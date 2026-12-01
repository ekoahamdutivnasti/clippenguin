# ============================================================================
# ClipPenguin — Clipboard Monitor & Writer
# Author:    ekoahamdutivnasti
# Website:   https://ekoahamdutivnasti.com/
# Instagram: https://www.instagram.com/ekoahamdutivnasti/?hl=en
# Copyright (c) 2026 ekoahamdutivnasti. All Rights Reserved.
# Unauthorized copying, redistribution, or modification without permission is prohibited.
# ============================================================================
"""GTK4 Clipboard monitor & writer for text and images."""

from __future__ import annotations

import hashlib
from typing import Callable, Optional

import gi

gi.require_version("Gdk", "4.0")
gi.require_version("Gtk", "4.0")
from gi.repository import Gdk, GLib

from .storage import ClipItem, Storage


class ClipboardMonitor:
    """Monitors the system clipboard via GTK4 Gdk.Clipboard and persists entries."""

    def __init__(
        self,
        storage: Storage,
        on_change: Optional[Callable[[], None]] = None,
    ) -> None:
        self.storage = storage
        self.on_change = on_change
        self.display = Gdk.Display.get_default()
        self.clipboard: Optional[Gdk.Clipboard] = (
            self.display.get_clipboard() if self.display else None
        )
        self._last_seen_hash: str = ""
        self._skip_self_hash: str = ""
        self._poll_id: Optional[int] = None

        if self.clipboard is not None:
            self.clipboard.connect("changed", self._on_clipboard_changed)

    def start(self) -> None:
        """Start periodic fallback polling (helpful on Wayland/X11 focus changes)."""
        self.check_now()
        if self._poll_id is None:
            self._poll_id = GLib.timeout_add(1200, self._poll_tick)

    def stop(self) -> None:
        if self._poll_id is not None:
            GLib.source_remove(self._poll_id)
            self._poll_id = None

    def _poll_tick(self) -> bool:
        self.check_now()
        return True

    def _on_clipboard_changed(self, _clipboard: Gdk.Clipboard) -> None:
        self.check_now()

    def check_now(self) -> None:
        """Inspect current clipboard formats and read text or image asynchronously."""
        if self.clipboard is None:
            return
        formats = self.clipboard.get_formats()
        if formats is None:
            return

        # Prefer image if clipboard holds an image (e.g. screenshot)
        if formats.contain_mime_type("image/png") or formats.contain_mime_type("image/jpeg") or formats.contain_mime_type("image/bmp"):
            self.clipboard.read_texture_async(None, self._on_texture_ready)
        elif formats.contain_mime_type("text/plain;charset=utf-8") or formats.contain_mime_type("text/plain") or formats.contain_gtype(str):
            self.clipboard.read_text_async(None, self._on_text_ready)

    def _on_text_ready(self, clipboard: Gdk.Clipboard, result) -> None:
        try:
            text = clipboard.read_text_finish(result)
        except Exception:
            return
        if not text or not text.strip():
            return

        h = hashlib.sha256(f"text:{text}".encode("utf-8")).hexdigest()
        if h == self._last_seen_hash:
            return
        self._last_seen_hash = h

        if h == self._skip_self_hash:
            self._skip_self_hash = ""
            return

        item = self.storage.add_text_clip(text)
        if item and self.on_change:
            self.on_change()

    def _on_texture_ready(self, clipboard: Gdk.Clipboard, result) -> None:
        try:
            texture = clipboard.read_texture_finish(result)
        except Exception:
            return
        if texture is None:
            return

        try:
            gbytes = texture.save_to_png_bytes()
            png_bytes = gbytes.get_data()
        except Exception:
            return
        if not png_bytes:
            return

        h = hashlib.sha256(b"image:" + png_bytes).hexdigest()
        if h == self._last_seen_hash:
            return
        self._last_seen_hash = h

        if h == self._skip_self_hash:
            self._skip_self_hash = ""
            return

        item = self.storage.add_image_clip(
            png_bytes, width=texture.get_width(), height=texture.get_height()
        )
        if item and self.on_change:
            self.on_change()

    # ── Copy Back Helpers ─────────────────────────────────────────────────

    def copy_text(self, text: str, record: bool = False) -> None:
        """Copy text to the system clipboard."""
        if self.clipboard is None:
            return
        h = hashlib.sha256(f"text:{text}".encode("utf-8")).hexdigest()
        if not record:
            self._skip_self_hash = h
            self._last_seen_hash = h
        self.clipboard.set(text)

    def copy_clip(self, item: ClipItem) -> bool:
        """Copy a stored ClipItem (text or image) back to the system clipboard."""
        if self.clipboard is None:
            return False

        if item.item_type == "image" and item.image_path:
            try:
                texture = Gdk.Texture.new_from_filename(item.image_path)
                self._skip_self_hash = item.content_hash
                self._last_seen_hash = item.content_hash
                self.clipboard.set(texture)
                return True
            except Exception:
                return False

        self.copy_text(item.content, record=False)
        return True
