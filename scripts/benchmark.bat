@echo off
cd /d "%~dp0.."
set PYTHONPATH=%CD%\src
python -m ctcg.sim.benchmark
pause
