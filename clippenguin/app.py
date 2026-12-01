# ============================================================================
# ClipPenguin — Single-Instance Application
# Author:    ekoahamdutivnasti
# Website:   https://ekoahamdutivnasti.com/
# Instagram: https://www.instagram.com/ekoahamdutivnasti/?hl=en
# Copyright (c) 2026 ekoahamdutivnasti. All Rights Reserved.
# Unauthorized copying, redistribution, or modification without permission is prohibited.
# ============================================================================
"""Single-instance GTK4/Libadwaita Application for ClipPenguin."""

from __future__ import annotations

import os
import subprocess
import sys
from pathlib import Path
from typing import Optional

import gi

gi.require_version("Gtk", "4.0")
gi.require_version("Adw", "1")
from gi.repository import Adw, Gio, GLib

from . import APP_ID
from .auto_paste import AutoPaster
from .clipboard_monitor import ClipboardMonitor
from .storage import Storage
from .ui import ClipPenguinWindow


class ClipPenguinApp(Adw.Application):
    """Main application class with single-instance toggle & daemon support."""

    def __init__(self) -> None:
        super().__init__(
            application_id=APP_ID,
            flags=Gio.ApplicationFlags.HANDLES_COMMAND_LINE,
        )
        self.storage: Optional[Storage] = None
        self.monitor: Optional[ClipboardMonitor] = None
        self.auto_paster: Optional[AutoPaster] = None
        self.window: Optional[ClipPenguinWindow] = None
        self._watcher_proc: Optional[subprocess.Popen] = None
        self._watcher_watch_id: Optional[int] = None
        self._daemon_mode = False

        self.add_main_option(
            "daemon",
            ord("d"),
            GLib.OptionFlags.NONE,
            GLib.OptionArg.NONE,
            "Run in background daemon mode (closing hides the window)",
            None,
        )
        self.add_main_option(
            "toggle",
            ord("t"),
            GLib.OptionFlags.NONE,
            GLib.OptionArg.NONE,
            "Toggle window visibility if already running",
            None,
        )
        self.add_main_option(
            "tab",
            0,
            GLib.OptionFlags.NONE,
            GLib.OptionArg.STRING,
            "Open directly to a tab: clipboard, saved, emoji, kaomoji, symbols",
            "TAB",
        )

    def do_startup(self) -> None:
        Adw.Application.do_startup(self)
        from gi.repository import Gtk
        Gtk.Window.set_default_icon_name(APP_ID)
        self.storage = Storage()
        self.auto_paster = AutoPaster()
        self.monitor = ClipboardMonitor(
            self.storage,
            on_change=self._on_clipboard_updated,
        )
        self.monitor.start()
        self._start_watcher()

    def _start_watcher(self) -> None:
        """Spawn the background X11/XWayland watcher so every copy is captured even when hidden."""
        if not os.environ.get("DISPLAY"):
            return
        project_root = str(Path(__file__).resolve().parent.parent)
        env = os.environ.copy()
        env["GDK_BACKEND"] = "x11"
        env["PYTHONPATH"] = (
            f"{project_root}:{env['PYTHONPATH']}"
            if env.get("PYTHONPATH")
            else project_root
        )
        try:
            self._watcher_proc = subprocess.Popen(
                [sys.executable, "-m", "clippenguin.watcher"],
                stdout=subprocess.PIPE,
                stderr=subprocess.DEVNULL,
                text=True,
                bufsize=1,
                env=env,
            )
            if self._watcher_proc.stdout is not None:
                self._watcher_watch_id = GLib.io_add_watch(
                    self._watcher_proc.stdout,
                    GLib.IOCondition.IN | GLib.IOCondition.HUP,
                    self._on_watcher_output,
                )
        except OSError:
            self._watcher_proc = None

    def _on_watcher_output(self, source, condition) -> bool:
        if condition & GLib.IOCondition.HUP:
            self._watcher_watch_id = None
            return False
        try:
            line = source.readline()
        except Exception:
            return False
        if not line:
            self._watcher_watch_id = None
            return False
        if line.strip() == "UPDATED":
            self._on_clipboard_updated()
        return True

    def _stop_watcher(self) -> None:
        if self._watcher_watch_id is not None:
            GLib.source_remove(self._watcher_watch_id)
            self._watcher_watch_id = None
        if self._watcher_proc is not None:
            try:
                self._watcher_proc.terminate()
                self._watcher_proc.wait(timeout=2)
            except Exception:
                try:
                    self._watcher_proc.kill()
                except Exception:
                    pass
            self._watcher_proc = None

    def _on_clipboard_updated(self) -> None:
        if self.window is not None:
            self.window.refresh_all()

    def _ensure_window(self) -> ClipPenguinWindow:
        if self.window is None:
            assert self.storage is not None and self.monitor is not None
            self.window = ClipPenguinWindow(
                application=self,
                storage=self.storage,
                monitor=self.monitor,
                auto_paster=self.auto_paster,
                daemon_mode=self._daemon_mode,
            )
        return self.window

    def do_command_line(self, command_line: Gio.ApplicationCommandLine) -> int:
        opts = command_line.get_options_dict().end().unpack()
        is_daemon = bool(opts.get("daemon", False))
        is_toggle = bool(opts.get("toggle", False))
        tab = opts.get("tab")

        if is_daemon and self.window is None:
            self._daemon_mode = True
            self.hold()
            self._ensure_window()
            # Stay hidden on initial daemon startup
            return 0

        win = self._ensure_window()
        if is_daemon:
            self._daemon_mode = True
            win.daemon_mode = True

        if tab in ("clipboard", "saved", "emoji", "kaomoji", "symbols"):
            win._switch_tab(tab)

        if is_toggle and win.get_visible() and win.is_active():
            win.set_visible(False)
        else:
            assert self.monitor is not None
            self.monitor.check_now()
            win.refresh_all()
            win.set_visible(True)
            win.present()

        return 0

    def do_shutdown(self) -> None:
        self._stop_watcher()
        if self.auto_paster is not None:
            self.auto_paster.close()
        if self.monitor is not None:
            self.monitor.stop()
        if self.storage is not None:
            self.storage.close()
        Adw.Application.do_shutdown(self)


def main(argv: Optional[list[str]] = None) -> int:
    app = ClipPenguinApp()
    return app.run(sys.argv if argv is None else argv)
