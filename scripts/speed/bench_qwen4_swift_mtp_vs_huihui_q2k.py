# -*- coding: utf-8 -*-
"""
AETHERMIND — BENCHMARK QWEN4-35B-A3B: SWIFT APEX V3 + MTP VS HUIHUI ABLITERATED i1-Q2_K
1) Swift-Qwen4-35B-A3B-VAL-APEX-NanoPlus-V3-Abliterated (22.31 GiB) + Strata_mtp (0.46 GiB)
   - CPU Baseline (-t 10 -ctk q4_0 -ctv q4_0)
   - CPU + MTP (--spec-type draft-mtp --spec-draft-n-max 2 -ctk f16 -ctv f16)
2) Huihui-Qwen4-35B-A3B-abliterated [i1-Q2_K] (23.82 GiB)
   - CPU (-t 8 -ctk q8_0 -ctv f16) e (-t 10 -ctk q4_0 -ctv q4_0)
"""
from __future__ import annotations

import json
import sys
import time
from pathlib import Path

sys.path.insert(0, r"F:\rotor-llm")
import run_autonomous_lambda_battery as base
import bench_qwen4_dflash2_and_recordes as q4

OUT_DIR = Path(r"F:\data\models\qwen4")
OUT_JSON = Path(r"F:\data\proof_qwen4_swift_mtp_huihui_q2k.json")


def dl_clean(urls_names: list[tuple[str, Path]]) -> bool:
    OUT_DIR.mkdir(parents=True, exist_ok=True)
    base.STAGING_DIR = OUT_DIR
    for url, dst in urls_names:
        base.TEMP_STAGING_GGUF = dst
        if not base.download_turbo(url, dst) or not dst.exists():
            return False
    return True


def wipe_dir():
    for f in OUT_DIR.glob("*"):
        try:
            f.unlink()
        except Exception:
            pass


def main() -> int:
    q4.kill_port(q4.PORT)
    results = []

    # --- 1. SWIFT APEX V3 + STRATA MTP ---
    s1 = OUT_DIR / "Swift-Qwen4-35B-A3B-VAL-APEX-NanoPlus-V3-Abliterated-00001-of-00002.gguf"
    s2 = OUT_DIR / "Swift-Qwen4-35B-A3B-VAL-APEX-NanoPlus-V3-Abliterated-00002-of-00002.gguf"
    mtp = OUT_DIR / "Strata_mtp-Swift-Qwen4-35B-A3B-Q4_0.gguf"
    wipe_dir()
    ok1 = dl_clean([
        ("https://huggingface.co/IsValorum/Swift-Qwen4-35B-A3B-VAL-APEX-NanoPlus-V3-Abliterated-GGUF/resolve/main/Strata_mtp-Swift-Qwen4-35B-A3B-Q4_0.gguf", mtp),
        ("https://huggingface.co/IsValorum/Swift-Qwen4-35B-A3B-VAL-APEX-NanoPlus-V3-Abliterated-GGUF/resolve/main/Swift-Qwen4-35B-A3B-VAL-APEX-NanoPlus-V3-Abliterated-00001-of-00002.gguf", s1),
        ("https://huggingface.co/IsValorum/Swift-Qwen4-35B-A3B-VAL-APEX-NanoPlus-V3-Abliterated-GGUF/resolve/main/Swift-Qwen4-35B-A3B-VAL-APEX-NanoPlus-V3-Abliterated-00002-of-00002.gguf", s2),
    ])
    if ok1:
        q4.MODEL_SHARD1 = s1
        for pid, mode, args in [
            (
                "swift_apex_v3_cpu_t10_q4kv",
                "Swift APEX V3 CPU 10T (Sem MTP)",
                [
                    "--device", "none", "-ngl", "0", "--fit", "off", "-c", "4096", "-cb", "-np", "1",
                    "-t", "10", "-tb", "14", "-C", "0x5555550", "-fa", "1", "-ctk", "q4_0", "-ctv", "q4_0",
                    "--no-repack", "--cache-reuse", "256", "--prio", "1", "--poll", "100",
                ],
            ),
            (
                "swift_apex_v3_cpu_t10_mtp_n2",
                "Swift APEX V3 CPU 10T + Strata MTP (n=2)",
                [
                    "--device", "none", "-ngl", "0", "--fit", "off", "-c", "4096", "-cb", "-np", "1",
                    "-t", "10", "-tb", "14", "-C", "0x5555550", "-fa", "1", "-ctk", "f16", "-ctv", "f16",
                    "-md", str(mtp), "--spec-type", "draft-mtp", "--spec-draft-n-max", "2",
                    "--no-repack", "--cache-reuse", "256", "--prio", "1", "--poll", "100",
                ],
            ),
        ]:
            res = q4.run_profile(pid, mode, args, is_gpu=False)
            results.append(res)
            OUT_JSON.write_text(json.dumps({"benchmark": "Qwen4 Swift APEX + Huihui i1-Q2_K", "results": results}, indent=2, ensure_ascii=False), encoding="utf-8")
    wipe_dir()

    # --- 2. HUIHUI QWEN4 ABLITERATED i1-Q2_K ---
    h1 = OUT_DIR / "Huihui-Qwen4-35B-A3B-abliterated.i1-Q2_K.gguf"
    ok2 = dl_clean([
        ("https://huggingface.co/mradermacher/Huihui-Qwen4-35B-A3B-abliterated-i1-GGUF/resolve/main/Huihui-Qwen4-35B-A3B-abliterated.i1-Q2_K.gguf", h1),
    ])
    if ok2:
        q4.MODEL_SHARD1 = h1
        for pid, mode, args in [
            (
                "huihui_qwen4_i1_q2k_cpu_t8",
                "Huihui Qwen4 i1-Q2_K CPU 8T",
                [
                    "--device", "none", "-ngl", "0", "--fit", "off", "-c", "4096", "-cb", "-np", "1",
                    "-t", "8", "-tb", "14", "-C", "0x5555550", "-fa", "1", "-ctk", "q8_0", "-ctv", "f16",
                    "--no-repack", "--cache-reuse", "256", "--prio", "1", "--poll", "100",
                ],
            ),
            (
                "huihui_qwen4_i1_q2k_cpu_t10_q4kv",
                "Huihui Qwen4 i1-Q2_K CPU 10T (KV q4_0)",
                [
                    "--device", "none", "-ngl", "0", "--fit", "off", "-c", "4096", "-cb", "-np", "1",
                    "-t", "10", "-tb", "14", "-C", "0x5555550", "-fa", "1", "-ctk", "q4_0", "-ctv", "q4_0",
                    "--no-repack", "--cache-reuse", "256", "--prio", "1", "--poll", "100",
                ],
            ),
        ]:
            res = q4.run_profile(pid, mode, args, is_gpu=False)
            results.append(res)
            OUT_JSON.write_text(json.dumps({"benchmark": "Qwen4 Swift APEX + Huihui i1-Q2_K", "results": results}, indent=2, ensure_ascii=False), encoding="utf-8")
    wipe_dir()

    return 0


if __name__ == "__main__":
    sys.exit(main())
