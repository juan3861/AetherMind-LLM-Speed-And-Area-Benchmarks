# -*- coding: utf-8 -*-
"""
AETHERMIND — ROUND 5B-2: Cirurgia de Tensores (-ot) na RX 580 com llama.cpp b13132 (Suporte Vulkan Qwen4 Completo)
Comparacao direta contra F03_b13132_repack_lzm_nomtp (8.54 t/s CPU puro, 8.55 chat, 8.41 Live-Chat):
  - R5_B4: 1-Hop Cirurgico APENAS output.weight (398MB Q6_K)=Vulkan0, resto CPU (--repack -lzm on)
  - R5_B5: Cirurgia ASI Completa (Atencao/SSM/Roteador/SharedExp/Output/KV=Vulkan0, _exps/PLE=CPU --repack)
  - R5_B6: Cirurgia ASI com -nkvo (KV em CPU, Atencao/SSM/Roteador/SharedExp/Output=Vulkan0, _exps=CPU)
"""
from __future__ import annotations

import json
import os
import sys
import time
from pathlib import Path

sys.path.insert(0, r"F:\rotor-llm")
import bench_qwen4_sota_engines_and_gpu as sota

BIN_B13132 = Path(r"F:\tools\lc_latest\llama-server.exe")
sota.OUT_JSON = Path(r"F:\data\proof_qwen4_round5_b13132_vk_surgery.json")
sota.OUT_LOG = Path(r"F:\data\qwen4_round5_b13132_vk_surgery.log")
sota.SRV_LOG_DIR = Path(r"F:\data\qwen4_round5_b13132_logs")


def main() -> int:
    sota.kill_port(sota.PORT)
    os.environ["GGML_VK_VISIBLE_DEVICES"] = "0"

    base_b13132 = [
        "--fit", "off", "-c", "4096", "-cb", "-np", "1",
        "-t", "10", "-tb", "20", "-C", "0x5555500", "--cpu-strict", "1",
        "-lzm", "on", "-fa", "on", "-ctk", "q4_0", "-ctv", "q4_0",
        "--repack", "--cache-reuse", "256", "--prio", "2", "--poll", "100",
    ]

    configs = [
        (
            "R5_B4_b13132_ot_output_only",
            "llama.cpp b13132 + RX580 VK",
            BIN_B13132,
            "b13132 Cirurgico 1-Hop: APENAS output.weight (398MB Q6_K)=Vulkan0, resto CPU (--repack)",
            base_b13132 + [
                "-ngl", "99", "-nkvo",
                "-ot", r"^output\.weight$=Vulkan0",
                "-ot", r".*=CPU",
            ],
            True,
        ),
        (
            "R5_B5_b13132_ot_asi_attn_gpu_exps_cpu",
            "llama.cpp b13132 + RX580 VK",
            BIN_B13132,
            "b13132 Cirurgia ASI: Atencao/SSM/Roteador/SharedExp/Output/KV=Vulkan0, _exps/PLE=CPU (--repack)",
            base_b13132 + [
                "-ngl", "99",
                "-ot", r"_exps\.weight=CPU",
                "-ot", r"per_layer=CPU",
                "-ot", r"token_embd=CPU",
                "-ot", r"^blk\.40\.=CPU",
            ],
            True,
        ),
        (
            "R5_B6_b13132_ot_asi_nkvo",
            "llama.cpp b13132 + RX580 VK",
            BIN_B13132,
            "b13132 Cirurgia ASI (-nkvo KV em CPU): Atencao/SSM/Output=Vulkan0, _exps/PLE=CPU",
            base_b13132 + [
                "-ngl", "99", "-nkvo",
                "-ot", r"_exps\.weight=CPU",
                "-ot", r"per_layer=CPU",
                "-ot", r"token_embd=CPU",
                "-ot", r"^blk\.40\.=CPU",
            ],
            True,
        ),
    ]

    results = []
    for pid, eng, binp, mode, args, is_gpu in configs:
        res = sota.run_profile(pid, eng, binp, mode, args, is_gpu=is_gpu, two_pass=True)
        results.append(res)
        sota.OUT_JSON.write_text(
            json.dumps(
                {
                    "benchmark": "Round 5B-2 RX 580 Surgical Tensor Override (b13132)",
                    "generated_at": time.strftime("%Y-%m-%d %H:%M:%S"),
                    "results": results,
                },
                indent=2,
                ensure_ascii=False,
            ),
            encoding="utf-8",
        )
    sota.slog("[DONE] Round 5B-2 RX 580 Surgical -ot concluido!")
    return 0


if __name__ == "__main__":
    sys.exit(main())
