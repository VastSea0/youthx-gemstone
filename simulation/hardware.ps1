$os=Get-CimInstance Win32_OperatingSystem
$cpu=Get-CimInstance Win32_Processor
@{
 Windows=$os.Caption+' '+$os.Version
 CPU=$cpu.Name
 Cores=$cpu.NumberOfCores
 Threads=$cpu.NumberOfLogicalProcessors
 MemoryGB=[math]::Round($os.TotalVisibleMemorySize/1MB,2)
 AvailableGB=[math]::Round($os.FreePhysicalMemory/1MB,2)
 GPU=(Get-CimInstance Win32_VideoController).Name
 NVIDIA=$(if(Get-Command nvidia-smi -ErrorAction SilentlyContinue){nvidia-smi --query-gpu=name,memory.total,driver_version --format=csv,noheader})
 FreeDiskGB=[math]::Round((Get-PSDrive (Get-Location).Drive.Name).Free/1GB)
 Python=(python --version)
 Node=(node --version)
 Git=(git --version)
 Profile=$(if($os.FreePhysicalMemory -gt 4MB -and $cpu.NumberOfCores -ge 6){'balanced'}else{'low'})
} | ConvertTo-Json | Set-Content -Encoding UTF8 hardware.json

