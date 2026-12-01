<p align="center">
  <img src="https://cms.ekoahamdutivnasti.com/wp-content/uploads/2026/12/clippenguin.png" alt="ClipPenguin Logo" width="200" />
</p>

<h1 align="center">🐧 ClipPenguin</h1>

<p align="center"><strong>by <a href="https://ekoahamdutivnasti.com/">ekoahamdutivnasti</a></strong></p>

A sleek, Windows 11-inspired floating Clipboard History, Saved Clips, Emoji, Kaomoji, and Symbol manager for Linux — built natively with **Python 3 + GTK 4 + Libadwaita** (zero pip dependencies!).

## Features

- **Windows 11 Fluent Floating UI** — Rounded floating popup with top drag pill, Light & Dark theme toggle, and clean icon tab bar with blue active indicator.
- **Clipboard History (`📋`)** — Captures copied **text and images/screenshots**, with instant search and **Clear all** (preserves pinned/saved items).
- **Save & Pin Clips (`♥`)** — Pin any clipboard card so it persists across restarts and clears, add custom labels, export clips to `.txt`/`.png` files, or create reusable snippets with **+ Save New**.
- **Emoji Picker (`☺`)** — Searchable Noto Color Emoji picker with categories and **Recent** tracking.
- **Kaomoji (`;-)`) & Symbols (`%±`)** — Quick one-click copy for kaomojis, arrows, math, currency, and punctuation symbols.
- **Single-Instance & Daemon Mode** — Run in the background (`--daemon`) and toggle the popup anytime with a keyboard shortcut (`--toggle`).

## Requirements

Uses libraries already preinstalled on Ubuntu / GNOME Linux:
- Python 3.10+
- GTK 4 & Libadwaita (`python3-gi`, `gir1.2-gtk-4.0`, `gir1.2-adw-1`)
- `fonts-noto-color-emoji` (for color emojis)

## Quick Start

```bash
# Run directly
python3 main.py

# Or install desktop entry, icon, CLI command & autostart
chmod +x install.sh
./install.sh

# Enable Windows-like 1-click direct auto-paste (Wayland & X11)
sudo ./setup_autopaste.sh

# Then launch or toggle from anywhere
clippenguin --toggle
```

### Open directly to a specific tab

```bash
clippenguin --tab emoji
clippenguin --tab saved
clippenguin --tab clipboard
```

### Set a Windows-like Shortcut (`Super+Shift+V` or `Ctrl+Alt+V`)

On Ubuntu GNOME:
1. Open **Settings → Keyboard → View and Customize Shortcuts → Custom Shortcuts**
2. Click **+**
3. **Name:** `ClipPenguin`
4. **Command:** `/home/$USER/.local/bin/clippenguin --toggle`
5. **Shortcut:** Press `Super+Shift+V` (or `Ctrl+Alt+V`)

---
## Credits

Made with 🐧 by **ekoahamdutivnasti**
- 🌐 Website: [https://ekoahamdutivnasti.com/](https://ekoahamdutivnasti.com/)
- 📸 Instagram: [@ekoahamdutivnasti](https://www.instagram.com/ekoahamdutivnasti/?hl=en)
