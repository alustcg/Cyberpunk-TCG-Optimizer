@echo off
rem Starts the Cyberpunk TCG Optimizer app (opens your browser at http://127.0.0.1:8765)
cd /d "%~dp0.."
set PYTHONPATH=%CD%\src
python -m ctcg.ui
pause
