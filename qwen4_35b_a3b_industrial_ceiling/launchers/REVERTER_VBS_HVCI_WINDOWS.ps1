# AETHERMIND — REVERTER VBS/HVCI (INTEG. MEMORIA) PARA PADRAO WINDOWS
$ErrorActionPreference = "Continue"
reg add "HKLM\SYSTEM\CurrentControlSet\Control\DeviceGuard" /v EnableVirtualizationBasedSecurity /t REG_DWORD /d 1 /f
reg add "HKLM\SYSTEM\CurrentControlSet\Control\DeviceGuard\Scenarios\HypervisorEnforcedCodeIntegrity" /v Enabled /t REG_DWORD /d 1 /f
bcdedit /set hypervisorlaunchtype auto
Write-Host "VBS/HVCI revertidos para padrao Windows. Reinicie para aplicar."
