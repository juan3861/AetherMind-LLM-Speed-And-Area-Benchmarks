# -*- coding: utf-8 -*-
"""
AETHERMIND — ROUND 5C: Head-to-Head i1-IQ2_XXS (IQ2_XXS_R4) vs i1-Q2_K (Q2_K_R4) em ik_llama.cpp Clang 23
Medicao justa (Prioridade AboveNormal + amostragem PT-BR limpa temp=0.6, min_p=0.08, top_p=0.85, presence_penalty=0.6)
com auditoria automatica de:
  - Velocidade (Warm TG, Chat PT-BR, Live-Chat, PP, TTFT, Pico)
  - Vazamento de caracteres CJK (chines/japones)
  - Qualidade matematica (300/7 = 42,86), codigo Python (is_pal), zero loops e fluidez real PT-BR
"""
from __future__ import annotations

import json
import os
import re
import subprocess
import sys
import time
from pathlib import Path
from typing import Any

sys.path.insert(0, r"F:\rotor-llm")
import bench_qwen4_sota_engines_and_gpu as sota

BIN_IK_CPU = Path(r"F:\tools\ik_llama_clang_build\bin\llama-server.exe")
MODEL_Q2K = Path(r"F:\data\models\qwen4\Huihui-Qwen4-35B-A3B-abliterated.i1-Q2_K.gguf")
MODEL_IQ2XXS = Path(r"F:\data\models\qwen4\Huihui-Qwen4-35B-A3B-abliterated.i1-IQ2_XXS.gguf")

sota.OUT_JSON = Path(r"F:\data\proof_qwen4_round5c_iq2xxs_vs_q2k.json")
sota.OUT_LOG = Path(r"F:\data\qwen4_round5c_iq2xxs_vs_q2k.log")
sota.SRV_LOG_DIR = Path(r"F:\data\qwen4_round5c_iq2xxs_logs")

CJK_RE = re.compile(r"[\u3040-\u30ff\u3400-\u4dbf\u4e00-\u9fff\uf900-\ufaff]")

# Monkey-patch sota.query para usar amostragem PT-BR limpa (temp=0.6, min_p=0.08, top_p=0.85, presence_penalty=0.6)
_orig_query = sota.query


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

# Eleva subprocessos llama-server para ABOVE_NORMAL_PRIORITY_CLASS (evita BelowNormal!)
_orig_popen = subprocess.Popen


class HighPrioPopen(_orig_popen):
    def __init__(self, *args, **kwargs):
        cf = kwargs.get("creationflags", 0)
        if args and isinstance(args[0], list) and any("llama-server" in str(a) for a in args[0][:2]):
            cf |= 0x00008000  # ABOVE_NORMAL_PRIORITY_CLASS
            kwargs["creationflags"] = cf
        super().__init__(*args, **kwargs)


sota.subprocess.Popen = HighPrioPopen


def main() -> int:
    sota.kill_port(sota.PORT)
    os.environ["PATH"] = (
        r"F:\tools\ik_llama_clang_build\bin;"
        r"F:\tools\llvm-mingw-20260922-ucrt-x86_64\bin;"
        + os.environ.get("PATH", "")
    )
    assert MODEL_IQ2XXS.exists() and MODEL_IQ2XXS.stat().st_size > 21 * 1024**3, (
        f"Arquivo incompleto: {MODEL_IQ2XXS}"
    )

    common = [
        "-c", "4096", "-cb", "-np", "1",
        "-b", "512", "-ub", "256", "--cache-ram", "0",
        "--jinja", "--reasoning", "off", "--reasoning-budget", "0",
        "-dple", "-rtr", "-mqkv", "-muge", "-rcache",
        "-fa", "on", "-ctk", "q4_0", "-ctv", "q4_0", "-ictk", "q8_0",
    ]

    configs: list[tuple[str, str, Path, Path, str, list[str]]] = [
        (
            "R5C_1_iq2_xxs_12t_full8",
            "ik_llama.cpp Clang23 (IQ2_XXS_R4)",
            BIN_IK_CPU,
            MODEL_IQ2XXS,
            "Huihui i1-IQ2_XXS (IQ2_XXS_R4 + Q5_K output) 12T (0x5555550) AboveNormal, 8/8 experts",
            ["-t", "12", "-tb", "20", "-cm", "0x5555550"] + common,
        ),
        (
            "R5C_2_iq2_xxs_10t_full8",
            "ik_llama.cpp Clang23 (IQ2_XXS_R4)",
            BIN_IK_CPU,
            MODEL_IQ2XXS,
            "Huihui i1-IQ2_XXS (IQ2_XXS_R4 + Q5_K output) 10T (0x5555500) AboveNormal, 8/8 experts",
            ["-t", "10", "-tb", "20", "-cm", "0x5555500"] + common,
        ),
        (
            "R5C_3_iq2_xxs_12t_ser6",
            "ik_llama.cpp Clang23 (IQ2_XXS_R4)",
            BIN_IK_CPU,
            MODEL_IQ2XXS,
            "Huihui i1-IQ2_XXS (IQ2_XXS_R4) 12T (0x5555550) AboveNormal + -ser 6,1 (6/8 experts)",
            ["-t", "12", "-tb", "20", "-cm", "0x5555550", "-ser", "6,1"] + common,
        ),
        (
            "R5C_4_q2k_12t_ctrl_clean",
            "ik_llama.cpp Clang23 (Q2_K_R4)",
            BIN_IK_CPU,
            MODEL_Q2K,
            "Controle Direto Huihui i1-Q2_K (Q2_K_R4) 12T (0x5555550) AboveNormal, 8/8 experts (temp=0.6)",
            ["-t", "12", "-tb", "20", "-cm", "0x5555550"] + common,
        ),
    ]

    results = []
    for pid, eng, binp, modelp, mode, args in configs:
        sota.MODEL_GGUF = modelp
        res = sota.run_profile(pid, eng, binp, mode, args, is_gpu=False, two_pass=True)
        res["model_file"] = modelp.name
        cjk_all: list[str] = []
        for r in (res.get("runs") or []):
            cjk_all.extend(CJK_RE.findall(r.get("text") or ""))
        if isinstance(res.get("live_chat_run"), dict):
            cjk_all.extend(CJK_RE.findall(res["live_chat_run"].get("text") or ""))
        res["cjk_leak_count"] = len(cjk_all)
        res["cjk_leak_chars"] = "".join(cjk_all[:20])
        sota.slog(f"  [CJK AUDIT] {pid}: cjk_leaks={len(cjk_all)} ({res['cjk_leak_chars']!r})")
        results.append(res)
        sota.OUT_JSON.write_text(
            json.dumps(
                {
                    "benchmark": "Round 5C Head-to-Head: Huihui i1-IQ2_XXS (IQ2_XXS_R4) vs i1-Q2_K (Q2_K_R4) AboveNormal + PT-BR Clean Sampling",
                    "generated_at": time.strftime("%Y-%m-%d %H:%M:%S"),
                    "results": results,
                },
                indent=2,
                ensure_ascii=False,
            ),
            encoding="utf-8",
        )
    sota.slog("[DONE] Round 5C Head-to-Head concluido!")
    return 0


if __name__ == "__main__":
    sys.exit(main())
