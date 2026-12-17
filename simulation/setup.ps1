$ErrorActionPreference='Stop'
Set-Location $PSScriptRoot
Get-Command python,node,git,npm.cmd
if(!(Test-Path .tools/bin/uv.exe)){
 python -m pip install --target .tools uv==0.13.17
 if($LASTEXITCODE){exit 1}
}
if(!(Test-Path .venv/Scripts/python.exe)){
 .\.tools\bin\uv.exe venv --python 3.12
 if($LASTEXITCODE){exit 1}
}
.\.tools\bin\uv.exe pip sync requirements.txt
if($LASTEXITCODE){exit 1}
npm.cmd ci
if($LASTEXITCODE){exit 1}
.\hardware.ps1
.\.venv\Scripts\python.exe -X utf8 verify.py
if($LASTEXITCODE){exit 1}
.\test.ps1

