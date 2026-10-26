#!/bin/sh
# Double-click in Finder to submit your A6 review results (macOS).
"$(dirname "$0")/submit_review.sh"
echo; echo "按回车键关闭窗口。"; read _
