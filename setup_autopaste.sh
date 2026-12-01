#!/usr/bin/env bash
# ============================================================================
# ClipPenguin — One-Time Auto-Paste Permission Setup (/dev/uinput)
# Author:    ekoahamdutivnasti
# Website:   https://ekoahamdutivnasti.com/
# Instagram: https://www.instagram.com/ekoahamdutivnasti/?hl=en
# Copyright (c) 2026 ekoahamdutivnasti. All Rights Reserved.
# Unauthorized copying, redistribution, or modification without permission is prohibited.
# ============================================================================
set -euo pipefail

if [ "$EUID" -ne 0 ]; then
  echo "Please run with sudo:  sudo ./setup_autopaste.sh"
  exit 1
fi

RULE_FILE="/etc/udev/rules.d/99-clippenguin-uinput.rules"

# Load uinput kernel module now and on boot
modprobe uinput || true
echo "uinput" > /etc/modules-load.d/clippenguin-uinput.conf

# Grant active desktop session user access to /dev/uinput (secure, standard systemd uaccess)
cat > "$RULE_FILE" <<'EOF'
KERNEL=="uinput", MODE="0660", TAG+="uaccess"
EOF

udevadm control --reload-rules
udevadm trigger /dev/uinput

echo "✅ Auto-paste enabled! Clicking any clipboard item, emoji, kaomoji, or symbol in ClipPenguin will now paste directly (just like Windows Win+V)."
echo "   Restarting ClipPenguin daemon if running..."
SUDO_USER_NAME="${SUDO_USER:-}"
if [ -n "$SUDO_USER_NAME" ]; then
  su - "$SUDO_USER_NAME" -c 'pkill -f "[c]lippenguin/main.py" 2>/dev/null || true; pkill -f "[c]lippenguin.watcher" 2>/dev/null || true'
fi
echo "   Press Super+Shift+V to open ClipPenguin and try clicking an item!"
