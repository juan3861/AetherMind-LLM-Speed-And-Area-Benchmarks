# -*- coding: utf-8 -*-
"""
AETHERMIND — AUDITORIA COMPLETA DE HARDWARE BARE-METAL + OS BOTTLENECKS
Coleta: Placa-mãe, BIOS, CPU (clocks, caches, stepping, microcode, NUMA),
RAM (todos os DIMMs, slots, fabricante, part number, velocidade, voltagem, canais),
GPUs (PCIe PnP/Location/Link Width/Driver/VRAM/Vulkan devices),
Armazenamento (SSDs/HDDs, modelo, interface, firmware, TRIM, saúde),
OS (Plano de Energia, VBS/HVCI, Large Pages privilege, Pagefile, processos pesados),
e estrutura de tensores/camadas do Huihui-Qwen4-35B-A3B.i1-Q2_K.gguf.
"""
from __future__ import annotations

import json
import subprocess
from pathlib import Path

OUT_JSON = Path(r"F:\data\hardware_full_audit_2026.json")

PS_SCRIPT = r"""
$ErrorActionPreference = 'SilentlyContinue'
$res = [ordered]@{}

$res['os'] = Get-CimInstance Win32_OperatingSystem | Select-Object Caption, Version, BuildNumber, OSArchitecture, TotalVisibleMemorySize, FreePhysicalMemory, TotalVirtualMemorySize, FreeVirtualMemory
$res['cs'] = Get-CimInstance Win32_ComputerSystem | Select-Object Manufacturer, Model, NumberOfProcessors, NumberOfLogicalProcessors, TotalPhysicalMemory, HypervisorPresent
$res['board'] = Get-CimInstance Win32_BaseBoard | Select-Object Manufacturer, Product, Version, SerialNumber
$res['bios'] = Get-CimInstance Win32_BIOS | Select-Object Manufacturer, Name, SMBIOSBIOSVersion, ReleaseDate, Version
$res['cpu'] = Get-CimInstance Win32_Processor | Select-Object Name, Manufacturer, ProcessorId, SocketDesignation, NumberOfCores, NumberOfEnabledCore, NumberOfLogicalProcessors, MaxClockSpeed, CurrentClockSpeed, ExtClock, L2CacheSize, L3CacheSize, Stepping, Description, VirtualizationFirmwareEnabled
$res['caches'] = @(Get-CimInstance Win32_CacheMemory | Select-Object Purpose, InstalledSize, MaxCacheSize, Level, Associativity)
$res['ram_arrays'] = @(Get-CimInstance Win32_PhysicalMemoryArray | Select-Object MemoryDevices, MaxCapacity, MemoryErrorCorrection, Use)
$res['ram_dimms'] = @(Get-CimInstance Win32_PhysicalMemory | Select-Object DeviceLocator, BankLabel, Manufacturer, PartNumber, SerialNumber, Capacity, Speed, ConfiguredClockSpeed, ConfiguredVoltage, DataWidth, TotalWidth, FormFactor, SMBIOSMemoryType, MemoryType)
$res['gpus'] = @(Get-CimInstance Win32_VideoController | Select-Object Name, AdapterCompatibility, AdapterRAM, DriverVersion, DriverDate, VideoProcessor, PNPDeviceID, Status, CurrentRefreshRate, VideoModeDescription)
$res['pci_gpus_detail'] = @(Get-PnpDevice -Class Display | ForEach-Object {
    $props = Get-PnpDeviceProperty -InstanceId $_.InstanceId | Where-Object { $_.KeyName -in @(
        'DEVPKEY_Device_LocationInfo',
        'DEVPKEY_Device_BusNumber',
        'DEVPKEY_Device_Address',
        'DEVPKEY_PciDevice_CurrentLinkSpeed',
        'DEVPKEY_PciDevice_CurrentLinkWidth',
        'DEVPKEY_PciDevice_MaxLinkSpeed',
        'DEVPKEY_PciDevice_MaxLinkWidth',
        'DEVPKEY_PciDevice_BaseClass',
        'DEVPKEY_Device_DriverVersion',
        'DEVPKEY_Device_HardwareIds'
    ) }
    $h = [ordered]@{ FriendlyName = $_.FriendlyName; InstanceId = $_.InstanceId; Status = $_.Status }
    foreach ($p in $props) { $h[$p.KeyName] = $p.Data }
    $h
})
$res['pci_storage_controllers'] = @(Get-PnpDevice -Class SCSIAdapter, HDC | Where-Object { $_.Status -eq 'OK' } | ForEach-Object {
    $props = Get-PnpDeviceProperty -InstanceId $_.InstanceId | Where-Object { $_.KeyName -in @(
        'DEVPKEY_Device_LocationInfo',
        'DEVPKEY_PciDevice_CurrentLinkSpeed',
        'DEVPKEY_PciDevice_CurrentLinkWidth',
        'DEVPKEY_PciDevice_MaxLinkSpeed',
        'DEVPKEY_PciDevice_MaxLinkWidth',
        'DEVPKEY_Device_HardwareIds'
    ) }
    $h = [ordered]@{ FriendlyName = $_.FriendlyName; InstanceId = $_.InstanceId; Class = $_.Class }
    foreach ($p in $props) { $h[$p.KeyName] = $p.Data }
    $h
})
$res['physical_disks'] = @(Get-PhysicalDisk | Select-Object DeviceId, FriendlyName, Model, SerialNumber, MediaType, BusType, Size, HealthStatus, OperationalStatus, FirmwareVersion, SpindleSpeed)
$res['disk_drives'] = @(Get-CimInstance Win32_DiskDrive | Select-Object Index, Model, InterfaceType, MediaType, Size, Partitions, FirmwareRevision, PNPDeviceID)
$res['volumes'] = @(Get-Volume | Where-Object { $_.DriveLetter } | Select-Object DriveLetter, FileSystemLabel, FileSystem, DriveType, Size, SizeRemaining, HealthStatus)
$res['pagefiles'] = @(Get-CimInstance Win32_PageFileUsage | Select-Object Name, AllocatedBaseSize, CurrentUsage, PeakUsage)
$res['device_guard_vbs'] = Get-CimInstance -ClassName Win32_DeviceGuard -Namespace root\Microsoft\Windows\DeviceGuard | Select-Object VirtualizationBasedSecurityStatus, SecurityServicesRunning, SecurityServicesConfigured
$res['power_scheme'] = (powercfg /getactivescheme) -join "`n"
$res['power_schemes_all'] = (powercfg /list) -join "`n"
$res['privileges'] = (whoami /priv) -join "`n"
$res['numa_nodes'] = @(Get-CimInstance Win32_PerfFormattedData_PerfOS_NUMANodeMemory | Select-Object Name, AvailableMBytes, FreeAndZeroPageListMBytes, StandbyListMBytes, TotalMBytes)

$res | ConvertTo-Json -Depth 6
"""

def main() -> int:
    r = subprocess.run(["powershell", "-NoProfile", "-Command", PS_SCRIPT], capture_output=True, text=True, timeout=60)
    raw = (r.stdout or "").strip()
    data = json.loads(raw)

    # Verifica dispositivos Vulkan/CPU listados pelo llama-server b13132
    lv = subprocess.run([r"F:\tools\lc_latest\llama-server.exe", "--list-devices"], capture_output=True, text=True, timeout=20)
    data["llama_list_devices"] = (lv.stdout or "") + "\n" + (lv.stderr or "")

    # Verifica microcode / CPU flags no registro Windows
    reg = subprocess.run(
        ["powershell", "-NoProfile", "-Command",
         "Get-ItemProperty 'HKLM:\\HARDWARE\\DESCRIPTION\\System\\CentralProcessor\\0' | Select-Object ProcessorNameString, Identifier, '~MHz', 'Update Revision', 'Previous Update Revision', 'Platform Specific Field 1' | ConvertTo-Json"],
        capture_output=True, text=True, timeout=15
    )
    try:
        data["cpu_registry"] = json.loads(reg.stdout)
    except Exception:
        data["cpu_registry"] = reg.stdout

    # Verifica ferramentas/compiladores/backends disponiveis no PC
    tools = {}
    for name, cmd in [
        ("git", ["git", "--version"]),
        ("cmake", ["cmake", "--version"]),
        ("cl", ["where", "cl"]),
        ("clang", ["where", "clang"]),
        ("gcc", ["where", "gcc"]),
        ("vulkaninfo", ["where", "vulkaninfo"]),
        ("python", ["python", "--version"]),
    ]:
        try:
            tr = subprocess.run(cmd, capture_output=True, text=True, timeout=10)
            tools[name] = (tr.stdout or tr.stderr or "").strip().splitlines()[:2]
        except Exception as e:
            tools[name] = [f"ERR: {e}"]
    data["installed_toolchains"] = tools

    OUT_JSON.write_text(json.dumps(data, indent=2, ensure_ascii=False), encoding="utf-8")
    print(f"[OK] Auditoria completa salva em {OUT_JSON} ({OUT_JSON.stat().st_size} bytes)")

    # Print resumo legível
    print("\n=== PLACA-MÃE & BIOS ===")
    print(json.dumps(data.get("board"), indent=2))
    print(json.dumps(data.get("bios"), indent=2))
    print("\n=== CPU ===")
    print(json.dumps(data.get("cpu"), indent=2))
    print("\n=== RAM DIMMs ===")
    print(json.dumps(data.get("ram_dimms"), indent=2))
    print("\n=== GPUs & PCIe ===")
    print(json.dumps(data.get("pci_gpus_detail"), indent=2))
    print(json.dumps(data.get("gpus"), indent=2))
    print("\n=== DISCOS & CONTROLADORAS ===")
    print(json.dumps(data.get("physical_disks"), indent=2))
    print(json.dumps(data.get("pci_storage_controllers"), indent=2))
    print("\n=== VBS / POWER / NUMA / PRIVILEGES ===")
    print("VBS:", data.get("device_guard_vbs"))
    print("POWER:", data.get("power_scheme"))
    print("NUMA:", data.get("numa_nodes"))
    print("LLAMA DEVICES:\n", data.get("llama_list_devices"))
    print("PRIVILEGES (SeLockMemory?):", [l for l in (data.get("privileges") or "").splitlines() if "Lock" in l or "Increase" in l])
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
