Set-Location $PSScriptRoot
if(Test-Path port.txt){
 $port=[int](Get-Content port.txt)
 Invoke-RestMethod "http://127.0.0.1:$port/stop" -Method Post -ContentType application/json -Body '{}'
}
