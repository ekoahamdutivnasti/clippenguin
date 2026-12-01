# ============================================================================
# ClipPenguin — Background X11/XWayland Clipboard Watcher
# Author:    ekoahamdutivnasti
# Website:   https://ekoahamdutivnasti.com/
# Instagram: https://www.instagram.com/ekoahamdutivnasti/?hl=en
# Copyright (c) 2026 ekoahamdutivnasti. All Rights Reserved.
# Unauthorized copying, redistribution, or modification without permission is prohibited.
# ============================================================================
"""Background X11/XWayland clipboard watcher for ClipPenguin.

Runs under GDK_BACKEND=x11 so it can capture every clipboard change (text and
screenshots/images) in the background on both Wayland (via XWayland) and X11,
even while the main ClipPenguin popup window is hidden or unfocused.
"""

from __future__ import annotations

import hashlib
import os
import signal
import sys

# Force X11 backend before importing GTK so unfocused clipboard reads work on Wayland via XWayland
os.environ["GDK_BACKEND"] = "x11"

import gi

gi.require_version("Gdk", "4.0")
gi.require_version("Gtk", "4.0")
from gi.repository import Gdk, GLib, Gtk

from .storage import Storage


class BackgroundWatcher:
    def __init__(self) -> None:
        self.storage = Storage()
        self.display = Gdk.Display.get_default()
        self.clipboard = self.display.get_clipboard() if self.display else None
        self._last_hash = ""
        self._reading = False
        self.loop = GLib.MainLoop()

        if self.clipboard is not None:
            self.clipboard.connect("changed", self._on_changed)

    def start(self) -> None:
        self._check_clipboard()
        # Fast 500ms fallback poll in addition to instant `changed` signal
        GLib.timeout_add(500, self._poll)
        self.loop.run()

    def stop(self) -> None:
        self.loop.quit()
        self.storage.close()

    def _poll(self) -> bool:
        self._check_clipboard()
        return True

    def _on_changed(self, _clipboard: Gdk.Clipboard) -> None:
        self._check_clipboard()

    def _check_clipboard(self) -> None:
        if self.clipboard is None or self._reading:
            return
        formats = self.clipboard.get_formats()
        if formats is None:
            return

        if (
            formats.contain_mime_type("image/png")
            or formats.contain_mime_type("image/jpeg")
            or formats.contain_mime_type("image/bmp")
        ):
            self._reading = True
            self.clipboard.read_texture_async(None, self._on_texture)
        elif (
            formats.contain_mime_type("text/plain;charset=utf-8")
            or formats.contain_mime_type("text/plain")
            or formats.contain_mime_type("UTF8_STRING")
            or formats.contain_gtype(str)
        ):
            self._reading = True
            self.clipboard.read_text_async(None, self._on_text)

    def _notify_parent(self) -> None:
        try:
            sys.stdout.write("UPDATED\n")
            sys.stdout.flush()
        except BrokenPipeError:
            self.stop()

    def _on_text(self, clipboard: Gdk.Clipboard, result) -> None:
        self._reading = False
        try:
            text = clipboard.read_text_finish(result)
        except Exception:
            return
        if not text or not text.strip():
            return

        h = hashlib.sha256(f"text:{text}".encode("utf-8")).hexdigest()
        if h == self._last_hash:
            return
        self._last_hash = h

        item = self.storage.add_text_clip(text)
        if item:
            self._notify_parent()

    def _on_texture(self, clipboard: Gdk.Clipboard, result) -> None:
        self._reading = False
        try:
            texture = clipboard.read_texture_finish(result)
        except Exception:
            return
        if texture is None:
            return

        try:
            png_bytes = texture.save_to_png_bytes().get_data()
        except Exception:
            return
        if not png_bytes:
            return

        h = hashlib.sha256(b"image:" + png_bytes).hexdigest()
        if h == self._last_hash:
            return
        self._last_hash = h

        item = self.storage.add_image_clip(
            png_bytes, width=texture.get_width(), height=texture.get_height()
        )
        if item:
            self._notify_parent()


def main() -> int:
    Gtk.init()
    watcher = BackgroundWatcher()

    def _handle_sig(_sig, _frame) -> None:
        GLib.idle_add(watcher.stop)

    signal.signal(signal.SIGINT, _handle_sig)
    signal.signal(signal.SIGTERM, _handle_sig)
    watcher.start()
    return 0


if __name__ == "__main__":
    sys.exit(main())
