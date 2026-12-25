"""Platform detection and adapter factory."""

from __future__ import annotations

import sys
from functools import lru_cache

from .base import Platform


@lru_cache(maxsize=1)
def get_platform() -> Platform:
    if sys.platform == "darwin":
        from .macos import MacOSPlatform

        return MacOSPlatform()
    if sys.platform == "win32":
        from .windows import WindowsPlatform

        return WindowsPlatform()
    if sys.platform.startswith(("linux", "freebsd", "openbsd")):
        from .linux import LinuxPlatform

        return LinuxPlatform()
    return Platform()
