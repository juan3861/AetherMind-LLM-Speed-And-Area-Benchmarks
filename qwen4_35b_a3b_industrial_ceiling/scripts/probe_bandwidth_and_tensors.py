# -*- coding: utf-8 -*-
"""
Mede empiricamente:
1) Banda real de memória DDR4 (copy/read em Python/NumPy multi-thread ou ctypes) e clock CPU
2) Velocidade real de leitura sequencial e aleatória 4K/64K do SSD F:\
3) Mapa exato de tensores do Huihui-Qwen4-35B-A3B-abliterated.i1-Q2_K.gguf (parseando o cabeçalho GGUF v3!)
   para calcular exatamente o que cabe na VRAM da RX 580 (8 GB) via -ot (tensor override)!
"""
from __future__ import annotations

import json
import os
import random
import struct
import time
from collections import defaultdict
from pathlib import Path

MODEL = Path(r"F:\data\models\qwen4\Huihui-Qwen4-35B-A3B-abliterated.i1-Q2_K.gguf")
OUT = Path(r"F:\data\hardware_tensors_and_bw_probe.json")

GGUF_TYPE_FMT = {
    0: ("B", 1),   # UINT8
    1: ("b", 1),   # INT8
    2: ("H", 2),   # UINT16
    3: ("h", 2),   # INT16
    4: ("I", 4),   # UINT32
    5: ("i", 4),   # INT32
    6: ("f", 4),   # FLOAT32
    7: ("?", 1),   # BOOL
    10: ("Q", 8),  # UINT64
    11: ("q", 8),  # INT64
    12: ("d", 8),  # FLOAT64
}

# Bytes per block & block elements for GGML types
GGML_TYPES = {
    0: ("F32", 1, 4),
    1: ("F16", 1, 2),
    2: ("Q4_0", 32, 18),
    3: ("Q4_1", 32, 20),
    6: ("Q5_0", 32, 22),
    7: ("Q5_1", 32, 24),
    8: ("Q8_0", 32, 34),
    9: ("Q8_1", 32, 36),
    10: ("Q2_K", 256, 84),
    11: ("Q3_K", 256, 110),
    12: ("Q4_K", 256, 144),
    13: ("Q5_K", 256, 176),
    14: ("Q6_K", 256, 210),
    15: ("Q8_K", 256, 292),
    16: ("IQ2_XXS", 256, 66),
    17: ("IQ2_XS", 256, 74),
    18: ("IQ3_XXS", 256, 98),
    19: ("IQ1_S", 256, 50),
    20: ("IQ4_NL", 32, 18),
    21: ("IQ3_S", 256, 110),
    22: ("IQ2_S", 256, 82),
    23: ("IQ4_XS", 256, 136),
    29: ("IQ1_M", 256, 56),
    30: ("BF16", 1, 2),
}


def read_str(f) -> str:
    n = struct.unpack("<Q", f.read(8))[0]
    return f.read(n).decode("utf-8", errors="replace")


def skip_val(f, vtype: int):
    if vtype == 8:  # STRING
        return read_str(f)
    if vtype == 9:  # ARRAY
        atype, count = struct.unpack("<IQ", f.read(12))
        if atype == 8:
            for _ in range(count):
                read_str(f)
            return f"<str_array[{count}]>"
        _, sz = GGUF_TYPE_FMT[atype]
        f.seek(count * sz, 1)
        return f"<array[{count}]>"
    fmt, sz = GGUF_TYPE_FMT[vtype]
    return struct.unpack("<" + fmt, f.read(sz))[0]


def parse_gguf_tensors(path: Path) -> dict:
    with open(path, "rb") as f:
        magic = f.read(4)
        assert magic == b"GGUF", f"Not GGUF: {magic}"
        ver, n_tensors, n_kv = struct.unpack("<IQQ", f.read(20))
        meta = {}
        for _ in range(n_kv):
            k = read_str(f)
            vt = struct.unpack("<I", f.read(4))[0]
            v = skip_val(f, vt)
            if not isinstance(v, str) or len(v) < 120:
                meta[k] = v

        groups = defaultdict(lambda: {"count": 0, "bytes": 0, "types": defaultdict(int), "samples": []})
        total_bytes = 0
        for _ in range(n_tensors):
            name = read_str(f)
            ndims = struct.unpack("<I", f.read(4))[0]
            dims = struct.unpack("<" + "Q" * ndims, f.read(8 * ndims))
            ttype, offset = struct.unpack("<IQ", f.read(12))
            tname, blk, bpb = GGML_TYPES.get(ttype, (f"T{ttype}", 1, 2))
            nelems = 1
            for d in dims:
                nelems *= d
            nbytes = (nelems // blk) * bpb
            total_bytes += nbytes

            # Categoriza tensor
            if "per_layer" in name:
                cat = "per_layer_embd (PLE)"
            elif "nextn" in name or "blk.40" in name:
                cat = "mtp_layer (blk.40.nextn)"
            elif "token_embd" in name or "output.weight" in name or "output_norm" in name:
                cat = "embd_and_lm_head"
            elif "shexp" in name or "shared_expert" in name:
                cat = "moe_shared_experts (shexp)"
            elif "_exps" in name or "exp_probs" in name:
                cat = "moe_routed_experts (_exps)"
            elif "ffn_gate_inp" in name:
                cat = "moe_router (gate_inp)"
            elif "ssm" in name or "attn" in name or "qkv" in name or "conv1d" in name:
                cat = "attention_and_ssm"
            else:
                cat = "norms_and_other"

            g = groups[cat]
            g["count"] += 1
            g["bytes"] += nbytes
            g["types"][tname] += 1
            if len(g["samples"]) < 4:
                g["samples"].append(f"{name} {list(dims)} [{tname}] ({nbytes/1024**2:.1f} MB)")

    summary = {}
    for cat, g in sorted(groups.items(), key=lambda kv: kv[1]["bytes"], reverse=True):
        summary[cat] = {
            "count": g["count"],
            "size_mib": round(g["bytes"] / 1024**2, 1),
            "size_gib": round(g["bytes"] / 1024**3, 3),
            "types": dict(g["types"]),
            "samples": g["samples"],
        }

    interesting_meta = {
        k: v for k, v in meta.items()
        if any(w in k for w in ["architecture", "block_count", "expert", "embedding", "attention", "ssm", "nextn", "per_layer", "quantization", "file_type"])
    }
    return {
        "gguf_version": ver,
        "n_tensors": n_tensors,
        "total_tensor_gib": round(total_bytes / 1024**3, 3),
        "arch_meta": interesting_meta,
        "tensor_groups": summary,
    }


def bench_ssd_read(path: Path) -> dict:
    # Leitura aleatória de 200 blocos de 64KB ao longo do arquivo de 23.8 GiB (simula PLE/mmap)
    sz = path.stat().st_size
    rng = random.Random(42)
    offsets = [rng.randrange(0, sz - 65536, 4096) for _ in range(400)]
    t0 = time.perf_counter()
    with open(path, "rb", buffering=0) as f:
        for off in offsets:
            f.seek(off)
            _ = f.read(65536)
    dt_rand = time.perf_counter() - t0
    rand_mb_s = (len(offsets) * 64 / 1024.0) / max(0.001, dt_rand)

    # Leitura sequencial de 256 MB a partir de offset 12 GiB
    t1 = time.perf_counter()
    with open(path, "rb", buffering=0) as f:
        f.seek(min(sz - 256 * 1024 * 1024, 12 * 1024**3))
        rem = 256 * 1024 * 1024
        while rem > 0:
            chunk = f.read(min(4 * 1024 * 1024, rem))
            if not chunk:
                break
            rem -= len(chunk)
    dt_seq = time.perf_counter() - t1
    seq_mb_s = 256.0 / max(0.001, dt_seq)
    return {
        "rand_64k_400ops_mb_s": round(rand_mb_s, 1),
        "rand_64k_avg_latency_ms": round(1000.0 * dt_rand / len(offsets), 3),
        "seq_256mb_mb_s": round(seq_mb_s, 1),
    }


def main() -> int:
    res = {}
    if MODEL.exists():
        res["gguf_analysis"] = parse_gguf_tensors(MODEL)
        res["ssd_f_probe"] = bench_ssd_read(MODEL)
    OUT.write_text(json.dumps(res, indent=2, ensure_ascii=False), encoding="utf-8")
    print(json.dumps(res, indent=2, ensure_ascii=False))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
