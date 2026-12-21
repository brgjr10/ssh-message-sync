#!/bin/bash
# Contact manager for sms-notify

CONTACTS_FILE="/home/brgjr10/.config/sms-notify/contacts.json"
mkdir -p "$(dirname "$CONTACTS_FILE")"
[[ -f "$CONTACTS_FILE" ]] || echo '{}' > "$CONTACTS_FILE"

normalize_number() {
    echo "$1" | sed 's/[^0-9]//g' | sed 's/^1//'
}

case "$1" in
    add)
        NUM=$(normalize_number "$2")
        NAME="$3"
        if [[ -z "$NUM" || -z "$NAME" ]]; then
            echo "Usage: $0 add <phone> <name>"
            exit 1
        fi
        jq --arg num "$NUM" --arg name "$NAME" '.[$num] = $name' "$CONTACTS_FILE" > "$CONTACTS_FILE.tmp" && mv "$CONTACTS_FILE.tmp" "$CONTACTS_FILE"
        echo "Added: $NUM -> $NAME"
        ;;
    remove)
        NUM=$(normalize_number "$2")
        if [[ -z "$NUM" ]]; then
            echo "Usage: $0 remove <phone>"
            exit 1
        fi
        jq --arg num "$NUM" 'del(.[$num])' "$CONTACTS_FILE" > "$CONTACTS_FILE.tmp" && mv "$CONTACTS_FILE.tmp" "$CONTACTS_FILE"
        echo "Removed: $NUM"
        ;;
    list)
        jq -r 'to_entries[] | "\(.key)\t\(.value)"' "$CONTACTS_FILE" | column -t -s $'\t'
        ;;
    show)
        NUM=$(normalize_number "$2")
        if [[ -z "$NUM" ]]; then
            echo "Usage: $0 show <phone>"
            exit 1
        fi
        jq -r --arg num "$NUM" '.[$num] // "Not found"' "$CONTACTS_FILE"
        ;;
    *)
        echo "Usage: $0 {add|remove|list|show} [args...]"
        echo "  add <phone> <name>    - Add/update a contact"
        echo "  remove <phone>        - Remove a contact"
        echo "  list                  - List all contacts"
        echo "  show <phone>          - Look up a contact"
        exit 1
        ;;
esac