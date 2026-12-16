# -*- coding: utf-8 -*-
"""
AETHERMIND — SUPER BENCHMARK SOTA 2026: llama.cpp b13373 vs ik_llama.cpp (Haswell AVX2 + IQK + RX 580)
Alvo: Huihui-Qwen4-35B-A3B-abliterated [i1-Q2_K] (23.824 GiB)

Testa as 12 combinações SOTA identificadas na auditoria bare-metal e pesquisa 2026:
  - Grupo A (llama.cpp b13373 de 16/12/2026):
      S01: CPU 10T R2_B (referência direta vs b13132)
      S02: CPU 10T --repack + -lzm on (repacking AVX2 apenas nos 13.1 GiB ativos, PLE lazy)
      S03: RX 580 Contíguo -ngl 18 (zero ping-pong PCIe entre atenção/experts, 1 salto/token!)
      S04: RX 580 Contíguo -ngl 20 + output.weight na VRAM (50% do modelo + LM head a 256 GB/s!)
      S05: RX 580 Cirúrgico -ot (100% densos/attn/ssm/hc/output + 16 camadas experts na VRAM)
      S06: RX 580 Novo b13373 --moe-cache-mib 4096 --moe-cache-cpu-share 1.0 (MUL_MAT_ID otimizado)
  - Grupo B (ik_llama.cpp compilado nativamente hoje -march=native Haswell + IQK + QSA-FA + PLE Prefetch + Vulkan):
      S07: ik_llama CPU 10T (-fmoe -dple sem MTP — mede ganho puro de IQK + QSA-FA + Windows PLE Prefetch)
      S08: ik_llama CPU 10T (-fmoe -dple -rtr — Run-Time Repack Haswell AVX2 + defer-ple)
      S09: ik_llama CPU 10T (-fmoe -dple + MTP Embutido n=2 p_min=0.50 + -mtprot q4_0)
      S10: ik_llama CPU 10T (-fmoe -dple + MTP n=2 p_min=0.45 + -mtprot q4_0 + -ser 6,1 Smart Expert Reduction)
      S11: ik_llama CPU 10T (Chained Speculative: ngram-mod + MTP Embutido + -mtprot q4_0 + -fmoe -dple)
      S12: ik_llama Híbrido RX 580 (-ngl 18 contíguo + -ot per_layer_token_embd=CPU + -fmoe -dple + MTP -mtprot q4_0)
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

BIN_B13373 = Path(r"F:\tools\lc_b13373\llama-server.exe")
BIN_IK = Path(r"F:\tools\ik_llama_build\bin\llama-server.exe")
BIN_IK_ALT = Path(r"F:\tools\ik_llama_build\llama-server.exe")
MODEL_GGUF = Path(r"F:\data\models\qwen4\Huihui-Qwen4-35B-A3B-abliterated.i1-Q2_K.gguf")
PORT = 5001
BASE_URL = f"http://127.0.0.1:{PORT}"

OUT_JSON = Path(r"F:\data\proof_qwen4_sota_2026_engines_gpu.json")
OUT_LOG = Path(r"F:\data\qwen4_sota_2026_engines_gpu.log")
SRV_LOG_DIR = Path(r"F:\data\qwen4_sota_logs")

PROMPTS = [
    ("conv_ptbr", "Cara, tô pensando em largar meu trampo atual mas tô com o pé atrás de dar ruim. O que cê faria?", 120),
    ("ironia_ptbr", "Acordei 6h num domingo com o vizinho testando furadeira na parede do meu quarto. Que paz espiritual, né?", 120),
    ("logica_math", "Quanto dá 300 dividido por 7 com duas casas decimais? Responda direto.", 60),
    ("codigo_py", "Escreva apenas uma função Python `is_pal(s)` que ignora espaços/acentos e retorna True se for palíndromo.", 140),
]
FOLLOWUP_USER = "Boa! E se eu tiver só 2 meses de reserva guardada no banco, você seguraria mais quanto tempo antes de pedir conta?"
SYS = "Você é um assistente brasileiro direto, humano e preciso. Sem listas desnecessárias e sem sermão."


def slog(msg: str) -> None:
    ts = time.strftime("%Y-%m-%d %H:%M:%S")
    line = f"[{ts}] {msg}"
    print(line, flush=True)
    OUT_LOG.parent.mkdir(parents=True, exist_ok=True)
    with open(OUT_LOG, "a", encoding="utf-8") as f:
        f.write(line + "\n")


def find_ik_bin() -> Path | None:
    for cand in [
        BIN_IK,
        BIN_IK_ALT,
        Path(r"F:\tools\ik_llama_build\bin\Release\llama-server.exe"),
        Path(r"F:\tools\ik_llama_build\examples\server\llama-server.exe"),
    ]:
        if cand.exists():
            return cand
    found = list(Path(r"F:\tools\ik_llama_build").rglob("llama-server.exe"))
    return found[0] if found else None


def kill_port(port: int) -> None:
    try:
        subprocess.run(
            [
                "powershell", "-NoProfile", "-Command",
                f"Get-CimInstance Win32_Process | Where-Object {{ $_.Name -eq 'llama-server.exe' -and $_.CommandLine -like '*{port}*' }} | ForEach-Object {{ taskkill /F /T /PID $_.ProcessId 2>$null | Out-Null }}",
            ],
            capture_output=True, text=True, timeout=15,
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
                if r.status == 200:
                    data = json.loads(r.read().decode())
                    if data.get("status") == "ok":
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
    timeout_s: float = 120.0,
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
            "ok": False, "error": str(e), "ttft_s": 0.0, "pp_tps": 0.0, "tg_tps": 0.0,
            "prompt_tokens": prompt_toks, "completion_tokens": comp_toks,
            "draft_n": 0, "draft_accepted": 0, "acceptance_pct": 0.0, "has_loop": False, "text": "",
        }

    total_s = time.perf_counter() - t0
    ttft_s = (t_first - t0) if t_first is not None else total_s
    txt = "".join(chunks).strip()
    if tg_tps <= 0 and comp_toks > 0:
        tg_tps = comp_toks / max(0.001, total_s - ttft_s)
    has_loop = bool(re.search(r"(.{18,}).{0,35}\1.{0,35}\1", re.sub(r"\s+", " ", txt.lower())))
    acc_pct = round(100.0 * draft_acc / draft_n, 1) if draft_n > 0 else 0.0
    return {
        "ok": bool(txt), "ttft_s": round(ttft_s, 3), "total_s": round(total_s, 3),
        "pp_tps": round(pp_tps, 2), "tg_tps": round(tg_tps, 2),
        "prompt_tokens": prompt_toks, "completion_tokens": comp_toks,
        "draft_n": draft_n, "draft_accepted": draft_acc, "acceptance_pct": acc_pct,
        "has_loop": has_loop, "text": txt,
    }


def run_profile(
    pid: str,
    engine_label: str,
    binary: Path,
    mode: str,
    args: list[str],
    is_gpu: bool,
    two_pass: bool = True,
) -> dict[str, Any]:
    slog("\n" + "=" * 94)
    slog(f"[SOTA] {pid} | {engine_label} | {mode}")
    slog(f"  RAM Livre: {psutil.virtual_memory().available / 1024**3:.2f} GiB | BIN={binary}")

    SRV_LOG_DIR.mkdir(parents=True, exist_ok=True)
    srv_log = SRV_LOG_DIR / f"{pid}.log"

    env = os.environ.copy()
    # Garante DLLs do GCC 16 / MinGW64 no PATH para o ik_llama.cpp
    env["PATH"] = r"F:\tools\gcc-16.2.0\mingw64\bin;C:\VulkanSDK\1.4.341.1\Bin;" + env.get("PATH", "")
    if is_gpu:
        env["GGML_VK_VISIBLE_DEVICES"] = "0"
        env["GGML_VK_DISABLE_HOST_VISIBLE_VIDMEM"] = "1"
        env["GGML_VK_ALLOW_SYSMEM_FALLBACK"] = "1"
        env.pop("VK_LOADER_LAYERS_DISABLE", None)
    else:
        env["VK_LOADER_LAYERS_DISABLE"] = "~all~"

    cmd = [str(binary), "-m", str(MODEL_GGUF), "--host", "127.0.0.1", "--port", str(PORT)] + args
    t_before = datetime.datetime.now()
    with open(srv_log, "w", encoding="utf-8", errors="replace") as lf:
        proc = subprocess.Popen(cmd, stdout=lf, stderr=subprocess.STDOUT, env=env, creationflags=subprocess.CREATE_NO_WINDOW)

    try:
        ok, boot_s, reason = wait_ready(proc, timeout_s=210.0)
        if not ok:
            tail = srv_log.read_text(encoding="utf-8", errors="replace")[-900:] if srv_log.exists() else ""
            tdr = check_tdr_since(t_before) if is_gpu else {"display_4101_count": 0, "wer_141_count": 0}
            slog(f"  [BOOT FAILED] {reason} em {boot_s}s | TDR={tdr}\n{tail}")
            return {
                "id": pid, "engine": engine_label, "binary": str(binary), "mode": mode, "is_gpu": is_gpu,
                "args": args, "status": "BOOT_FAILED", "reason": reason, "boot_s": boot_s, "tdr_events": tdr, "log_tail": tail,
            }

        rss_start_mb = round(psutil.Process(proc.pid).memory_info().rss / 1024**2, 1)
        slog(f"  [+] Online em {boot_s}s | RSS inicial={rss_start_mb} MB")

        pass1_runs: list[dict[str, Any]] = []
        pass2_runs: list[dict[str, Any]] = []
        first_reply = ""
        early_stopped = False

        passes = [(1, pass1_runs), (2, pass2_runs)] if two_pass else [(1, pass1_runs)]
        for pnum, bucket in passes:
            slog(f"  --- Passada {pnum} ({'Warm-up Experts' if pnum == 1 else 'Regime Permanente RAM/VRAM Quente'}) ---")
            for idx, (pname, ptxt, mtok) in enumerate(PROMPTS):
                res = query([{"role": "system", "content": SYS}, {"role": "user", "content": ptxt}], max_tokens=mtok, cache_prompt=False)
                if pnum == 1 and idx == 0 and res["ok"]:
                    first_reply = res["text"]
                acc_s = f" | draft={res['draft_accepted']}/{res['draft_n']} ({res['acceptance_pct']}%)" if res["draft_n"] > 0 else ""
                slog(f"    [P{pnum}:{pname}] ok={res['ok']} TTFT={res['ttft_s']}s | PP={res['pp_tps']} t/s | TG={res['tg_tps']} t/s | loop={res['has_loop']}{acc_s}")
                bucket.append({"name": pname, **res})
                if pnum == 1 and idx == 1 and is_gpu:
                    best2 = max((x["tg_tps"] for x in bucket if x["ok"]), default=0.0)
                    if best2 < 4.5:
                        slog(f"    [EARLY-STOP GPU] max TG={best2} < 4.5 t/s nos 2 primeiros prompts; avançando.")
                        early_stopped = True
                        break
            if early_stopped:
                break

        live_chat = None
        if not early_stopped and first_reply:
            _ = query([{"role": "system", "content": SYS}, {"role": "user", "content": PROMPTS[0][1]}], max_tokens=48, cache_prompt=True)
            lc = query(
                [
                    {"role": "system", "content": SYS},
                    {"role": "user", "content": PROMPTS[0][1]},
                    {"role": "assistant", "content": first_reply[:240]},
                    {"role": "user", "content": FOLLOWUP_USER},
                ],
                max_tokens=110,
                cache_prompt=True,
            )
            live_chat = lc
            acc_s = f" | draft={lc['draft_accepted']}/{lc['draft_n']} ({lc['acceptance_pct']}%)" if lc["draft_n"] > 0 else ""
            slog(f"    [live_chat (KV Quente)] ok={lc['ok']} TTFT={lc['ttft_s']}s | PP={lc['pp_tps']} t/s | TG={lc['tg_tps']} t/s{acc_s}")

        try:
            rss_end_mb = round(psutil.Process(proc.pid).memory_info().rss / 1024**2, 1)
        except Exception:
            rss_end_mb = rss_start_mb
        eval_runs = [r for r in pass2_runs if r["ok"]] if pass2_runs else ([r for r in pass1_runs[1:] if r["ok"]] or [r for r in pass1_runs if r["ok"]])
        all_ok = [r for r in (pass1_runs + pass2_runs) if r["ok"]] + ([live_chat] if live_chat and live_chat.get("ok") else [])

        warm_avg_tg = round(sum(r["tg_tps"] for r in eval_runs) / len(eval_runs), 2) if eval_runs else 0.0
        conv_tg = round(sum(r["tg_tps"] for r in eval_runs[:2]) / max(1, len(eval_runs[:2])), 2) if eval_runs else 0.0
        tech_tg = round(sum(r["tg_tps"] for r in eval_runs[2:]) / max(1, len(eval_runs[2:])), 2) if len(eval_runs) >= 3 else warm_avg_tg
        peak_tg = round(max((r["tg_tps"] for r in all_ok), default=0.0), 2)
        warm_avg_pp = round(sum(r["pp_tps"] for r in eval_runs) / len(eval_runs), 2) if eval_runs else 0.0
        warm_avg_ttft = round(sum(r["ttft_s"] for r in eval_runs) / len(eval_runs), 3) if eval_runs else 99.0

        tot_dn = sum(r.get("draft_n", 0) for r in eval_runs)
        tot_da = sum(r.get("draft_accepted", 0) for r in eval_runs)
        acc_pct = round(100.0 * tot_da / tot_dn, 1) if tot_dn > 0 else 0.0

        math_r = next((r for r in eval_runs if r["name"] == "logica_math"), None)
        code_r = next((r for r in eval_runs if r["name"] == "codigo_py"), None)
        tdr = check_tdr_since(t_before) if is_gpu else {"display_4101_count": 0, "wer_141_count": 0}

        slog(
            f"  [=] RESULTADO {pid}: Warm TG={warm_avg_tg} t/s (Conv={conv_tg} / Tech={tech_tg}) | "
            f"Pico={peak_tg} t/s | PP={warm_avg_pp} t/s | TTFT={warm_avg_ttft}s | "
            f"LiveChat={live_chat['tg_tps'] if live_chat else 'N/A'} t/s | Acc={acc_pct}% | RSS={rss_end_mb} MB | TDR={tdr}"
        )
        return {
            "id": pid, "engine": engine_label, "binary": str(binary), "mode": mode, "is_gpu": is_gpu,
            "args": args, "status": "COMPLETED", "boot_s": boot_s,
            "rss_start_mb": rss_start_mb, "rss_mb": rss_end_mb,
            "warm_avg_tg_tps": warm_avg_tg, "conv_warm_tg_tps": conv_tg, "tech_warm_tg_tps": tech_tg,
            "peak_tg_tps": peak_tg, "warm_avg_pp_tps": warm_avg_pp, "warm_avg_ttft_s": warm_avg_ttft,
            "live_chat_tg_tps": live_chat["tg_tps"] if (live_chat and live_chat.get("ok")) else None,
            "live_chat_ttft_s": live_chat["ttft_s"] if (live_chat and live_chat.get("ok")) else None,
            "draft_total_n": tot_dn, "draft_total_accepted": tot_da, "draft_acceptance_pct": acc_pct,
            "quality_checks": {
                "math_exact_42_86": bool(math_r and re.search(r"42[.,]8[56]", math_r.get("text", ""))),
                "code_has_is_pal": bool(code_r and "def is_pal" in code_r.get("text", "")),
                "zero_loops": not any(r.get("has_loop", False) for r in all_ok),
            },
            "tdr_events": tdr,
            "pass1_runs": pass1_runs,
            "runs": pass2_runs if pass2_runs else pass1_runs,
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


def main() -> int:
    if not MODEL_GGUF.exists() or not BIN_B13373.exists():
        slog(f"ERRO: Modelo ou b13373 ausente! MODEL={MODEL_GGUF.exists()} B13373={BIN_B13373.exists()}")
        return 1

    ik_bin = find_ik_bin()
    slog(f"Motor A (llama.cpp b13373): {BIN_B13373}")
    slog(f"Motor B (ik_llama.cpp):     {ik_bin}")

    kill_port(PORT)
    configs: list[tuple[str, str, Path, str, list[str], bool]] = [
        # --- GRUPO A: llama.cpp b13373 (16/12/2026) ---
        (
            "S01_b13373_cpu_r2b_ref",
            "llama.cpp b13373",
            BIN_B13373,
            "b13373 CPU 10T Strict (0x5555500) + MTP Embutido (n=2, prob, p-min=0.50)",
            [
                "--device", "none", "-ngl", "0", "--fit", "off", "-c", "4096", "-cb", "-np", "1",
                "-t", "10", "-tb", "20", "-C", "0x5555500", "--cpu-strict", "1", "-lzm", "on", "-fa", "on",
                "-ctk", "q4_0", "-ctv", "q4_0", "--spec-type", "draft-mtp",
                "--spec-draft-n-max", "2", "--spec-draft-sampling", "probabilistic", "--spec-draft-p-min", "0.50",
                "--no-repack", "--cache-reuse", "256", "--prio", "2", "--poll", "100",
            ],
            False,
        ),
        (
            "S02_b13373_cpu_repack_lzm_on",
            "llama.cpp b13373",
            BIN_B13373,
            "b13373 CPU 10T + --repack AVX2 + -lzm on + MTP Embutido (n=2, p-min=0.50)",
            [
                "--device", "none", "-ngl", "0", "--fit", "off", "-c", "4096", "-cb", "-np", "1",
                "-t", "10", "-tb", "20", "-C", "0x5555500", "--cpu-strict", "1", "-lzm", "on", "-fa", "on",
                "-ctk", "q4_0", "-ctv", "q4_0", "--spec-type", "draft-mtp",
                "--spec-draft-n-max", "2", "--spec-draft-sampling", "probabilistic", "--spec-draft-p-min", "0.50",
                "--repack", "--cache-reuse", "256", "--prio", "2", "--poll", "100",
            ],
            False,
        ),
        (
            "S03_b13373_rx580_ngl18_contiguous",
            "llama.cpp b13373 + RX580",
            BIN_B13373,
            "b13373 RX 580 Contíguo (-ngl 18, 1 salto PCIe, PLE=CPU) + MTP Embutido",
            [
                "--device", "Vulkan0", "-ngl", "18", "--fit", "off", "-c", "4096", "-cb", "-np", "1",
                "-ot", "per_layer_token_embd=CPU", "-lzm", "on",
                "-t", "10", "-tb", "20", "-C", "0x5555500", "-fa", "on", "-ctk", "q4_0", "-ctv", "q4_0",
                "--spec-type", "draft-mtp", "--spec-draft-n-max", "2", "--spec-draft-sampling", "probabilistic", "--spec-draft-p-min", "0.50",
                "--no-repack", "--cache-reuse", "256", "--prio", "2", "--poll", "100",
            ],
            True,
        ),
        (
            "S04_b13373_rx580_ngl20_output_gpu",
            "llama.cpp b13373 + RX580",
            BIN_B13373,
            "b13373 RX 580 Max Contíguo (-ngl 20 + output.weight=Vulkan0, 50% na GDDR5) + MTP",
            [
                "--device", "Vulkan0", "-ngl", "20", "--fit", "off", "-c", "4096", "-cb", "-np", "1",
                "-ot", "per_layer_token_embd=CPU,output\\.weight=Vulkan0", "-lzm", "on",
                "-t", "10", "-tb", "20", "-C", "0x5555500", "-fa", "on", "-ctk", "q4_0", "-ctv", "q4_0",
                "--spec-type", "draft-mtp", "--spec-draft-n-max", "2", "--spec-draft-sampling", "probabilistic", "--spec-draft-p-min", "0.50",
                "--no-repack", "--cache-reuse", "256", "--prio", "2", "--poll", "100",
            ],
            True,
        ),
        (
            "S05_b13373_rx580_surgical_ot",
            "llama.cpp b13373 + RX580",
            BIN_B13373,
            "b13373 RX 580 Cirúrgico -ot (Todos Attn/SSM/Output + 16 camadas Experts na VRAM) + MTP",
            [
                "--device", "Vulkan0", "-ngl", "99", "--fit", "off", "-c", "4096", "-cb", "-np", "1",
                "-ot", "per_layer_token_embd=CPU,blk\\.(1[6-9]|2[0-9]|3[0-9])\\.ffn_.*_exps=CPU", "-lzm", "on",
                "-t", "10", "-tb", "20", "-C", "0x5555500", "-fa", "on", "-ctk", "q4_0", "-ctv", "q4_0",
                "--spec-type", "draft-mtp", "--spec-draft-n-max", "2", "--spec-draft-sampling", "probabilistic", "--spec-draft-p-min", "0.50",
                "--no-repack", "--cache-reuse", "256", "--prio", "2", "--poll", "100",
            ],
            True,
        ),
        (
            "S06_b13373_rx580_new_moecache_4gb",
            "llama.cpp b13373 + RX580",
            BIN_B13373,
            "b13373 RX 580 Novo MoE-Cache 4GiB (--cpu-moe --moe-cache-mib 4096 --moe-cache-cpu-share 1.0) + MTP",
            [
                "--device", "Vulkan0", "-ngl", "99", "--cpu-moe", "--moe-cache-mib", "4096", "--moe-cache-cpu-share", "1.0",
                "--fit", "off", "-c", "4096", "-cb", "-np", "1", "-lzm", "on",
                "-t", "10", "-tb", "20", "-C", "0x5555500", "-fa", "on", "-ctk", "q4_0", "-ctv", "q4_0",
                "--spec-type", "draft-mtp", "--spec-draft-n-max", "2", "--spec-draft-sampling", "probabilistic", "--spec-draft-p-min", "0.50",
                "--no-repack", "--cache-reuse", "256", "--prio", "2", "--poll", "100",
            ],
            True,
        ),
    ]

    if ik_bin and ik_bin.exists():
        # --- GRUPO B: ik_llama.cpp (Haswell AVX2 + IQK + Qwen4 QSA-FA + Windows PLE Prefetch + Vulkan) ---
        # Nota: Fused MoE já é ativo por padrão em ik_llama.cpp; máscara de afinidade usa -cm
        configs.extend([
            (
                "S07_ik_cpu_10t_fmoe_dple_nomtp",
                "ik_llama.cpp (Haswell IQK)",
                ik_bin,
                "ik_llama CPU 10T (Fused-MoE + -dple + -ictk q8_0, Sem MTP — ganho puro IQK/QSA-FA/PLE)",
                [
                    "-ngl", "0", "-c", "4096", "-cb", "-np", "1",
                    "-t", "10", "-tb", "20", "-cm", "0x5555500",
                    "-dple", "-fa", "on", "-ctk", "q4_0", "-ctv", "q4_0", "-ictk", "q8_0",
                ],
                False,
            ),
            (
                "S08_ik_cpu_10t_fmoe_dple_rtr",
                "ik_llama.cpp (Haswell IQK)",
                ik_bin,
                "ik_llama CPU 10T (Fused-MoE + -dple + -rtr Run-Time Repack Haswell AVX2, Sem MTP)",
                [
                    "-ngl", "0", "-c", "4096", "-cb", "-np", "1",
                    "-t", "10", "-tb", "20", "-cm", "0x5555500",
                    "-dple", "-rtr", "-fa", "on", "-ctk", "q4_0", "-ctv", "q4_0", "-ictk", "q8_0",
                ],
                False,
            ),
            (
                "S09_ik_cpu_10t_fmoe_dple_mtp_mtprot",
                "ik_llama.cpp (Haswell IQK)",
                ik_bin,
                "ik_llama CPU 10T (Fused-MoE + -dple + MTP n=2 p_min=0.50 + -mtprot q4_0)",
                [
                    "-ngl", "0", "-c", "4096", "-cb", "-np", "1",
                    "-t", "10", "-tb", "20", "-cm", "0x5555500",
                    "-dple", "-fa", "on", "-ctk", "q4_0", "-ctv", "q4_0", "-ictk", "q8_0",
                    "--spec-type", "mtp:n_max=2,p_min=0.50", "-mtprot", "q4_0",
                ],
                False,
            ),
            (
                "S10_ik_cpu_10t_fmoe_dple_rtr_mtp_mtprot",
                "ik_llama.cpp (Haswell IQK)",
                ik_bin,
                "ik_llama CPU 10T (Fused-MoE + -dple + -rtr + MTP n=2 p_min=0.50 + -mtprot q4_0)",
                [
                    "-ngl", "0", "-c", "4096", "-cb", "-np", "1",
                    "-t", "10", "-tb", "20", "-cm", "0x5555500",
                    "-dple", "-rtr", "-fa", "on", "-ctk", "q4_0", "-ctv", "q4_0", "-ictk", "q8_0",
                    "--spec-type", "mtp:n_max=2,p_min=0.50", "-mtprot", "q4_0",
                ],
                False,
            ),
            (
                "S11_ik_cpu_10t_ser6_mtp_mtprot",
                "ik_llama.cpp (Haswell IQK)",
                ik_bin,
                "ik_llama CPU 10T (Fused-MoE + -dple + -rtr + -ser 6,1 Smart Expert Reduction + MTP + -mtprot q4_0)",
                [
                    "-ngl", "0", "-c", "4096", "-cb", "-np", "1",
                    "-t", "10", "-tb", "20", "-cm", "0x5555500",
                    "-dple", "-rtr", "-ser", "6,1", "-fa", "on", "-ctk", "q4_0", "-ctv", "q4_0", "-ictk", "q8_0",
                    "--spec-type", "mtp:n_max=2,p_min=0.45", "-mtprot", "q4_0",
                ],
                False,
            ),
            (
                "S12_ik_cpu_10t_chained_ngram_mtp",
                "ik_llama.cpp (Haswell IQK)",
                ik_bin,
                "ik_llama CPU 10T (2-Stage Chained: ngram-mod + MTP n=2 p_min=0.45 + -rtr -dple -mtprot q4_0)",
                [
                    "-ngl", "0", "-c", "4096", "-cb", "-np", "1",
                    "-t", "10", "-tb", "20", "-cm", "0x5555500",
                    "-dple", "-rtr", "-fa", "on", "-ctk", "q4_0", "-ctv", "q4_0", "-ictk", "q8_0",
                    "--spec-type", "ngram-mod:n_max=32,n_min=2,ngram_size_n=8",
                    "--spec-type", "mtp:n_max=2,p_min=0.45", "-mtprot", "q4_0",
                ],
                False,
            ),
            (
                "S13_ik_rx580_ngl18_fmoe_dple_mtp",
                "ik_llama.cpp + RX580",
                ik_bin,
                "ik_llama Híbrido RX 580 (-ngl 18 contíguo + PLE=CPU + Fused-MoE + -dple + MTP -mtprot q4_0)",
                [
                    "-ngl", "18", "-c", "4096", "-cb", "-np", "1",
                    "-ot", "per_layer_token_embd=CPU",
                    "-t", "10", "-tb", "20", "-cm", "0x5555500",
                    "-dple", "-fa", "on", "-ctk", "q4_0", "-ctv", "q4_0", "-ictk", "q8_0",
                    "--spec-type", "mtp:n_max=2,p_min=0.50", "-mtprot", "q4_0",
                ],
                True,
            ),
        ])

    results: list[dict[str, Any]] = []
    for pid, eng, binp, mode, args, is_gpu in configs:
        res = run_profile(pid, eng, binp, mode, args, is_gpu=is_gpu, two_pass=True)
        results.append(res)
        completed = [r for r in results if r.get("status") == "COMPLETED"]
        completed_sorted = sorted(completed, key=lambda x: x.get("warm_avg_tg_tps", 0.0), reverse=True)
        best = completed_sorted[0] if completed_sorted else None
        best_peak = max(completed, key=lambda x: x.get("peak_tg_tps", 0.0), default=None)
        OUT_JSON.write_text(
            json.dumps(
                {
                    "benchmark": "Huihui-Qwen4-35B-A3B [i1-Q2_K] — SOTA 2026 Showdown (llama.cpp b13373 vs ik_llama.cpp Haswell + RX 580)",
                    "generated_at": time.strftime("%Y-%m-%d %H:%M:%S"),
                    "previous_records": {
                        "b13132_p08_warm_avg_tps": 8.02,
                        "b13132_r2b_warm_avg_tps": 7.76,
                        "b13132_r2b_conv_tps": 6.35,
                        "b13132_r2b_peak_tps": 11.38,
                    },
                    "summary": {
                        "tested": len(results),
                        "completed": len(completed),
                        "winner_id": best["id"] if best else None,
                        "winner_engine": best["engine"] if best else None,
                        "winner_warm_avg_tg_tps": best["warm_avg_tg_tps"] if best else 0.0,
                        "winner_conv_tg_tps": best.get("conv_warm_tg_tps", 0.0) if best else 0.0,
                        "winner_peak_tg_tps": best_peak["peak_tg_tps"] if best_peak else 0.0,
                        "winner_peak_id": best_peak["id"] if best_peak else None,
                        "zero_tdr": all(
                            r.get("tdr_events", {}).get("display_4101_count", 0) == 0
                            and r.get("tdr_events", {}).get("wer_141_count", 0) == 0
                            for r in results
                        ),
                    },
                    "results": results,
                },
                indent=2,
                ensure_ascii=False,
            ),
            encoding="utf-8",
        )

    slog("\n[DONE] SUPER BENCHMARK SOTA 2026 CONCLUÍDO! JSON: " + str(OUT_JSON))
    return 0


if __name__ == "__main__":
    sys.exit(main())
