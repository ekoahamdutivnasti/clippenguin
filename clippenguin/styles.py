# ============================================================================
# ClipPenguin — Fluent Light & Dark CSS Themes
# Author:    ekoahamdutivnasti
# Website:   https://ekoahamdutivnasti.com/
# Instagram: https://www.instagram.com/ekoahamdutivnasti/?hl=en
# Copyright (c) 2026 ekoahamdutivnasti. All Rights Reserved.
# Unauthorized copying, redistribution, or modification without permission is prohibited.
# ============================================================================
"""Windows 11 Fluent-inspired GTK4 CSS themes (Light & Dark) for ClipPenguin."""

from __future__ import annotations

BASE_CSS = """
window.clippenguin-window {
    background-color: @cp_bg;
    color: @cp_fg;
    border-radius: 14px;
    border: 1px solid @cp_border;
    font-family: "Ubuntu Sans", "Ubuntu", "Inter", "Segoe UI", sans-serif;
}

.cp-header {
    padding: 8px 12px 2px 12px;
    background: transparent;
}

.cp-drag-pill {
    min-width: 38px;
    min-height: 4px;
    border-radius: 99px;
    background-color: @cp_pill;
    margin-top: 4px;
    margin-bottom: 4px;
}

.cp-icon-btn {
    min-width: 28px;
    min-height: 28px;
    padding: 4px;
    border-radius: 8px;
    background: transparent;
    border: none;
    color: @cp_fg_muted;
    box-shadow: none;
}

.cp-icon-btn:hover {
    background-color: @cp_hover;
    color: @cp_fg;
}

/* ── Top Tab Bar (Windows 11 Win+V style) ─────────────────────────── */

.cp-tab-bar {
    padding: 4px 12px 6px 12px;
    border-bottom: 1px solid @cp_divider;
}

.cp-tab-btn {
    min-width: 46px;
    min-height: 36px;
    padding: 4px 8px;
    border-radius: 8px;
    background: transparent;
    border: none;
    box-shadow: none;
    color: @cp_fg_muted;
    font-size: 15px;
    font-weight: 500;
}

.cp-tab-btn:hover {
    background-color: @cp_hover;
    color: @cp_fg;
}

.cp-tab-btn.active {
    color: @cp_fg;
    font-weight: 700;
}

.cp-tab-indicator {
    min-height: 3px;
    min-width: 22px;
    border-radius: 99px;
    background-color: transparent;
    margin-top: 2px;
}

.cp-tab-indicator.active {
    background-color: @cp_accent;
}

/* ── Section Header & Controls ────────────────────────────────────── */

.cp-section-header {
    padding: 10px 14px 6px 14px;
}

.cp-section-title {
    font-size: 15px;
    font-weight: 600;
    color: @cp_fg;
}

.cp-clear-btn {
    padding: 4px 12px;
    min-height: 26px;
    border-radius: 6px;
    background-color: @cp_card_bg;
    border: 1px solid @cp_card_border;
    color: @cp_fg;
    font-size: 12px;
    font-weight: 500;
    box-shadow: 0 1px 2px rgba(0, 0, 0, 0.05);
}

.cp-clear-btn:hover {
    background-color: @cp_hover_strong;
}

.cp-accent-btn {
    padding: 4px 12px;
    min-height: 26px;
    border-radius: 6px;
    background-color: @cp_accent;
    border: none;
    color: #ffffff;
    font-size: 12px;
    font-weight: 600;
}

.cp-accent-btn:hover {
    opacity: 0.9;
}

.cp-search-entry {
    margin: 2px 14px 8px 14px;
    padding: 6px 10px;
    min-height: 32px;
    border-radius: 8px;
    background-color: @cp_card_bg;
    border: 1px solid @cp_card_border;
    color: @cp_fg;
    font-size: 13px;
}

.cp-search-entry:focus-within {
    border-color: @cp_accent;
}

/* ── Clipboard Cards ──────────────────────────────────────────────── */

.cp-list-box {
    padding: 2px 14px 12px 14px;
}

.cp-card {
    background-color: @cp_card_bg;
    border: 1px solid @cp_card_border;
    border-radius: 10px;
    padding: 10px 12px;
    margin-bottom: 8px;
    box-shadow: 0 1px 3px rgba(0, 0, 0, 0.06);
}

.cp-card:hover {
    background-color: @cp_card_hover;
    border-color: @cp_card_border_hover;
}

.cp-card.pinned {
    border-left: 3px solid @cp_accent;
}

.cp-card-title {
    font-size: 11px;
    font-weight: 700;
    color: @cp_accent;
    margin-bottom: 2px;
}

.cp-card-text {
    font-size: 13px;
    color: @cp_fg;
}

.cp-card-meta {
    font-size: 11px;
    color: @cp_fg_muted;
    margin-top: 4px;
}

.cp-card-action {
    min-width: 26px;
    min-height: 26px;
    padding: 3px;
    border-radius: 6px;
    background: transparent;
    border: none;
    box-shadow: none;
    color: @cp_fg_muted;
    font-size: 13px;
}

.cp-card-action:hover {
    background-color: @cp_hover;
    color: @cp_fg;
}

.cp-card-action.pinned {
    color: @cp_accent;
}

.cp-thumb {
    border-radius: 6px;
    border: 1px solid @cp_card_border;
}

/* ── Emoji / Kaomoji / Symbols ────────────────────────────────────── */

.cp-cat-bar {
    padding: 0px 14px 6px 14px;
}

.cp-cat-pill {
    padding: 3px 9px;
    min-height: 24px;
    border-radius: 99px;
    background: transparent;
    border: 1px solid transparent;
    color: @cp_fg_muted;
    font-size: 11px;
    font-weight: 600;
    box-shadow: none;
}

.cp-cat-pill:hover {
    background-color: @cp_hover;
    color: @cp_fg;
}

.cp-cat-pill.active {
    background-color: @cp_accent_soft;
    color: @cp_accent;
    border-color: @cp_accent_soft;
}

.cp-emoji-btn {
    min-width: 38px;
    min-height: 38px;
    padding: 2px;
    border-radius: 8px;
    background: transparent;
    border: none;
    box-shadow: none;
    font-family: "Noto Color Emoji", "Apple Color Emoji", "Segoe UI Emoji", sans-serif;
    font-size: 21px;
}

.cp-emoji-btn:hover {
    background-color: @cp_hover;
}

.cp-kaomoji-btn {
    padding: 6px 10px;
    min-height: 34px;
    border-radius: 8px;
    background-color: @cp_card_bg;
    border: 1px solid @cp_card_border;
    color: @cp_fg;
    font-size: 13px;
    box-shadow: none;
}

.cp-kaomoji-btn:hover {
    background-color: @cp_card_hover;
    border-color: @cp_accent;
}

.cp-symbol-btn {
    min-width: 40px;
    min-height: 38px;
    padding: 4px;
    border-radius: 8px;
    background-color: @cp_card_bg;
    border: 1px solid @cp_card_border;
    color: @cp_fg;
    font-size: 16px;
    box-shadow: none;
}

.cp-symbol-btn:hover {
    background-color: @cp_card_hover;
    border-color: @cp_accent;
}

/* ── Empty State & Footer & Toast ─────────────────────────────────── */

.cp-empty-title {
    font-size: 14px;
    font-weight: 600;
    color: @cp_fg;
}

.cp-empty-sub {
    font-size: 12px;
    color: @cp_fg_muted;
}

.cp-footer {
    padding: 6px 14px 8px 14px;
    border-top: 1px solid @cp_divider;
}

.cp-brand {
    font-size: 11px;
    font-weight: 600;
    color: @cp_fg_muted;
}

.cp-toast {
    background-color: @cp_accent;
    color: #ffffff;
    padding: 6px 14px;
    border-radius: 99px;
    font-size: 12px;
    font-weight: 600;
    margin-bottom: 12px;
    box-shadow: 0 4px 12px rgba(0, 0, 0, 0.25);
}
"""

LIGHT_VARS = """
@define-color cp_bg #eef2f9;
@define-color cp_fg #1a1d24;
@define-color cp_fg_muted #5b6475;
@define-color cp_border rgba(0, 0, 0, 0.12);
@define-color cp_divider rgba(0, 0, 0, 0.08);
@define-color cp_pill #94a3b8;
@define-color cp_hover rgba(0, 0, 0, 0.06);
@define-color cp_hover_strong rgba(0, 0, 0, 0.09);
@define-color cp_card_bg #ffffff;
@define-color cp_card_hover #f8faff;
@define-color cp_card_border rgba(0, 0, 0, 0.08);
@define-color cp_card_border_hover rgba(0, 103, 192, 0.35);
@define-color cp_accent #0067c0;
@define-color cp_accent_soft rgba(0, 103, 192, 0.13);
"""

DARK_VARS = """
@define-color cp_bg #20232b;
@define-color cp_fg #f3f6fc;
@define-color cp_fg_muted #9aa4b8;
@define-color cp_border rgba(255, 255, 255, 0.10);
@define-color cp_divider rgba(255, 255, 255, 0.08);
@define-color cp_pill #64748b;
@define-color cp_hover rgba(255, 255, 255, 0.08);
@define-color cp_hover_strong rgba(255, 255, 255, 0.13);
@define-color cp_card_bg #2b2f3a;
@define-color cp_card_hover #323745;
@define-color cp_card_border rgba(255, 255, 255, 0.08);
@define-color cp_card_border_hover rgba(76, 194, 255, 0.45);
@define-color cp_accent #4cc2ff;
@define-color cp_accent_soft rgba(76, 194, 255, 0.16);
"""


def get_css(theme: str) -> str:
    """Return the complete CSS string for 'light' or 'dark'."""
    vars_block = DARK_VARS if theme == "dark" else LIGHT_VARS
    return vars_block + "\n" + BASE_CSS
