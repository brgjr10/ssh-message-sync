#!/bin/bash
# Enhanced SMS notification with contact names and message logging

set -euo pipefail

# Export your active desktop session D-Bus address
export DISPLAY=:0
export DBUS_SESSION_BUS_ADDRESS=unix:path=/run/user/$(id -u)/bus

# Argument-count validation: exactly 3 args (base64 sender, base64 recipients, base64 content)
if [[ $# -ne 3 ]]; then
    echo "Usage: $0 <base64-sender> <base64-recipients> <base64-content>" >&2
    exit 1
fi

# Dependency checks
for cmd in base64 jq notify-send; do
    if ! command -v "$cmd" >/dev/null 2>&1; then
        echo "Error: required command not found: $cmd" >&2
        exit 1
    fi
done

# Configuration
CONTACTS_FILE="$HOME/.config/sms-notify/contacts.json"
LOG_DIR="$HOME/.local/share/sms-notify/logs"
LAST_CONTACT_FILE="$HOME/.local/share/sms-notify/last-contact"
mkdir -p "$(dirname "$CONTACTS_FILE")"
mkdir -p "$LOG_DIR"

# Decode the Base64 sender, recipients, content passed from iOS
SENDER=$(echo "$1" | base64 -d)
RECIPIENTS=$(echo "$2" | base64 -d)
MSG=$(echo "$3" | base64 -d)

# Multi-line safety: replace literal newlines in MSG with a single space
# so the log stays line-based.
MSG="${MSG//$'\n'/ }"

# Normalize phone number (remove +1, spaces, dashes, parentheses)
normalize_number() {
    echo "$1" | sed 's/[^0-9]//g' | sed 's/^1//'
}
SENDER_NORM=$(normalize_number "$SENDER")

# Look up sender contact name
SENDER_NAME="$SENDER_NORM"
if [[ -f "$CONTACTS_FILE" ]]; then
    LOOKUP=$(jq -r --arg num "$SENDER_NORM" '.[$num] // empty' "$CONTACTS_FILE" 2>/dev/null) || true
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
            LOOKUP=$(jq -r --arg num "$r_norm" '.[$num] // empty' "$CONTACTS_FILE" 2>/dev/null) || true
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

# Log rotation/retention
# Keep only the most recent N monthly log files (default 12).
RETENTION_MONTHS="${SMS_LOG_RETENTION_MONTHS:-12}"
mapfile -t LOG_FILES < <(ls -1t "$LOG_DIR"/*.log 2>/dev/null || true)
if [[ ${#LOG_FILES[@]} -gt $RETENTION_MONTHS ]]; then
    for old_file in "${LOG_FILES[@]:$RETENTION_MONTHS}"; do
        rm -f -- "$old_file"
    done
fi

# Trim any single log file exceeding 10 MiB to its last 5000 lines.
MAX_LOG_SIZE=$((10 * 1024 * 1024))  # 10 MiB
TRIM_LINES=5000
if [[ -f "$LOG_FILE" ]] && [[ $(stat -c '%s' "$LOG_FILE") -gt $MAX_LOG_SIZE ]]; then
    TMP_FILE=$(mktemp "$LOG_DIR/.${LOG_FILE##*/}.XXXXXX")
    tail -n "$TRIM_LINES" "$LOG_FILE" > "$TMP_FILE" && mv "$TMP_FILE" "$LOG_FILE"
fi

# Remember the last contacted person so the app can open to them on notification click
echo "$SENDER_NAME" > "$LAST_CONTACT_FILE"

# Trigger the desktop notification (desktop-entry hint makes clicking it launch the app)
notify-send -i mail-message-new --hint=string:desktop-entry:sms-viewer.desktop "Text from $SENDER_NAME" "$MSG" || true
