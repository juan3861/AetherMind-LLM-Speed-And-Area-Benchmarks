# -*- coding: utf-8 -*-
"""
AETHERMIND — BENCHMARK MULTI-QUANTIZAÇÃO + MTP + --n-cpu-moe (RX 580 + XEON)
Objetivo: Atingir 10–15+ t/s no Huihui-Qwen3.6-35B-A3B-abliterated sem travar o sistema e sem tela preta.
Candidatos:
  1) huihui-ai/Huihui-Qwen3.6-35B-A3B-abliterated-MTP-GGUF -> Q2_K (12.34 GiB, com MTP nativo!)
  2) mradermacher/Huihui-Qwen3.6-35B-A3B-abliterated-i1-GGUF -> i1-IQ2_M (10.86 GiB, cabe com folga / --repack / GPU)
  3) mradermacher/Huihui-Qwen3.6-35B-A3B-abliterated-i1-GGUF -> i1-IQ3_XXS (12.69 GiB, 3-bit leve)
"""
from __future__ import annotations

import json
import os
import sys
import time
from pathlib import Path
from typing import Any

import psutil

sys.path.insert(0, r"F:\rotor-llm")
import run_autonomous_lambda_battery as base
import bench_huihui_qwen36_35b_max_speed as r1

OUT_JSON = Path(r"F:\data\proof_huihui_quants_mtp_max_speed.json")
OUT_LOG = Path(r"F:\data\huihui_quants_mtp_max_speed.log")
STAGING_FILE = Path(r"C:\AetherMind_Staging_C\_active_huihui_quant.gguf")

CANDIDATES: list[dict[str, Any]] = [
    {
        "quant_id": "huihui_mtp_q2k",
        "name": "Huihui-Qwen3.6-35B-A3B-abliterated-MTP [Q2_K]",
        "size_gib": 12.34,
        "url": "https://huggingface.co/huihui-ai/Huihui-Qwen3.6-35B-A3B-abliterated-MTP-GGUF/resolve/main/Huihui-Qwen3.6-35B-A3B-abliterated-ggml-model-Q2_K.gguf",
        "has_mtp": True,
        "test_repack": False,
    },
    {
        "quant_id": "mradermacher_i1_iq2m",
        "name": "Huihui-Qwen3.6-35B-A3B-abliterated [i1-IQ2_M]",
        "size_gib": 10.86,
        "url": "https://huggingface.co/mradermacher/Huihui-Qwen3.6-35B-A3B-abliterated-i1-GGUF/resolve/main/Huihui-Qwen3.6-35B-A3B-abliterated.i1-IQ2_M.gguf",
        "has_mtp": False,
        "test_repack": True,
    },
    {
        "quant_id": "mradermacher_i1_iq3xxs",
        "name": "Huihui-Qwen3.6-35B-A3B-abliterated [i1-IQ3_XXS]",
        "size_gib": 12.69,
        "url": "https://huggingface.co/mradermacher/Huihui-Qwen3.6-35B-A3B-abliterated-i1-GGUF/resolve/main/Huihui-Qwen3.6-35B-A3B-abliterated.i1-IQ3_XXS.gguf",
        "has_mtp": False,
        "test_repack": False,
    },
]


def qlog(msg: str) -> None:
    ts = time.strftime("%Y-%m-%d %H:%M:%S")
    line = f"[{ts}] {msg}"
    print(line, flush=True)
    OUT_LOG.parent.mkdir(parents=True, exist_ok=True)
    with open(OUT_LOG, "a", encoding="utf-8") as f:
        f.write(line + "\n")


def build_profiles_for_candidate(cand: dict[str, Any]) -> list[dict[str, Any]]:
    qid = cand["quant_id"]
    profiles: list[dict[str, Any]] = [
        {
            "id": f"{qid}__cpu_t8_asym_norepack",
            "quant": cand["name"],
            "mode": "CPU",
            "desc": "CPU 8T 0x5555550 -fa 1 -ctk q8_0 -ctv f16 --no-repack",
            "is_gpu": False,
            "args": [
                "--device", "none", "-ngl", "0", "--fit", "off", "-c", "4096", "-cb", "-np", "1",
                "-t", "8", "-tb", "14", "-C", "0x5555550", "-fa", "1", "-ctk", "q8_0", "-ctv", "f16",
                "--no-repack", "--cache-reuse", "256", "--prio", "1", "--poll", "100",
            ],
        },
        {
            "id": f"{qid}__cpu_t10_asym_norepack",
            "quant": cand["name"],
            "mode": "CPU",
            "desc": "CPU 10T 0x5555550 -fa 1 -ctk q8_0 -ctv f16 --no-repack",
            "is_gpu": False,
            "args": [
                "--device", "none", "-ngl", "0", "--fit", "off", "-c", "4096", "-cb", "-np", "1",
                "-t", "10", "-tb", "14", "-C", "0x5555550", "-fa", "1", "-ctk", "q8_0", "-ctv", "f16",
                "--no-repack", "--cache-reuse", "256", "--prio", "1", "--poll", "100",
            ],
        },
    ]

    if cand["has_mtp"]:
        profiles.extend([
            {
                "id": f"{qid}__cpu_t8_mtp_n2_f16",
                "quant": cand["name"],
                "mode": "CPU + MTP",
                "desc": "CPU 8T + MTP Draft-2 (-ctk f16 -ctv f16 --spec-type draft-mtp --spec-draft-n-max 2)",
                "is_gpu": False,
                "args": [
                    "--device", "none", "-ngl", "0", "--fit", "off", "-c", "4096", "-cb", "-np", "1",
                    "-t", "8", "-tb", "14", "-C", "0x5555550", "-fa", "1", "-ctk", "f16", "-ctv", "f16",
                    "--spec-type", "draft-mtp", "--spec-draft-n-max", "2",
                    "--no-repack", "--cache-reuse", "256", "--prio", "1", "--poll", "100",
                ],
            },
            {
                "id": f"{qid}__cpu_t10_mtp_n2_q8",
                "quant": cand["name"],
                "mode": "CPU + MTP",
                "desc": "CPU 10T + MTP Draft-2 (-ctk q8_0 -ctv f16 --spec-type draft-mtp --spec-draft-n-max 2)",
                "is_gpu": False,
                "args": [
                    "--device", "none", "-ngl", "0", "--fit", "off", "-c", "4096", "-cb", "-np", "1",
                    "-t", "10", "-tb", "14", "-C", "0x5555550", "-fa", "1", "-ctk", "q8_0", "-ctv", "f16",
                    "--spec-type", "draft-mtp", "--spec-draft-n-max", "2",
                    "--no-repack", "--cache-reuse", "256", "--prio", "1", "--poll", "100",
                ],
            },
            {
                "id": f"{qid}__cpu_t8_mtp_n1_f16",
                "quant": cand["name"],
                "mode": "CPU + MTP",
                "desc": "CPU 8T + MTP Draft-1 (-ctk f16 -ctv f16 --spec-type draft-mtp --spec-draft-n-max 1)",
                "is_gpu": False,
                "args": [
                    "--device", "none", "-ngl", "0", "--fit", "off", "-c", "4096", "-cb", "-np", "1",
                    "-t", "8", "-tb", "14", "-C", "0x5555550", "-fa", "1", "-ctk", "f16", "-ctv", "f16",
                    "--spec-type", "draft-mtp", "--spec-draft-n-max", "1",
                    "--no-repack", "--cache-reuse", "256", "--prio", "1", "--poll", "100",
                ],
            },
        ])

    if cand["test_repack"]:
        profiles.append({
            "id": f"{qid}__cpu_t8_repack",
            "quant": cand["name"],
            "mode": "CPU (REPACK)",
            "desc": "CPU 8T + AVX2 REPACK (-t 8 -C 0x5555550 -fa 1 -ctk q8_0 -ctv f16 --repack)",
            "is_gpu": False,
            "args": [
                "--device", "none", "-ngl", "0", "--fit", "off", "-c", "4096", "-cb", "-np", "1",
                "-t", "8", "-tb", "14", "-C", "0x5555550", "-fa", "1", "-ctk", "q8_0", "-ctv", "f16",
                "--repack", "--cache-reuse", "256", "--prio", "1", "--poll", "100",
            ],
        })

    # GPU RX 580 + --n-cpu-moe (mantém 24 ou 28 camadas de experts na CPU, resto na RX 580!)
    profiles.extend([
        {
            "id": f"{qid}__gpu_rx580_ncmoe28_t8",
            "quant": cand["name"],
            "mode": "GPU RX580 (--n-cpu-moe 28)",
            "desc": "RX 580 Atenção + Experts finais (-ngl 99 --n-cpu-moe 28 -t 8 -fa 1 -ctk q8_0 -ctv f16)",
            "is_gpu": True,
            "args": [
                "-ngl", "99", "--n-cpu-moe", "28", "--fit", "off", "-c", "4096", "-cb", "-np", "1",
                "-t", "8", "-tb", "14", "-C", "0x5555550", "-fa", "1", "-ctk", "q8_0", "-ctv", "f16",
                "--no-repack", "--cache-reuse", "256", "--prio", "1", "--poll", "100",
            ],
        },
        {
            "id": f"{qid}__gpu_rx580_cmoe_cache1024_t8",
            "quant": cand["name"],
            "mode": "GPU RX580 (--cpu-moe + cache 1G)",
            "desc": "RX 580 Atenção + MoE Cache 1024 MiB (-ngl 99 --cpu-moe --moe-cache-mib 1024 -t 8)",
            "is_gpu": True,
            "args": [
                "-ngl", "99", "--cpu-moe", "--moe-cache-mib", "1024", "--fit", "off", "-c", "4096", "-cb", "-np", "1",
                "-t", "8", "-tb", "14", "-C", "0x5555550", "-fa", "1", "-ctk", "q8_0", "-ctv", "f16",
                "--no-repack", "--cache-reuse", "256", "--prio", "1", "--poll", "100",
            ],
        },
    ])
    return profiles


def main() -> int:
    r1.MODEL_PATH = STAGING_FILE
    r1.kill_port(r1.PORT)
    paused = r1.pause_voice_llm()

    # Redirecionar log do r1 para OUT_LOG
    r1.OUT_LOG = OUT_LOG
    base.LOG_FILE = OUT_LOG

    all_results: list[dict[str, Any]] = []
    try:
        for cand in CANDIDATES:
            qlog("\n" + "#" * 86)
            qlog(f"[CANDIDATO] {cand['name']} ({cand['size_gib']} GiB)")
            qlog("#" * 86)

            STAGING_FILE.parent.mkdir(parents=True, exist_ok=True)
            base.STAGING_DIR = STAGING_FILE.parent
            base.TEMP_STAGING_GGUF = STAGING_FILE
            STAGING_FILE.unlink(missing_ok=True)

            ok_dl = base.download_turbo(cand["url"], STAGING_FILE)
            if not ok_dl or not STAGING_FILE.exists():
                qlog(f"[ERRO] Falha no download de {cand['name']}")
                all_results.append({"id": cand["quant_id"], "status": "DOWNLOAD_FAILED"})
                continue

            profiles = build_profiles_for_candidate(cand)
            try:
                for p in profiles:
                    # Guard para --repack: so roda se RAM livre >= size_gib * 1.45
                    if "--repack" in p["args"]:
                        avail_gb = psutil.virtual_memory().available / 1024**3
                        if avail_gb < cand["size_gib"] * 1.45:
                            qlog(f"[SKIP REPACK] RAM livre {avail_gb:.2f} GiB insuficiente para repack seguro.")
                            all_results.append({**p, "status": "SKIPPED_LOW_RAM_FOR_REPACK"})
                            continue

                    # Adicionar VK_LOADER_LAYERS_DISABLE=~all~ quando CPU-only
                    old_vk = os.environ.get("VK_LOADER_LAYERS_DISABLE")
                    if not p["is_gpu"]:
                        os.environ["VK_LOADER_LAYERS_DISABLE"] = "~all~"
                    else:
                        os.environ.pop("VK_LOADER_LAYERS_DISABLE", None)

                    res = r1.run_config(p)
                    if old_vk is not None:
                        os.environ["VK_LOADER_LAYERS_DISABLE"] = old_vk

                    all_results.append(res)
                    doc = {
                        "benchmark": "Huihui-Qwen3.6-35B-A3B Multi-Quant + MTP + --n-cpu-moe Speed Suite",
                        "generated_at": time.strftime("%Y-%m-%d %H:%M:%S"),
                        "results": all_results,
                    }
                    OUT_JSON.write_text(json.dumps(doc, indent=2, ensure_ascii=False), encoding="utf-8")
            finally:
                r1.kill_port(r1.PORT)
                STAGING_FILE.unlink(missing_ok=True)
    finally:
        r1.kill_port(r1.PORT)
        STAGING_FILE.unlink(missing_ok=True)
        if paused:
            r1.restore_voice_llm()

    completed = [r for r in all_results if r.get("status") == "COMPLETED"]
    completed.sort(key=lambda x: x.get("warm_avg_tg_tps", 0), reverse=True)
    qlog("\n" + "#" * 86)
    qlog("RANKING MULTI-QUANTIZAÇÃO (TG WARM tok/s):")
    for idx, r in enumerate(completed, 1):
        qlog(f"  {idx}º [{r['mode']}] {r['id']}: TG={r['warm_avg_tg_tps']} t/s | PP={r['warm_avg_pp_tps']} t/s | TTFT={r['warm_avg_ttft_s']}s")
    qlog("#" * 86)
    return 0


if __name__ == "__main__":
    sys.exit(main())
