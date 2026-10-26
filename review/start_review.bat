@echo off
rem Start the A6 human review page (Windows). Double-click or run: review\start_review.bat
chcp 65001 >nul
set PYTHONIOENCODING=utf-8
cd /d "%~dp0.."
set "PY="
for %%P in (".venv\Scripts\python.exe" ".venv-local\Scripts\python.exe") do if not defined PY if exist %%P %%P -c "import sys; sys.exit(sys.version_info < (3, 8))" >nul 2>nul && set "PY=%%~P"
if not defined PY py -3 -c "import sys; sys.exit(sys.version_info < (3, 8))" >nul 2>nul && set "PY=py -3"
if not defined PY python -c "import sys; sys.exit(sys.version_info < (3, 8))" >nul 2>nul && set "PY=python"
if not defined PY (
  echo No Python 3.8+ found. Install it from https://www.python.org/downloads/
  pause
  exit /b 1
)
%PY% review\server.py %*
pause
