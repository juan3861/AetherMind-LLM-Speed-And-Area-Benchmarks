# -*- coding: utf-8 -*-
"""
Download turbo para SSD F:\data\models\qwen4:
1) mradermacher/Huihui-Qwen4-35B-A3B-abliterated-i1-GGUF -> Huihui-Qwen4-35B-A3B-abliterated.i1-Q2_K.gguf (23.824 GiB)
2) unsloth/Qwen4-35B-A3B-GGUF -> MTP/mtp-Qwen4-35B-A3B-Q4_K.gguf (1.470 GiB)
"""
from __future__ import annotations

import shutil
import sys
import time
from pathlib import Path

sys.path.insert(0, r"F:\rotor-llm")
import run_autonomous_lambda_battery as base

OUT_DIR = Path(r"F:\data\models\qwen4")

FILES = [
    (
        "https://huggingface.co/unsloth/Qwen4-35B-A3B-GGUF/resolve/main/MTP/mtp-Qwen4-35B-A3B-Q4_K.gguf",
        OUT_DIR / "mtp-Qwen4-35B-A3B-Q4_K.gguf",
        1_500_000_000,
    ),
    (
        "https://huggingface.co/mradermacher/Huihui-Qwen4-35B-A3B-abliterated-i1-GGUF/resolve/main/Huihui-Qwen4-35B-A3B-abliterated.i1-Q2_K.gguf",
        OUT_DIR / "Huihui-Qwen4-35B-A3B-abliterated.i1-Q2_K.gguf",
        25_000_000_000,
    ),
]


def main() -> int:
    OUT_DIR.mkdir(parents=True, exist_ok=True)
    free_gb = shutil.disk_usage(OUT_DIR).free / (1024**3)
    print(f"[DISK] F:\\ free before download: {free_gb:.2f} GiB", flush=True)

    base.STAGING_DIR = OUT_DIR
    for url, dst, min_bytes in FILES:
        if dst.exists() and dst.stat().st_size >= min_bytes:
            print(f"[SKIP] Already exists: {dst.name} ({dst.stat().st_size / 1024**3:.3f} GiB)", flush=True)
            continue
        t0 = time.perf_counter()
        print(f"[DL] Starting {dst.name} from {url}", flush=True)
        base.TEMP_STAGING_GGUF = dst
        ok = base.download_turbo(url, dst)
        dt = time.perf_counter() - t0
        if not ok or not dst.exists() or dst.stat().st_size < min_bytes:
            print(f"[FAIL] Download failed or incomplete for {dst.name}", flush=True)
            return 1
        sz_gib = dst.stat().st_size / (1024**3)
        mbps = (dst.stat().st_size / (1024**2)) / max(0.1, dt)
        print(f"[OK] {dst.name}: {sz_gib:.3f} GiB in {dt:.1f}s ({mbps:.1f} MiB/s)", flush=True)

    free_after = shutil.disk_usage(OUT_DIR).free / (1024**3)
    print(f"[DONE] All files ready. F:\\ free after download: {free_after:.2f} GiB", flush=True)
    return 0


if __name__ == "__main__":
    sys.exit(main())
