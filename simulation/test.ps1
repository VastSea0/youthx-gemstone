Set-Location $PSScriptRoot
.\node_modules\.bin\vite.cmd build
if($LASTEXITCODE){exit 1}
.\.venv\Scripts\python.exe -X utf8 -m unittest discover -v
exit $LASTEXITCODE

