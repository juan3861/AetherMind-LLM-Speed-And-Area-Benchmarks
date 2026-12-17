import json
import sys
from pathlib import Path

sys.path.insert(0, r"F:\rotor-llm")
import bench_qwen4_dflash2_and_recordes as q4

OUT_JSON = Path(r"F:\data\proof_qwen4_swift_mtp_huihui_q2k.json")
H1 = Path(r"F:\data\models\qwen4\Huihui-Qwen4-35B-A3B-abliterated.i1-Q2_K.gguf")


def main() -> int:
    if not H1.exists():
        print("ERRO: Huihui Qwen4 nao encontrado!")
        return 1
    q4.kill_port(q4.PORT)
    q4.MODEL_SHARD1 = H1

    prev = []
    if OUT_JSON.exists():
        try:
            prev = json.loads(OUT_JSON.read_text(encoding="utf-8")).get("results", [])
        except Exception:
            prev = []

    results = list(prev)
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

    return 0


if __name__ == "__main__":
    sys.exit(main())
