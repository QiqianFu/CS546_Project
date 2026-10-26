# Shared helper: pick a Python 3 interpreter for the review launchers.
cd "$(dirname "$0")/.." || exit 1
for candidate in .venv/bin/python .venv-local/bin/python python3 python; do
  if command -v "$candidate" >/dev/null 2>&1 && "$candidate" -c 'import sys; sys.exit(sys.version_info < (3, 8))' 2>/dev/null; then
    PYTHON="$candidate"; break
  fi
done
if [ -z "$PYTHON" ]; then
  echo "没有找到 Python 3.8 以上版本，请先安装 Python：https://www.python.org/downloads/"
  exit 1
fi
