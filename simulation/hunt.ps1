param([string]$Target='spot',[int]$Scenarios=100,[int]$Seed=42)
Set-Location $PSScriptRoot
.\.venv\Scripts\python.exe bench.py $Scenarios $Seed $Target
