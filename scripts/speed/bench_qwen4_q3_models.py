# -*- coding: utf-8 -*-
"""
AETHERMIND — BENCHMARK QWEN4-35B-A3B VERSÕES Q3 / IQ3
1) Huihui-Qwen4-35B-A3B-abliterated.Q3_K_S.gguf (25.91 GiB) — kernel Q3_K_S direto AVX2
2) Qwen4-35B-A3B-Q4_0-QAT.i1-IQ3_XXS.gguf (24.14 GiB) — QAT + iMatrix 3-bit
"""
from __future__ import annotations

import json
import sys
from pathlib import Path

sys.path.insert(0, r"F:\rotor-llm")
import run_autonomous_lambda_battery as base
import bench_qwen4_dflash2_and_recordes as q4

OUT_DIR = Path(r"F:\data\models\qwen4")
OUT_JSON = Path(r"F:\data\proof_qwen4_q3_models.json")

CANDIDATES = [
    {
        "id": "huihui_qwen4_q3_k_s",
        "name": "Huihui-Qwen4-35B-A3B-abliterated [Q3_K_S]",
        "url": "https://huggingface.co/mradermacher/Huihui-Qwen4-35B-A3B-abliterated-GGUF/resolve/main/Huihui-Qwen4-35B-A3B-abliterated.Q3_K_S.gguf",
        "fn": "Huihui-Qwen4-35B-A3B-abliterated.Q3_K_S.gguf",
    },
    {
        "id": "qwen4_qat_i1_iq3xxs",
        "name": "Qwen4-35B-A3B-Q4_0-QAT [i1-IQ3_XXS]",
        "url": "https://huggingface.co/mradermacher/Qwen4-35B-A3B-Q4_0-QAT-i1-GGUF/resolve/main/Qwen4-35B-A3B-Q4_0-QAT.i1-IQ3_XXS.gguf",
        "fn": "Qwen4-35B-A3B-Q4_0-QAT.i1-IQ3_XXS.gguf",
    },
]


def wipe_dir():
    for f in OUT_DIR.glob("*"):
        try:
            f.unlink()
        except Exception:
            pass


def main() -> int:
    q4.kill_port(q4.PORT)
    OUT_DIR.mkdir(parents=True, exist_ok=True)
    base.STAGING_DIR = OUT_DIR
    results = []

    for c in CANDIDATES:
        wipe_dir()
        dst = OUT_DIR / c["fn"]
        base.TEMP_STAGING_GGUF = dst
        if not base.download_turbo(c["url"], dst) or not dst.exists():
            results.append({"id": c["id"], "status": "DOWNLOAD_FAILED"})
            continue

        q4.MODEL_SHARD1 = dst
        for pid, mode, args in [
            (
                f"{c['id']}__cpu_t10_q4kv",
                f"{c['name']} CPU 10T (KV q4_0)",
                [
                    "--device", "none", "-ngl", "0", "--fit", "off", "-c", "4096", "-cb", "-np", "1",
                    "-t", "10", "-tb", "14", "-C", "0x5555550", "-fa", "1", "-ctk", "q4_0", "-ctv", "q4_0",
                    "--no-repack", "--cache-reuse", "256", "--prio", "1", "--poll", "100",
                ],
            ),
            (
                f"{c['id']}__cpu_t8_asym",
                f"{c['name']} CPU 8T (KV q8/f16)",
                [
                    "--device", "none", "-ngl", "0", "--fit", "off", "-c", "4096", "-cb", "-np", "1",
                    "-t", "8", "-tb", "14", "-C", "0x5555550", "-fa", "1", "-ctk", "q8_0", "-ctv", "f16",
                    "--no-repack", "--cache-reuse", "256", "--prio", "1", "--poll", "100",
                ],
            ),
        ]:
            res = q4.run_profile(pid, mode, args, is_gpu=False)
            results.append(res)
            OUT_JSON.write_text(json.dumps({"benchmark": "Qwen4-35B-A3B Q3 / IQ3", "results": results}, indent=2, ensure_ascii=False), encoding="utf-8")
        wipe_dir()

    return 0


if __name__ == "__main__":
    sys.exit(main())
