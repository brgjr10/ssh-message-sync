#!/bin/bash
# Install SMS Viewer to ~/.local/bin and create desktop entry

set -e

cd "$(dirname "${BASH_SOURCE[0]}")"

INSTALL_DIR="$HOME/.local/bin"
DESKTOP_DIR="$HOME/.local/share/applications"
ICON_DIR="$HOME/.local/share/icons/hicolor/256x256/apps"

mkdir -p "$INSTALL_DIR" "$DESKTOP_DIR" "$ICON_DIR"

# Copy launcher wrapper (runs PySide6 source as sms-viewer)
cp sms-viewer "$INSTALL_DIR/sms-viewer"
chmod +x "$INSTALL_DIR/sms-viewer"

# Copy source (run from source with: python3 sms-viewer-source)
cp ../sms-viewer/main.py "$INSTALL_DIR/sms-viewer-source"
chmod +x "$INSTALL_DIR/sms-viewer-source"

# Copy desktop file (points at the PySide6 source via sms-viewer wrapper)
sed "s|Exec=sms-viewer|Exec=$INSTALL_DIR/sms-viewer|" sms-viewer.desktop > "$DESKTOP_DIR/sms-viewer.desktop"

# Copy iMessage-style icon
cp sms-viewer.svg "$ICON_DIR/sms-viewer.svg"

# Update desktop database
update-desktop-database "$DESKTOP_DIR" 2>/dev/null || true
gtk-update-icon-cache "$HOME/.local/share/icons/hicolor" 2>/dev/null || true

# Mark desktop file trusted and executable so GNOME launches it
chmod +x "$DESKTOP_DIR/sms-viewer.desktop"
gio set "$DESKTOP_DIR/sms-viewer.desktop" metadata::trusted true 2>/dev/null || true

echo "SMS Viewer installed!"
echo "Run 'sms-viewer' from terminal or find it in your application menu."
echo "Run from source: python3 sms-viewer-source"
