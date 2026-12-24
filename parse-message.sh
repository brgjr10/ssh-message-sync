#!/bin/bash
# Parse incoming base64 sender, recipients, content and write to file

OUT="${PASSED_FILE:-/tmp/parsed-message.txt}"

SENDER=$(echo "$1" | base64 -d)
RECIPIENTS=$(echo "$2" | base64 -d)
MESSAGE=$(echo "$3" | base64 -d)

{
    echo "SENDER=$SENDER"
    echo "RECIPIENTS=$RECIPIENTS"
    echo "MESSAGE=$MESSAGE"
} > "$OUT"

echo "Wrote parsed message to $OUT"