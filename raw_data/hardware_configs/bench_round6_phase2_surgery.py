# -*- coding: utf-8 -*-
"""
AETHERMIND — ROUND 6 FASE 2: CIRURGIA NUCLEAR DOS 685.56 MiB/tok DE BF16 (hc_* + indexer)
Usa o motor vencedor da Fase 1: ik_llama.cpp 7b101f5 Clang 23 ThinLTO + -ger + -ctk q8_0 -ctv q8_0 + AboveNormal
(que ja bateu 17.37 t/s pico, 82.23 t/s PP e 0.996s TTFT no i1-Q2_K original!)

Testa com pausa termica de 20s entre perfis (comparacao justa sem throttling acumulado):
  1) R6_5_surgical_HC_Q6_0_R4 : BF16 hc_* + indexer -> Q6_0_R4 (-418.37 MiB/tok = -19.5% DDR4 + kernels AVX2 R4!)
  2) R6_4_surgical_HC_Q8_0    : BF16 hc_* + indexer -> Q8_0    (-315 MiB/tok = lossless +0.0004 PPL!)
  3) R6_6_surgical_HC_Q5_0_R4 : BF16 hc_* + indexer -> Q5_0_R4 (-460 MiB/tok = -21.4% DDR4 + kernels AVX2 R4!)
  4) R6_CTRL_orig_fresh       : Controle final no i1-Q2_K original apos mesma pausa termica (para delta 100% exato!)

Preserva em disco APENAS o melhor modelo cirurgico com 100% qualidade (42,86 + is_pal + 0 loop + 0 CJK)
+ o i1-Q2_K original intacto.
"""
from __future__ import annotations

import json
import os
import shutil
import subprocess
import sys
import time
from pathlib import Path
from typing import Any

sys.path.insert(0, r"F:\rotor-llm")
import bench_round6_nuclear_surgery as r6
import bench_qwen4_sota_engines_and_gpu as sota

sota.OUT_JSON = Path(r"F:\data\proof_qwen4_round6_phase2_surgery.json")
sota.OUT_LOG = Path(r"F:\data\qwen4_round6_phase2_surgery.log")
sota.SRV_LOG_DIR = Path(r"F:\data\qwen4_round6_phase2_logs")


def build_surgical_gguf_safe(out_path: Path, qtype: str) -> bool:
    if out_path.exists():
        out_path.unlink()
    env = os.environ.copy()
    env["IK_ONLY_QUANTIZE_FLOAT"] = "1"
    env["PATH"] = f"{r6.BIN_DIR};F:\\tools\\llvm-mingw-20260922-ucrt-x86_64\\bin;" + env.get("PATH", "")
    cmd = [
        str(r6.BIN_QNT),
        "--custom-q", "ssm_beta_alpha=bf16",
        str(r6.ORIG_GGUF),
        str(out_path),
        qtype,
        "12",
    ]
    sota.slog(f"[SURGERY] Gerando {out_path.name} (BF16 hc_* + indexer -> {qtype}, timeout=1200s)...")
    t0 = time.perf_counter()
    p = subprocess.run(cmd, env=env, capture_output=True, text=True, timeout=1200)
    dt = round(time.perf_counter() - t0, 1)
    if p.returncode != 0 or not out_path.exists() or out_path.stat().st_size < 20 * 1024**3:
        sota.slog(f"[SURGERY ERR] rc={p.returncode} em {dt}s | tail={((p.stdout or '') + (p.stderr or ''))[-600:]}")
        return False
    sota.slog(f"[SURGERY OK] {out_path.name} ({out_path.stat().st_size/1024**3:.3f} GiB) criado em {dt}s!")
    return True


def main() -> int:
    sota.kill_port(sota.PORT)
    os.environ["PATH"] = f"{r6.BIN_DIR};F:\\tools\\llvm-mingw-20260922-ucrt-x86_64\\bin;" + os.environ.get("PATH", "")

    # Limpa qualquer arquivo cirurgico incompleto anterior
    for p in r6.WORK_DIR.glob("Huihui-Qwen4-35B-A3B-abliterated.i1-Q2_K-HC_*.gguf"):
        sota.slog(f"[CLEAN] Removendo arquivo temporario anterior: {p.name}")
        p.unlink()

    win_args = [
        "-t", "12", "-tb", "20", "-cm", "0x5555550",
        "-c", "4096", "-cb", "-np", "1",
        "-b", "512", "-ub", "256", "--cache-ram", "0",
        "--jinja", "--reasoning", "off", "--reasoning-budget", "0",
        "--temp", "0.6", "--top-p", "0.85", "--min-p", "0.08", "--presence-penalty", "0.6",
        "-dple", "-rtr", "-mqkv", "-muge", "-ger",
        "-fa", "on", "-ctk", "q8_0", "-ctv", "q8_0", "-ictk", "q8_0",
    ]

    results: list[dict[str, Any]] = []

    # 1) Controle fresco com os mesmos flags vencedores (R6_3) apos pausa termica
    sota.slog("[COOLDOWN] 20s para normalizar PL1/temperatura antes do controle...")
    time.sleep(20)
    sota.MODEL_GGUF = r6.ORIG_GGUF
    ctrl_res = sota.run_profile(
        "R6_CTRL_orig_q2k_ger_kvq8",
        "ik_llama 7b101f5 ThinLTO (Controle Original)",
        r6.BIN_SRV,
        "Controle Fresco: i1-Q2_K Original (685 MiB BF16) + 7b101f5 ThinLTO + -ger + KV q8_0",
        win_args,
        is_gpu=False,
        two_pass=True,
    )
    r6.audit_and_record(results, ctrl_res, r6.ORIG_GGUF.name)
    ctrl_tg = float(ctrl_res.get("warm_avg_tg_tps") or 0.0)

    # 2) Cirurgias BF16 -> Q6_0_R4 e Q5_0_R4 (e Q8_0 apenas se Q6_0_R4 falhar qualidade!)
    surgical_specs = [
        (
            "R6_5_surgical_HC_Q6_0_R4",
            "Q6_0_R4",
            r6.WORK_DIR / "Huihui-Qwen4-35B-A3B-abliterated.i1-Q2_K-HC_Q6_0_R4.gguf",
            "Cirurgia BF16->Q6_0_R4 (APENAS hc_* + indexer; -418.4 MiB/tok + kernels AVX2 R4!)",
        ),
        (
            "R6_6_surgical_HC_Q5_0_R4",
            "Q5_0_R4",
            r6.WORK_DIR / "Huihui-Qwen4-35B-A3B-abliterated.i1-Q2_K-HC_Q5_0_R4.gguf",
            "Cirurgia BF16->Q5_0_R4 (APENAS hc_* + indexer; -460 MiB/tok + kernels AVX2 R4!)",
        ),
    ]

    best_qtype: str | None = None
    best_path: Path | None = None
    best_tg = ctrl_tg

    for pid, qtype, gpath, mode in surgical_specs:
        # Libera espaco no F:\ antes de gerar o proximo cirurgico
        for _, _, old_p, _ in surgical_specs:
            if old_p != gpath and old_p.exists():
                old_p.unlink()
        if not build_surgical_gguf_safe(gpath, qtype):
            continue
        sota.slog("[COOLDOWN] 20s para normalizar PL1/temperatura antes do benchmark cirurgico...")
        time.sleep(20)
        sota.MODEL_GGUF = gpath
        res = sota.run_profile(
            pid,
            "ik_llama 7b101f5 ThinLTO + BF16 Surgery",
            r6.BIN_SRV,
            mode,
            win_args,
            is_gpu=False,
            two_pass=True,
        )
        r6.audit_and_record(results, res, gpath.name)

        qc = res.get("quality_checks") or {}
        ok_qual = (
            bool(qc.get("math_exact_42_86"))
            and bool(qc.get("code_has_is_pal"))
            and bool(qc.get("zero_loops"))
            and (res.get("cjk_leak_count", 99) == 0)
        )
        tg = float(res.get("warm_avg_tg_tps") or 0.0)
        conv = float(res.get("conv_warm_tg_tps") or 0.0)
        sota.slog(f"  [VEREDITO {pid}] ok_qual={ok_qual} | TG={tg:.2f} (vs ctrl {ctrl_tg:.2f}) | Conv={conv:.2f}")
        if ok_qual and tg > best_tg:
            best_tg = tg
            best_qtype = qtype
            best_path = gpath

    # Se nem Q6_0_R4 nem Q5_0_R4 passaram qualidade 100%, testa Q8_0 (lossless)
    if best_qtype is None:
        for _, _, old_p, _ in surgical_specs:
            if old_p.exists():
                old_p.unlink()
        gpath_q8 = r6.WORK_DIR / "Huihui-Qwen4-35B-A3B-abliterated.i1-Q2_K-HC_Q8_0.gguf"
        if build_surgical_gguf_safe(gpath_q8, "Q8_0"):
            time.sleep(20)
            sota.MODEL_GGUF = gpath_q8
            res = sota.run_profile(
                "R6_4_surgical_HC_Q8_0",
                "ik_llama 7b101f5 ThinLTO + BF16 Surgery",
                r6.BIN_SRV,
                "Cirurgia BF16->Q8_0 Lossless (APENAS hc_* + indexer; -315 MiB/tok)",
                win_args,
                is_gpu=False,
                two_pass=True,
            )
            r6.audit_and_record(results, res, gpath_q8.name)
            qc = res.get("quality_checks") or {}
            ok_qual = (
                bool(qc.get("math_exact_42_86"))
                and bool(qc.get("code_has_is_pal"))
                and bool(qc.get("zero_loops"))
                and (res.get("cjk_leak_count", 99) == 0)
            )
            tg = float(res.get("warm_avg_tg_tps") or 0.0)
            if ok_qual and tg > best_tg:
                best_tg = tg
                best_qtype = "Q8_0"
                best_path = gpath_q8

    # Garante que APENAS o vencedor cirurgico fique em disco (recriando se foi sobrescrito pelo teste seguinte)
    for p in r6.WORK_DIR.glob("Huihui-Qwen4-35B-A3B-abliterated.i1-Q2_K-HC_*.gguf"):
        if best_path is None or p != best_path:
            p.unlink()
    if best_qtype and best_path and not best_path.exists():
        sota.slog(f"[RESTORE WINNER] Recriando vencedor cirurgico {best_path.name} ({best_qtype})...")
        build_surgical_gguf_safe(best_path, best_qtype)

    sota.slog(f"[DONE] Round 6 Fase 2 concluida! Ctrl={ctrl_tg:.2f} -> Melhor={best_tg:.2f} t/s | Winner={best_qtype or 'ORIG'}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
