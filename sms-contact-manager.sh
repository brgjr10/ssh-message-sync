#!/bin/bash
# Contact manager for sms-notify
set -euo pipefail

CONTACTS_FILE="$HOME/.config/sms-notify/contacts.json"

command -v jq >/dev/null 2>&1 || {
    echo "Error: jq is required but not installed" >&2
    exit 1
}

mkdir -p "$(dirname "$CONTACTS_FILE")"
[[ -f "$CONTACTS_FILE" ]] || echo '{}' > "$CONTACTS_FILE"

normalize_number() {
    echo "$1" | sed 's/[^0-9]//g' | sed 's/^1//'
}

apply_jq() {
    if ! jq "$@" > "$CONTACTS_FILE.tmp"; then
        echo "Error: failed to update contacts file" >&2
        rm -f "$CONTACTS_FILE.tmp"
        exit 1
    fi
    mv "$CONTACTS_FILE.tmp" "$CONTACTS_FILE"
}

usage() {
    echo "Usage: $0 {add|remove|edit|list|show} [args...]"
    echo "  add <phone> <name>    - Add/update a contact"
    echo "  remove <phone>        - Remove a contact"
    echo "  edit <phone> <name>   - Update the name of an existing contact"
    echo "  list                  - List all contacts"
    echo "  show <phone>          - Look up a contact"
}

case "${1:-}" in
    add)
        if [[ $# -ne 3 ]]; then
            echo "Usage: $0 add <phone> <name>" >&2
            exit 1
        fi
        NUM=$(normalize_number "$2")
        NAME="$3"
        if [[ -z "$NUM" || -z "$NAME" ]]; then
            echo "Usage: $0 add <phone> <name>" >&2
            exit 1
        fi
        apply_jq --arg num "$NUM" --arg name "$NAME" '.[$num] = $name' "$CONTACTS_FILE"
        echo "Added: $NUM -> $NAME"
        ;;
    edit)
        if [[ $# -ne 3 ]]; then
            echo "Usage: $0 edit <phone> <newname>" >&2
            exit 1
        fi
        NUM=$(normalize_number "$2")
        NAME="$3"
        if [[ -z "$NUM" || -z "$NAME" ]]; then
            echo "Usage: $0 edit <phone> <newname>" >&2
            exit 1
        fi
        if ! jq -e --arg num "$NUM" '.[$num]' "$CONTACTS_FILE" >/dev/null; then
            echo "Error: contact not found: $NUM" >&2
            exit 1
        fi
        apply_jq --arg num "$NUM" --arg name "$NAME" '.[$num] = $name' "$CONTACTS_FILE"
        echo "Updated: $NUM -> $NAME"
        ;;
    remove)
        if [[ $# -ne 2 ]]; then
            echo "Usage: $0 remove <phone>" >&2
            exit 1
        fi
        NUM=$(normalize_number "$2")
        if [[ -z "$NUM" ]]; then
            echo "Usage: $0 remove <phone>" >&2
            exit 1
        fi
        apply_jq --arg num "$NUM" 'del(.[$num])' "$CONTACTS_FILE"
        echo "Removed: $NUM"
        ;;
    list)
        if [[ $# -ne 1 ]]; then
            echo "Usage: $0 list" >&2
            exit 1
        fi
        if ! jq -r 'to_entries[] | "\(.key)\t\(.value)"' "$CONTACTS_FILE" | column -t -s $'\t'; then
            echo "Error: failed to read contacts file" >&2
            exit 1
        fi
        ;;
    show)
        if [[ $# -ne 2 ]]; then
            echo "Usage: $0 show <phone>" >&2
            exit 1
        fi
        NUM=$(normalize_number "$2")
        if [[ -z "$NUM" ]]; then
            echo "Usage: $0 show <phone>" >&2
            exit 1
        fi
        if ! RESULT=$(jq -r --arg num "$NUM" '.[$num] // "Not found"' "$CONTACTS_FILE"); then
            echo "Error: failed to read contacts file" >&2
            exit 1
        fi
        echo "$RESULT"
        ;;
    *)
        usage >&2
        exit 1
        ;;
esac
