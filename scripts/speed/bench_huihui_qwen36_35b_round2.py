# -*- coding: utf-8 -*-
"""
AETHERMIND — ROUND 2: REFINAMENTO DE VELOCIDADE MÁXIMA (CPU + GPU RX 580)
Testa os ajustes finos derivados do Round 1 (-t 6/7/8, KV q8_0/q8_0, mascara 0x5555555,
e GPU Vulkan com -t 7 + -ngl 8 / -ot MoE Split).
"""
from __future__ import annotations

import json
import sys
import time
from pathlib import Path

sys.path.insert(0, r"F:\rotor-llm")
import bench_huihui_qwen36_35b_max_speed as r1

OUT_R2_JSON = Path(r"F:\data\proof_huihui_qwen36_35b_round2.json")

ROUND2_CONFIGS = [
    {
        "id": "cpu_r2_t6_asym",
        "mode": "CPU",
        "desc": "6 Threads (-t 6 -tb 14 -C 0x5555550 -fa 1 -ctk q8_0 -ctv f16 --no-repack)",
        "is_gpu": False,
        "args": [
            "--device", "none", "-ngl", "0", "--fit", "off", "-c", "4096", "-cb", "-np", "1",
            "-t", "6", "-tb", "14", "-C", "0x5555550", "-fa", "1", "-ctk", "q8_0", "-ctv", "f16",
            "--no-repack", "--cache-reuse", "256", "--prio", "1", "--poll", "100",
        ],
    },
    {
        "id": "cpu_r2_t8_asym",
        "mode": "CPU",
        "desc": "8 Threads (-t 8 -tb 14 -C 0x5555550 -fa 1 -ctk q8_0 -ctv f16 --no-repack)",
        "is_gpu": False,
        "args": [
            "--device", "none", "-ngl", "0", "--fit", "off", "-c", "4096", "-cb", "-np", "1",
            "-t", "8", "-tb", "14", "-C", "0x5555550", "-fa", "1", "-ctk", "q8_0", "-ctv", "f16",
            "--no-repack", "--cache-reuse", "256", "--prio", "1", "--poll", "100",
        ],
    },
    {
        "id": "cpu_r2_t7_q8_q8",
        "mode": "CPU",
        "desc": "7 Threads + KV q8_0/q8_0 (-t 7 -tb 14 -C 0x5555550 -fa 1 -ctk q8_0 -ctv q8_0 --no-repack)",
        "is_gpu": False,
        "args": [
            "--device", "none", "-ngl", "0", "--fit", "off", "-c", "4096", "-cb", "-np", "1",
            "-t", "7", "-tb", "14", "-C", "0x5555550", "-fa", "1", "-ctk", "q8_0", "-ctv", "q8_0",
            "--no-repack", "--cache-reuse", "256", "--prio", "1", "--poll", "100",
        ],
    },
    {
        "id": "cpu_r2_t7_mask5555555",
        "mode": "CPU",
        "desc": "7 Threads + 14 Fisicos (-t 7 -tb 14 -C 0x5555555 -fa 1 -ctk q8_0 -ctv f16 --no-repack)",
        "is_gpu": False,
        "args": [
            "--device", "none", "-ngl", "0", "--fit", "off", "-c", "4096", "-cb", "-np", "1",
            "-t", "7", "-tb", "14", "-C", "0x5555555", "-fa", "1", "-ctk", "q8_0", "-ctv", "f16",
            "--no-repack", "--cache-reuse", "256", "--prio", "1", "--poll", "100",
        ],
    },
    {
        "id": "gpu_r2_moe_split_t7",
        "mode": "GPU+CPU (MoE Split)",
        "desc": "RX 580 Atenção/KV + Experts CPU com -t 7 (-ngl 99 -ot .ffn_.*_exps.=CPU -t 7 -fa 1 -ctk q8_0 -ctv f16)",
        "is_gpu": True,
        "args": [
            "-ngl", "99", "-ot", ".ffn_.*_exps.=CPU", "--fit", "off", "-c", "4096", "-cb", "-np", "1",
            "-t", "7", "-tb", "14", "-C", "0x5555550", "-fa", "1", "-ctk", "q8_0", "-ctv", "f16",
            "--no-repack", "--cache-reuse", "256", "--prio", "1", "--poll", "100",
        ],
    },
    {
        "id": "gpu_r2_ngl8_t7",
        "mode": "GPU+CPU (Híbrido)",
        "desc": "RX 580 8 Camadas + CPU -t 7 (-ngl 8 -t 7 -fa 1 -ctk q8_0 -ctv f16)",
        "is_gpu": True,
        "args": [
            "-ngl", "8", "--fit", "off", "-c", "4096", "-cb", "-np", "1",
            "-t", "7", "-tb", "14", "-C", "0x5555550", "-fa", "1", "-ctk", "q8_0", "-ctv", "f16",
            "--no-repack", "--cache-reuse", "256", "--prio", "1", "--poll", "100",
        ],
    },
]

def main() -> int:
    r1.kill_port(r1.PORT)
    paused = r1.pause_voice_llm()
    results = []
    try:
        for cfg in ROUND2_CONFIGS:
            res = r1.run_config(cfg)
            results.append(res)
            doc = {
                "benchmark": "Huihui-Qwen3.6-35B-A3B-abliterated (i1-IQ3_M) — Round 2 Refinamento",
                "generated_at": time.strftime("%Y-%m-%d %H:%M:%S"),
                "results": results,
            }
            OUT_R2_JSON.write_text(json.dumps(doc, indent=2, ensure_ascii=False), encoding="utf-8")
    finally:
        r1.kill_port(r1.PORT)
        if paused:
            r1.restore_voice_llm()

    completed = [r for r in results if r.get("status") == "COMPLETED"]
    completed.sort(key=lambda x: x.get("warm_avg_tg_tps", 0), reverse=True)
    r1.log("\n" + "#" * 84)
    r1.log("RANKING ROUND 2 (TG tok/s):")
    for idx, r in enumerate(completed, 1):
        r1.log(f"  {idx}º [{r['mode']}] {r['id']}: TG={r['warm_avg_tg_tps']} t/s | PP={r['warm_avg_pp_tps']} t/s | TTFT={r['warm_avg_ttft_s']}s")
    r1.log("#" * 84)
    return 0

if __name__ == "__main__":
    sys.exit(main())
