# -*- coding: utf-8 -*-
"""
AETHERMIND — TESTE CONTROLADO DFLASH2 NA RX 580 (GPU) VS CPU AVX2
Modelo: Nanbeige4.3-3B-Q4_K_M (2.60 GiB) + Nanbeige4.3-3B-Dflash2-Q4_K_M (0.48 GiB)
"""
from __future__ import annotations

import json
import sys
import time
from pathlib import Path

sys.path.insert(0, r"F:\rotor-llm")
import run_autonomous_lambda_battery as base
import bench_qwen4_dflash2_and_recordes as q4

STG = Path(r"C:\AetherMind_Staging_C")
MODEL_MAIN = STG / "Nanbeige4.3-3B-Q4_K_M.gguf"
MODEL_DF2 = STG / "Nanbeige4.3-3B-Dflash2-Q4_K_M.gguf"
OUT_JSON = Path(r"F:\data\proof_nanbeige_3b_dflash2.json")

URL_MAIN = "https://huggingface.co/Nanbeige/Nanbeige4.3-3B-GGUF/resolve/main/Nanbeige4.3-3B-Q4_K_M.gguf"
URL_DF2 = "https://huggingface.co/Nanbeige/Nanbeige4.3-3B-Dflash2-GGUF/resolve/main/Nanbeige4.3-3B-Dflash2-Q4_K_M.gguf"


def main() -> int:
    STG.mkdir(parents=True, exist_ok=True)
    base.STAGING_DIR = STG
    for url, dst in [(URL_MAIN, MODEL_MAIN), (URL_DF2, MODEL_DF2)]:
        if not dst.exists() or dst.stat().st_size < 100 * 1024 * 1024:
            base.TEMP_STAGING_GGUF = dst
            if not base.download_turbo(url, dst):
                q4.qlog(f"ERRO download {dst.name}")
                return 1

    q4.MODEL_SHARD1 = MODEL_MAIN
    q4.kill_port(q4.PORT)

    configs = [
        (
            "nanbeige3b_gpu_rx580_baseline",
            "GPU RX580 Baseline (Sem DFlash2)",
            [
                "-ngl", "99", "--fit", "off", "-c", "4096", "-cb", "-np", "1",
                "-t", "7", "-tb", "14", "-C", "0x5555550", "-fa", "1", "-ctk", "f16", "-ctv", "f16",
                "--cache-reuse", "256", "--prio", "1", "--poll", "100",
            ],
            True,
        ),
        (
            "nanbeige3b_gpu_rx580_dflash2",
            "GPU RX580 + DFlash2 (draft-dflash2)",
            [
                "-ngl", "99", "--fit", "off", "-c", "4096", "-cb", "-np", "1",
                "-t", "7", "-tb", "14", "-C", "0x5555550", "-fa", "1", "-ctk", "f16", "-ctv", "f16",
                "-md", str(MODEL_DF2), "-ngld", "99", "--spec-type", "draft-dflash2", "--spec-draft-n-max", "8",
                "--cache-reuse", "256", "--prio", "1", "--poll", "100",
            ],
            True,
        ),
        (
            "nanbeige3b_cpu_baseline",
            "CPU 8T Baseline (Sem DFlash2)",
            [
                "--device", "none", "-ngl", "0", "--fit", "off", "-c", "4096", "-cb", "-np", "1",
                "-t", "8", "-tb", "14", "-C", "0x5555550", "-fa", "1", "-ctk", "f16", "-ctv", "f16",
                "--cache-reuse", "256", "--prio", "1", "--poll", "100",
            ],
            False,
        ),
        (
            "nanbeige3b_cpu_dflash2",
            "CPU 8T + DFlash2 (draft-dflash2)",
            [
                "--device", "none", "-ngl", "0", "--fit", "off", "-c", "4096", "-cb", "-np", "1",
                "-t", "8", "-tb", "14", "-C", "0x5555550", "-fa", "1", "-ctk", "f16", "-ctv", "f16",
                "-md", str(MODEL_DF2), "--spec-type", "draft-dflash2", "--spec-draft-n-max", "8",
                "--cache-reuse", "256", "--prio", "1", "--poll", "100",
            ],
            False,
        ),
    ]

    results = []
    try:
        for pid, mode, args, is_gpu in configs:
            res = q4.run_profile(pid, mode, args, is_gpu)
            results.append(res)
            OUT_JSON.write_text(json.dumps({"benchmark": "Nanbeige4.3-3B Baseline vs DFlash2 (GPU RX580 & CPU)", "generated_at": time.strftime("%Y-%m-%d %H:%M:%S"), "results": results}, indent=2, ensure_ascii=False), encoding="utf-8")
    finally:
        q4.kill_port(q4.PORT)
        MODEL_MAIN.unlink(missing_ok=True)
        MODEL_DF2.unlink(missing_ok=True)

    return 0


if __name__ == "__main__":
    sys.exit(main())
