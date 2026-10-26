#!/bin/sh
# Submit your A6 review results: review/submit_review.sh <你的名字>
. "$(dirname "$0")/_python.sh"
"$PYTHON" review/submit.py "$@"
