"""Tests for the settings UI server: auth, config API, uploads."""

from __future__ import annotations

import json
import socket
import threading
import urllib.error
import urllib.request
from importlib.resources import files

import pytest

from ai_coding_alerts import config as cfg
from ai_coding_alerts import webui


@pytest.fixture()
def server(aia_home):
    """Run a real UI server on a random port against the temp data dir."""
    state = webui.UIState()
    from http.server import ThreadingHTTPServer

    httpd = ThreadingHTTPServer(("127.0.0.1", 0), webui.make_handler(state))
    thread = threading.Thread(target=httpd.serve_forever, daemon=True)
    thread.start()
    port = httpd.server_address[1]
    base = f"http://127.0.0.1:{port}/{state.token}"
    yield base, state, port
    httpd.shutdown()
    httpd.server_close()


def get(url):
    with urllib.request.urlopen(url) as response:
        return json.loads(response.read())


def post(url, data=None, raw=None, headers=None):
    if raw is not None:
        body = raw
    elif data is not None:
        body = json.dumps(data).encode()
    else:
        body = b""
    request = urllib.request.Request(url, data=body, method="POST")
    for key, value in (headers or {}).items():
        request.add_header(key, value)
    if data is not None:
        request.add_header("Content-Type", "application/json")
    with urllib.request.urlopen(request) as response:
        return json.loads(response.read())


def test_index_serves_html(server):
    base, _, _ = server
    with urllib.request.urlopen(base + "/") as response:
        html = response.read().decode()
    assert "AI Coding Alerts" in html
    assert "text/html" in response.headers["Content-Type"]


def test_wrong_token_forbidden(server):
    _, _, port = server
    with pytest.raises(urllib.error.HTTPError) as excinfo:
        urllib.request.urlopen(f"http://127.0.0.1:{port}/wrong-token/api/state")
    assert excinfo.value.code == 403


def test_state_endpoint(server):
    base, _, _ = server
    state = get(base + "/api/state")
    assert state["ok"] is True
    assert "config" in state and "hooks" in state and "sounds" in state
    assert state["config"]["enabled"] is True


def test_config_save_roundtrip(server):
    base, _, _ = server
    result = post(base + "/api/config", data={"dedupe_seconds": 8, "popup_colors": {"attention": "#112233"}})
    assert result["ok"] is True
    config = cfg.load_config()
    assert config["dedupe_seconds"] == 8
    assert config["popup_colors"]["attention"] == "#112233"
    # untouched keys intact
    assert config["popup"] is True


def test_config_rejects_unknown_keys(server):
    base, _, _ = server
    post(base + "/api/config", data={"evil_key": "x", "dedupe_seconds": 3})
    raw = cfg.load_raw_config()
    assert "evil_key" not in raw
    assert raw["dedupe_seconds"] == 3


def test_sound_upload_and_listing(server):
    base, _, _ = server
    payload = b"FAKEAUDIO" * 100
    result = post(base + "/api/sound/upload?name=my%20sound!.wav", raw=payload)
    assert result["ok"] is True
    assert result["name"] == "my_sound_.wav" or "my" in result["name"]
    state = get(base + "/api/state")
    user_sounds = state["sounds"]["user"]
    assert any("my" in s["name"] for s in user_sounds)


def test_sound_upload_rejects_bad_extension(server):
    base, _, _ = server
    with pytest.raises(urllib.error.HTTPError) as excinfo:
        post(base + "/api/sound/upload?name=evil.exe", raw=b"MZ")
    assert excinfo.value.code == 400


def test_sound_upload_empty_rejected(server):
    base, _, _ = server
    with pytest.raises(urllib.error.HTTPError):
        post(base + "/api/sound/upload?name=x.wav", raw=b"")


def test_filename_sanitization():
    assert webui.sanitize_filename("../../etc/passwd") == "passwd"
    assert webui.sanitize_filename("my file (1).mp3") == "my_file_1.mp3"
    assert len(webui.sanitize_filename("x" * 200)) <= 80


def test_snooze_endpoints(server):
    base, _, _ = server
    post(base + "/api/snooze", data={"minutes": 5})
    state = get(base + "/api/snooze-state")
    assert state["remaining"] > 250
    post(base + "/api/unsnooze")
    state = get(base + "/api/snooze-state")
    assert state["remaining"] == 0


def test_unknown_route_404(server):
    base, _, _ = server
    with pytest.raises(urllib.error.HTTPError) as excinfo:
        urllib.request.urlopen(base + "/api/nonexistent")
    assert excinfo.value.code == 404


def test_serve_uses_requested_port(monkeypatch, capsys):
    probe = socket.socket()
    probe.bind(("127.0.0.1", 0))
    requested_port = probe.getsockname()[1]
    probe.close()

    monkeypatch.setattr(webui.ThreadingHTTPServer, "serve_forever", lambda self: None)
    assert webui.serve(open_browser=False, port=requested_port) == 0
    assert f"http://127.0.0.1:{requested_port}/" in capsys.readouterr().out


def test_serve_reports_busy_fixed_port(capsys):
    busy = socket.socket()
    busy.bind(("127.0.0.1", 0))
    busy.listen()
    try:
        result = webui.serve(open_browser=False, port=busy.getsockname()[1])
    finally:
        busy.close()
    assert result == 1
    assert "Could not start settings UI" in capsys.readouterr().err


def test_ui_cli_forwards_port(monkeypatch):
    from ai_coding_alerts import cli

    calls = {}

    def fake_serve(*, open_browser, port):
        calls["open_browser"] = open_browser
        calls["port"] = port
        return 0

    monkeypatch.setattr(cli.webui, "serve", fake_serve)
    assert cli.main(["ui", "--no-browser", "--port", "8765"]) == 0
    assert calls == {"open_browser": False, "port": 8765}


@pytest.mark.parametrize("bad_port", ["0", "65536", "abc"])
def test_ui_cli_rejects_invalid_port(bad_port):
    from ai_coding_alerts import cli

    with pytest.raises(SystemExit):
        cli.build_parser().parse_args(["ui", "--port", bad_port])


def test_state_includes_viral_sound_statuses(server):
    base, _, _ = server
    state = get(base + "/api/state")
    viral = state["viral_sounds"]
    assert len(viral) >= 10
    first = viral[0]
    assert {"id", "title", "category", "duration_seconds", "source_page", "path", "downloaded"} <= first.keys()
    assert all(item["downloaded"] is False for item in viral)


def test_install_viral_endpoint_downloads_selected_sound(server, monkeypatch, tmp_path):
    base, _, _ = server
    target = tmp_path / "selected.mp3"
    calls = []

    def fake_download(sound_id):
        calls.append(sound_id)
        target.write_bytes(b"ID3" + b"x" * 200)
        return {
            "ok": True,
            "id": sound_id,
            "title": "cevap versene",
            "category": "attention",
            "filename": target.name,
            "path": str(target),
            "already_exists": False,
        }

    monkeypatch.setattr(webui.viral_sounds, "download_sound", fake_download)
    result = post(base + "/api/sound/install-viral", data={"id": "cevap-versene"})
    assert result["ok"] is True
    assert result["path"] == str(target)
    assert calls == ["cevap-versene"]


def test_install_viral_endpoint_rejects_unknown_sound(server):
    base, _, _ = server
    with pytest.raises(urllib.error.HTTPError) as excinfo:
        post(base + "/api/sound/install-viral", data={"id": "missing-id"})
    assert excinfo.value.code == 404


def test_index_contains_viral_sound_browser(server):
    base, _, _ = server
    with urllib.request.urlopen(base + "/") as response:
        html = response.read().decode()
    assert "viral-list" in html
    assert "downloadViral" in html
    assert "Turkish viral sounds" in html


def test_ui_renders_dynamic_content_without_innerhtml():
    html = files("ai_coding_alerts").joinpath("assets/webui.html").read_text(encoding="utf-8")
    assert "innerHTML" not in html
    assert "replaceChildren" in html
