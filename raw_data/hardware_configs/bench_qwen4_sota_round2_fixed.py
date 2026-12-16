# -*- coding: utf-8 -*-
"""
AETHERMIND — SUPER BENCHMARK SOTA 2026 (RODADA DEFINITIVA CORRIGIDA)
Testa os 13 perfis cirúrgicos corrigidos com base nas descobertas dos logs:
  - b13132 + --repack + -lzm on (repacking AVX2 nos 13.1 GiB ativos, PLE lazy!)
  - b13132 + RX 580 Contíguo -ngl 15 e -ngl 16 + output.weight=Vulkan0 (cabe na 7.37 GiB VRAM!)
  - b13373 + RX 580 --moe-cache-mib 3072 (cabe com folga na VRAM!)
  - ik_llama.cpp CPU Haswell Puro (-DGGML_VULKAN=OFF, zero bug Vulkan_Host):
      Fused-MoE + -dple (Windows PLE Prefetch) + -rtr (Run-Time Repack) +
      MTP Embutido + -mtprot q4_0 (requantização 398MB->140MB) + -ser 6,1 + Chained ngram+MTP!
"""
from __future__ import annotations

import json
import sys
import time
from pathlib import Path
from typing import Any

sys.path.insert(0, r"F:\rotor-llm")
import bench_qwen4_sota_engines_and_gpu as sota

BIN_B13132 = Path(r"F:\tools\lc_latest\llama-server.exe")
BIN_B13373 = Path(r"F:\tools\lc_b13373\llama-server.exe")
BIN_IK_CPU = Path(r"F:\tools\ik_llama_cpu_build\bin\llama-server.exe")

sota.OUT_JSON = Path(r"F:\data\proof_qwen4_sota_2026_final.json")
sota.OUT_LOG = Path(r"F:\data\qwen4_sota_2026_final.log")
sota.SRV_LOG_DIR = Path(r"F:\data\qwen4_sota_final_logs")


def main() -> int:
    sota.kill_port(sota.PORT)
    sota.slog(f"BIN_B13132={BIN_B13132.exists()} | BIN_B13373={BIN_B13373.exists()} | BIN_IK_CPU={BIN_IK_CPU.exists()}")

    configs: list[tuple[str, str, Path, str, list[str], bool]] = [
        # --- GRUPO 1: llama.cpp b13132 + --repack + -lzm on (NOVO!) ---
        (
            "F01_b13132_repack_lzm_r2b",
            "llama.cpp b13132",
            BIN_B13132,
            "b13132 CPU 10T Strict (0x5555500) + --repack + -lzm on + MTP (n=2, prob, p-min=0.50)",
            [
                "--device", "none", "-ngl", "0", "--fit", "off", "-c", "4096", "-cb", "-np", "1",
                "-t", "10", "-tb", "20", "-C", "0x5555500", "--cpu-strict", "1", "-lzm", "on", "-fa", "on",
                "-ctk", "q4_0", "-ctv", "q4_0", "--spec-type", "draft-mtp",
                "--spec-draft-n-max", "2", "--spec-draft-sampling", "probabilistic", "--spec-draft-p-min", "0.50",
                "--repack", "--cache-reuse", "256", "--prio", "2", "--poll", "100",
            ],
            False,
        ),
        (
            "F02_b13132_repack_lzm_greedy_pmin50",
            "llama.cpp b13132",
            BIN_B13132,
            "b13132 CPU 10T Strict + --repack + -lzm on + MTP (n=2, greedy, p-min=0.50)",
            [
                "--device", "none", "-ngl", "0", "--fit", "off", "-c", "4096", "-cb", "-np", "1",
                "-t", "10", "-tb", "20", "-C", "0x5555500", "--cpu-strict", "1", "-lzm", "on", "-fa", "on",
                "-ctk", "q4_0", "-ctv", "q4_0", "--spec-type", "draft-mtp",
                "--spec-draft-n-max", "2", "--spec-draft-sampling", "greedy", "--spec-draft-p-min", "0.50",
                "--repack", "--cache-reuse", "256", "--prio", "2", "--poll", "100",
            ],
            False,
        ),
        (
            "F03_b13132_repack_lzm_nomtp",
            "llama.cpp b13132",
            BIN_B13132,
            "b13132 CPU 10T Strict + --repack + -lzm on (Sem MTP — controle puro repack)",
            [
                "--device", "none", "-ngl", "0", "--fit", "off", "-c", "4096", "-cb", "-np", "1",
                "-t", "10", "-tb", "20", "-C", "0x5555500", "--cpu-strict", "1", "-lzm", "on", "-fa", "on",
                "-ctk", "q4_0", "-ctv", "q4_0",
                "--repack", "--cache-reuse", "256", "--prio", "2", "--poll", "100",
            ],
            False,
        ),
        # --- GRUPO 2: RX 580 Dedicada (Contíguo -ngl 15 / -ngl 16 + output GPU / b13373 MoE-Cache 3GiB) ---
        (
            "F04_b13132_rx580_ngl15_contiguous",
            "llama.cpp b13132 + RX580",
            BIN_B13132,
            "b13132 RX 580 Contíguo (-ngl 15, 1 salto PCIe, PLE=CPU, --repack) + MTP",
            [
                "--device", "Vulkan0", "-ngl", "15", "--fit", "off", "-c", "4096", "-cb", "-np", "1",
                "-ot", "per_layer_token_embd=CPU", "-lzm", "on",
                "-t", "10", "-tb", "20", "-C", "0x5555500", "-fa", "on", "-ctk", "q4_0", "-ctv", "q4_0",
                "--spec-type", "draft-mtp", "--spec-draft-n-max", "2", "--spec-draft-sampling", "greedy", "--spec-draft-p-min", "0.50",
                "--repack", "--cache-reuse", "256", "--prio", "2", "--poll", "100",
            ],
            True,
        ),
        (
            "F05_b13132_rx580_ngl14_output_gpu",
            "llama.cpp b13132 + RX580",
            BIN_B13132,
            "b13132 RX 580 Contíguo (-ngl 14 + output.weight=Vulkan0, KV CPU -nkvo) + MTP",
            [
                "--device", "Vulkan0", "-ngl", "14", "-nkvo", "--fit", "off", "-c", "4096", "-cb", "-np", "1",
                "-ot", "per_layer_token_embd=CPU,output\\.weight=Vulkan0", "-lzm", "on",
                "-t", "10", "-tb", "20", "-C", "0x5555500", "-fa", "on", "-ctk", "q4_0", "-ctv", "q4_0",
                "--spec-type", "draft-mtp", "--spec-draft-n-max", "2", "--spec-draft-sampling", "greedy", "--spec-draft-p-min", "0.50",
                "--repack", "--cache-reuse", "256", "--prio", "2", "--poll", "100",
            ],
            True,
        ),
        (
            "F06_b13373_rx580_moecache_3072",
            "llama.cpp b13373 + RX580",
            BIN_B13373,
            "b13373 RX 580 Novo MoE-Cache 3GiB (--cpu-moe --moe-cache-mib 3072 --moe-cache-cpu-share 1.0)",
            [
                "--device", "Vulkan0", "-ngl", "99", "--cpu-moe", "--moe-cache-mib", "3072", "--moe-cache-cpu-share", "1.0",
                "--fit", "off", "-c", "4096", "-cb", "-np", "1", "-lzm", "on",
                "-t", "10", "-tb", "20", "-C", "0x5555500", "-fa", "on", "-ctk", "q4_0", "-ctv", "q4_0",
                "--spec-type", "draft-mtp", "--spec-draft-n-max", "2", "--spec-draft-sampling", "greedy", "--spec-draft-p-min", "0.50",
                "--repack", "--cache-reuse", "256", "--prio", "2", "--poll", "100",
            ],
            True,
        ),
    ]

    if BIN_IK_CPU.exists():
        # --- GRUPO 3: ik_llama.cpp CPU Haswell Puro (-DGGML_VULKAN=OFF, zero bug Vulkan_Host) ---
        configs.extend([
            (
                "F07_ik_cpu_10t_dple_nomtp",
                "ik_llama.cpp (Haswell CPU)",
                BIN_IK_CPU,
                "ik_llama CPU 10T (Fused-MoE + -dple + -ictk q8_0, Sem MTP — IQK/QSA-FA puro)",
                [
                    "-ngl", "0", "-c", "4096", "-cb", "-np", "1",
                    "-t", "10", "-tb", "20", "-cm", "0x5555500",
                    "-dple", "-fa", "on", "-ctk", "q4_0", "-ctv", "q4_0", "-ictk", "q8_0",
                ],
                False,
            ),
            (
                "F08_ik_cpu_10t_dple_rtr_nomtp",
                "ik_llama.cpp (Haswell CPU)",
                BIN_IK_CPU,
                "ik_llama CPU 10T (Fused-MoE + -dple + -rtr Run-Time Repack Haswell AVX2, Sem MTP)",
                [
                    "-ngl", "0", "-c", "4096", "-cb", "-np", "1",
                    "-t", "10", "-tb", "20", "-cm", "0x5555500",
                    "-dple", "-rtr", "-fa", "on", "-ctk", "q4_0", "-ctv", "q4_0", "-ictk", "q8_0",
                ],
                False,
            ),
            (
                "F09_ik_cpu_10t_dple_mtp_mtprot",
                "ik_llama.cpp (Haswell CPU)",
                BIN_IK_CPU,
                "ik_llama CPU 10T (Fused-MoE + -dple + MTP n=2 p_min=0.50 + -mtprot q4_0)",
                [
                    "-ngl", "0", "-c", "4096", "-cb", "-np", "1",
                    "-t", "10", "-tb", "20", "-cm", "0x5555500",
                    "-dple", "-fa", "on", "-ctk", "q4_0", "-ctv", "q4_0", "-ictk", "q8_0",
                    "--spec-type", "mtp:n_max=2,p_min=0.50", "-mtprot", "q4_0",
                ],
                False,
            ),
            (
                "F10_ik_cpu_10t_dple_rtr_mtp_mtprot",
                "ik_llama.cpp (Haswell CPU)",
                BIN_IK_CPU,
                "ik_llama CPU 10T (Fused-MoE + -dple + -rtr + MTP n=2 p_min=0.50 + -mtprot q4_0)",
                [
                    "-ngl", "0", "-c", "4096", "-cb", "-np", "1",
                    "-t", "10", "-tb", "20", "-cm", "0x5555500",
                    "-dple", "-rtr", "-fa", "on", "-ctk", "q4_0", "-ctv", "q4_0", "-ictk", "q8_0",
                    "--spec-type", "mtp:n_max=2,p_min=0.50", "-mtprot", "q4_0",
                ],
                False,
            ),
            (
                "F11_ik_cpu_10t_ser6_rtr_mtp_mtprot",
                "ik_llama.cpp (Haswell CPU)",
                BIN_IK_CPU,
                "ik_llama CPU 10T (Fused-MoE + -dple + -rtr + -ser 6,1 + MTP n=2 p_min=0.45 + -mtprot q4_0)",
                [
                    "-ngl", "0", "-c", "4096", "-cb", "-np", "1",
                    "-t", "10", "-tb", "20", "-cm", "0x5555500",
                    "-dple", "-rtr", "-ser", "6,1", "-fa", "on", "-ctk", "q4_0", "-ctv", "q4_0", "-ictk", "q8_0",
                    "--spec-type", "mtp:n_max=2,p_min=0.45", "-mtprot", "q4_0",
                ],
                False,
            ),
            (
                "F12_ik_cpu_10t_chained_ngram_mtp",
                "ik_llama.cpp (Haswell CPU)",
                BIN_IK_CPU,
                "ik_llama CPU 10T (Chained 2-Stage: ngram-mod + MTP n=2 p_min=0.45 + -dple -rtr -mtprot q4_0)",
                [
                    "-ngl", "0", "-c", "4096", "-cb", "-np", "1",
                    "-t", "10", "-tb", "20", "-cm", "0x5555500",
                    "-dple", "-rtr", "-fa", "on", "-ctk", "q4_0", "-ctv", "q4_0", "-ictk", "q8_0",
                    "--spec-type", "ngram-mod:n_max=32,n_min=2,ngram_size_n=8",
                    "--spec-type", "mtp:n_max=2,p_min=0.45", "-mtprot", "q4_0",
                ],
                False,
            ),
            (
                "F13_ik_cpu_14t_dple_rtr_mtp_mtprot",
                "ik_llama.cpp (Haswell CPU)",
                BIN_IK_CPU,
                "ik_llama CPU 14T Físicos (0x5555555) + -dple + -rtr + MTP n=2 p_min=0.50 + -mtprot q4_0",
                [
                    "-ngl", "0", "-c", "4096", "-cb", "-np", "1",
                    "-t", "14", "-tb", "24", "-cm", "0x5555555",
                    "-dple", "-rtr", "-fa", "on", "-ctk", "q4_0", "-ctv", "q4_0", "-ictk", "q8_0",
                    "--spec-type", "mtp:n_max=2,p_min=0.50", "-mtprot", "q4_0",
                ],
                False,
            ),
        ])

    results: list[dict[str, Any]] = []
    for pid, eng, binp, mode, args, is_gpu in configs:
        res = sota.run_profile(pid, eng, binp, mode, args, is_gpu=is_gpu, two_pass=True)
        results.append(res)
        completed = [r for r in results if r.get("status") == "COMPLETED"]
        completed_sorted = sorted(completed, key=lambda x: x.get("warm_avg_tg_tps", 0.0), reverse=True)
        best = completed_sorted[0] if completed_sorted else None
        best_peak = max(completed, key=lambda x: x.get("peak_tg_tps", 0.0), default=None)
        sota.OUT_JSON.write_text(
            json.dumps(
                {
                    "benchmark": "Huihui-Qwen4-35B-A3B [i1-Q2_K] — SOTA 2026 Showdown Final (b13132 repack/RX580 vs b13373 vs ik_llama.cpp Haswell)",
                    "generated_at": time.strftime("%Y-%m-%d %H:%M:%S"),
                    "previous_records": {
                        "b13132_p08_warm_avg_tps": 8.02,
                        "b13132_r2b_warm_avg_tps": 7.76,
                        "b13132_r2b_conv_tps": 6.35,
                        "b13132_r2b_peak_tps": 11.38,
                    },
                    "summary": {
                        "tested": len(results),
                        "completed": len(completed),
                        "winner_id": best["id"] if best else None,
                        "winner_engine": best["engine"] if best else None,
                        "winner_warm_avg_tg_tps": best["warm_avg_tg_tps"] if best else 0.0,
                        "winner_conv_tg_tps": best.get("conv_warm_tg_tps", 0.0) if best else 0.0,
                        "winner_live_chat_tg_tps": best.get("live_chat_tg_tps", 0.0) if best else 0.0,
                        "winner_peak_tg_tps": best_peak["peak_tg_tps"] if best_peak else 0.0,
                        "winner_peak_id": best_peak["id"] if best_peak else None,
                        "zero_tdr": all(
                            r.get("tdr_events", {}).get("display_4101_count", 0) == 0
                            and r.get("tdr_events", {}).get("wer_141_count", 0) == 0
                            for r in results
                        ),
                    },
                    "results": results,
                },
                indent=2,
                ensure_ascii=False,
            ),
            encoding="utf-8",
        )

    sota.slog("\n[DONE] SUPER BENCHMARK SOTA FINAL CONCLUÍDO! JSON: " + str(sota.OUT_JSON))
    return 0


if __name__ == "__main__":
    sys.exit(main())
