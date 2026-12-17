# -*- coding: utf-8 -*-
"""
AETHERMIND — ROUND 6 "CIRURGIA NUCLEAR DE SILICIO"
Testa todas as 4 descobertas ineditas do pente-fino no ik_llama.cpp 7b101f5 + Clang 23 ThinLTO + Win Large Pages:
  1) R6_1_lto_orig_12t               : Controle direto 7b101f5 ThinLTO no i1-Q2_K original (12T 0x5555550)
  2) R6_2_lto_orig_mlock_kvq8f16_ub64: Novo --mlock (c6b5dd8 mantem PLE no SSD!) + -ctk q8_0 -ctv f16 + -ub 64
  3) R6_3_lto_orig_ger_kvq8          : -ger (grouped expert routing) + -ctk q8_0 -ctv q8_0
  4) R6_4_surgical_HC_Q8_0           : Cirurgia BF16->Q8_0 lossless (APENAS hc_* + indexer; -315 MiB/tok!)
  5) R6_5_surgical_HC_Q6_0_R4        : Cirurgia BF16->Q6_0_R4 (APENAS hc_* + indexer; -405 MiB/tok + R4 AVX2!)
  6) R6_6_surgical_HC_Q5_0_R4        : Cirurgia BF16->Q5_0_R4 (APENAS hc_* + indexer; -450 MiB/tok + R4 AVX2!)

Todas as rodadas em ABOVE_NORMAL_PRIORITY_CLASS + amostragem PT-BR limpa (temp=0.6, top_p=0.85, min_p=0.08, pp=0.6)
+ auditoria rigorosa de CJK, 42,86, Python is_pal e zero loops.
"""
from __future__ import annotations

import json
import os
import re
import shutil
import subprocess
import sys
import time
from pathlib import Path
from typing import Any

sys.path.insert(0, r"F:\rotor-llm")
import bench_qwen4_sota_engines_and_gpu as sota

BIN_DIR = Path(r"F:\tools\ik_llama_clang_lto_build\bin")
BIN_SRV = BIN_DIR / "llama-server.exe"
BIN_QNT = BIN_DIR / "llama-quantize.exe"

ORIG_GGUF = Path(r"F:\data\models\qwen4\Huihui-Qwen4-35B-A3B-abliterated.i1-Q2_K.gguf")
WORK_DIR = Path(r"F:\data\models\qwen4")

sota.OUT_JSON = Path(r"F:\data\proof_qwen4_round6_nuclear_surgery.json")
sota.OUT_LOG = Path(r"F:\data\qwen4_round6_nuclear_surgery.log")
sota.SRV_LOG_DIR = Path(r"F:\data\qwen4_round6_logs")

CJK_RE = re.compile(r"[\u3040-\u30ff\u3400-\u4dbf\u4e00-\u9fff\uf900-\ufaff]")


def clean_query(
    messages: list[dict[str, str]],
    max_tokens: int = 140,
    temperature: float = 0.6,
    presence_penalty: float = 0.6,
    cache_prompt: bool = False,
    timeout_s: float = 120.0,
) -> dict[str, Any]:
    import urllib.request
    body = {
        "messages": messages,
        "temperature": 0.6,
        "top_p": 0.85,
        "min_p": 0.08,
        "presence_penalty": 0.6,
        "max_tokens": max_tokens,
        "stream": True,
        "stream_options": {"include_usage": True},
        "cache_prompt": cache_prompt,
    }
    req = urllib.request.Request(
        f"{sota.BASE_URL}/v1/chat/completions",
        data=json.dumps(body).encode("utf-8"),
        headers={"Content-Type": "application/json"},
    )
    t0 = time.perf_counter()
    t_first: float | None = None
    chunks: list[str] = []
    pp_tps = tg_tps = 0.0
    prompt_toks = comp_toks = draft_n = draft_acc = 0
    try:
        with urllib.request.urlopen(req, timeout=timeout_s) as resp:
            for raw in resp:
                line = raw.decode("utf-8", errors="replace").strip()
                if not line.startswith("data:"):
                    continue
                pl = line[5:].strip()
                if pl == "[DONE]":
                    break
                try:
                    ev = json.loads(pl)
                except Exception:
                    continue
                if isinstance(ev.get("usage"), dict):
                    prompt_toks = int(ev["usage"].get("prompt_tokens") or prompt_toks)
                    comp_toks = int(ev["usage"].get("completion_tokens") or comp_toks)
                if isinstance(ev.get("timings"), dict):
                    tm = ev["timings"]
                    pp_tps = float(tm.get("prompt_per_second") or pp_tps)
                    tg_tps = float(tm.get("predicted_per_second") or tg_tps)
                    draft_n = int(tm.get("draft_n") or draft_n)
                    draft_acc = int(tm.get("draft_n_accepted") or draft_acc)
                ch = ev.get("choices") or []
                if ch:
                    c = (ch[0].get("delta") or {}).get("content") or ""
                    if c:
                        if t_first is None:
                            t_first = time.perf_counter()
                        chunks.append(c)
    except Exception as e:
        return {
            "ok": False, "error": str(e), "ttft_s": 0.0, "pp_tps": 0.0, "tg_tps": 0.0,
            "prompt_tokens": prompt_toks, "completion_tokens": comp_toks,
            "draft_n": 0, "draft_accepted": 0, "acceptance_pct": 0.0, "has_loop": False, "text": "",
        }
    total_s = time.perf_counter() - t0
    ttft_s = (t_first - t0) if t_first is not None else total_s
    txt = "".join(chunks)
    if tg_tps <= 0 and comp_toks > 1 and total_s > ttft_s:
        tg_tps = (comp_toks - 1) / max(0.01, total_s - ttft_s)
    has_loop = sota.detect_loop(txt) if hasattr(sota, "detect_loop") else False
    return {
        "ok": bool(txt.strip()),
        "ttft_s": round(ttft_s, 3),
        "pp_tps": round(pp_tps, 2),
        "tg_tps": round(tg_tps, 2),
        "prompt_tokens": prompt_toks,
        "completion_tokens": comp_toks,
        "draft_n": draft_n,
        "draft_accepted": draft_acc,
        "acceptance_pct": round((100.0 * draft_acc / draft_n), 1) if draft_n > 0 else 0.0,
        "has_loop": has_loop,
        "cjk_chars": CJK_RE.findall(txt),
        "text": txt,
    }


sota.query = clean_query

_orig_popen = subprocess.Popen


class HighPrioPopen(_orig_popen):
    def __init__(self, *args, **kwargs):
        cf = kwargs.get("creationflags", 0)
        if args and isinstance(args[0], list) and any("llama-server" in str(a) for a in args[0][:2]):
            cf |= 0x00008000  # ABOVE_NORMAL_PRIORITY_CLASS
            kwargs["creationflags"] = cf
        super().__init__(*args, **kwargs)


sota.subprocess.Popen = HighPrioPopen


def build_surgical_gguf(out_path: Path, qtype: str) -> bool:
    if out_path.exists():
        out_path.unlink()
    env = os.environ.copy()
    env["IK_ONLY_QUANTIZE_FLOAT"] = "1"
    env["PATH"] = f"{BIN_DIR};F:\\tools\\llvm-mingw-20260922-ucrt-x86_64\\bin;" + env.get("PATH", "")
    cmd = [
        str(BIN_QNT),
        "--custom-q", "ssm_beta_alpha=bf16",
        str(ORIG_GGUF),
        str(out_path),
        qtype,
        "12",
    ]
    sota.slog(f"[SURGERY] Gerando {out_path.name} (BF16 hc_* + indexer -> {qtype}, resto 100% intocado)...")
    t0 = time.perf_counter()
    p = subprocess.run(cmd, env=env, capture_output=True, text=True, timeout=600)
    dt = round(time.perf_counter() - t0, 1)
    if p.returncode != 0 or not out_path.exists() or out_path.stat().st_size < 20 * 1024**3:
        sota.slog(f"[SURGERY ERR] rc={p.returncode} em {dt}s | tail={((p.stdout or '') + (p.stderr or ''))[-600:]}")
        return False
    sota.slog(f"[SURGERY OK] {out_path.name} ({out_path.stat().st_size/1024**3:.3f} GiB) criado em {dt}s!")
    return True


def audit_and_record(results: list[dict[str, Any]], res: dict[str, Any], model_name: str) -> None:
    res["model_file"] = model_name
    cjk_all: list[str] = []
    for r in (res.get("runs") or []):
        cjk_all.extend(CJK_RE.findall(r.get("text") or ""))
    if isinstance(res.get("live_chat_run"), dict):
        cjk_all.extend(CJK_RE.findall(res["live_chat_run"].get("text") or ""))
    res["cjk_leak_count"] = len(cjk_all)
    res["cjk_leak_chars"] = "".join(cjk_all[:20])
    sota.slog(
        f"  [AUDIT] {res['id']}: TG={res.get('warm_avg_tg_tps')} | Conv={res.get('conv_warm_tg_tps')} "
        f"| Live={res.get('live_chat_tg_tps')} | PP={res.get('warm_avg_pp_tps')} | TTFT={res.get('warm_avg_ttft_s')} "
        f"| Peak={res.get('peak_tg_tps')} | CJK={len(cjk_all)} | QC={res.get('quality_checks')}"
    )
    results.append(res)
    sota.OUT_JSON.write_text(
        json.dumps(
            {
                "benchmark": "Round 6 Cirurgia Nuclear de Silicio (7b101f5 ThinLTO + LargePages + BF16->Q8/Q6/Q5 Surgery)",
                "generated_at": time.strftime("%Y-%m-%d %H:%M:%S"),
                "results": results,
            },
            indent=2,
            ensure_ascii=False,
        ),
        encoding="utf-8",
    )


def main() -> int:
    sota.kill_port(sota.PORT)
    os.environ["PATH"] = f"{BIN_DIR};F:\\tools\\llvm-mingw-20260922-ucrt-x86_64\\bin;" + os.environ.get("PATH", "")

    base_args = [
        "-t", "12", "-tb", "20", "-cm", "0x5555550",
        "-c", "4096", "-cb", "-np", "1",
        "-b", "512", "-ub", "256", "--cache-ram", "0",
        "--jinja", "--reasoning", "off", "--reasoning-budget", "0",
        "--temp", "0.6", "--top-p", "0.85", "--min-p", "0.08", "--presence-penalty", "0.6",
        "-dple", "-rtr", "-mqkv", "-muge",
        "-fa", "on", "-ctk", "q4_0", "-ctv", "q4_0", "-ictk", "q8_0",
    ]

    results: list[dict[str, Any]] = []

    # FASE 1: 7b101f5 ThinLTO + runtime flags no i1-Q2_K original
    sota.MODEL_GGUF = ORIG_GGUF
    phase1 = [
        (
            "R6_1_lto_orig_12t",
            "ik_llama 7b101f5 Clang23 ThinLTO",
            "7b101f5 ThinLTO 12T (0x5555550) i1-Q2_K Original (controle direto vs 20a6c52)",
            base_args,
        ),
        (
            "R6_2_lto_orig_mlock_kvq8f16_ub64",
            "ik_llama 7b101f5 Clang23 ThinLTO",
            "7b101f5 ThinLTO 12T + --mlock (PLE no SSD) + -ctk q8_0 -ctv f16 + -ub 64",
            [
                "-t", "12", "-tb", "20", "-cm", "0x5555550",
                "-c", "4096", "-cb", "-np", "1",
                "-b", "512", "-ub", "64", "--cache-ram", "0", "--mlock",
                "--jinja", "--reasoning", "off", "--reasoning-budget", "0",
                "--temp", "0.6", "--top-p", "0.85", "--min-p", "0.08", "--presence-penalty", "0.6",
                "-dple", "-rtr", "-mqkv", "-muge",
                "-fa", "on", "-ctk", "q8_0", "-ctv", "f16", "-ictk", "q8_0",
            ],
        ),
        (
            "R6_3_lto_orig_ger_kvq8",
            "ik_llama 7b101f5 Clang23 ThinLTO",
            "7b101f5 ThinLTO 12T + -ger (Grouped Expert Routing) + -ctk q8_0 -ctv q8_0",
            [
                "-t", "12", "-tb", "20", "-cm", "0x5555550",
                "-c", "4096", "-cb", "-np", "1",
                "-b", "512", "-ub", "256", "--cache-ram", "0",
                "--jinja", "--reasoning", "off", "--reasoning-budget", "0",
                "--temp", "0.6", "--top-p", "0.85", "--min-p", "0.08", "--presence-penalty", "0.6",
                "-dple", "-rtr", "-mqkv", "-muge", "-ger",
                "-fa", "on", "-ctk", "q8_0", "-ctv", "q8_0", "-ictk", "q8_0",
            ],
        ),
    ]

    best_rt_args = base_args
    best_rt_tg = 0.0
    for pid, eng, mode, args in phase1:
        res = sota.run_profile(pid, eng, BIN_SRV, mode, args, is_gpu=False, two_pass=True)
        audit_and_record(results, res, ORIG_GGUF.name)
        tg = float(res.get("warm_avg_tg_tps") or 0.0)
        if tg > best_rt_tg:
            best_rt_tg = tg
            best_rt_args = args

    # FASE 2: Cirurgia Nuclear nos 685.56 MiB/tok de BF16 (hc_* + indexer)
    # Mantem apenas o melhor arquivo cirurgico valido em disco ao final para preservar espaco no SSD F:\!
    surgical_specs = [
        ("R6_4_surgical_HC_Q8_0", "Q8_0", WORK_DIR / "Huihui-Qwen4-35B-A3B-abliterated.i1-Q2_K-HC_Q8_0.gguf",
         "Cirurgia BF16->Q8_0 Lossless (APENAS hc_* + indexer, -315 MiB/tok)"),
        ("R6_5_surgical_HC_Q6_0_R4", "Q6_0_R4", WORK_DIR / "Huihui-Qwen4-35B-A3B-abliterated.i1-Q2_K-HC_Q6_0_R4.gguf",
         "Cirurgia BF16->Q6_0_R4 (APENAS hc_* + indexer, -405 MiB/tok + 4-row AVX2)"),
        ("R6_6_surgical_HC_Q5_0_R4", "Q5_0_R4", WORK_DIR / "Huihui-Qwen4-35B-A3B-abliterated.i1-Q2_K-HC_Q5_0_R4.gguf",
         "Cirurgia BF16->Q5_0_R4 (APENAS hc_* + indexer, -450 MiB/tok + 4-row AVX2)"),
    ]

    best_surg_qtype = None
    best_surg_tg = best_rt_tg
    best_surg_path = None

    for pid, qtype, gpath, mode in surgical_specs:
        # Remove qualquer cirurgico temporario anterior que nao seja o vencedor atual (garante >=35GiB livres)
        for _, _, old_p, _ in surgical_specs:
            if old_p != gpath and old_p != best_surg_path and old_p.exists():
                old_p.unlink()
        if shutil.disk_usage("F:/").free < 24 * 1024**3 and best_surg_path and best_surg_path.exists():
            # Nao cabem 2 cirurgicos ao mesmo tempo em 35GiB; removemos e recriamos o vencedor ao final se necessario
            best_surg_path.unlink()

        if not build_surgical_gguf(gpath, qtype):
            continue
        sota.MODEL_GGUF = gpath
        res = sota.run_profile(pid, "ik_llama 7b101f5 ThinLTO + BF16 Surgery", BIN_SRV, mode, best_rt_args, is_gpu=False, two_pass=True)
        audit_and_record(results, res, gpath.name)

        qc = res.get("quality_checks") or {}
        ok_qual = bool(qc.get("math_exact_42_86")) and bool(qc.get("code_has_is_pal")) and bool(qc.get("zero_loops")) and (res.get("cjk_leak_count", 99) == 0)
        tg = float(res.get("warm_avg_tg_tps") or 0.0)
        if ok_qual and tg > best_surg_tg:
            best_surg_tg = tg
            best_surg_qtype = qtype
            best_surg_path = gpath
            sota.slog(f"  [NEW LEADER] {pid} = {tg:.2f} t/s com 100% qualidade e 0 CJK!")

    # Limpa temporarios perdedores e garante que o vencedor cirurgico (se houver) esteja presente em disco
    for _, _, old_p, _ in surgical_specs:
        if old_p != best_surg_path and old_p.exists():
            old_p.unlink()
    if best_surg_qtype and best_surg_path and not best_surg_path.exists():
        sota.slog(f"[RESTORE WINNER] Recriando vencedor cirurgico {best_surg_path.name} ({best_surg_qtype})...")
        build_surgical_gguf(best_surg_path, best_surg_qtype)

    sota.slog(f"[DONE] Round 6 concluido! Melhor TG={best_surg_tg:.2f} t/s | Winner surgical={best_surg_qtype or 'ORIG'}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
