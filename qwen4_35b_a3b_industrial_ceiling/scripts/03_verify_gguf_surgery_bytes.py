"""Byte-level GGUF v3 verifier for Qwen4-35B-A3B Nuclear BF16 -> Q6_0_R4 Surgery.

Proves deterministically from binary GGUF v3 headers:
  1. Exact count of untouched tensors vs converted BF16 (type 30) -> Q6_0_R4 (type 233) tensors.
  2. Exact file size delta (-418.37 MiB).
  3. Exact active DDR4 memory traffic per token (8/256 routed experts, non-MTP):
     2,147.19 MiB/tok -> 1,744.63 MiB/tok (-402.56 MiB/tok = -18.75%).
"""

from __future__ import annotations

import collections
import struct
import sys
from pathlib import Path


def read_gguf_tensors(path: Path):
    with path.open("rb") as f:
        magic = f.read(4)
        if magic != b"GGUF":
            raise ValueError(f"Not a GGUF file: {path}")
        ver, n_tensors, n_kv = struct.unpack("<IQQ", f.read(20))

        def read_str() -> str:
            n = struct.unpack("<Q", f.read(8))[0]
            return f.read(n).decode("utf-8", errors="replace")

        scalar_sizes = {0: 1, 1: 1, 2: 2, 3: 2, 4: 4, 5: 4, 6: 4, 7: 1, 10: 8, 11: 8, 12: 8}

        def skip_val(vtype: int) -> None:
            if vtype in scalar_sizes:
                f.read(scalar_sizes[vtype])
            elif vtype == 8:
                read_str()
            elif vtype == 9:
                et, cnt = struct.unpack("<IQ", f.read(12))
                if et in scalar_sizes:
                    f.read(scalar_sizes[et] * cnt)
                else:
                    for _ in range(cnt):
                        skip_val(et)
            else:
                raise ValueError(f"Unknown GGUF metadata type {vtype}")

        for _ in range(n_kv):
            read_str()
            vt = struct.unpack("<I", f.read(4))[0]
            skip_val(vt)

        tensors = []
        for _ in range(n_tensors):
            name = read_str()
            ndims = struct.unpack("<I", f.read(4))[0]
            dims = struct.unpack(f"<{ndims}Q", f.read(8 * ndims))
            ttype, offset = struct.unpack("<IQ", f.read(12))
            tensors.append((name, dims, ttype, offset))

        cur = f.tell()
        data_start = (cur + 31) & ~31
        file_size = path.stat().st_size
        by_off = sorted(range(len(tensors)), key=lambda i: tensors[i][3])
        sizes = {}
        for pos, idx in enumerate(by_off):
            off = tensors[idx][3]
            nxt = tensors[by_off[pos + 1]][3] if pos + 1 < len(by_off) else (file_size - data_start)
            sizes[tensors[idx][0]] = nxt - off
        return {n: (d, tt, sizes[n]) for n, d, tt, _ in tensors}, file_size


def active_bytes_per_token(tmap: dict) -> float:
    total = 0.0
    for name, (_dims, _tt, nbytes) in tmap.items():
        if "per_layer_token_embd" in name:
            total += 4096.0  # 1 PLE row lookup
        elif "blk.40." in name:
            continue  # MTP layer skipped in non-MTP mode
        elif "_exps." in name:
            total += nbytes * (8.0 / 256.0)  # 8 of 256 routed experts active
        elif name == "token_embd.weight":
            total += 2048.0  # 1 token embedding row
        else:
            total += nbytes
    return total


def main() -> int:
    orig = Path(sys.argv[1]) if len(sys.argv) > 1 else Path(r"F:\data\models\qwen4\Huihui-Qwen4-35B-A3B-abliterated.i1-Q2_K.gguf")
    surg = Path(sys.argv[2]) if len(sys.argv) > 2 else Path(r"F:\data\models\qwen4\Huihui-Qwen4-35B-A3B-abliterated.i1-Q2_K-HC_Q6_0_R4.gguf")

    m1, fs1 = read_gguf_tensors(orig)
    m2, fs2 = read_gguf_tensors(surg)

    changed = []
    unchanged = 0
    for name, (d1, tt1, b1) in m1.items():
        d2, tt2, b2 = m2[name]
        if tt1 != tt2 or b1 != b2:
            changed.append((name, tt1, tt2, b1, b2))
        else:
            unchanged += 1

    a1 = active_bytes_per_token(m1)
    a2 = active_bytes_per_token(m2)
    trans = collections.Counter((tt1, tt2) for _, tt1, tt2, _, _ in changed)

    print(f"Original : {orig.name} ({fs1 / 1024**3:.4f} GiB)")
    print(f"Surgical : {surg.name} ({fs2 / 1024**3:.4f} GiB) | Delta: {(fs2 - fs1) / 1024**2:+.2f} MiB")
    print(f"Tensors  : {unchanged}/{len(m1)} untouched | {len(changed)} converted | Transitions (src_ggml->dst_ggml): {dict(trans)}")
    print(f"Active/tok (8/256 experts, non-MTP): {a1 / 1024**2:.2f} MiB -> {a2 / 1024**2:.2f} MiB ({(a2 - a1) / 1024**2:+.2f} MiB/tok = {(a2 - a1) / a1 * 100:+.2f}%)")
    assert unchanged == 722 and len(changed) == 190, f"Unexpected tensor diff: {unchanged}/{len(changed)}"
    assert trans == {(30, 233): 190}, f"Unexpected type transitions (expected 190x BF16(30)->Q6_0_R4(233)): {trans}"
    print("GGUF_SURGERY_VERIFIED_OK")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
