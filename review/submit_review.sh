#!/bin/sh
# Submit your A6 review results: review/submit_review.sh <your name>
. "$(dirname "$0")/_python.sh"
"$PYTHON" review/submit.py "$@"
