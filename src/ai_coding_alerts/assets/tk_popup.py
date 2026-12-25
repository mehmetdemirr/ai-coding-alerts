"""Standalone cross-platform fallback popup using tkinter (stdlib).

Executed as a detached subprocess:
    python tk_popup.py --kind attention --title T --message M --subtitle S --duration 0

Duration 0 means the popup stays until dismissed. Click anywhere, press
Esc/Return or the Close button to dismiss.
"""

from __future__ import annotations

import argparse
import contextlib
import sys

COLORS = {
    "attention": ("#b3261e", "#ffffff"),
    "complete": ("#1a7f37", "#ffffff"),
    "info": ("#0b5cad", "#ffffff"),
}


def parse_args(argv: list[str]) -> argparse.Namespace:
    parser = argparse.ArgumentParser()
    parser.add_argument("--kind", default="info")
    parser.add_argument("--title", default="AI Coding Alerts")
    parser.add_argument("--message", default="")
    parser.add_argument("--subtitle", default="")
    parser.add_argument("--duration", type=float, default=8.0)
    parser.add_argument("--accent", default="")
    parser.add_argument("--hint", default="Click or press Esc to dismiss")
    parser.add_argument("--button", default="OK")
    parser.add_argument("--width", type=int, default=620)
    parser.add_argument("--height", type=int, default=220)
    parser.add_argument("--position", default="center")
    return parser.parse_args(argv)


def main(argv: list[str]) -> int:
    args = parse_args(argv)
    try:
        import tkinter as tk
    except Exception:
        return 1

    accent, foreground = COLORS.get(args.kind, COLORS["info"])
    if args.accent:
        candidate = args.accent if args.accent.startswith("#") else f"#{args.accent}"
        if len(candidate) == 7:
            accent = candidate

    root = tk.Tk()
    root.title(args.title or "AI Coding Alerts")
    root.configure(bg=accent)
    with contextlib.suppress(Exception):
        root.attributes("-topmost", True)

    width, height = max(320, args.width), max(140, args.height)
    screen_w = root.winfo_screenwidth()
    screen_h = root.winfo_screenheight()
    x = max(0, (screen_w - width) // 2)
    margin = 60
    if args.position == "top":
        y = margin
    elif args.position == "bottom":
        y = max(0, screen_h - height - margin)
    else:
        y = max(0, int((screen_h - height) / 2))
    root.geometry(f"{width}x{height}+{x}+{y}")

    inner = tk.Frame(root, bg=accent, padx=28, pady=20)
    inner.pack(fill="both", expand=True)

    title_text = args.title or "AI Coding Alerts"
    tk.Label(
        inner,
        text=title_text,
        bg=accent,
        fg=foreground,
        font=("Helvetica", 22, "bold"),
        anchor="w",
        justify="left",
    ).pack(fill="x")

    if args.subtitle:
        tk.Label(
            inner,
            text=args.subtitle,
            bg=accent,
            fg=foreground,
            font=("Helvetica", 13),
            anchor="w",
            justify="left",
        ).pack(fill="x", pady=(4, 0))

    if args.message and args.message != title_text:
        tk.Label(
            inner,
            text=args.message,
            bg=accent,
            fg=foreground,
            font=("Helvetica", 15),
            anchor="w",
            justify="left",
            wraplength=width - 70,
        ).pack(fill="x", pady=(10, 0))

    def close(_event=None) -> None:
        with contextlib.suppress(Exception):
            root.destroy()

    if args.hint:
        tk.Label(
            inner,
            text=args.hint,
            bg=accent,
            fg=foreground,
            font=("Helvetica", 10),
            anchor="w",
        ).pack(side="bottom", anchor="w")

    button = tk.Button(
        inner,
        text=args.button,
        command=close,
        font=("Helvetica", 13, "bold"),
        padx=18,
        pady=4,
    )
    button.pack(side="bottom", anchor="e", pady=(14, 0))

    root.bind("<Escape>", close)
    root.bind("<Return>", close)
    root.bind("<Button-1>", close)
    for child in inner.winfo_children():
        if child is not button:
            child.bind("<Button-1>", close)

    if args.duration and args.duration > 0:
        root.after(int(args.duration * 1000), close)

    try:
        root.lift()
        root.focus_force()
    except Exception:
        pass

    try:
        root.mainloop()
    except Exception:
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
