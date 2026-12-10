#!/usr/bin/env bash
set -eu
if [ "$#" -ne 3 ]; then
    echo "Usage: check-incident.sh MANIFEST CHECK_ID FRESH_OUTPUT_DIRECTORY" >&2
    exit 2
fi
exec python3 "$(dirname "$0")/run_checks.py" "$1" --incident "$2" --out "$3"
