# -*- coding: utf-8 -*-
"""
Mini-shootout de 3 minutos sobre o campeão V01 (ik_llama.cpp Clang 23.1.2, 12.01 t/s avg / 17.10 pico):
  - T01: V01 + -ser 6,1 (Smart Expert Reduction: 6/8 experts, zero MTP)
  - T02: V01 em 12 núcleos físicos (-t 12 -cm 0x5555550)
  - T03: V01 em 14 núcleos físicos (-t 14 -cm 0x5555555)
"""
from __future__ import annotations

import json
import os
import sys
import time
from pathlib import Path

sys.path.insert(0, r"F:\rotor-llm")
import bench_qwen4_sota_engines_and_gpu as sota

BIN_IK_CLANG = Path(r"F:\tools\ik_llama_clang_build\bin\llama-server.exe")
sota.OUT_JSON = Path(r"F:\data\proof_qwen4_ik_v01_turbo_variants.json")
sota.OUT_LOG = Path(r"F:\data\qwen4_ik_v01_turbo_variants.log")
sota.SRV_LOG_DIR = Path(r"F:\data\qwen4_ik_v01_turbo_logs")


def main() -> int:
    sota.kill_port(sota.PORT)
    os.environ["PATH"] = r"F:\tools\llvm-mingw-20260922-ucrt-x86_64\bin;" + os.environ.get("PATH", "")

    base_v01 = [
        "-c", "4096", "-cb", "-np", "1",
        "-b", "512", "-ub", "256", "--cache-ram", "0",
        "--jinja", "--reasoning", "off", "--reasoning-effort", "none", "--reasoning-budget", "0",
        "-dple", "-rtr", "-mqkv", "-muge", "-rcache",
        "-fa", "on", "-ctk", "q4_0", "-ctv", "q4_0", "-ictk", "q8_0",
    ]

    configs = [
        (
            "T01_v01_10t_ser6_nomtp",
            "ik_llama.cpp Clang23 Haswell",
            BIN_IK_CLANG,
            "ik_llama Clang23 10T (V01 + -ser 6,1 Smart Expert Reduction, Sem MTP)",
            ["-t", "10", "-tb", "20", "-cm", "0x5555500", "-ser", "6,1"] + base_v01,
        ),
        (
            "T02_v01_12t_mask550_nomtp",
            "ik_llama.cpp Clang23 Haswell",
            BIN_IK_CLANG,
            "ik_llama Clang23 12T (V01 em 0x5555550, Sem MTP)",
            ["-t", "12", "-tb", "20", "-cm", "0x5555550"] + base_v01,
        ),
        (
            "T03_v01_14t_mask555_nomtp",
            "ik_llama.cpp Clang23 Haswell",
            BIN_IK_CLANG,
            "ik_llama Clang23 14T (V01 em 0x5555555 Todos Físicos, Sem MTP)",
            ["-t", "14", "-tb", "24", "-cm", "0x5555555"] + base_v01,
        ),
    ]

    results = []
    for pid, eng, binp, mode, args in configs:
        res = sota.run_profile(pid, eng, binp, mode, args, is_gpu=False, two_pass=True)
        results.append(res)
        sota.OUT_JSON.write_text(
            json.dumps({"benchmark": "V01 Turbo Variants", "generated_at": time.strftime("%Y-%m-%d %H:%M:%S"), "results": results}, indent=2, ensure_ascii=False),
            encoding="utf-8",
        )
    sota.slog("[DONE] V01 Turbo Variants concluído!")
    return 0


if __name__ == "__main__":
    sys.exit(main())
