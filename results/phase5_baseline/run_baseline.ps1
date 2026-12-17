$ErrorActionPreference = 'Stop'
Set-Location 'C:\source\CyberpunkTCGOptimizer'
$env:PYTHONPATH = 'C:\source\CyberpunkTCGOptimizer\src'
$sw = [System.Diagnostics.Stopwatch]::StartNew()
$startIso = (Get-Date).ToString('u')
python -m ctcg.optim.optimiser --fmt bo3 --agent greedy --population 12 --offspring 12 `
  --generations 30 --gauntlet 10 --matches 3 --holdout 12 --holdout-matches 8 `
  --holdout-every 5 --workers 20 --seed 1 --out results\phase5_baseline 2>&1 |
  Tee-Object -FilePath results\phase5_baseline\run.stdout.log
$code = $LASTEXITCODE
$sw.Stop()
$endIso = (Get-Date).ToString('u')
$summary = @"
START=$startIso
END=$endIso
EXITCODE=$code
SECONDS=$([math]::Round($sw.Elapsed.TotalSeconds,1))
"@
Set-Content -Path results\phase5_baseline\RUN_TIMING.txt -Value $summary -Encoding utf8
Write-Host $summary
