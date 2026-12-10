@echo off
rem Recommended real optimisation run using all CPU cores. Edit the numbers if you like.
rem Check how long it will take first:  python -m ctcg.sim.benchmark
cd /d "%~dp0.."
set PYTHONPATH=%CD%\src
python -m ctcg.optim.optimiser --fmt bo3 --agent greedy --population 12 --offspring 12 --generations 30 ^
  --gauntlet 10 --matches 3 --holdout 12 --holdout-matches 8 --holdout-every 5 --workers %NUMBER_OF_PROCESSORS% ^
  --seed 1 --out results\optim\run1 --resume
pause
