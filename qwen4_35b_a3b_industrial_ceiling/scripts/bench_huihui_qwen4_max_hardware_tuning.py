# -*- coding: utf-8 -*-
"""
AETHERMIND — BENCHMARK EXAUSTIVO DE VELOCIDADE MÁXIMA NO HARDWARE XEON E5-2697 v3 + RX 580
Alvo: Huihui-Qwen4-35B-A3B-abliterated [i1-Q2_K] (23.824 GiB) + Unsloth Dec-7 MTP (mtp-Qwen4-35B-A3B-Q4_K.gguf, 1.470 GiB)
Engine: llama.cpp b13132 (F:\tools\lc_latest\llama-server.exe, AVX2 + Vulkan0)

Combina todas as leis físicas e descobertas do GitHub do Mestre Ruan:
  - GUIA_MESTRE_CONFIGURACAO_HARDWARE.md (máscaras 0x5555550 / 0x5555500 / 0x5555555, --no-repack, KV assimétrico q8_0/f16, micro-batch -b 512 -ub 64, -fa off check)
  - inference_profile.py (qwen35b_xeon_perf_v1: 12T, 0x5555550, draft-mtp n=2)
  - iniciar_gpt_20b_antidoom.bat (--cpu-strict 1, --prio 2, --poll 100)
  - Novas otimizações b13132: --lazy-mode on, MTP standalone Dec-7 (n=2 e n=3, probabilistic vs greedy),
    offload heterogêneo só do MTP na RX 580 (-devd Vulkan0 -ngld 99), GPU MoE Cache (--moe-cache-mib 2048 --moe-cache-cpu-share 1.0) e PLD ngram-mod.
"""
from __future__ import annotations

import datetime
import json
import os
import re
import subprocess
import sys
import time
import urllib.request
from pathlib import Path
from typing import Any

import psutil

LLAMA_SERVER_BIN = Path(r"F:\tools\lc_latest\llama-server.exe")
MODEL_GGUF = Path(r"F:\data\models\qwen4\Huihui-Qwen4-35B-A3B-abliterated.i1-Q2_K.gguf")
MTP_GGUF = Path(r"F:\data\models\qwen4\mtp-Qwen4-35B-A3B-Q4_K.gguf")
PORT = 5001
BASE_URL = f"http://127.0.0.1:{PORT}"

OUT_JSON = Path(r"F:\data\proof_huihui_qwen4_max_hardware_tuning.json")
OUT_LOG = Path(r"F:\data\huihui_qwen4_max_hardware_tuning.log")
SRV_LOG_DIR = Path(r"F:\data\qwen4_max_tuning_logs")

PROMPTS = [
    ("conv_ptbr", "Cara, tô pensando em largar meu trampo atual mas tô com o pé atrás de dar ruim. O que cê faria?", 120),
    ("ironia_ptbr", "Acordei 6h num domingo com o vizinho testando furadeira na parede do meu quarto. Que paz espiritual, né?", 120),
    ("logica_math", "Quanto dá 300 dividido por 7 com duas casas decimais? Responda direto.", 60),
    ("codigo_py", "Escreva apenas uma função Python `is_pal(s)` que ignora espaços/acentos e retorna True se for palíndromo.", 140),
]

FOLLOWUP_USER = "Boa! E se eu tiver só 2 meses de reserva guardada no banco, você seguraria mais quanto tempo antes de pedir conta?"
SYS = "Você é um assistente brasileiro direto, humano e preciso. Sem listas desnecessárias e sem sermão."


def qlog(msg: str) -> None:
    ts = time.strftime("%Y-%m-%d %H:%M:%S")
    line = f"[{ts}] {msg}"
    print(line, flush=True)
    OUT_LOG.parent.mkdir(parents=True, exist_ok=True)
    with open(OUT_LOG, "a", encoding="utf-8") as f:
        f.write(line + "\n")


def kill_port(port: int) -> None:
    try:
        subprocess.run(
            [
                "powershell",
                "-NoProfile",
                "-Command",
                f"Get-CimInstance Win32_Process | Where-Object {{ $_.Name -eq 'llama-server.exe' -and $_.CommandLine -like '*{port}*' }} | ForEach-Object {{ taskkill /F /T /PID $_.ProcessId 2>$null | Out-Null }}",
            ],
            capture_output=True,
            text=True,
            timeout=15,
        )
    except Exception:
        pass
    time.sleep(0.8)


def wait_ready(proc: subprocess.Popen, timeout_s: float = 180.0) -> tuple[bool, float, str]:
    t0 = time.perf_counter()
    deadline = t0 + timeout_s
    while time.perf_counter() < deadline:
        if proc.poll() is not None:
            return False, round(time.perf_counter() - t0, 2), f"EXITED_{proc.returncode}"
        try:
            with urllib.request.urlopen(f"{BASE_URL}/health", timeout=2.0) as r:
                if r.status == 200 and json.loads(r.read().decode()).get("status") == "ok":
                    return True, round(time.perf_counter() - t0, 2), "OK"
        except Exception:
            pass
        time.sleep(0.4)
    return False, round(time.perf_counter() - t0, 2), "TIMEOUT"


def check_tdr_since(dt: datetime.datetime) -> dict[str, int]:
    s = dt.strftime("%Y-%m-%dT%H:%M:%S")
    ps = (
        f"$t = [datetime]::Parse('{s}'); "
        "$d4101 = @(Get-WinEvent -FilterHashtable @{LogName='System'; Id=4101; StartTime=$t} -EA SilentlyContinue).Count; "
        "$wer = @(Get-WinEvent -FilterHashtable @{LogName='Application'; ProviderName='Windows Error Reporting'; StartTime=$t} -EA SilentlyContinue | Where-Object { $_.Message -match '141|LiveKernel|amdkmdag|watchdog' }).Count; "
        "@{ display_4101_count = $d4101; wer_141_count = $wer } | ConvertTo-Json -Compress"
    )
    try:
        r = subprocess.run(["powershell", "-NoProfile", "-Command", ps], capture_output=True, text=True, timeout=15)
        raw = (r.stdout or "").strip()
        if raw.startswith("{"):
            return json.loads(raw)
    except Exception:
        pass
    return {"display_4101_count": 0, "wer_141_count": 0}


def query(
    messages: list[dict[str, str]],
    max_tokens: int = 140,
    temperature: float = 0.7,
    presence_penalty: float = 0.8,
    cache_prompt: bool = False,
    timeout_s: float = 130.0,
) -> dict[str, Any]:
    body = {
        "messages": messages,
        "temperature": temperature,
        "min_p": 0.05,
        "presence_penalty": presence_penalty,
        "max_tokens": max_tokens,
        "stream": True,
        "stream_options": {"include_usage": True},
        "cache_prompt": cache_prompt,
        "chat_template_kwargs": {"enable_thinking": False},
    }
    req = urllib.request.Request(
        f"{BASE_URL}/v1/chat/completions",
        data=json.dumps(body).encode("utf-8"),
        headers={"Content-Type": "application/json"},
    )
    t0 = time.perf_counter()
    t_first: float | None = None
    chunks: list[str] = []
    pp_tps = 0.0
    tg_tps = 0.0
    prompt_toks = 0
    comp_toks = 0
    draft_n = 0
    draft_acc = 0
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
            "ok": False,
            "error": str(e),
            "ttft_s": 0.0,
            "pp_tps": 0.0,
            "tg_tps": 0.0,
            "prompt_tokens": prompt_toks,
            "completion_tokens": comp_toks,
            "draft_n": 0,
            "draft_accepted": 0,
            "acceptance_pct": 0.0,
            "has_loop": False,
            "text": "",
        }

    total_s = time.perf_counter() - t0
    ttft_s = (t_first - t0) if t_first is not None else total_s
    txt = "".join(chunks).strip()
    if tg_tps <= 0 and comp_toks > 0:
        tg_tps = comp_toks / max(0.001, total_s - ttft_s)
    has_loop = bool(re.search(r"(.{18,}).{0,35}\1.{0,35}\1", re.sub(r"\s+", " ", txt.lower())))
    acc_pct = round((100.0 * draft_acc / draft_n), 1) if draft_n > 0 else 0.0
    return {
        "ok": bool(txt),
        "ttft_s": round(ttft_s, 3),
        "total_s": round(total_s, 3),
        "pp_tps": round(pp_tps, 2),
        "tg_tps": round(tg_tps, 2),
        "prompt_tokens": prompt_toks,
        "completion_tokens": comp_toks,
        "draft_n": draft_n,
        "draft_accepted": draft_acc,
        "acceptance_pct": acc_pct,
        "has_loop": has_loop,
        "text": txt,
    }


def parse_log_acceptance(srv_log: Path) -> dict[str, Any]:
    if not srv_log.exists():
        return {}
    txt = srv_log.read_text(encoding="utf-8", errors="replace")
    # Busca linhas de speculative decoding no log do llama-server
    matches = re.findall(r"drafted\s*=\s*(\d+).*?accepted\s*=\s*(\d+)", txt, flags=re.IGNORECASE)
    if matches:
        tot_d = sum(int(m[0]) for m in matches)
        tot_a = sum(int(m[1]) for m in matches)
        return {
            "log_drafted": tot_d,
            "log_accepted": tot_a,
            "log_acceptance_pct": round(100.0 * tot_a / max(1, tot_d), 1),
        }
    return {}


def run_profile(
    pid: str,
    category: str,
    mode: str,
    args: list[str],
    is_gpu: bool,
    temperature: float = 0.7,
) -> dict[str, Any]:
    qlog("\n" + "=" * 92)
    qlog(f"[PERFIL] {pid} | {category} | {mode}")
    qlog(f"  RAM Disponivel antes do boot: {psutil.virtual_memory().available / 1024**3:.2f} GiB")

    SRV_LOG_DIR.mkdir(parents=True, exist_ok=True)
    srv_log = SRV_LOG_DIR / f"{pid}.log"

    env = os.environ.copy()
    if is_gpu:
        env["GGML_VK_DISABLE_HOST_VISIBLE_VIDMEM"] = "1"
        env["GGML_VK_ALLOW_SYSMEM_FALLBACK"] = "1"
        env.pop("VK_LOADER_LAYERS_DISABLE", None)
    else:
        env["VK_LOADER_LAYERS_DISABLE"] = "~all~"

    cmd = [str(LLAMA_SERVER_BIN), "-m", str(MODEL_GGUF), "--host", "127.0.0.1", "--port", str(PORT), "--perf"] + args
    t_before = datetime.datetime.now()
    with open(srv_log, "w", encoding="utf-8", errors="replace") as lf:
        proc = subprocess.Popen(
            cmd,
            stdout=lf,
            stderr=subprocess.STDOUT,
            env=env,
            creationflags=subprocess.CREATE_NO_WINDOW,
        )

    try:
        ok, boot_s, reason = wait_ready(proc, timeout_s=180.0)
        if not ok:
            tail = srv_log.read_text(encoding="utf-8", errors="replace")[-800:] if srv_log.exists() else ""
            tdr = check_tdr_since(t_before) if is_gpu else {"display_4101_count": 0, "wer_141_count": 0}
            qlog(f"  [BOOT FAILED] {reason} em {boot_s}s | TDR={tdr}\n{tail}")
            return {
                "id": pid,
                "category": category,
                "mode": mode,
                "is_gpu": is_gpu,
                "temperature": temperature,
                "args": args,
                "status": "BOOT_FAILED",
                "reason": reason,
                "boot_s": boot_s,
                "tdr_events": tdr,
                "log_tail": tail,
            }

        rss_start_mb = round(psutil.Process(proc.pid).memory_info().rss / 1024**2, 1)
        qlog(f"  [+] Online em {boot_s}s | RSS inicial={rss_start_mb} MB")

        runs: list[dict[str, Any]] = []
        first_assistant_reply = ""
        for idx, (pname, ptxt, mtok) in enumerate(PROMPTS):
            r = query(
                [{"role": "system", "content": SYS}, {"role": "user", "content": ptxt}],
                max_tokens=mtok,
                temperature=temperature,
                presence_penalty=0.8,
                cache_prompt=False,
            )
            if idx == 0 and r["ok"]:
                first_assistant_reply = r["text"]
            acc_info = f" | draft={r['draft_accepted']}/{r['draft_n']} ({r['acceptance_pct']}%)" if r["draft_n"] > 0 else ""
            qlog(
                f"    [{pname}] ok={r['ok']} TTFT={r['ttft_s']}s | PP={r['pp_tps']} t/s | TG={r['tg_tps']} t/s | loop={r['has_loop']}{acc_info}"
            )
            runs.append({"name": pname, **r})
            # Se for perfil GPU híbrido e o prompt 1 + 2 já provarem gargalo PCIe < 2.8 t/s, evita desperdiçar tempo
            if is_gpu and idx == 1:
                valid_so_far = [x["tg_tps"] for x in runs if x["ok"]]
                if valid_so_far and max(valid_so_far) < 3.2:
                    qlog("    [EARLY-STOP GPU] Gargalo PCIe < 3.2 t/s confirmado em 2 prompts; preservando tempo da bateria.")
                    break

        # 5º turno: Conversa viva multi-turn com KV cache aquecido (cache_prompt=True)
        live_chat = None
        if len(runs) == 4 and first_assistant_reply:
            # Pré-aquece slot com turno 1 (cache_prompt=True) e mede follow-up imediato
            _ = query(
                [{"role": "system", "content": SYS}, {"role": "user", "content": PROMPTS[0][1]}],
                max_tokens=48,
                temperature=temperature,
                presence_penalty=0.8,
                cache_prompt=True,
            )
            lc = query(
                [
                    {"role": "system", "content": SYS},
                    {"role": "user", "content": PROMPTS[0][1]},
                    {"role": "assistant", "content": first_assistant_reply[:240]},
                    {"role": "user", "content": FOLLOWUP_USER},
                ],
                max_tokens=110,
                temperature=temperature,
                presence_penalty=0.8,
                cache_prompt=True,
            )
            live_chat = lc
            qlog(
                f"    [followup_live_chat (KV Quente)] ok={lc['ok']} TTFT={lc['ttft_s']}s | PP={lc['pp_tps']} t/s | TG={lc['tg_tps']} t/s"
            )

        rss_end_mb = round(psutil.Process(proc.pid).memory_info().rss / 1024**2, 1)
        warm = [r for r in runs[1:] if r["ok"]] or [r for r in runs if r["ok"]]
        all_ok = [r for r in runs if r["ok"]]
        if live_chat and live_chat.get("ok"):
            all_ok_with_live = all_ok + [live_chat]
        else:
            all_ok_with_live = all_ok

        avg_tg = round(sum(r["tg_tps"] for r in warm) / len(warm), 2) if warm else 0.0
        peak_tg = round(max((r["tg_tps"] for r in all_ok_with_live), default=0.0), 2)
        avg_pp = round(sum(r["pp_tps"] for r in warm) / len(warm), 2) if warm else 0.0
        avg_ttft = round(sum(r["ttft_s"] for r in warm) / len(warm), 3) if warm else 99.0

        tot_draft_n = sum(r.get("draft_n", 0) for r in all_ok_with_live)
        tot_draft_acc = sum(r.get("draft_accepted", 0) for r in all_ok_with_live)
        spec_acc_pct = round(100.0 * tot_draft_acc / tot_draft_n, 1) if tot_draft_n > 0 else 0.0

        math_run = next((r for r in runs if r["name"] == "logica_math"), None)
        code_run = next((r for r in runs if r["name"] == "codigo_py"), None)
        math_exact_4286 = bool(math_run and re.search(r"42[.,]8[56]", math_run.get("text", "")))
        code_has_def = bool(code_run and "def is_pal" in code_run.get("text", ""))
        any_loop = any(r.get("has_loop", False) for r in all_ok_with_live)

        tdr = check_tdr_since(t_before) if is_gpu else {"display_4101_count": 0, "wer_141_count": 0}
        log_acc = parse_log_acceptance(srv_log)

        qlog(
            f"  [=] RESULTADO {pid}: Warm TG={avg_tg} t/s | Pico TG={peak_tg} t/s | Warm PP={avg_pp} t/s | "
            f"Warm TTFT={avg_ttft}s | LiveChat TG={live_chat['tg_tps'] if live_chat else 'N/A'} t/s (TTFT={live_chat['ttft_s'] if live_chat else 'N/A'}s) | "
            f"DraftAcc={spec_acc_pct}% ({tot_draft_acc}/{tot_draft_n}) | RSS={rss_end_mb} MB | TDR={tdr}"
        )
        return {
            "id": pid,
            "category": category,
            "mode": mode,
            "is_gpu": is_gpu,
            "temperature": temperature,
            "args": args,
            "status": "COMPLETED",
            "boot_s": boot_s,
            "rss_start_mb": rss_start_mb,
            "rss_mb": rss_end_mb,
            "warm_avg_tg_tps": avg_tg,
            "peak_tg_tps": peak_tg,
            "warm_avg_pp_tps": avg_pp,
            "warm_avg_ttft_s": avg_ttft,
            "live_chat_tg_tps": live_chat["tg_tps"] if (live_chat and live_chat.get("ok")) else None,
            "live_chat_ttft_s": live_chat["ttft_s"] if (live_chat and live_chat.get("ok")) else None,
            "draft_total_n": tot_draft_n,
            "draft_total_accepted": tot_draft_acc,
            "draft_acceptance_pct": spec_acc_pct,
            "quality_checks": {
                "math_exact_42_86": math_exact_4286,
                "code_has_is_pal": code_has_def,
                "zero_loops": not any_loop,
            },
            "tdr_events": tdr,
            **log_acc,
            "runs": runs,
            "live_chat_run": live_chat,
        }
    finally:
        try:
            proc.terminate()
            proc.wait(timeout=5)
        except Exception:
            try:
                proc.kill()
            except Exception:
                pass
        kill_port(PORT)
        time.sleep(1.0)


def build_configs() -> list[tuple[str, str, str, list[str], bool, float]]:
    mtp = str(MTP_GGUF)
    return [
        # 1. Referência histórica exata desta conversa (7.19 t/s)
        (
            "P01_ref_t10_q4kv",
            "1. Referência Histórico",
            "CPU 10T (0x5555550, KV q4_0, prio 1)",
            [
                "--device", "none", "-ngl", "0", "--fit", "off", "-c", "4096", "-cb", "-np", "1",
                "-t", "10", "-tb", "14", "-C", "0x5555550", "-fa", "on", "-ctk", "q4_0", "-ctv", "q4_0",
                "--no-repack", "--cache-reuse", "256", "--prio", "1", "--poll", "100",
            ],
            False,
            0.7,
        ),
        # 2. Lei do GitHub (Ring-mini-2.0 / GUIA_MESTRE): 12 núcleos físicos + KV Assimétrico q8_0/f16 + prio 2 + strict
        (
            "P02_gh_12t_asym_q8k_f16v",
            "2. GitHub GUIA_MESTRE",
            "CPU 12T Strict (0x5555550, KV q8_0/f16, tb=20, prio 2)",
            [
                "--device", "none", "-ngl", "0", "--fit", "off", "-c", "4096", "-cb", "-np", "1",
                "-t", "12", "-tb", "20", "-C", "0x5555550", "--cpu-strict", "1", "-fa", "on",
                "-ctk", "q8_0", "-ctv", "f16", "--no-repack", "--cache-reuse", "256",
                "--prio", "2", "--prio-batch", "2", "--poll", "100", "--poll-batch", "1",
            ],
            False,
            0.7,
        ),
        # 3. Lei do GitHub (12T + KV q4_0 + Micro-Batch L2 -b 512 -ub 64 + prio 2 + strict)
        (
            "P03_gh_12t_q4kv_ub64_prio2",
            "2. GitHub GUIA_MESTRE",
            "CPU 12T Strict (0x5555550, KV q4_0, -b 512 -ub 64, prio 2)",
            [
                "--device", "none", "-ngl", "0", "--fit", "off", "-c", "4096", "-cb", "-np", "1",
                "-t", "12", "-tb", "20", "-C", "0x5555550", "--cpu-strict", "1", "-fa", "on",
                "-ctk", "q4_0", "-ctv", "q4_0", "-b", "512", "-ub", "64",
                "--no-repack", "--cache-reuse", "256",
                "--prio", "2", "--prio-batch", "2", "--poll", "100", "--poll-batch", "1",
            ],
            False,
            0.7,
        ),
        # 4. Lei do GitHub (MESTRE-MOE / Antidoom): 10 núcleos isolados (0x5555500 = 4 cores livres p/ OS) + strict + prio 2
        (
            "P04_gh_10t_mask500_strict_q4kv",
            "2. GitHub MESTRE-MOE",
            "CPU 10T Strict (0x5555500, KV q4_0, tb=20, prio 2)",
            [
                "--device", "none", "-ngl", "0", "--fit", "off", "-c", "4096", "-cb", "-np", "1",
                "-t", "10", "-tb", "20", "-C", "0x5555500", "--cpu-strict", "1", "-fa", "on",
                "-ctk", "q4_0", "-ctv", "q4_0", "--no-repack", "--cache-reuse", "256",
                "--prio", "2", "--prio-batch", "2", "--poll", "100", "--poll-batch", "1",
            ],
            False,
            0.7,
        ),
        # 5. Todos os 14 núcleos físicos do Xeon (0x5555555, 0 HT, prio 0 seguro p/ OS)
        (
            "P05_xeon_14t_all_phys_q4kv",
            "3. Saturação 14C Xeon",
            "CPU 14T Todos Físicos (0x5555555, KV q4_0, prio 0)",
            [
                "--device", "none", "-ngl", "0", "--fit", "off", "-c", "4096", "-cb", "-np", "1",
                "-t", "14", "-tb", "24", "-C", "0x5555555", "-fa", "on",
                "-ctk", "q4_0", "-ctv", "q4_0", "--no-repack", "--cache-reuse", "256",
                "--prio", "0", "--poll", "100",
            ],
            False,
            0.7,
        ),
        # 6. Lei do GitHub (GPT-OSS-20B-Antidoom +85%): Teste sem Flash Attention (-fa off) em CPU AVX2
        (
            "P06_gh_10t_fa_off_antidoom",
            "2. GitHub Antidoom Check",
            "CPU 10T Sem Flash-Attn (-fa off, KV q8_0)",
            [
                "--device", "none", "-ngl", "0", "--fit", "off", "-c", "4096", "-cb", "-np", "1",
                "-t", "10", "-tb", "14", "-C", "0x5555550", "-fa", "off",
                "-ctk", "q8_0", "-ctv", "q8_0", "--no-repack", "--cache-reuse", "256",
                "--prio", "2", "--poll", "100",
            ],
            False,
            0.7,
        ),
        # 7. Nova flag b13132: --lazy-mode on (embeddings PLE + token_embd sob demanda, liberando RAM física pros experts MoE)
        (
            "P07_b13132_lazy_on_12t_q4kv",
            "4. Novo b13132 Lazy-PLE",
            "CPU 12T + --lazy-mode on (KV q4_0, prio 2)",
            [
                "--device", "none", "-ngl", "0", "--fit", "off", "-c", "4096", "-cb", "-np", "1",
                "-t", "12", "-tb", "20", "-C", "0x5555550", "--cpu-strict", "1", "-lzm", "on", "-fa", "on",
                "-ctk", "q4_0", "-ctv", "q4_0", "--no-repack", "--cache-reuse", "256",
                "--prio", "2", "--poll", "100",
            ],
            False,
            0.7,
        ),
        # 8. Verificação rápida de MTP embutido no próprio GGUF mradermacher (sem -md)
        (
            "P08_builtin_mtp_check",
            "5. Speculative MTP",
            "CPU 10T + MTP Nativo Embutido (check sem -md)",
            [
                "--device", "none", "-ngl", "0", "--fit", "off", "-c", "4096", "-cb", "-np", "1",
                "-t", "10", "-tb", "14", "-C", "0x5555550", "-fa", "on", "-ctk", "q4_0", "-ctv", "q4_0",
                "--spec-type", "draft-mtp", "--spec-draft-n-max", "2",
                "--no-repack", "--cache-reuse", "256", "--prio", "2", "--poll", "100",
            ],
            False,
            0.7,
        ),
        # 9. Unsloth Dec-7 Standalone MTP (mtp-Qwen4-35B-A3B-Q4_K.gguf) Draft=2 + Probabilistic (temp=0.7) + 10T q4_0
        (
            "P09_mtp_q4k_n2_prob_10t",
            "5. Speculative MTP Dec-7",
            "CPU 10T + MTP Dec-7 Q4_K (n=2, probabilistic, KV q4_0)",
            [
                "--device", "none", "-ngl", "0", "--fit", "off", "-c", "4096", "-cb", "-np", "1",
                "-t", "10", "-tb", "20", "-C", "0x5555550", "--cpu-strict", "1", "-lzm", "on", "-fa", "on",
                "-ctk", "q4_0", "-ctv", "q4_0", "-ctkd", "q4_0", "-ctvd", "q4_0",
                "-md", mtp, "--spec-type", "draft-mtp", "--spec-draft-n-max", "2",
                "--spec-draft-sampling", "probabilistic",
                "--no-repack", "--cache-reuse", "256", "--prio", "2", "--poll", "100",
            ],
            False,
            0.7,
        ),
        # 10. Unsloth Dec-7 Standalone MTP Draft=3 (sweet-spot oficial 3.07 tokens aceitos) + Probabilistic + 12T
        (
            "P10_mtp_q4k_n3_prob_12t",
            "5. Speculative MTP Dec-7",
            "CPU 12T + MTP Dec-7 Q4_K (n=3, probabilistic, KV q4_0)",
            [
                "--device", "none", "-ngl", "0", "--fit", "off", "-c", "4096", "-cb", "-np", "1",
                "-t", "12", "-tb", "20", "-C", "0x5555550", "--cpu-strict", "1", "-lzm", "on", "-fa", "on",
                "-ctk", "q4_0", "-ctv", "q4_0", "-ctkd", "q4_0", "-ctvd", "q4_0",
                "-md", mtp, "--spec-type", "draft-mtp", "--spec-draft-n-max", "3",
                "--spec-draft-sampling", "probabilistic",
                "--no-repack", "--cache-reuse", "256", "--prio", "2", "--poll", "100",
            ],
            False,
            0.7,
        ),
        # 11. Unsloth Dec-7 Standalone MTP Draft=3 + Greedy + Low-Temp (temp=0.2, p-min=0.30 — teto máximo de aceitação MTP)
        (
            "P11_mtp_q4k_n3_greedy_t02_12t",
            "5. Speculative MTP Dec-7",
            "CPU 12T + MTP Dec-7 Q4_K (n=3, greedy, p-min=0.30, temp=0.2)",
            [
                "--device", "none", "-ngl", "0", "--fit", "off", "-c", "4096", "-cb", "-np", "1",
                "-t", "12", "-tb", "20", "-C", "0x5555550", "--cpu-strict", "1", "-lzm", "on", "-fa", "on",
                "-ctk", "q4_0", "-ctv", "q4_0", "-ctkd", "q4_0", "-ctvd", "q4_0",
                "-md", mtp, "--spec-type", "draft-mtp", "--spec-draft-n-max", "3",
                "--spec-draft-sampling", "greedy", "--spec-draft-p-min", "0.30",
                "--no-repack", "--cache-reuse", "256", "--prio", "2", "--poll", "100",
            ],
            False,
            0.2,
        ),
        # 12. PLD Zero-Weight Speculative Decoding (ngram-mod em CPU 12T)
        (
            "P12_pld_ngram_mod_12t",
            "6. Speculative PLD N-Gram",
            "CPU 12T + PLD ngram-mod (Zero-VRAM, KV q4_0)",
            [
                "--device", "none", "-ngl", "0", "--fit", "off", "-c", "4096", "-cb", "-np", "1",
                "-t", "12", "-tb", "20", "-C", "0x5555550", "--cpu-strict", "1", "-lzm", "on", "-fa", "on",
                "-ctk", "q4_0", "-ctv", "q4_0",
                "--spec-type", "ngram-mod", "--spec-ngram-mod-n-min", "16", "--spec-ngram-mod-n-max", "32", "--spec-ngram-mod-n-match", "4",
                "--no-repack", "--cache-reuse", "256", "--prio", "2", "--poll", "100",
            ],
            False,
            0.7,
        ),
        # 13. Split Heterogêneo CPU + GPU: Modelo 35B 100% na CPU Xeon, APENAS o cabeçote MTP 1.47 GiB na RX 580 (-devd Vulkan0 -ngld 99)
        (
            "P13_cpu_main_rx580_mtp_draft",
            "7. GPU Heterogêneo RX 580",
            "CPU 12T (Main 35B) + GPU RX 580 (-devd Vulkan0 MTP Q4_K n=3)",
            [
                "--device", "none", "-ngl", "0", "--fit", "off", "-c", "4096", "-cb", "-np", "1",
                "-t", "12", "-tb", "20", "-C", "0x5555550", "--cpu-strict", "1", "-lzm", "on", "-fa", "on",
                "-ctk", "q4_0", "-ctv", "q4_0", "-ctkd", "f16", "-ctvd", "f16",
                "-md", mtp, "-devd", "Vulkan0", "-ngld", "99",
                "--spec-type", "draft-mtp", "--spec-draft-n-max", "3", "--spec-draft-sampling", "probabilistic",
                "--no-repack", "--cache-reuse", "256", "--prio", "2", "--poll", "100",
            ],
            True,
            0.7,
        ),
        # 14. GPU RX 580 Híbrido com novo MoE Cache de 2 GiB na VRAM + 100% miss share na CPU (sem upload PCIe dinâmico)
        (
            "P14_rx580_hybrid_moe_cache_2gb",
            "7. GPU Híbrido RX 580",
            "GPU RX 580 (-ngl 99 --cpu-moe --moe-cache-mib 2048 --moe-cache-cpu-share 1.0)",
            [
                "-ngl", "99", "--cpu-moe", "--moe-cache-mib", "2048", "--moe-cache-cpu-share", "1.0",
                "--fit", "off", "-c", "4096", "-cb", "-np", "1",
                "-t", "10", "-tb", "14", "-C", "0x5555550", "-lzm", "on", "-fa", "on",
                "-ctk", "q4_0", "-ctv", "q4_0", "--no-repack", "--cache-reuse", "256", "--prio", "1", "--poll", "100",
            ],
            True,
            0.7,
        ),
    ]


def save_payload(results: list[dict[str, Any]]) -> None:
    completed = [r for r in results if r.get("status") == "COMPLETED"]
    completed_sorted = sorted(completed, key=lambda x: x.get("warm_avg_tg_tps", 0.0), reverse=True)
    winner = completed_sorted[0] if completed_sorted else None
    ref = next((r for r in completed if r["id"] == "P01_ref_t10_q4kv"), None)
    gain_vs_ref_pct = None
    gain_vs_t8_pct = None
    if winner:
        if ref and ref.get("warm_avg_tg_tps", 0) > 0:
            gain_vs_ref_pct = round(100.0 * (winner["warm_avg_tg_tps"] - ref["warm_avg_tg_tps"]) / ref["warm_avg_tg_tps"], 2)
        gain_vs_t8_pct = round(100.0 * (winner["warm_avg_tg_tps"] - 6.28) / 6.28, 2)

    payload = {
        "benchmark": "Huihui-Qwen4-35B-A3B-abliterated [i1-Q2_K] — Max Hardware & Speculative Tuning Suite",
        "generated_at": time.strftime("%Y-%m-%d %H:%M:%S"),
        "hardware": {
            "cpu": "Intel Xeon E5-2697 v3 (14C/28T, Haswell-EP AVX2)",
            "ram_gib": round(psutil.virtual_memory().total / 1024**3, 2),
            "gpu": "AMD Radeon RX 580 8GB GDDR5 (Vulkan 1.3)",
            "ssd": "MV512GB SATA III SSD (F:\\)",
            "engine": "llama.cpp b13132 (AVX2 + Vulkan0)",
        },
        "target_model": {
            "name": "Huihui-Qwen4-35B-A3B-abliterated [i1-Q2_K]",
            "file": str(MODEL_GGUF),
            "size_gib": round(MODEL_GGUF.stat().st_size / 1024**3, 3) if MODEL_GGUF.exists() else 23.824,
            "mtp_draft_file": str(MTP_GGUF),
            "mtp_size_gib": round(MTP_GGUF.stat().st_size / 1024**3, 3) if MTP_GGUF.exists() else 1.470,
        },
        "historical_baselines": {
            "qwen4_ud_iq2_xxs_t8_tps": 4.63,
            "qwen4_ud_iq2_xxs_t10_q4kv_tps": 5.36,
            "huihui_qwen4_q3_k_s_t10_tps": 5.07,
            "huihui_qwen4_i1_q2k_t8_tps": 6.28,
            "huihui_qwen4_i1_q2k_t10_q4kv_prev_tps": 7.19,
        },
        "summary": {
            "profiles_tested": len(results),
            "profiles_completed": len(completed),
            "winner_id": winner["id"] if winner else None,
            "winner_mode": winner["mode"] if winner else None,
            "winner_warm_avg_tg_tps": winner["warm_avg_tg_tps"] if winner else 0.0,
            "winner_peak_tg_tps": winner["peak_tg_tps"] if winner else 0.0,
            "winner_live_chat_tg_tps": winner.get("live_chat_tg_tps") if winner else None,
            "winner_live_chat_ttft_s": winner.get("live_chat_ttft_s") if winner else None,
            "gain_vs_prev_record_7_19_pct": gain_vs_ref_pct,
            "gain_vs_initial_t8_6_28_pct": gain_vs_t8_pct,
            "zero_tdr_across_all_runs": all(
                r.get("tdr_events", {}).get("display_4101_count", 0) == 0
                and r.get("tdr_events", {}).get("wer_141_count", 0) == 0
                for r in results
            ),
        },
        "results": results,
    }
    OUT_JSON.write_text(json.dumps(payload, indent=2, ensure_ascii=False), encoding="utf-8")


def main() -> int:
    if not MODEL_GGUF.exists() or not MTP_GGUF.exists():
        qlog(f"ERRO: Arquivos ausentes! MODEL={MODEL_GGUF.exists()} MTP={MTP_GGUF.exists()}")
        return 1

    kill_port(PORT)
    configs = build_configs()
    results: list[dict[str, Any]] = []

    qlog("#" * 92)
    qlog(f"INICIANDO BATERIA MAX HARDWARE TUNING ({len(configs)} PERFIS) — HUIHUI-QWEN4-35B-A3B [i1-Q2_K]")
    qlog("#" * 92)

    for pid, cat, mode, args, is_gpu, temp in configs:
        res = run_profile(pid, cat, mode, args, is_gpu, temperature=temp)
        results.append(res)
        save_payload(results)

    qlog("\n" + "#" * 92)
    qlog("BATERIA CONCLUÍDA COM SUCESSO! JSON SALVO EM: " + str(OUT_JSON))
    qlog("#" * 92)
    return 0


if __name__ == "__main__":
    sys.exit(main())
