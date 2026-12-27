#!/bin/bash
# Install SMS Viewer to ~/.local/bin and create desktop entry

set -e

cd "$(dirname "${BASH_SOURCE[0]}")"

INSTALL_DIR="$HOME/.local/bin"
DESKTOP_DIR="$HOME/.local/share/applications"
ICON_DIR="$HOME/.local/share/icons/hicolor/256x256/apps"

mkdir -p "$INSTALL_DIR" "$DESKTOP_DIR" "$ICON_DIR"

# Install the launcher (decides binary vs source at runtime)
cp sms-viewer "$INSTALL_DIR/sms-viewer"
chmod +x "$INSTALL_DIR/sms-viewer"

# Install the built binary if present (built via: pyinstaller sms-viewer.spec --name sms-viewer.bin --distpath sms-viewer-dist)
if [[ -f sms-viewer-dist/sms-viewer.bin ]]; then
    cp sms-viewer-dist/sms-viewer.bin "$INSTALL_DIR/sms-viewer.bin"
    chmod +x "$INSTALL_DIR/sms-viewer.bin"
fi

# Always install source fallback
cp ../sms-viewer/main.py "$INSTALL_DIR/sms-viewer-source"
chmod +x "$INSTALL_DIR/sms-viewer-source"

# Copy desktop file (Exec rewritten to the launcher)
sed "s|Exec=sms-viewer|Exec=$INSTALL_DIR/sms-viewer|" sms-viewer.desktop > "$DESKTOP_DIR/sms-viewer.desktop"

# Copy icon svg
cp sms-viewer.svg "$ICON_DIR/sms-viewer.svg"

# Update desktop database
update-desktop-database "$DESKTOP_DIR" 2>/dev/null || true
gtk-update-icon-cache "$HOME/.local/share/icons/hicolor" 2>/dev/null || true

# Mark desktop file trusted and executable so GNOME launches it
chmod +x "$DESKTOP_DIR/sms-viewer.desktop"
gio set "$DESKTOP_DIR/sms-viewer.desktop" metadata::trusted true 2>/dev/null || true

echo "Installed!"
echo "Run 'sms-viewer' from terminal or find it in your application menu."
