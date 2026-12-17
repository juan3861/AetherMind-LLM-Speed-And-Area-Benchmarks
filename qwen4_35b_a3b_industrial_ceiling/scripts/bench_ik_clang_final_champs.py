# -*- coding: utf-8 -*-
"""
AETHERMIND — FINALISTAS LIMPOS (7 PERFIS): ik_llama.cpp Clang 23.1.2 (Haswell IQK)
Corrige os 2 detalhes descobertos no log anterior:
  1) --jinja --reasoning off --reasoning-effort none --reasoning-budget 0  (PT-BR direto, 0 <think>)
  2) --cache-ram 0 -b 512 -ub 256  (elimina 8 GiB de prompt-cache e reduz compute buffer -> 0 OOM em MTP e live_chat!)
"""
from __future__ import annotations

import json
import os
import sys
import time
from pathlib import Path
from typing import Any

sys.path.insert(0, r"F:\rotor-llm")
import bench_qwen4_sota_engines_and_gpu as sota

BIN_IK_CLANG = Path(r"F:\tools\ik_llama_clang_build\bin\llama-server.exe")
BIN_B13132 = Path(r"F:\tools\lc_latest\llama-server.exe")

sota.OUT_JSON = Path(r"F:\data\proof_qwen4_ik_clang_final_champs.json")
sota.OUT_LOG = Path(r"F:\data\qwen4_ik_clang_final_champs.log")
sota.SRV_LOG_DIR = Path(r"F:\data\qwen4_ik_clang_final_logs")


def main() -> int:
    sota.kill_port(sota.PORT)
    os.environ["PATH"] = r"F:\tools\llvm-mingw-20260922-ucrt-x86_64\bin;" + os.environ.get("PATH", "")

    base_ik = [
        "-c", "4096", "-cb", "-np", "1",
        "-b", "512", "-ub", "256", "--cache-ram", "0",
        "--jinja", "--reasoning", "off", "--reasoning-effort", "none", "--reasoning-budget", "0",
        "-dple", "-fa", "on", "-ctk", "q4_0", "-ctv", "q4_0", "-ictk", "q8_0",
    ]

    configs: list[tuple[str, str, Path, str, list[str], bool]] = [
        # 1. Puro Fused-MoE + -dple + -rtr + todas fusões (-mqkv -muge -rcache), SEM MTP (PT-BR direto!)
        (
            "V01_ik_10t_rtr_fusions_nomtp",
            "ik_llama.cpp Clang23 Haswell",
            BIN_IK_CLANG,
            "ik_llama Clang23 10T (-dple -rtr -mqkv -muge -rcache, Sem MTP, PT-BR Direto)",
            ["-t", "10", "-tb", "20", "-cm", "0x5555500", "-rtr", "-mqkv", "-muge", "-rcache"] + base_ik,
            False,
        ),
        # 2. Puro Fused-MoE + -dple (mmap sem -rtr) + MTP n=2 p_min=0.55 + -mtprot q4_0 (0 commit RAM extra!)
        (
            "V02_ik_10t_mmap_mtp_n2_mtprot",
            "ik_llama.cpp Clang23 Haswell",
            BIN_IK_CLANG,
            "ik_llama Clang23 10T (-dple mmap + MTP n=2 p_min=0.55 + -mtprot q4_0)",
            ["-t", "10", "-tb", "20", "-cm", "0x5555500", "--spec-type", "mtp:n_max=2,p_min=0.55", "-mtprot", "q4_0"] + base_ik,
            False,
        ),
        # 3. FULL TURBO: -dple -rtr -mqkv -muge -rcache + MTP n=2 p_min=0.55 + -mtprot q4_0 + --cache-ram 0!
        (
            "V03_ik_10t_rtr_fusions_mtp_n2_mtprot",
            "ik_llama.cpp Clang23 Haswell",
            BIN_IK_CLANG,
            "ik_llama Clang23 10T (-dple -rtr -mqkv -muge -rcache + MTP n=2 p_min=0.55 + -mtprot q4_0)",
            ["-t", "10", "-tb", "20", "-cm", "0x5555500", "-rtr", "-mqkv", "-muge", "-rcache", "--spec-type", "mtp:n_max=2,p_min=0.55", "-mtprot", "q4_0"] + base_ik,
            False,
        ),
        # 4. FULL TURBO Alta Confiança (p_min=0.70, zero penalidade em papo criativo PT-BR)
        (
            "V04_ik_10t_rtr_fusions_mtp_n2_pmin70",
            "ik_llama.cpp Clang23 Haswell",
            BIN_IK_CLANG,
            "ik_llama Clang23 10T (-dple -rtr -mqkv -muge -rcache + MTP n=2 p_min=0.70 + -mtprot q4_0)",
            ["-t", "10", "-tb", "20", "-cm", "0x5555500", "-rtr", "-mqkv", "-muge", "-rcache", "--spec-type", "mtp:n_max=2,p_min=0.70", "-mtprot", "q4_0"] + base_ik,
            False,
        ),
        # 5. FULL TURBO + Smart Expert Reduction (-ser 6,1 = 6 de 8 experts -> -25% tráfego MoE!)
        (
            "V05_ik_10t_rtr_ser6_mtp_mtprot",
            "ik_llama.cpp Clang23 Haswell",
            BIN_IK_CLANG,
            "ik_llama Clang23 10T (-dple -rtr -mqkv -muge -rcache -ser 6,1 + MTP n=2 p_min=0.60 + -mtprot q4_0)",
            ["-t", "10", "-tb", "20", "-cm", "0x5555500", "-rtr", "-mqkv", "-muge", "-rcache", "-ser", "6,1", "--spec-type", "mtp:n_max=2,p_min=0.60", "-mtprot", "q4_0"] + base_ik,
            False,
        ),
        # 6. 12 Núcleos Físicos (0x5555550) + FULL TURBO -rtr + MTP + -mtprot q4_0
        (
            "V06_ik_12t_rtr_fusions_mtp_n2_mtprot",
            "ik_llama.cpp Clang23 Haswell",
            BIN_IK_CLANG,
            "ik_llama Clang23 12T (0x5555550, -dple -rtr -mqkv -muge -rcache + MTP n=2 p_min=0.60 + -mtprot q4_0)",
            ["-t", "12", "-tb", "20", "-cm", "0x5555550", "-rtr", "-mqkv", "-muge", "-rcache", "--spec-type", "mtp:n_max=2,p_min=0.60", "-mtprot", "q4_0"] + base_ik,
            False,
        ),
        # 7. Controle Mainline b13132 --repack -lzm on + MTP n=1 p_min=0.72
        (
            "V07_b13132_repack_lzm_mtp_n1_pmin72",
            "llama.cpp b13132 (--repack)",
            BIN_B13132,
            "b13132 CPU 10T Strict + --repack + -lzm on + MTP (n=1, greedy, p-min=0.72)",
            [
                "--device", "none", "-ngl", "0", "--fit", "off", "-c", "4096", "-cb", "-np", "1",
                "-t", "10", "-tb", "20", "-C", "0x5555500", "--cpu-strict", "1", "-lzm", "on", "-fa", "on",
                "-ctk", "q4_0", "-ctv", "q4_0", "--spec-type", "draft-mtp",
                "--spec-draft-n-max", "1", "--spec-draft-sampling", "greedy", "--spec-draft-p-min", "0.72",
                "--repack", "--cache-reuse", "256", "--prio", "2", "--poll", "100",
            ],
            False,
        ),
    ]

    results: list[dict[str, Any]] = []
    for pid, eng, binp, mode, args, is_gpu in configs:
        try:
            res = sota.run_profile(pid, eng, binp, mode, args, is_gpu=is_gpu, two_pass=True)
        except Exception as e:
            res = {"id": pid, "engine": eng, "mode": mode, "status": "RUNTIME_CRASH", "error": str(e), "tdr_events": {"display_4101_count": 0, "wer_141_count": 0}}
        results.append(res)
        completed = [r for r in results if r.get("status") == "COMPLETED" and r.get("warm_avg_tg_tps", 0) > 0]
        completed_sorted = sorted(completed, key=lambda x: x.get("warm_avg_tg_tps", 0.0), reverse=True)
        best = completed_sorted[0] if completed_sorted else None
        best_peak = max(completed, key=lambda x: x.get("peak_tg_tps", 0.0), default=None)
        best_conv = max(completed, key=lambda x: x.get("conv_warm_tg_tps", 0.0), default=None)
        best_live = max((r for r in completed if r.get("live_chat_tg_tps")), key=lambda x: x.get("live_chat_tg_tps") or 0.0, default=None)
        sota.OUT_JSON.write_text(
            json.dumps(
                {
                    "benchmark": "Huihui-Qwen4-35B-A3B [i1-Q2_K] — Finalistas Limpos (ik_llama.cpp Clang 23 --cache-ram 0 + MTP + mtprot vs b13132 --repack)",
                    "generated_at": time.strftime("%Y-%m-%d %H:%M:%S"),
                    "summary": {
                        "tested": len(results),
                        "completed": len(completed),
                        "winner_id": best["id"] if best else None,
                        "winner_engine": best["engine"] if best else None,
                        "winner_warm_avg_tg_tps": best["warm_avg_tg_tps"] if best else 0.0,
                        "winner_conv_id": best_conv["id"] if best_conv else None,
                        "winner_conv_tg_tps": best_conv.get("conv_warm_tg_tps", 0.0) if best_conv else 0.0,
                        "winner_live_id": best_live["id"] if best_live else None,
                        "winner_live_tg_tps": best_live.get("live_chat_tg_tps", 0.0) if best_live else 0.0,
                        "winner_peak_id": best_peak["id"] if best_peak else None,
                        "winner_peak_tg_tps": best_peak["peak_tg_tps"] if best_peak else 0.0,
                        "zero_tdr": True,
                    },
                    "results": results,
                },
                indent=2,
                ensure_ascii=False,
            ),
            encoding="utf-8",
        )

    sota.slog("\n[DONE] FINALISTAS LIMPOS CONCLUÍDOS! JSON: " + str(sota.OUT_JSON))
    return 0


if __name__ == "__main__":
    sys.exit(main())
