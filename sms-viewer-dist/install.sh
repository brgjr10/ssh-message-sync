#!/bin/bash
# Install SMS Viewer to ~/.local/bin and create desktop entry

set -e

INSTALL_DIR="$HOME/.local/bin"
DESKTOP_DIR="$HOME/.local/share/applications"
ICON_DIR="$HOME/.local/share/icons/hicolor/256x256/apps"

mkdir -p "$INSTALL_DIR" "$DESKTOP_DIR" "$ICON_DIR"

# Copy packaged binary (used by the desktop shortcut)
cp sms-viewer.bin "$INSTALL_DIR/sms-viewer"
chmod +x "$INSTALL_DIR/sms-viewer"

# Copy launcher wrapper (for PATH)
cp sms-viewer "$INSTALL_DIR/sms-viewer-launcher"
chmod +x "$INSTALL_DIR/sms-viewer-launcher"

# Copy source (run from source with: python3 sms-viewer-source)
cp main.py "$INSTALL_DIR/sms-viewer-source"
chmod +x "$INSTALL_DIR/sms-viewer-source"

# Copy desktop file (points at the PySide6 source via python3)
sed "s|Exec=/usr/bin/python3 sms-viewer-source|Exec=/usr/bin/python3 $INSTALL_DIR/sms-viewer-source|" sms-viewer.desktop > "$DESKTOP_DIR/sms-viewer.desktop"

# Create simple icon
cat > "$ICON_DIR/sms-viewer.svg" << 'EOF'
<svg xmlns="http://www.w3.org/2000/svg" width="256" height="256" viewBox="0 0 256 256">
  <rect width="256" height="256" rx="32" fill="#1a73e8"/>
  <path d="M64 80h128v96H64z" fill="white" rx="8"/>
  <circle cx="96" cy="112" r="12" fill="#1a73e8"/>
  <rect x="120" y="104" width="80" height="16" rx="4" fill="#1a73e8"/>
  <rect x="120" y="128" width="60" height="12" rx="3" fill="#1a73e8" opacity="0.7"/>
  <rect x="80" y="152" width="70" height="12" rx="3" fill="#1a73e8" opacity="0.7"/>
  <path d="M100 180h56v8h-56z" fill="#e8eaed" rx="4"/>
  <path d="M108 184h40v2h-40z" fill="#1a73e8" rx="2"/>
</svg>
EOF

# Update desktop database
update-desktop-database "$DESKTOP_DIR" 2>/dev/null || true
gtk-update-icon-cache "$HOME/.local/share/icons/hicolor" 2>/dev/null || true

# Mark desktop file trusted and executable so GNOME launches it
chmod +x "$DESKTOP_DIR/sms-viewer.desktop"
gio set "$DESKTOP_DIR/sms-viewer.desktop" metadata::trusted true 2>/dev/null || true

echo "SMS Viewer installed!"
echo "Run 'sms-viewer' from terminal or find it in your application menu."
echo "Run from source: python3 sms-viewer-source"
