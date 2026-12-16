# AETHERMIND — TURBO WINDOWS FOR XEON HASWELL-EP (VBS/HVCI OFF + LARGE PAGES)
# Reversivel 100% via REVERTER_VBS_HVCI_WINDOWS.ps1
# NAO reinicia o PC automaticamente (entra em vigor no proximo reinicio).
$ErrorActionPreference = "Continue"
$logFile = "F:\data\turbo_windows_vbs_largepages.log"
Start-Transcript -Path $logFile -Force | Out-Null

Write-Host "=== [1/3] VERIFICANDO PRIVILEGIO ADMIN ==="
$isAdmin = ([Security.Principal.WindowsPrincipal][Security.Principal.WindowsIdentity]::GetCurrent()).IsInRole([Security.Principal.WindowsBuiltInRole]::Administrator)
Write-Host "IS_ADMIN=$isAdmin | USER=$env:USERNAME | TIME=$(Get-Date -Format 'yyyy-MM-dd HH:mm:ss')"
if (-not $isAdmin) {
    Write-Host "[ERRO] Script nao elevado como Administrador."
    Stop-Transcript | Out-Null
    exit 1
}

Write-Host "=== [2/3] DESATIVANDO VBS + HVCI (INTEGRIDADE DA MEMORIA) + HYPERVISOR ==="
reg add "HKLM\SYSTEM\CurrentControlSet\Control\DeviceGuard" /v EnableVirtualizationBasedSecurity /t REG_DWORD /d 0 /f
reg add "HKLM\SYSTEM\CurrentControlSet\Control\DeviceGuard\Scenarios\HypervisorEnforcedCodeIntegrity" /v Enabled /t REG_DWORD /d 0 /f
reg add "HKLM\SYSTEM\CurrentControlSet\Control\DeviceGuard\Scenarios\HypervisorEnforcedCodeIntegrity" /v WasEnabledBy /t REG_DWORD /d 0 /f
reg add "HKLM\SYSTEM\CurrentControlSet\Control\Lsa" /v LsaCfgFlags /t REG_DWORD /d 0 /f
bcdedit /set hypervisorlaunchtype off
Write-Host "BCDEDIT_EXIT=$LASTEXITCODE"

Write-Host "=== [3/3] HABILITANDO LARGE PAGES (SeLockMemoryPrivilege) PARA juanp ==="
$sid = (New-Object System.Security.Principal.NTAccount("juanp")).Translate([System.Security.Principal.SecurityIdentifier]).Value
Write-Host "USER_SID=$sid"
$tmpCfg = "$env:TEMP\secpol_before.inf"
$newCfg = "$env:TEMP\secpol_after.inf"
$tmpDb  = "$env:TEMP\secpol_apply.sdb"
Remove-Item $tmpCfg,$newCfg,$tmpDb -Force -ErrorAction SilentlyContinue

secedit /export /cfg $tmpCfg /areas USER_RIGHTS
$lines = Get-Content -Path $tmpCfg -Encoding Unicode
$found = $false
$out = foreach ($line in $lines) {
    if ($line -match '^SeLockMemoryPrivilege\s*=') {
        $found = $true
        if ($line -notmatch [regex]::Escape($sid)) {
            "$line,*$sid"
        } else {
            $line
        }
    } else {
        $line
    }
}
if (-not $found) {
    $inserted = $false
    $out2 = foreach ($line in $out) {
        $line
        if (-not $inserted -and $line -match '^\[Privilege Rights\]') {
            "SeLockMemoryPrivilege = *$sid"
            $inserted = $true
        }
    }
    $out = $out2
}
Set-Content -Path $newCfg -Value $out -Encoding Unicode
secedit /configure /db $tmpDb /cfg $newCfg /areas USER_RIGHTS /quiet
Write-Host "SECEDIT_EXIT=$LASTEXITCODE"

Write-Host "=== [VERIFICACAO FINAL] ==="
Get-ItemProperty "HKLM:\SYSTEM\CurrentControlSet\Control\DeviceGuard" | Select-Object EnableVirtualizationBasedSecurity
Get-ItemProperty "HKLM:\SYSTEM\CurrentControlSet\Control\DeviceGuard\Scenarios\HypervisorEnforcedCodeIntegrity" | Select-Object Enabled, WasEnabledBy
bcdedit /enum "{current}" | Select-String -Pattern "hypervisorlaunchtype"
$verifyCfg = "$env:TEMP\secpol_verify.inf"
Remove-Item $verifyCfg -Force -ErrorAction SilentlyContinue
secedit /export /cfg $verifyCfg /areas USER_RIGHTS | Out-Null
Get-Content $verifyCfg -Encoding Unicode | Select-String -Pattern "SeLockMemoryPrivilege"
Write-Host "TURBO_WINDOWS_DONE=OK"
Stop-Transcript | Out-Null
