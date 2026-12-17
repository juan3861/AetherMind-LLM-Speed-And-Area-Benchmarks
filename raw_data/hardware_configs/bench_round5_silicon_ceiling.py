# -*- coding: utf-8 -*-
"""
AETHERMIND — ROUND 5 "TETO DO SILICIO" (ik_llama.cpp Clang 23: -gr, 12T+-ser, Vulkan -ot Cirurgico RX 580)
Alvo: Huihui-Qwen4-35B-A3B-abliterated [i1-Q2_K] (23.824 GiB)

Testa de forma empirica e 100% comparavel (mesmos 4 prompts + Live-Chat + 2-pass + qualidade + TDR):
  Grupo A (CPU Pura Haswell AVX2 + IQK — F:\tools\ik_llama_clang_build\bin\llama-server.exe):
    - R5_A1: T02 (12T 0x5555550) + -gr (--graph-reuse, 8/8 experts)
    - R5_A2: T02 (12T 0x5555550) + -gr + -ser 6,1 (6/8 experts em 12 cores)
    - R5_A3: T02 (12T 0x5555550) + -gr + -ser 5,1 (5/8 experts em 12 cores)
    - R5_A4: T02 (12T 0x5555550) + -gr + --spec-type ngram-simple (speculative zero-VRAM)
  Grupo B (Cirurgia de Tensores -ot na RX 580 8GB — E:\ik_llama_clang_vk_build\bin\llama-server.exe):
    - R5_B1: 1-Hop Cirurgico APENAS output.weight=Vulkan0 (398 MB Q6_K -> 256 GB/s GDDR5, resto CPU)
    - R5_B2: Cirurgia ASI Completa (Atencao/SSM/Roteador/SharedExp/Output/KV=Vulkan0, _exps/PLE=CPU -rtr)
    - R5_B3: Hibrido 1-Hop Contiguo (ultimas 8 camadas blk.32..39 + output.weight=Vulkan0, resto CPU)
"""
from __future__ import annotations

import json
import os
import sys
import time
from pathlib import Path

sys.path.insert(0, r"F:\rotor-llm")
import bench_qwen4_sota_engines_and_gpu as sota

BIN_IK_CPU = Path(r"F:\tools\ik_llama_clang_build\bin\llama-server.exe")
BIN_IK_VK = Path(r"E:\ik_llama_clang_vk_build\bin\llama-server.exe")

sota.OUT_JSON = Path(r"F:\data\proof_qwen4_round5_silicon_ceiling.json")
sota.OUT_LOG = Path(r"F:\data\qwen4_round5_silicon_ceiling.log")
sota.SRV_LOG_DIR = Path(r"F:\data\qwen4_round5_logs")


def main() -> int:
    sota.kill_port(sota.PORT)
    os.environ["PATH"] = (
        r"F:\tools\ik_llama_clang_build\bin;"
        r"E:\ik_llama_clang_vk_build\bin;"
        r"F:\tools\llvm-mingw-20260922-ucrt-x86_64\bin;"
        + os.environ.get("PATH", "")
    )
    os.environ["GGML_VK_VISIBLE_DEVICES"] = "0"

    base_12t = [
        "-t", "12", "-tb", "20", "-cm", "0x5555550",
        "-c", "4096", "-cb", "-np", "1",
        "-b", "512", "-ub", "256", "--cache-ram", "0",
        "--jinja", "--reasoning", "off", "--reasoning-budget", "0",
        "-dple", "-rtr", "-mqkv", "-muge", "-rcache",
        "-fa", "on", "-ctk", "q4_0", "-ctv", "q4_0", "-ictk", "q8_0",
    ]

    configs = [
        (
            "R5_A1_12t_gr_full8",
            "ik_llama.cpp Clang23 Haswell",
            BIN_IK_CPU,
            "ik_llama Clang23 12T (T02 + -gr Graph Reuse, 8/8 experts)",
            base_12t + ["-gr"],
            False,
        ),
        (
            "R5_A2_12t_gr_ser6",
            "ik_llama.cpp Clang23 Haswell",
            BIN_IK_CPU,
            "ik_llama Clang23 12T (T02 + -gr + -ser 6,1 — 6/8 experts)",
            base_12t + ["-gr", "-ser", "6,1"],
            False,
        ),
        (
            "R5_A3_12t_gr_ser5",
            "ik_llama.cpp Clang23 Haswell",
            BIN_IK_CPU,
            "ik_llama Clang23 12T (T02 + -gr + -ser 5,1 — 5/8 experts)",
            base_12t + ["-gr", "-ser", "5,1"],
            False,
        ),
        (
            "R5_A4_12t_gr_ngram",
            "ik_llama.cpp Clang23 Haswell",
            BIN_IK_CPU,
            "ik_llama Clang23 12T (T02 + -gr + ngram-simple zero-VRAM)",
            base_12t + ["-gr", "--spec-type", "ngram-simple"],
            False,
        ),
    ]

    if BIN_IK_VK.exists():
        # Nota: com Vulkan, -rtr e -mqkv/-muge continuam otimizando os tensores CPU,
        # e -ot "...=CPU" evita alocacao Vulkan_Host (pinned RAM OOM).
        configs.extend([
            (
                "R5_B1_vk_ot_output_only",
                "ik_llama.cpp Clang23 + RX580 VK",
                BIN_IK_VK,
                "ik_llama VK Cirurgico 1-Hop: APENAS output.weight (398MB Q6_K)=Vulkan0, resto CPU",
                base_12t + [
                    "-gr", "-ngl", "99", "-nkvo",
                    "-ot", r"^output\.weight$=Vulkan0,.*=CPU",
                ],
                True,
            ),
            (
                "R5_B2_vk_ot_asi_attn_gpu_exps_cpu",
                "ik_llama.cpp Clang23 + RX580 VK",
                BIN_IK_VK,
                "ik_llama VK Cirurgia ASI: Atencao/SSM/Roteador/SharedExp/Output/KV=Vulkan0, _exps/PLE=CPU",
                base_12t + [
                    "-gr", "-ngl", "99",
                    "-ot", r"_exps\.weight=CPU,per_layer=CPU,token_embd=CPU,^blk\.40\.=CPU",
                ],
                True,
            ),
            (
                "R5_B3_vk_ot_last8_contiguous",
                "ik_llama.cpp Clang23 + RX580 VK",
                BIN_IK_VK,
                "ik_llama VK 1-Hop Contiguo: blk.32..39 + output.weight=Vulkan0, blk.0..31=CPU",
                base_12t + [
                    "-gr", "-ngl", "99",
                    "-ot", r"^blk\.3[2-9]\.=Vulkan0,^output\.weight$=Vulkan0,.*=CPU",
                ],
                True,
            ),
        ])
    else:
        sota.slog(f"[WARN] BIN_IK_VK ausente em {BIN_IK_VK}; rodando apenas Grupo A.")

    results = []
    for pid, eng, binp, mode, args, is_gpu in configs:
        res = sota.run_profile(pid, eng, binp, mode, args, is_gpu=is_gpu, two_pass=True)
        results.append(res)
        sota.OUT_JSON.write_text(
            json.dumps(
                {
                    "benchmark": "Round 5 Silicon Ceiling (ik_llama -gr, 12T -ser, RX580 -ot Vulkan)",
                    "generated_at": time.strftime("%Y-%m-%d %H:%M:%S"),
                    "results": results,
                },
                indent=2,
                ensure_ascii=False,
            ),
            encoding="utf-8",
        )

    sota.slog("[DONE] Round 5A/5B concluido!")
    return 0


if __name__ == "__main__":
    sys.exit(main())
