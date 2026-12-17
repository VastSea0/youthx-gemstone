param([string]$Session)
Set-Location $PSScriptRoot
.\.venv\Scripts\python.exe server.py $Session
