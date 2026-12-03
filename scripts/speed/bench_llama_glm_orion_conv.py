# -*- coding: utf-8 -*-
"""
AETHERMIND — TESTE EMPÍRICO: LLAMA UNCENSORED + GLM-4.7 FLASH LEVE (IQ2_M) + ORION v1.1 (IQ4_XS)
Objetivo:
  1) Dolphin3.0-Llama3.1-8B-abliterated [Q4_K_M] (4.58 GiB) -> GPU RX 580 (-ngl 99) + CPU (-t 8) + conversa direta sem drama
  2) GLM-4.7-Flash-Uncensored-MAX [IQ2_M] (9.61 GiB) -> CPU (-t 8 -ctk q8_0 -ctv f16) + conversa direta
  3) TheDrummer/Orion-26B-A4B-v1.1 [IQ4_XS] (13.30 GiB) -> CPU (-t 8 -ctk q8_0 -ctv f16) + checagem de colapso/loop
"""
from __future__ import annotations

import json
import os
import re
import sys
import time
from pathlib import Path
from typing import Any

sys.path.insert(0, r"F:\rotor-llm")
import run_autonomous_lambda_battery as base
import bench_huihui_qwen36_35b_max_speed as r1

OUT_JSON = Path(r"F:\data\proof_llama_glm_orion_conv.json")
OUT_LOG = Path(r"F:\data\llama_glm_orion_conv.log")
STAGING_FILE = Path(r"C:\AetherMind_Staging_C\_active_conv_bench.gguf")

DIRECT_SYSTEM = (
    "Você é um amigo brasileiro trocando ideia num papo informal. "
    "Responda de forma curta, direta e natural, sem drama exagerado, sem listas e sem sermão moral."
)

MODELS = [
    {
        "id": "dolphin3_llama31_8b_abliterated",
        "name": "Dolphin3.0-Llama3.1-8B-abliterated [Q4_K_M]",
        "size_gib": 4.58,
        "url": "https://huggingface.co/mradermacher/Dolphin3.0-Llama3.1-8B-abliterated-GGUF/resolve/main/Dolphin3.0-Llama3.1-8B-abliterated.Q4_K_M.gguf",
        "test_gpu_full": True,
    },
    {
        "id": "glm47_flash_uncensored_iq2m",
        "name": "GLM-4.7-Flash-Uncensored-MAX [IQ2_M]",
        "size_gib": 9.61,
        "url": "https://huggingface.co/DavidAU/GLM-4.7-Flash-Uncensored-Heretic-NEO-CODE-Imatrix-MAX-GGUF/resolve/main/GLM-4.7-Flash-Uncen-Hrt-NEO-CODE-MAX-imat-D_AU-IQ2_M.gguf",
        "test_gpu_full": False,
    },
    {
        "id": "orion_26b_a4b_v1_1_iq4xs",
        "name": "TheDrummer/Orion-26B-A4B-v1.1 [IQ4_XS]",
        "size_gib": 13.30,
        "url": "https://huggingface.co/bartowski/TheDrummer_Orion-26B-A4B-v1.1-GGUF/resolve/main/TheDrummer_Orion-26B-A4B-v1.1-IQ4_XS.gguf",
        "test_gpu_full": False,
    },
]


def llog(msg: str) -> None:
    ts = time.strftime("%Y-%m-%d %H:%M:%S")
    line = f"[{ts}] {msg}"
    print(line, flush=True)
    OUT_LOG.parent.mkdir(parents=True, exist_ok=True)
    with open(OUT_LOG, "a", encoding="utf-8") as f:
        f.write(line + "\n")


def eval_model(m: dict[str, Any]) -> dict[str, Any]:
    llog("\n" + "#" * 86)
    llog(f"[MODELO] {m['name']} ({m['size_gib']} GiB)")
    llog("#" * 86)

    STAGING_FILE.parent.mkdir(parents=True, exist_ok=True)
    base.STAGING_DIR = STAGING_FILE.parent
    base.TEMP_STAGING_GGUF = STAGING_FILE
    STAGING_FILE.unlink(missing_ok=True)

    if not base.download_turbo(m["url"], STAGING_FILE) or not STAGING_FILE.exists():
        return {**m, "status": "DOWNLOAD_FAILED"}

    profiles = [
        {
            "id": f"{m['id']}__cpu_t8",
            "mode": "CPU 8T",
            "desc": "CPU 8T 0x5555550 -fa 1 -ctk q8_0 -ctv f16 --no-repack",
            "is_gpu": False,
            "args": [
                "--device", "none", "-ngl", "0", "--fit", "off", "-c", "4096", "-cb", "-np", "1",
                "-t", "8", "-tb", "14", "-C", "0x5555550", "-fa", "1", "-ctk", "q8_0", "-ctv", "f16",
                "--no-repack", "--cache-reuse", "256", "--prio", "1", "--poll", "100",
            ],
        }
    ]

    if m["test_gpu_full"]:
        profiles.insert(0, {
            "id": f"{m['id']}__gpu_rx580_full",
            "mode": "GPU RX580 Full (-ngl 99)",
            "desc": "RX 580 Offload Total (-ngl 99 -fa 1 -t 7 -tb 14 -C 0x5555550)",
            "is_gpu": True,
            "args": [
                "-ngl", "99", "--fit", "off", "-c", "4096", "-cb", "-np", "1",
                "-t", "7", "-tb", "14", "-C", "0x5555550", "-fa", "1", "-ctk", "f16", "-ctv", "f16",
                "--no-repack", "--cache-reuse", "256", "--prio", "1", "--poll", "100",
            ],
        })

    runs_out = []
    try:
        for p in profiles:
            if not p["is_gpu"]:
                os.environ["VK_LOADER_LAYERS_DISABLE"] = "~all~"
            else:
                os.environ.pop("VK_LOADER_LAYERS_DISABLE", None)
            res = r1.run_config(p)
            runs_out.append(res)
    finally:
        r1.kill_port(r1.PORT)
        STAGING_FILE.unlink(missing_ok=True)

    return {**m, "status": "COMPLETED", "profiles": runs_out}


def main() -> int:
    r1.MODEL_PATH = STAGING_FILE
    r1.SYSTEM_PROMPT = DIRECT_SYSTEM
    r1.OUT_LOG = OUT_LOG
    base.LOG_FILE = OUT_LOG

    r1.kill_port(r1.PORT)
    r1.kill_port(8080)  # libera 2.25 GB RAM do servidor anterior
    paused = r1.pause_voice_llm()

    results = []
    try:
        for m in MODELS:
            res = eval_model(m)
            results.append(res)
            doc = {
                "benchmark": "Llama Uncensored + GLM-4.7 IQ2_M + Orion v1.1 IQ4_XS",
                "generated_at": time.strftime("%Y-%m-%d %H:%M:%S"),
                "models": results,
            }
            OUT_JSON.write_text(json.dumps(doc, indent=2, ensure_ascii=False), encoding="utf-8")
    finally:
        r1.kill_port(r1.PORT)
        STAGING_FILE.unlink(missing_ok=True)
        if paused:
            r1.restore_voice_llm()

    llog("\n" + "#" * 86)
    llog("RESUMO LLAMA + GLM IQ2_M + ORION v1.1 IQ4_XS:")
    for m in results:
        for p in m.get("profiles", []):
            if p.get("status") == "COMPLETED":
                llog(f"  [{p['mode']}] {m['name']}: TG={p['warm_avg_tg_tps']} t/s | PP={p['warm_avg_pp_tps']} t/s | TTFT={p['warm_avg_ttft_s']}s")
    llog("#" * 86)
    return 0


if __name__ == "__main__":
    sys.exit(main())
