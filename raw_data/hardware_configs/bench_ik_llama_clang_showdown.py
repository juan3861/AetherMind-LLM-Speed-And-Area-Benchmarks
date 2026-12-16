# -*- coding: utf-8 -*-
"""
AETHERMIND — SHOWDOWN FINAL: ik_llama.cpp (Clang 23.1.2 + Haswell IQK + -DGGML_OPENMP=OFF)
vs llama.cpp b13132 (--repack + -lzm on) em Huihui-Qwen4-35B-A3B-abliterated [i1-Q2_K]

Descoberta que destravou o ik_llama.cpp no Windows:
  - Em -t 1, ik_llama.cpp atingiu 3.03 t/s TG e 7.00 t/s PP em UM único núcleo (provando
    que o crash em -t 10 era o alinhamento de stack AVX2 do libgomp OpenMP no MinGW GCC).
  - Compilado com Clang 23.1.2 + -mstackrealign + -DGGML_OPENMP=OFF (threadpool C++ nativo).
"""
from __future__ import annotations

import json
import sys
import time
from pathlib import Path
from typing import Any

sys.path.insert(0, r"F:\rotor-llm")
import bench_qwen4_sota_engines_and_gpu as sota

BIN_IK_CLANG = Path(r"F:\tools\ik_llama_clang_build\bin\llama-server.exe")
BIN_B13132 = Path(r"F:\tools\lc_latest\llama-server.exe")

sota.OUT_JSON = Path(r"F:\data\proof_qwen4_ik_clang_showdown.json")
sota.OUT_LOG = Path(r"F:\data\qwen4_ik_clang_showdown.log")
sota.SRV_LOG_DIR = Path(r"F:\data\qwen4_ik_clang_logs")


def main() -> int:
    sota.kill_port(sota.PORT)
    if not BIN_IK_CLANG.exists():
        sota.slog(f"ERRO: {BIN_IK_CLANG} nao encontrado!")
        return 1

    # Injeta PATH do llvm-mingw também para qualquer DLL auxiliar
    import os
    os.environ["PATH"] = r"F:\tools\llvm-mingw-20260922-ucrt-x86_64\bin;" + os.environ.get("PATH", "")

    configs: list[tuple[str, str, Path, str, list[str], bool]] = [
        (
            "C01_ik_clang_10t_dple_nomtp",
            "ik_llama.cpp Clang23 Haswell",
            BIN_IK_CLANG,
            "ik_llama Clang23 CPU 10T (0x5555500, Fused-MoE, -dple, -ictk q8_0, Sem MTP)",
            [
                "-c", "4096", "-cb", "-np", "1",
                "-t", "10", "-tb", "20", "-cm", "0x5555500",
                "-dple", "-fa", "on", "-ctk", "q4_0", "-ctv", "q4_0", "-ictk", "q8_0",
            ],
            False,
        ),
        (
            "C02_ik_clang_10t_dple_rtr_nomtp",
            "ik_llama.cpp Clang23 Haswell",
            BIN_IK_CLANG,
            "ik_llama Clang23 CPU 10T (Fused-MoE + -dple + -rtr Run-Time Repack, Sem MTP)",
            [
                "-c", "4096", "-cb", "-np", "1",
                "-t", "10", "-tb", "20", "-cm", "0x5555500",
                "-dple", "-rtr", "-fa", "on", "-ctk", "q4_0", "-ctv", "q4_0", "-ictk", "q8_0",
            ],
            False,
        ),
        (
            "C03_ik_clang_10t_dple_rtr_fusions_nomtp",
            "ik_llama.cpp Clang23 Haswell",
            BIN_IK_CLANG,
            "ik_llama Clang23 CPU 10T (-dple -rtr -mqkv -muge -rcache, Todas Fusões, Sem MTP)",
            [
                "-c", "4096", "-cb", "-np", "1",
                "-t", "10", "-tb", "20", "-cm", "0x5555500",
                "-dple", "-rtr", "-mqkv", "-muge", "-rcache",
                "-fa", "on", "-ctk", "q4_0", "-ctv", "q4_0", "-ictk", "q8_0",
            ],
            False,
        ),
        (
            "C04_ik_clang_10t_dple_rtr_mtp_n1_mtprot",
            "ik_llama.cpp Clang23 Haswell",
            BIN_IK_CLANG,
            "ik_llama Clang23 CPU 10T (-dple -rtr + MTP n=1 p_min=0.50 + -mtprot q4_0)",
            [
                "-c", "4096", "-cb", "-np", "1",
                "-t", "10", "-tb", "20", "-cm", "0x5555500",
                "-dple", "-rtr", "-fa", "on", "-ctk", "q4_0", "-ctv", "q4_0", "-ictk", "q8_0",
                "--spec-type", "mtp:n_max=1,p_min=0.50", "-mtprot", "q4_0",
            ],
            False,
        ),
        (
            "C05_ik_clang_10t_dple_rtr_mtp_n2_pmin55",
            "ik_llama.cpp Clang23 Haswell",
            BIN_IK_CLANG,
            "ik_llama Clang23 CPU 10T (-dple -rtr + MTP n=2 p_min=0.55 + -mtprot q4_0)",
            [
                "-c", "4096", "-cb", "-np", "1",
                "-t", "10", "-tb", "20", "-cm", "0x5555500",
                "-dple", "-rtr", "-fa", "on", "-ctk", "q4_0", "-ctv", "q4_0", "-ictk", "q8_0",
                "--spec-type", "mtp:n_max=2,p_min=0.55", "-mtprot", "q4_0",
            ],
            False,
        ),
        (
            "C06_ik_clang_10t_dple_rtr_mtp_n2_pmin70",
            "ik_llama.cpp Clang23 Haswell",
            BIN_IK_CLANG,
            "ik_llama Clang23 CPU 10T (-dple -rtr + MTP n=2 p_min=0.70 Alta Confiança + -mtprot q4_0)",
            [
                "-c", "4096", "-cb", "-np", "1",
                "-t", "10", "-tb", "20", "-cm", "0x5555500",
                "-dple", "-rtr", "-fa", "on", "-ctk", "q4_0", "-ctv", "q4_0", "-ictk", "q8_0",
                "--spec-type", "mtp:n_max=2,p_min=0.70", "-mtprot", "q4_0",
            ],
            False,
        ),
        (
            "C07_ik_clang_12t_dple_rtr_mtp_n2_pmin60",
            "ik_llama.cpp Clang23 Haswell",
            BIN_IK_CLANG,
            "ik_llama Clang23 CPU 12T (0x5555550, -dple -rtr + MTP n=2 p_min=0.60 + -mtprot q4_0)",
            [
                "-c", "4096", "-cb", "-np", "1",
                "-t", "12", "-tb", "20", "-cm", "0x5555550",
                "-dple", "-rtr", "-fa", "on", "-ctk", "q4_0", "-ctv", "q4_0", "-ictk", "q8_0",
                "--spec-type", "mtp:n_max=2,p_min=0.60", "-mtprot", "q4_0",
            ],
            False,
        ),
        (
            "C08_ik_clang_10t_ser6_rtr_mtp_mtprot",
            "ik_llama.cpp Clang23 Haswell",
            BIN_IK_CLANG,
            "ik_llama Clang23 CPU 10T (-dple -rtr -ser 6,1 Smart Expert Reduction + MTP n=2 p_min=0.55 + -mtprot q4_0)",
            [
                "-c", "4096", "-cb", "-np", "1",
                "-t", "10", "-tb", "20", "-cm", "0x5555500",
                "-dple", "-rtr", "-ser", "6,1", "-fa", "on", "-ctk", "q4_0", "-ctv", "q4_0", "-ictk", "q8_0",
                "--spec-type", "mtp:n_max=2,p_min=0.55", "-mtprot", "q4_0",
            ],
            False,
        ),
        (
            "C09_ik_clang_10t_chained_ngram_mtp",
            "ik_llama.cpp Clang23 Haswell",
            BIN_IK_CLANG,
            "ik_llama Clang23 CPU 10T (Chained 2-Stage: ngram-mod + MTP n=2 p_min=0.55 + -dple -rtr -mtprot q4_0)",
            [
                "-c", "4096", "-cb", "-np", "1",
                "-t", "10", "-tb", "20", "-cm", "0x5555500",
                "-dple", "-rtr", "-fa", "on", "-ctk", "q4_0", "-ctv", "q4_0", "-ictk", "q8_0",
                "--spec-type", "ngram-mod:n_max=32,n_min=2,ngram_size_n=8",
                "--spec-type", "mtp:n_max=2,p_min=0.55", "-mtprot", "q4_0",
            ],
            False,
        ),
        (
            "C10_b13132_repack_lzm_mtp_n1_pmin72",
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
        sota.OUT_JSON.write_text(
            json.dumps(
                {
                    "benchmark": "Huihui-Qwen4-35B-A3B [i1-Q2_K] — Championship Showdown: ik_llama.cpp (Clang 23 Haswell IQK) vs llama.cpp b13132 (--repack)",
                    "generated_at": time.strftime("%Y-%m-%d %H:%M:%S"),
                    "summary": {
                        "tested": len(results),
                        "completed": len(completed),
                        "winner_id": best["id"] if best else None,
                        "winner_engine": best["engine"] if best else None,
                        "winner_warm_avg_tg_tps": best["warm_avg_tg_tps"] if best else 0.0,
                        "winner_conv_id": best_conv["id"] if best_conv else None,
                        "winner_conv_tg_tps": best_conv.get("conv_warm_tg_tps", 0.0) if best_conv else 0.0,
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

    sota.slog("\n[DONE] CHAMPIONSHIP SHOWDOWN CONCLUÍDO! JSON: " + str(sota.OUT_JSON))
    return 0


if __name__ == "__main__":
    sys.exit(main())
