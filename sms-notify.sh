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

# Decode the Base64 sender, recipients, content passed from iOS
SENDER=$(echo "$1" | base64 -d)
RECIPIENTS=$(echo "$2" | base64 -d)
MSG=$(echo "$3" | base64 -d)

# Normalize phone number (remove +1, spaces, dashes, parentheses)
normalize_number() {
    echo "$1" | sed 's/[^0-9]//g' | sed 's/^1//'
}
SENDER_NORM=$(normalize_number "$SENDER")

# Look up sender contact name
SENDER_NAME="$SENDER_NORM"
if [[ -f "$CONTACTS_FILE" ]]; then
    LOOKUP=$(jq -r --arg num "$SENDER_NORM" '.[$num] // empty' "$CONTACTS_FILE" 2>/dev/null)
    if [[ -n "$LOOKUP" ]]; then SENDER_NAME="$LOOKUP"; fi
fi

# Build participant name list: sender + all recipients (as contact names)
PARTICIPANT_NAMES="$SENDER_NAME"
if [[ -n "$RECIPIENTS" ]]; then
    IFS=',' read -ra RECIPIENT_LIST <<< "$RECIPIENTS"
    FIRST=1
    for r in "${RECIPIENT_LIST[@]}"; do
        r_norm=$(normalize_number "$r")
        [[ -z "$r_norm" ]] && continue
        if [[ -f "$CONTACTS_FILE" ]]; then
            LOOKUP=$(jq -r --arg num "$r_norm" '.[$num] // empty' "$CONTACTS_FILE" 2>/dev/null)
            if [[ -n "$LOOKUP" ]]; then NAME="$LOOKUP"; else NAME="$r_norm"; fi
        else
            NAME="$r_norm"
        fi
        if (( FIRST )); then
            PARTICIPANT_NAMES="$NAME"
            FIRST=0
        else
            PARTICIPANT_NAMES="$PARTICIPANT_NAMES,$NAME"
        fi
    done
fi

# Log the message
LOG_FILE="$LOG_DIR/$(date +%Y-%m).log"
TIMESTAMP=$(date '+%Y-%m-%d %H:%M:%S')
# Format: From: <sender name> | Participants: <comma-separated names> | <message>
if [[ -n "$PARTICIPANT_NAMES" ]]; then
    echo "[$TIMESTAMP] From: $SENDER_NAME | Participants: $PARTICIPANT_NAMES | $MSG" >> "$LOG_FILE"
else
    echo "[$TIMESTAMP] From: $SENDER_NAME | Participants: $SENDER_NAME | $MSG" >> "$LOG_FILE"
fi

# Remember the last contacted person so the app can open to them on notification click
echo "$SENDER_NAME" > "$LAST_CONTACT_FILE"

# Trigger the desktop notification (desktop-entry hint makes clicking it launch the app)
notify-send -i mail-message-new --hint=string:desktop-entry:sms-viewer.desktop "Text from $SENDER_NAME" "$MSG"