# -*- coding: utf-8 -*-
"""
Mede ao vivo no bare-metal:
1) Microcode exato da CPU Xeon E5-2697 v3 (detecta se Turbo Boost Unlock esta ativo ou travado)
2) Clock real sob carga multi-thread (PerfCounter % Processor Performance * 2.60 GHz)
3) Banda real de memória DDR4 em GB/s (multi-thread numpy copy/read em 512 MB fora da L3 de 35 MB)
4) Config de TDR (GraphicsDrivers TdrDelay / TdrDdiDelay) e ferramentas em F:\tools\lc_latest
"""
from __future__ import annotations

import concurrent.futures
import json
import subprocess
import time
from pathlib import Path

import numpy as np


def check_registry_and_tools() -> dict:
    ps = r"""
$out = [ordered]@{}
$cpu0 = Get-ItemProperty 'HKLM:\HARDWARE\DESCRIPTION\System\CentralProcessor\0' -EA SilentlyContinue
$out['cpu_mhz_reg'] = $cpu0.'~MHz'
$out['cpu_update_rev_hex'] = if ($cpu0.'Update Revision') { [BitConverter]::ToString($cpu0.'Update Revision') } else { $null }
$out['cpu_prev_rev_hex'] = if ($cpu0.'Previous Update Revision') { [BitConverter]::ToString($cpu0.'Previous Update Revision') } else { $null }
$gd = Get-ItemProperty 'HKLM:\SYSTEM\CurrentControlSet\Control\GraphicsDrivers' -EA SilentlyContinue
$out['tdr_delay'] = $gd.TdrDelay
$out['tdr_ddi_delay'] = $gd.TdrDdiDelay
$out['tdr_level'] = $gd.TdrLevel
$mm = Get-ItemProperty 'HKLM:\SYSTEM\CurrentControlSet\Control\Session Manager\Memory Management' -EA SilentlyContinue
$out['large_system_cache'] = $mm.LargeSystemCache
$out['disable_paging_executive'] = $mm.DisablePagingExecutive
$out['feature_settings_override'] = $mm.FeatureSettingsOverride
$out['feature_settings_override_mask'] = $mm.FeatureSettingsOverrideMask
$out['lc_latest_files'] = @(Get-ChildItem 'F:\tools\lc_latest' -File -EA SilentlyContinue | Select-Object -ExpandProperty Name)
$out['tools_dirs'] = @(Get-ChildItem 'F:\tools' -Directory -EA SilentlyContinue | Select-Object -ExpandProperty Name)
$out | ConvertTo-Json -Depth 4
"""
    r = subprocess.run(["powershell", "-NoProfile", "-Command", ps], capture_output=True, text=True, timeout=20)
    return json.loads(r.stdout)


def bench_ram_bandwidth_and_clock() -> dict:
    # Aloca 512 MB (14x maior que a L3 de 35 MB do E5-2697 v3) para medir DDR4 real
    n_threads = 10
    chunk_mb = 64  # 10 * 64 MB = 640 MB total
    n_elems = (chunk_mb * 1024 * 1024) // 8
    src = [np.ones(n_elems, dtype=np.float64) for _ in range(n_threads)]
    dst = [np.empty(n_elems, dtype=np.float64) for _ in range(n_threads)]

    # Inicia leitura de clock durante a carga
    clock_ps = (
        "(Get-Counter '\\Processor Information(_Total)\\% Processor Performance' -SampleInterval 1 -MaxSamples 3).CounterSamples "
        "| Select-Object -ExpandProperty CookedValue"
    )
    clock_proc = subprocess.Popen(["powershell", "-NoProfile", "-Command", clock_ps], stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True)

    def worker_copy(i: int) -> None:
        s, d = src[i], dst[i]
        for _ in range(6):
            np.copyto(d, s)

    def worker_read(i: int) -> float:
        s = src[i]
        acc = 0.0
        for _ in range(8):
            acc += float(s.sum())
        return acc

    # Copy (1 read + 1 write = 2x bytes traffic)
    t0 = time.perf_counter()
    with concurrent.futures.ThreadPoolExecutor(max_workers=n_threads) as ex:
        list(ex.map(worker_copy, range(n_threads)))
    dt_copy = time.perf_counter() - t0
    copy_gb_s = (n_threads * chunk_mb * 6 * 2 / 1024.0) / max(0.001, dt_copy)

    # Read-only (semelhante a leitura de pesos LLM!)
    t1 = time.perf_counter()
    with concurrent.futures.ThreadPoolExecutor(max_workers=n_threads) as ex:
        list(ex.map(worker_read, range(n_threads)))
    dt_read = time.perf_counter() - t1
    read_gb_s = (n_threads * chunk_mb * 8 / 1024.0) / max(0.001, dt_read)

    out_clk, _ = clock_proc.communicate(timeout=15)
    pcts = []
    for line in (out_clk or "").splitlines():
        try:
            pcts.append(float(line.strip().replace(",", ".")))
        except Exception:
            pass
    avg_pct = sum(pcts) / len(pcts) if pcts else 0.0
    est_ghz = round(2.601 * (avg_pct / 100.0), 3) if avg_pct else 0.0

    return {
        "ram_copy_10t_gb_s": round(copy_gb_s, 2),
        "ram_read_10t_gb_s": round(read_gb_s, 2),
        "perf_pct_samples": [round(x, 1) for x in pcts],
        "est_live_cpu_ghz_under_load": est_ghz,
    }


def main() -> int:
    res = {
        "registry_and_tools": check_registry_and_tools(),
        "live_bw_and_clock": bench_ram_bandwidth_and_clock(),
    }
    print(json.dumps(res, indent=2, ensure_ascii=False))
    Path(r"F:\data\hardware_live_bw_clock.json").write_text(json.dumps(res, indent=2, ensure_ascii=False), encoding="utf-8")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
