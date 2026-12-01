#!/usr/bin/env bash
# ============================================================================
# ClipPenguin Installer
# Author:    ekoahamdutivnasti
# Website:   https://ekoahamdutivnasti.com/
# Instagram: https://www.instagram.com/ekoahamdutivnasti/?hl=en
# Copyright (c) 2026 ekoahamdutivnasti. All Rights Reserved.
# Unauthorized copying, redistribution, or modification without permission is prohibited.
# ============================================================================
set -euo pipefail

APP_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
BIN_DIR="$HOME/.local/bin"
APPS_DIR="$HOME/.local/share/applications"
ICONS_DIR="$HOME/.local/share/icons/hicolor/256x256/apps"
AUTOSTART_DIR="$HOME/.config/autostart"

mkdir -p "$BIN_DIR" "$APPS_DIR" "$ICONS_DIR" "$AUTOSTART_DIR"

# 1. Install executable launcher in ~/.local/bin/clippenguin
cat > "$BIN_DIR/clippenguin" <<EOF
#!/usr/bin/env bash
exec python3 "$APP_DIR/main.py" "\$@"
EOF
chmod +x "$BIN_DIR/clippenguin"
chmod +x "$APP_DIR/main.py"

# 2. Install PNG icon under both app_id and short name (remove legacy SVG)
rm -f "$HOME/.local/share/icons/hicolor/scalable/apps/clippenguin.svg"
cp "$APP_DIR/assets/clippenguin.png" "$ICONS_DIR/clippenguin.png"
cp "$APP_DIR/assets/clippenguin.png" "$ICONS_DIR/com.ekoahamdutivnasti.clippenguin.png"

# 3. Install desktop entry matching GTK4 application_id (fixes Wayland dock icon!)
rm -f "$APPS_DIR/clippenguin.desktop"
cat > "$APPS_DIR/com.ekoahamdutivnasti.clippenguin.desktop" <<EOF
[Desktop Entry]
Type=Application
Name=ClipPenguin
GenericName=Clipboard & Emoji Manager
Comment=Windows 11-style Clipboard & Emoji Manager for Linux by ekoahamdutivnasti
Exec=$BIN_DIR/clippenguin --toggle
Icon=$ICONS_DIR/com.ekoahamdutivnasti.clippenguin.png
Terminal=false
Categories=Utility;GTK;
Keywords=clipboard;emoji;kaomoji;symbols;paste;history;clippenguin;
StartupWMClass=com.ekoahamdutivnasti.clippenguin
StartupNotify=false
EOF

# 4. Install autostart entry (daemon mode)
cat > "$AUTOSTART_DIR/clippenguin.desktop" <<EOF
[Desktop Entry]
Type=Application
Name=ClipPenguin Daemon
Comment=Background clipboard monitor for ClipPenguin by ekoahamdutivnasti
Exec=$BIN_DIR/clippenguin --daemon
Icon=$ICONS_DIR/com.ekoahamdutivnasti.clippenguin.png
Terminal=false
X-GNOME-Autostart-enabled=true
EOF

update-desktop-database "$APPS_DIR" 2>/dev/null || true
gtk-update-icon-cache -f "$HOME/.local/share/icons/hicolor" 2>/dev/null || true

echo "✅ ClipPenguin installed!"
echo "   • CLI command:  clippenguin (make sure ~/.local/bin is in your PATH)"
echo "   • App Launcher: Search 'ClipPenguin' in your application menu"
echo "   • Autostart:    Enabled in $AUTOSTART_DIR/clippenguin.desktop"
echo ""
echo "💡 Tip: To bind a Windows-like shortcut (e.g. Super+Shift+V or Ctrl+Alt+V) on Ubuntu GNOME:"
echo "   Settings → Keyboard → View and Customize Shortcuts → Custom Shortcuts → +"
echo "   Name:     ClipPenguin"
echo "   Command:  $BIN_DIR/clippenguin --toggle"
echo "   Shortcut: Super+Shift+V (or Ctrl+Alt+V)"
