Set-Location $PSScriptRoot
if(!(Test-Path .venv/Scripts/python.exe) -or !(Test-Path dist/index.html)){throw "01-Kurulum.bat"}
.\.venv\Scripts\python.exe -X utf8 server.py

