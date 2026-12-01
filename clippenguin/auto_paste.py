# ============================================================================
# ClipPenguin — Direct Auto-Paste Helper (Wayland & X11)
# Author:    ekoahamdutivnasti
# Website:   https://ekoahamdutivnasti.com/
# Instagram: https://www.instagram.com/ekoahamdutivnasti/?hl=en
# Copyright (c) 2026 ekoahamdutivnasti. All Rights Reserved.
# Unauthorized copying, redistribution, or modification without permission is prohibited.
# ============================================================================
"""Simulates Ctrl+V after hiding ClipPenguin so clicked items paste directly.

Supports:
  1. Native Linux /dev/uinput (pure Python, works on Wayland & X11, zero deps)
  2. ydotool (Wayland & X11)
  3. wtype (wlroots Wayland compositors)
  4. xdotool (X11)
"""

from __future__ import annotations

import fcntl
import os
import shutil
import struct
import subprocess
import time
from typing import Optional

# Linux uinput ioctl constants (x86_64 / arm64)
_UI_SET_EVBIT = 0x40045564
_UI_SET_KEYBIT = 0x40045565
_UI_DEV_SETUP = 0x405C5503
_UI_DEV_CREATE = 0x5501
_UI_DEV_DESTROY = 0x5502

_EV_SYN = 0x00
_EV_KEY = 0x01
_SYN_REPORT = 0
_BUS_USB = 0x03

_KEY_LEFTCTRL = 29
_KEY_LEFTSHIFT = 42
_KEY_V = 47


class _UInputKeyboard:
    """Minimal persistent virtual keyboard using Linux /dev/uinput."""

    def __init__(self) -> None:
        self._fd: Optional[int] = None

    def ensure_open(self) -> bool:
        if self._fd is not None:
            return True
        if not os.access("/dev/uinput", os.W_OK):
            return False
        try:
            fd = os.open("/dev/uinput", os.O_WRONLY | os.O_NONBLOCK)
            fcntl.ioctl(fd, _UI_SET_EVBIT, _EV_KEY)
            fcntl.ioctl(fd, _UI_SET_KEYBIT, _KEY_LEFTCTRL)
            fcntl.ioctl(fd, _UI_SET_KEYBIT, _KEY_LEFTSHIFT)
            fcntl.ioctl(fd, _UI_SET_KEYBIT, _KEY_V)

            # struct uinput_setup (92 bytes): input_id (4xH) + name (80s) + ff_effects_max (I)
            setup = struct.pack(
                "HHHH80sI",
                _BUS_USB,
                0x1234,
                0x5678,
                1,
                b"ClipPenguin Virtual Keyboard",
                0,
            )
            fcntl.ioctl(fd, _UI_DEV_SETUP, setup)
            fcntl.ioctl(fd, _UI_DEV_CREATE)
            self._fd = fd
            # Give compositor a brief moment to register the new virtual keyboard
            time.sleep(0.08)
            return True
        except OSError:
            return False

    def _emit(self, ev_type: int, code: int, value: int) -> None:
        assert self._fd is not None
        now = time.time()
        sec = int(now)
        usec = int((now - sec) * 1_000_000)
        # struct input_event (24 bytes on 64-bit Linux): llHHi
        os.write(self._fd, struct.pack("llHHi", sec, usec, ev_type, code, value))

    def send_ctrl_v(self) -> bool:
        if not self.ensure_open():
            return False
        try:
            self._emit(_EV_KEY, _KEY_LEFTCTRL, 1)
            self._emit(_EV_SYN, _SYN_REPORT, 0)
            time.sleep(0.015)

            self._emit(_EV_KEY, _KEY_V, 1)
            self._emit(_EV_SYN, _SYN_REPORT, 0)
            time.sleep(0.015)

            self._emit(_EV_KEY, _KEY_V, 0)
            self._emit(_EV_SYN, _SYN_REPORT, 0)
            time.sleep(0.015)

            self._emit(_EV_KEY, _KEY_LEFTCTRL, 0)
            self._emit(_EV_SYN, _SYN_REPORT, 0)
            return True
        except OSError:
            self.close()
            return False

    def close(self) -> None:
        if self._fd is not None:
            try:
                fcntl.ioctl(self._fd, _UI_DEV_DESTROY)
            except OSError:
                pass
            try:
                os.close(self._fd)
            except OSError:
                pass
            self._fd = None


class AutoPaster:
    """Cross-desktop Ctrl+V simulator for ClipPenguin."""

    def __init__(self) -> None:
        self._uinput = _UInputKeyboard()
        # Pre-open virtual keyboard at startup if /dev/uinput is already writable
        self._uinput.ensure_open()

    def is_available(self) -> bool:
        if self._uinput._fd is not None or os.access("/dev/uinput", os.W_OK):
            return True
        if shutil.which("ydotool"):
            return True
        if shutil.which("wtype") and os.environ.get("WAYLAND_DISPLAY"):
            return True
        if shutil.which("xdotool") and os.environ.get("DISPLAY"):
            return True
        return False

    def paste(self) -> bool:
        """Simulate Ctrl+V into the currently focused window."""
        # 1. Native Linux /dev/uinput (fastest, works on Wayland + X11)
        if self._uinput.send_ctrl_v():
            return True

        # 2. ydotool fallback
        ydotool = shutil.which("ydotool")
        if ydotool:
            # Try ydotool 1.x keycode syntax, fallback to 0.1.x syntax
            res = subprocess.run(
                [ydotool, "key", "29:1", "47:1", "47:0", "29:0"],
                stdout=subprocess.DEVNULL,
                stderr=subprocess.DEVNULL,
            )
            if res.returncode == 0:
                return True
            res = subprocess.run(
                [ydotool, "key", "ctrl+v"],
                stdout=subprocess.DEVNULL,
                stderr=subprocess.DEVNULL,
            )
            if res.returncode == 0:
                return True

        # 3. wtype fallback (wlroots Wayland)
        wtype = shutil.which("wtype")
        if wtype and os.environ.get("WAYLAND_DISPLAY"):
            res = subprocess.run(
                [wtype, "-M", "ctrl", "-P", "v", "-p", "v", "-m", "ctrl"],
                stdout=subprocess.DEVNULL,
                stderr=subprocess.DEVNULL,
            )
            if res.returncode == 0:
                return True

        # 4. xdotool fallback (X11)
        xdotool = shutil.which("xdotool")
        if xdotool and os.environ.get("DISPLAY"):
            res = subprocess.run(
                [xdotool, "key", "--clearmodifiers", "ctrl+v"],
                stdout=subprocess.DEVNULL,
                stderr=subprocess.DEVNULL,
            )
            if res.returncode == 0:
                return True

        return False

    def close(self) -> None:
        self._uinput.close()
