# -*- coding: utf-8 -*-
import json, sys, time
from pathlib import Path

sys.path.insert(0, r"F:\rotor-llm")
import bench_qwen4_dflash2_and_recordes as q4

OUT_JSON = Path(r"F:\data\proof_qwen4_extra_tuning.json")

def main():
    q4.kill_port(q4.PORT)
    configs = [
        (
            "qwen4_35b_cpu_t10_q4kv",
            "CPU 10T (-t 10 -ctk q4_0 -ctv q4_0)",
            [
                "--device", "none", "-ngl", "0", "--fit", "off", "-c", "4096", "-cb", "-np", "1",
                "-t", "10", "-tb", "14", "-C", "0x5555550", "-fa", "1", "-ctk", "q4_0", "-ctv", "q4_0",
                "--no-repack", "--cache-reuse", "256", "--prio", "1", "--poll", "100",
            ],
            False,
        ),
        (
            "qwen4_35b_gpu_rx580_cmoe_only",
            "GPU RX580 (--cpu-moe sem DFlash2)",
            [
                "-ngl", "99", "--cpu-moe", "--fit", "off", "-c", "4096", "-cb", "-np", "1",
                "-t", "8", "-tb", "14", "-C", "0x5555550", "-fa", "1", "-ctk", "f16", "-ctv", "f16",
                "--no-repack", "--cache-reuse", "256", "--prio", "1", "--poll", "100",
            ],
            True,
        ),
        (
            "qwen4_35b_gpu_rx580_ngl8",
            "GPU RX580 Híbrido (-ngl 8 sem DFlash2)",
            [
                "-ngl", "8", "--fit", "off", "-c", "4096", "-cb", "-np", "1",
                "-t", "8", "-tb", "14", "-C", "0x5555550", "-fa", "1", "-ctk", "q8_0", "-ctv", "f16",
                "--no-repack", "--cache-reuse", "256", "--prio", "1", "--poll", "100",
            ],
            True,
        ),
    ]
    results = []
    for pid, mode, args, is_gpu in configs:
        res = q4.run_profile(pid, mode, args, is_gpu)
        results.append(res)
        OUT_JSON.write_text(json.dumps({"benchmark": "Qwen4-35B Extra Tuning", "results": results}, indent=2, ensure_ascii=False), encoding="utf-8")
    return 0

if __name__ == "__main__":
    sys.exit(main())
