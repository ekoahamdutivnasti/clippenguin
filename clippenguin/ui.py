# ============================================================================
# ClipPenguin — Floating Window UI
# Author:    ekoahamdutivnasti
# Website:   https://ekoahamdutivnasti.com/
# Instagram: https://www.instagram.com/ekoahamdutivnasti/?hl=en
# Copyright (c) 2026 ekoahamdutivnasti. All Rights Reserved.
# Unauthorized copying, redistribution, or modification without permission is prohibited.
# ============================================================================
"""Windows 11-inspired GTK4 floating window UI for ClipPenguin."""

from __future__ import annotations

import datetime
from pathlib import Path
from typing import Dict, List, Optional

import gi

gi.require_version("Gdk", "4.0")
gi.require_version("Gtk", "4.0")
gi.require_version("Adw", "1")
from gi.repository import Adw, Gdk, Gio, GLib, Gtk, Pango

from . import APP_NAME, AUTHOR, INSTAGRAM_URL, WEBSITE_URL
from .auto_paste import AutoPaster
from .clipboard_monitor import ClipboardMonitor
from .data import EMOJI_CATEGORIES, KAOMOJI_CATEGORIES, SYMBOL_CATEGORIES
from .storage import ClipItem, Storage
from .styles import get_css


def _format_time(ts: float) -> str:
    dt = datetime.datetime.fromtimestamp(ts)
    now = datetime.datetime.now()
    delta = now - dt
    if delta.total_seconds() < 60:
        return "Just now"
    if delta.total_seconds() < 3600:
        mins = int(delta.total_seconds() // 60)
        return f"{mins}m ago"
    if dt.date() == now.date():
        return dt.strftime("%I:%M %p").lstrip("0")
    return dt.strftime("%b %d, %I:%M %p")


class ClipPenguinWindow(Gtk.ApplicationWindow):
    """Floating Windows 11-style Clipboard & Emoji popup window."""

    def __init__(
        self,
        application: Adw.Application,
        storage: Storage,
        monitor: ClipboardMonitor,
        auto_paster: Optional[AutoPaster] = None,
        daemon_mode: bool = False,
    ) -> None:
        super().__init__(application=application, title=f"{APP_NAME} by {AUTHOR}")
        self.storage = storage
        self.monitor = monitor
        self.auto_paster = auto_paster
        self.daemon_mode = daemon_mode

        self.set_default_size(380, 500)
        self.set_size_request(340, 420)
        self.set_decorated(False)
        self.add_css_class("clippenguin-window")

        # CSS provider for Light/Dark Fluent theme
        self._css_provider = Gtk.CssProvider()
        Gtk.StyleContext.add_provider_for_display(
            Gdk.Display.get_default(),
            self._css_provider,
            Gtk.STYLE_PROVIDER_PRIORITY_APPLICATION,
        )

        saved_theme = self.storage.get_setting("theme", "light")
        self._theme = saved_theme if saved_theme in ("light", "dark") else "light"
        self._apply_theme(self._theme)

        self._toast_timeout_id: Optional[int] = None
        self._tab_buttons: Dict[str, Gtk.Button] = {}
        self._tab_indicators: Dict[str, Gtk.Widget] = {}
        self._active_tab = "clipboard"
        self._active_emoji_cat = "Smileys"
        self._active_kaomoji_cat = "All"
        self._active_symbol_cat = "All"

        # Keyboard shortcuts (Escape to hide/close)
        key_ctrl = Gtk.EventControllerKey()
        key_ctrl.connect("key-pressed", self._on_key_pressed)
        self.add_controller(key_ctrl)

        # Refresh clipboard when window gains focus (crucial on Wayland!)
        self.connect("notify::is-active", self._on_active_changed)
        self.connect("close-request", self._on_close_request)

        # Root overlay (for floating toast notifications)
        self._overlay = Gtk.Overlay()
        self.set_child(self._overlay)

        root_box = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=0)
        self._overlay.set_child(root_box)

        # Toast label overlay
        self._toast_label = Gtk.Label(label="")
        self._toast_label.add_css_class("cp-toast")
        self._toast_label.set_halign(Gtk.Align.CENTER)
        self._toast_label.set_valign(Gtk.Align.END)
        self._toast_label.set_visible(False)
        self._toast_label.set_can_target(False)
        self._overlay.add_overlay(self._toast_label)

        # 1. Top Draggable Header Bar (Theme toggle | Drag Pill | Close X)
        root_box.append(self._build_header())

        # 2. Windows 11-Style Icon Tab Bar
        root_box.append(self._build_tab_bar())

        # 3. Main Stack of Pages
        self._stack = Gtk.Stack()
        self._stack.set_transition_type(Gtk.StackTransitionType.CROSSFADE)
        self._stack.set_transition_duration(120)
        self._stack.set_vexpand(True)
        root_box.append(self._stack)

        self._stack.add_named(self._build_saved_page(), "saved")
        self._stack.add_named(self._build_emoji_page(), "emoji")
        self._stack.add_named(self._build_kaomoji_page(), "kaomoji")
        self._stack.add_named(self._build_symbols_page(), "symbols")
        self._stack.add_named(self._build_clipboard_page(), "clipboard")

        # 4. Subtle Branding Footer
        root_box.append(self._build_footer())

        # Activate default Clipboard tab
        self._switch_tab("clipboard")
        self.refresh_all()

    # ── Theme ─────────────────────────────────────────────────────────────

    def _apply_theme(self, theme: str) -> None:
        self._theme = theme
        self._css_provider.load_from_string(get_css(theme))
        self.storage.set_setting("theme", theme)
        if hasattr(self, "_theme_btn"):
            self._theme_btn.set_label("☀️" if theme == "dark" else "🌙")
            self._theme_btn.set_tooltip_text(
                "Switch to Light Theme" if theme == "dark" else "Switch to Dark Theme"
            )

    def _toggle_theme(self, _btn: Gtk.Button) -> None:
        self._apply_theme("dark" if self._theme == "light" else "light")

    # ── Header & Tab Bar ──────────────────────────────────────────────────

    def _build_header(self) -> Gtk.Widget:
        handle = Gtk.WindowHandle()
        header = Gtk.CenterBox()
        header.add_css_class("cp-header")
        handle.set_child(header)

        # Left: Theme Toggle
        self._theme_btn = Gtk.Button(label="🌙" if self._theme == "light" else "☀️")
        self._theme_btn.add_css_class("cp-icon-btn")
        self._theme_btn.set_tooltip_text("Toggle Light / Dark Theme")
        self._theme_btn.connect("clicked", self._toggle_theme)
        header.set_start_widget(self._theme_btn)

        # Center: Windows 11-style drag handle pill
        pill = Gtk.Box()
        pill.add_css_class("cp-drag-pill")
        pill.set_valign(Gtk.Align.CENTER)
        pill.set_halign(Gtk.Align.CENTER)
        header.set_center_widget(pill)

        # Right: Close button
        close_btn = Gtk.Button(label="✕")
        close_btn.add_css_class("cp-icon-btn")
        close_btn.set_tooltip_text("Close (Esc)")
        close_btn.connect("clicked", lambda _b: self._close_or_hide())
        header.set_end_widget(close_btn)

        return handle

    def _build_tab_bar(self) -> Gtk.Widget:
        bar = Gtk.Box(orientation=Gtk.Orientation.HORIZONTAL, spacing=4)
        bar.add_css_class("cp-tab-bar")
        bar.set_homogeneous(True)

        tabs = [
            ("saved", "♥", "Saved & Pinned Clips"),
            ("emoji", "☺", "Emojis"),
            ("kaomoji", ";-)", "Kaomoji"),
            ("symbols", "%±", "Symbols"),
            ("clipboard", "📋", "Clipboard History"),
        ]

        for tab_id, icon_text, tooltip in tabs:
            col = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=0)
            col.set_halign(Gtk.Align.CENTER)

            btn = Gtk.Button(label=icon_text)
            btn.add_css_class("cp-tab-btn")
            btn.set_tooltip_text(tooltip)
            btn.connect("clicked", lambda _b, tid=tab_id: self._switch_tab(tid))

            indicator = Gtk.Box()
            indicator.add_css_class("cp-tab-indicator")
            indicator.set_halign(Gtk.Align.CENTER)

            col.append(btn)
            col.append(indicator)
            bar.append(col)

            self._tab_buttons[tab_id] = btn
            self._tab_indicators[tab_id] = indicator

        return bar

    def _switch_tab(self, tab_id: str) -> None:
        self._active_tab = tab_id
        self._stack.set_visible_child_name(tab_id)
        for tid, btn in self._tab_buttons.items():
            ind = self._tab_indicators[tid]
            if tid == tab_id:
                btn.add_css_class("active")
                ind.add_css_class("active")
            else:
                btn.remove_css_class("active")
                ind.remove_css_class("active")

        if tab_id == "clipboard":
            self.monitor.check_now()
            self._refresh_clipboard_list()
        elif tab_id == "saved":
            self._refresh_saved_list()
        elif tab_id == "emoji":
            self._refresh_emoji_grid()

    def _build_footer(self) -> Gtk.Widget:
        footer = Gtk.CenterBox()
        footer.add_css_class("cp-footer")

        safe_ig = GLib.markup_escape_text(INSTAGRAM_URL)
        safe_web = GLib.markup_escape_text(WEBSITE_URL)
        brand = Gtk.Label()
        brand.set_markup(
            f'🐧 {APP_NAME} · by '
            f'<a href="{safe_web}">{AUTHOR}</a> · '
            f'<a href="{safe_ig}">Instagram</a>'
        )
        brand.add_css_class("cp-brand")
        brand.connect("activate-link", self._on_open_link)
        footer.set_center_widget(brand)
        return footer

    def _on_open_link(self, _label: Gtk.Label, uri: str) -> bool:
        launcher = Gtk.UriLauncher.new(uri)
        launcher.launch(self, None, None)
        return True

    # ── Clipboard History Page ────────────────────────────────────────────

    def _build_clipboard_page(self) -> Gtk.Widget:
        page = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=0)

        # Header: "Clipboard" + "Clear all"
        hdr = Gtk.Box(orientation=Gtk.Orientation.HORIZONTAL, spacing=8)
        hdr.add_css_class("cp-section-header")
        self._clip_title_lbl = Gtk.Label(label="Clipboard")
        self._clip_title_lbl.add_css_class("cp-section-title")
        self._clip_title_lbl.set_hexpand(True)
        self._clip_title_lbl.set_xalign(0.0)
        hdr.append(self._clip_title_lbl)

        clear_btn = Gtk.Button(label="Clear all")
        clear_btn.add_css_class("cp-clear-btn")
        clear_btn.set_tooltip_text("Clear unpinned clipboard history (keeps saved items)")
        clear_btn.connect("clicked", self._on_clear_all)
        hdr.append(clear_btn)
        page.append(hdr)

        # Search entry
        self._clip_search = Gtk.SearchEntry()
        self._clip_search.set_placeholder_text("Search clipboard history...")
        self._clip_search.add_css_class("cp-search-entry")
        self._clip_search.connect("search-changed", lambda _e: self._refresh_clipboard_list())
        page.append(self._clip_search)

        # Scrollable cards list
        scroll = Gtk.ScrolledWindow()
        scroll.set_vexpand(True)
        scroll.set_policy(Gtk.PolicyType.NEVER, Gtk.PolicyType.AUTOMATIC)

        self._clip_list_box = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=0)
        self._clip_list_box.add_css_class("cp-list-box")
        scroll.set_child(self._clip_list_box)
        page.append(scroll)

        return page

    def _refresh_clipboard_list(self) -> None:
        self._clear_box(self._clip_list_box)
        query = self._clip_search.get_text() if hasattr(self, "_clip_search") else ""
        items = self.storage.list_clips(pinned_only=False, search=query)

        if hasattr(self, "_clip_title_lbl"):
            self._clip_title_lbl.set_label(
                f"Clipboard ({len(items)})" if items else "Clipboard"
            )

        if not items:
            self._clip_list_box.append(
                self._build_empty_state(
                    "📋",
                    "Your clipboard is empty",
                    "Copy any text or screenshot and it will appear here.",
                )
            )
            return

        for item in items:
            self._clip_list_box.append(self._build_clip_card(item))

    def _on_clear_all(self, _btn: Gtk.Button) -> None:
        removed = self.storage.clear_unpinned()
        self.refresh_all()
        if removed:
            self.show_toast(f"Cleared {removed} unpinned item{'s' if removed != 1 else ''}")
        else:
            self.show_toast("No unpinned items to clear")

    # ── Saved / Pinned Clips Page ─────────────────────────────────────────

    def _build_saved_page(self) -> Gtk.Widget:
        page = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=0)

        hdr = Gtk.Box(orientation=Gtk.Orientation.HORIZONTAL, spacing=8)
        hdr.add_css_class("cp-section-header")
        title = Gtk.Label(label="Saved Clips")
        title.add_css_class("cp-section-title")
        title.set_hexpand(True)
        title.set_xalign(0.0)
        hdr.append(title)

        add_btn = Gtk.Button(label="+ Save New")
        add_btn.add_css_class("cp-accent-btn")
        add_btn.set_tooltip_text("Create a new saved snippet")
        add_btn.connect("clicked", self._on_new_snippet_dialog)
        hdr.append(add_btn)
        page.append(hdr)

        self._saved_search = Gtk.SearchEntry()
        self._saved_search.set_placeholder_text("Search saved clips...")
        self._saved_search.add_css_class("cp-search-entry")
        self._saved_search.connect("search-changed", lambda _e: self._refresh_saved_list())
        page.append(self._saved_search)

        scroll = Gtk.ScrolledWindow()
        scroll.set_vexpand(True)
        scroll.set_policy(Gtk.PolicyType.NEVER, Gtk.PolicyType.AUTOMATIC)

        self._saved_list_box = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=0)
        self._saved_list_box.add_css_class("cp-list-box")
        scroll.set_child(self._saved_list_box)
        page.append(scroll)

        return page

    def _refresh_saved_list(self) -> None:
        self._clear_box(self._saved_list_box)
        query = self._saved_search.get_text() if hasattr(self, "_saved_search") else ""
        items = self.storage.list_clips(pinned_only=True, search=query)

        if not items:
            self._saved_list_box.append(
                self._build_empty_state(
                    "📌",
                    "No saved clips yet",
                    "Pin any clipboard item or click '+ Save New' to keep snippets forever.",
                )
            )
            return

        for item in items:
            self._saved_list_box.append(self._build_clip_card(item))

    def _on_new_snippet_dialog(self, _btn: Gtk.Button) -> None:
        dialog = Gtk.Window(
            transient_for=self,
            modal=True,
            title="Save New Snippet",
            default_width=340,
            default_height=250,
        )
        dialog.add_css_class("clippenguin-window")

        box = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=10)
        box.set_margin_top(16)
        box.set_margin_bottom(16)
        box.set_margin_start(16)
        box.set_margin_end(16)
        dialog.set_child(box)

        lbl = Gtk.Label(label="Save a reusable snippet")
        lbl.add_css_class("cp-section-title")
        lbl.set_xalign(0.0)
        box.append(lbl)

        title_entry = Gtk.Entry()
        title_entry.set_placeholder_text("Label (optional, e.g. Email, Address)")
        box.append(title_entry)

        text_view = Gtk.TextView()
        text_view.set_wrap_mode(Gtk.WrapMode.WORD_CHAR)
        text_view.set_vexpand(True)
        frame = Gtk.Frame()
        scroll = Gtk.ScrolledWindow()
        scroll.set_min_content_height(100)
        scroll.set_child(text_view)
        frame.set_child(scroll)
        box.append(frame)

        btn_row = Gtk.Box(orientation=Gtk.Orientation.HORIZONTAL, spacing=8)
        btn_row.set_halign(Gtk.Align.END)

        cancel_btn = Gtk.Button(label="Cancel")
        cancel_btn.add_css_class("cp-clear-btn")
        cancel_btn.connect("clicked", lambda _b: dialog.close())
        btn_row.append(cancel_btn)

        save_btn = Gtk.Button(label="Save")
        save_btn.add_css_class("cp-accent-btn")

        def do_save(_b: Gtk.Button) -> None:
            buf = text_view.get_buffer()
            start, end = buf.get_bounds()
            text = buf.get_text(start, end, False).strip()
            if not text:
                return
            self.storage.add_text_clip(
                text, is_pinned=True, title=title_entry.get_text().strip()
            )
            dialog.close()
            self.refresh_all()
            self.show_toast("Snippet saved!")

        save_btn.connect("clicked", do_save)
        btn_row.append(save_btn)
        box.append(btn_row)

        dialog.present()

    # ── Clipboard Card Widget ─────────────────────────────────────────────

    def _build_clip_card(self, item: ClipItem) -> Gtk.Widget:
        card = Gtk.Box(orientation=Gtk.Orientation.HORIZONTAL, spacing=8)
        card.add_css_class("cp-card")
        if item.is_pinned:
            card.add_css_class("pinned")

        # Clickable content area (copies item on click)
        content_box = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=2)
        content_box.set_hexpand(True)
        content_box.set_valign(Gtk.Align.CENTER)

        click = Gtk.GestureClick()
        click.connect("released", lambda _g, _n, _x, _y, it=item: self._on_copy_clip(it))
        content_box.add_controller(click)

        if item.title:
            title_lbl = Gtk.Label(label=item.title)
            title_lbl.add_css_class("cp-card-title")
            title_lbl.set_xalign(0.0)
            title_lbl.set_ellipsize(Pango.EllipsizeMode.END)
            content_box.append(title_lbl)

        if item.item_type == "image" and item.image_path and Path(item.image_path).exists():
            pic = Gtk.Picture.new_for_filename(item.image_path)
            pic.set_content_fit(Gtk.ContentFit.CONTAIN)
            pic.set_size_request(-1, 84)
            pic.set_can_shrink(True)
            pic.add_css_class("cp-thumb")
            content_box.append(pic)

            meta = Gtk.Label(label=f"{item.content} · {_format_time(item.updated_at)}")
            meta.add_css_class("cp-card-meta")
            meta.set_xalign(0.0)
            content_box.append(meta)
        else:
            preview = item.content.strip().replace("\r\n", "\n")
            lines = preview.split("\n")
            if len(lines) > 3:
                preview = "\n".join(lines[:3]) + " …"
            if len(preview) > 220:
                preview = preview[:220] + "…"

            text_lbl = Gtk.Label(label=preview)
            text_lbl.add_css_class("cp-card-text")
            text_lbl.set_xalign(0.0)
            text_lbl.set_wrap(True)
            text_lbl.set_wrap_mode(Pango.WrapMode.WORD_CHAR)
            text_lbl.set_lines(3)
            text_lbl.set_ellipsize(Pango.EllipsizeMode.END)
            content_box.append(text_lbl)

            meta = Gtk.Label(label=_format_time(item.updated_at))
            meta.add_css_class("cp-card-meta")
            meta.set_xalign(0.0)
            content_box.append(meta)

        card.append(content_box)

        # Right-side action column (top: ... menu, bottom: Pin/Save icon — matches Windows 11!)
        actions = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=4)
        actions.set_valign(Gtk.Align.FILL)

        menu_btn = Gtk.MenuButton(label="•••")
        menu_btn.add_css_class("cp-card-action")
        menu_btn.set_tooltip_text("More options")
        menu_btn.set_popover(self._build_card_popover(item))
        actions.append(menu_btn)

        spacer = Gtk.Box()
        spacer.set_vexpand(True)
        actions.append(spacer)

        pin_btn = Gtk.Button(label="📌")
        pin_btn.add_css_class("cp-card-action")
        if item.is_pinned:
            pin_btn.add_css_class("pinned")
            pin_btn.set_tooltip_text("Unpin / remove from Saved")
        else:
            pin_btn.set_tooltip_text("Pin / Save clip")
        pin_btn.connect("clicked", lambda _b, it=item: self._on_toggle_pin(it))
        actions.append(pin_btn)

        card.append(actions)
        return card

    def _build_card_popover(self, item: ClipItem) -> Gtk.Popover:
        pop = Gtk.Popover()
        box = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=2)
        box.set_margin_top(4)
        box.set_margin_bottom(4)
        box.set_margin_start(4)
        box.set_margin_end(4)

        def add_item(label: str, callback) -> None:
            btn = Gtk.Button(label=label)
            btn.add_css_class("flat")
            btn.set_halign(Gtk.Align.FILL)

            def _wrapped(_b):
                pop.popdown()
                callback()

            btn.connect("clicked", _wrapped)
            box.append(btn)

        add_item("📋  Copy only", lambda: self._on_copy_clip(item, auto_paste=False))
        add_item(
            "📌  Unpin" if item.is_pinned else "📌  Save / Pin",
            lambda: self._on_toggle_pin(item),
        )
        if item.item_type == "text":
            add_item("🏷️  Add / Edit Label", lambda: self._on_label_dialog(item))
        add_item("💾  Export to File...", lambda: self._on_export_clip(item))
        add_item("🗑️  Delete", lambda: self._on_delete_clip(item))

        pop.set_child(box)
        return pop

    def _trigger_auto_paste(self, fallback_msg: str) -> None:
        """Hide window to restore focus to the previous app, then send Ctrl+V."""
        if self.auto_paster is not None and self.auto_paster.is_available():
            self.set_visible(False)

            def _do_paste() -> bool:
                assert self.auto_paster is not None
                self.auto_paster.paste()
                return False

            GLib.timeout_add(130, _do_paste)
        else:
            self.show_toast(fallback_msg)

    def _on_copy_clip(self, item: ClipItem, auto_paste: bool = True) -> None:
        if self.monitor.copy_clip(item):
            if auto_paste:
                self._trigger_auto_paste("Copied! Run sudo ./setup_autopaste.sh for auto-paste")
            else:
                self.show_toast("Copied to clipboard!")
        else:
            self.show_toast("Could not copy item")

    def _on_toggle_pin(self, item: ClipItem) -> None:
        pinned = self.storage.toggle_pin(item.id)
        self.refresh_all()
        self.show_toast("Saved to pinned clips!" if pinned else "Unpinned clip")

    def _on_delete_clip(self, item: ClipItem) -> None:
        self.storage.delete_clip(item.id)
        self.refresh_all()
        self.show_toast("Deleted")

    def _on_label_dialog(self, item: ClipItem) -> None:
        dialog = Gtk.Window(
            transient_for=self,
            modal=True,
            title="Label Clip",
            default_width=300,
        )
        dialog.add_css_class("clippenguin-window")
        box = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=10)
        box.set_margin_top(14)
        box.set_margin_bottom(14)
        box.set_margin_start(14)
        box.set_margin_end(14)
        dialog.set_child(box)

        entry = Gtk.Entry()
        entry.set_text(item.title)
        entry.set_placeholder_text("Enter label (e.g. Work Email)")
        box.append(entry)

        row = Gtk.Box(orientation=Gtk.Orientation.HORIZONTAL, spacing=8)
        row.set_halign(Gtk.Align.END)
        cancel = Gtk.Button(label="Cancel")
        cancel.add_css_class("cp-clear-btn")
        cancel.connect("clicked", lambda _b: dialog.close())
        save = Gtk.Button(label="Save")
        save.add_css_class("cp-accent-btn")

        def do_save(_w=None) -> None:
            self.storage.update_clip_title(item.id, entry.get_text())
            dialog.close()
            self.refresh_all()
            self.show_toast("Label saved!")

        entry.connect("activate", do_save)
        save.connect("clicked", do_save)
        row.append(cancel)
        row.append(save)
        box.append(row)
        dialog.present()

    def _on_export_clip(self, item: ClipItem) -> None:
        dialog = Gtk.FileDialog()
        if item.item_type == "image":
            dialog.set_initial_name("clippenguin-image.png")
        else:
            dialog.set_initial_name("clippenguin-clip.txt")

        def on_done(dlg: Gtk.FileDialog, res) -> None:
            try:
                gfile = dlg.save_finish(res)
            except Exception:
                return
            if gfile is None:
                return
            dest = Path(gfile.get_path())
            try:
                if item.item_type == "image" and item.image_path:
                    dest.write_bytes(Path(item.image_path).read_bytes())
                else:
                    dest.write_text(item.content, encoding="utf-8")
                self.show_toast(f"Saved to {dest.name}")
            except OSError:
                self.show_toast("Failed to save file")

        dialog.save(self, None, on_done)

    # ── Emoji Picker Page ─────────────────────────────────────────────────

    def _build_emoji_page(self) -> Gtk.Widget:
        page = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=0)

        hdr = Gtk.Box(orientation=Gtk.Orientation.HORIZONTAL, spacing=8)
        hdr.add_css_class("cp-section-header")
        title = Gtk.Label(label="Emoji")
        title.add_css_class("cp-section-title")
        title.set_xalign(0.0)
        hdr.append(title)
        page.append(hdr)

        self._emoji_search = Gtk.SearchEntry()
        self._emoji_search.set_placeholder_text("Search emojis (e.g. heart, penguin, fire)...")
        self._emoji_search.add_css_class("cp-search-entry")
        self._emoji_search.connect("search-changed", lambda _e: self._refresh_emoji_grid())
        page.append(self._emoji_search)

        # Category pills bar
        cat_scroll = Gtk.ScrolledWindow()
        cat_scroll.set_policy(Gtk.PolicyType.AUTOMATIC, Gtk.PolicyType.NEVER)
        cat_box = Gtk.Box(orientation=Gtk.Orientation.HORIZONTAL, spacing=4)
        cat_box.add_css_class("cp-cat-bar")
        cat_scroll.set_child(cat_box)
        page.append(cat_scroll)

        self._emoji_cat_btns: Dict[str, Gtk.Button] = {}
        cats = ["Recent"] + list(EMOJI_CATEGORIES.keys())
        for cat in cats:
            btn = Gtk.Button(label=cat)
            btn.add_css_class("cp-cat-pill")
            if cat == self._active_emoji_cat:
                btn.add_css_class("active")
            btn.connect("clicked", lambda _b, c=cat: self._select_emoji_cat(c))
            cat_box.append(btn)
            self._emoji_cat_btns[cat] = btn

        # Emoji Grid
        scroll = Gtk.ScrolledWindow()
        scroll.set_vexpand(True)
        scroll.set_policy(Gtk.PolicyType.NEVER, Gtk.PolicyType.AUTOMATIC)

        self._emoji_flow = Gtk.FlowBox()
        self._emoji_flow.set_valign(Gtk.Align.START)
        self._emoji_flow.set_max_children_per_line(8)
        self._emoji_flow.set_min_children_per_line(6)
        self._emoji_flow.set_selection_mode(Gtk.SelectionMode.NONE)
        self._emoji_flow.set_homogeneous(True)
        self._emoji_flow.set_margin_start(12)
        self._emoji_flow.set_margin_end(12)
        self._emoji_flow.set_margin_bottom(12)
        scroll.set_child(self._emoji_flow)
        page.append(scroll)

        return page

    def _select_emoji_cat(self, cat: str) -> None:
        self._active_emoji_cat = cat
        for c, btn in self._emoji_cat_btns.items():
            if c == cat:
                btn.add_css_class("active")
            else:
                btn.remove_css_class("active")
        self._refresh_emoji_grid()

    def _refresh_emoji_grid(self) -> None:
        self._clear_flowbox(self._emoji_flow)
        query = self._emoji_search.get_text().strip().lower()

        emojis: List[str] = []
        if query:
            seen = set()
            for entries in EMOJI_CATEGORIES.values():
                for em, kw in entries:
                    if em not in seen and (query in kw or query in em):
                        emojis.append(em)
                        seen.add(em)
        elif self._active_emoji_cat == "Recent":
            emojis = self.storage.get_recent_emojis()
            if not emojis:
                emojis = ["🐧", "😀", "😂", "❤️", "👍", "🔥", "✨", "🎉", "🙏", "😎", "🚀", "✅"]
        else:
            emojis = [em for em, _ in EMOJI_CATEGORIES.get(self._active_emoji_cat, [])]

        for em in emojis:
            btn = Gtk.Button(label=em)
            btn.add_css_class("cp-emoji-btn")
            btn.connect("clicked", lambda _b, e=em: self._on_pick_emoji(e))
            self._emoji_flow.append(btn)

    def _on_pick_emoji(self, emoji: str) -> None:
        self.storage.record_emoji(emoji)
        self.monitor.copy_text(emoji, record=False)
        self._trigger_auto_paste(f"Copied {emoji}")

    # ── Kaomoji Page ──────────────────────────────────────────────────────

    def _build_kaomoji_page(self) -> Gtk.Widget:
        page = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=0)

        hdr = Gtk.Box(orientation=Gtk.Orientation.HORIZONTAL, spacing=8)
        hdr.add_css_class("cp-section-header")
        title = Gtk.Label(label="Kaomoji")
        title.add_css_class("cp-section-title")
        title.set_xalign(0.0)
        hdr.append(title)
        page.append(hdr)

        cat_scroll = Gtk.ScrolledWindow()
        cat_scroll.set_policy(Gtk.PolicyType.AUTOMATIC, Gtk.PolicyType.NEVER)
        cat_box = Gtk.Box(orientation=Gtk.Orientation.HORIZONTAL, spacing=4)
        cat_box.add_css_class("cp-cat-bar")
        cat_scroll.set_child(cat_box)
        page.append(cat_scroll)

        self._kaomoji_cat_btns: Dict[str, Gtk.Button] = {}
        for cat in ["All"] + list(KAOMOJI_CATEGORIES.keys()):
            btn = Gtk.Button(label=cat)
            btn.add_css_class("cp-cat-pill")
            if cat == self._active_kaomoji_cat:
                btn.add_css_class("active")
            btn.connect("clicked", lambda _b, c=cat: self._select_kaomoji_cat(c))
            cat_box.append(btn)
            self._kaomoji_cat_btns[cat] = btn

        scroll = Gtk.ScrolledWindow()
        scroll.set_vexpand(True)
        scroll.set_policy(Gtk.PolicyType.NEVER, Gtk.PolicyType.AUTOMATIC)

        self._kaomoji_flow = Gtk.FlowBox()
        self._kaomoji_flow.set_valign(Gtk.Align.START)
        self._kaomoji_flow.set_max_children_per_line(3)
        self._kaomoji_flow.set_selection_mode(Gtk.SelectionMode.NONE)
        self._kaomoji_flow.set_row_spacing(6)
        self._kaomoji_flow.set_column_spacing(6)
        self._kaomoji_flow.set_margin_start(14)
        self._kaomoji_flow.set_margin_end(14)
        self._kaomoji_flow.set_margin_top(4)
        self._kaomoji_flow.set_margin_bottom(12)
        scroll.set_child(self._kaomoji_flow)
        page.append(scroll)

        self._refresh_kaomoji_grid()
        return page

    def _select_kaomoji_cat(self, cat: str) -> None:
        self._active_kaomoji_cat = cat
        for c, btn in self._kaomoji_cat_btns.items():
            if c == cat:
                btn.add_css_class("active")
            else:
                btn.remove_css_class("active")
        self._refresh_kaomoji_grid()

    def _refresh_kaomoji_grid(self) -> None:
        self._clear_flowbox(self._kaomoji_flow)
        items: List[str] = []
        if self._active_kaomoji_cat == "All":
            for lst in KAOMOJI_CATEGORIES.values():
                items.extend(lst)
        else:
            items = KAOMOJI_CATEGORIES.get(self._active_kaomoji_cat, [])

        for k in items:
            btn = Gtk.Button(label=k)
            btn.add_css_class("cp-kaomoji-btn")
            btn.connect("clicked", lambda _b, s=k: self._copy_symbol(s))
            self._kaomoji_flow.append(btn)

    # ── Symbols Page ──────────────────────────────────────────────────────

    def _build_symbols_page(self) -> Gtk.Widget:
        page = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=0)

        hdr = Gtk.Box(orientation=Gtk.Orientation.HORIZONTAL, spacing=8)
        hdr.add_css_class("cp-section-header")
        title = Gtk.Label(label="Symbols")
        title.add_css_class("cp-section-title")
        title.set_xalign(0.0)
        hdr.append(title)
        page.append(hdr)

        self._symbol_search = Gtk.SearchEntry()
        self._symbol_search.set_placeholder_text("Search symbols (e.g. arrow, rupee, pi)...")
        self._symbol_search.add_css_class("cp-search-entry")
        self._symbol_search.connect("search-changed", lambda _e: self._refresh_symbols_grid())
        page.append(self._symbol_search)

        cat_scroll = Gtk.ScrolledWindow()
        cat_scroll.set_policy(Gtk.PolicyType.AUTOMATIC, Gtk.PolicyType.NEVER)
        cat_box = Gtk.Box(orientation=Gtk.Orientation.HORIZONTAL, spacing=4)
        cat_box.add_css_class("cp-cat-bar")
        cat_scroll.set_child(cat_box)
        page.append(cat_scroll)

        self._symbol_cat_btns: Dict[str, Gtk.Button] = {}
        for cat in ["All"] + list(SYMBOL_CATEGORIES.keys()):
            btn = Gtk.Button(label=cat)
            btn.add_css_class("cp-cat-pill")
            if cat == self._active_symbol_cat:
                btn.add_css_class("active")
            btn.connect("clicked", lambda _b, c=cat: self._select_symbol_cat(c))
            cat_box.append(btn)
            self._symbol_cat_btns[cat] = btn

        scroll = Gtk.ScrolledWindow()
        scroll.set_vexpand(True)
        scroll.set_policy(Gtk.PolicyType.NEVER, Gtk.PolicyType.AUTOMATIC)

        self._symbol_flow = Gtk.FlowBox()
        self._symbol_flow.set_valign(Gtk.Align.START)
        self._symbol_flow.set_max_children_per_line(7)
        self._symbol_flow.set_min_children_per_line(5)
        self._symbol_flow.set_selection_mode(Gtk.SelectionMode.NONE)
        self._symbol_flow.set_row_spacing(6)
        self._symbol_flow.set_column_spacing(6)
        self._symbol_flow.set_margin_start(14)
        self._symbol_flow.set_margin_end(14)
        self._symbol_flow.set_margin_top(4)
        self._symbol_flow.set_margin_bottom(12)
        scroll.set_child(self._symbol_flow)
        page.append(scroll)

        self._refresh_symbols_grid()
        return page

    def _select_symbol_cat(self, cat: str) -> None:
        self._active_symbol_cat = cat
        for c, btn in self._symbol_cat_btns.items():
            if c == cat:
                btn.add_css_class("active")
            else:
                btn.remove_css_class("active")
        self._refresh_symbols_grid()

    def _refresh_symbols_grid(self) -> None:
        self._clear_flowbox(self._symbol_flow)
        query = self._symbol_search.get_text().strip().lower()

        entries = []
        if query:
            for lst in SYMBOL_CATEGORIES.values():
                for sym, kw in lst:
                    if query in kw or query in sym:
                        entries.append((sym, kw))
        elif self._active_symbol_cat == "All":
            for lst in SYMBOL_CATEGORIES.values():
                entries.extend(lst)
        else:
            entries = SYMBOL_CATEGORIES.get(self._active_symbol_cat, [])

        for sym, kw in entries:
            btn = Gtk.Button(label=sym)
            btn.add_css_class("cp-symbol-btn")
            btn.set_tooltip_text(kw)
            btn.connect("clicked", lambda _b, s=sym: self._copy_symbol(s))
            self._symbol_flow.append(btn)

    def _copy_symbol(self, text: str) -> None:
        self.monitor.copy_text(text, record=False)
        self._trigger_auto_paste(f"Copied {text}")

    # ── Helpers ───────────────────────────────────────────────────────────

    def refresh_all(self) -> None:
        self._refresh_clipboard_list()
        self._refresh_saved_list()

    def show_toast(self, message: str, duration_ms: int = 1600) -> None:
        if self._toast_timeout_id is not None:
            GLib.source_remove(self._toast_timeout_id)
            self._toast_timeout_id = None
        self._toast_label.set_label(message)
        self._toast_label.set_visible(True)
        self._toast_timeout_id = GLib.timeout_add(duration_ms, self._hide_toast)

    def _hide_toast(self) -> bool:
        self._toast_label.set_visible(False)
        self._toast_timeout_id = None
        return False

    def _build_empty_state(self, icon: str, heading: str, sub: str) -> Gtk.Widget:
        box = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=6)
        box.set_valign(Gtk.Align.CENTER)
        box.set_halign(Gtk.Align.CENTER)
        box.set_margin_top(48)
        box.set_margin_bottom(24)

        ico = Gtk.Label(label=icon)
        ico.set_markup(f'<span size="28000">{icon}</span>')
        box.append(ico)

        t = Gtk.Label(label=heading)
        t.add_css_class("cp-empty-title")
        box.append(t)

        s = Gtk.Label(label=sub)
        s.add_css_class("cp-empty-sub")
        s.set_wrap(True)
        s.set_justify(Gtk.Justification.CENTER)
        s.set_max_width_chars(32)
        box.append(s)
        return box

    @staticmethod
    def _clear_box(box: Gtk.Box) -> None:
        child = box.get_first_child()
        while child is not None:
            nxt = child.get_next_sibling()
            box.remove(child)
            child = nxt

    @staticmethod
    def _clear_flowbox(fb: Gtk.FlowBox) -> None:
        child = fb.get_first_child()
        while child is not None:
            nxt = child.get_next_sibling()
            fb.remove(child)
            child = nxt

    # ── Events ────────────────────────────────────────────────────────────

    def _on_active_changed(self, _win, _pspec) -> None:
        if self.is_active():
            self.monitor.check_now()

    def _on_key_pressed(self, _ctrl, keyval: int, _keycode: int, _state) -> bool:
        if keyval == Gdk.KEY_Escape:
            self._close_or_hide()
            return True
        return False

    def _close_or_hide(self) -> None:
        if self.daemon_mode:
            self.set_visible(False)
        else:
            self.close()

    def _on_close_request(self, _win) -> bool:
        if self.daemon_mode:
            self.set_visible(False)
            return True
        return False
