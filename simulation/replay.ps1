param([string]$Session)
Set-Location $PSScriptRoot
.\.venv\Scripts\python.exe -X utf8 server.py $Session

