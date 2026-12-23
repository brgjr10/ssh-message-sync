#!/bin/bash
# Enhanced SMS notification with contact names and message logging

# Export your active desktop session D-Bus address
export DISPLAY=:0
export DBUS_SESSION_BUS_ADDRESS=unix:path=/run/user/$(id -u)/bus

# Configuration
CONTACTS_FILE="/home/brgjr10/.config/sms-notify/contacts.json"
LOG_DIR="/home/brgjr10/.local/share/sms-notify/logs"
LAST_CONTACT_FILE="/home/brgjr10/.local/share/sms-notify/last-contact"
mkdir -p "$(dirname "$CONTACTS_FILE")"
mkdir -p "$LOG_DIR"

# Decode the Base64 sender and message passed from iOS
SENDER=$(echo "$1" | base64 -d)
MSG=$(echo "$2" | base64 -d)

# Normalize phone number (remove +1, spaces, dashes, parentheses)
normalize_number() {
    echo "$1" | sed 's/[^0-9]//g' | sed 's/^1//'
}
SENDER_NORM=$(normalize_number "$SENDER")

# Look up contact name
CONTACT_NAME="$SENDER"
if [[ -f "$CONTACTS_FILE" ]]; then
    LOOKUP=$(jq -r --arg num "$SENDER_NORM" '.[$num] // empty' "$CONTACTS_FILE" 2>/dev/null)
    if [[ -n "$LOOKUP" ]]; then
        CONTACT_NAME="$LOOKUP"
    fi
fi

# Log the message
LOG_FILE="$LOG_DIR/$(date +%Y-%m).log"
TIMESTAMP=$(date '+%Y-%m-%d %H:%M:%S')
echo "[$TIMESTAMP] From: $SENDER_NORM ($CONTACT_NAME) | $MSG" >> "$LOG_FILE"

# Remember the last contacted person so the app can open to them on notification click
echo "$CONTACT_NAME" > "$LAST_CONTACT_FILE"

# Trigger the desktop notification (desktop-entry hint makes clicking it launch the app)
notify-send -i mail-message-new --hint=string:desktop-entry:sms-viewer.desktop "Text from $CONTACT_NAME" "$MSG"
