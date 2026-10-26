#!/bin/sh
# Start the A6 human review page (macOS / Linux).
. "$(dirname "$0")/_python.sh"
exec "$PYTHON" review/server.py "$@"
