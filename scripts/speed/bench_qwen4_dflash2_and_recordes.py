# -*- coding: utf-8 -*-
"""
AETHERMIND — BENCHMARK QWEN4-35B-A3B + DFLASH2 + PRESENCE_PENALTY (CONTRA LOOPS)
Compara:
  1) Qwen4-35B-A3B-UD-IQ2_XXS Baseline (CPU 8T, sem DFlash2)
  2) Qwen4-35B-A3B-UD-IQ2_XXS + DFlash2 (CPU 8T, --spec-type draft-dflash2)
  3) Qwen4-35B-A3B-UD-IQ2_XXS + DFlash2 + RX 580 (--n-cpu-moe 28)
Mede: TG (t/s), PP (t/s), TTFT (s), Aceitação DFlash2, Loops com presence_penalty=0.8,
      e qualidade em Conversa PT-BR, Lógica e Código Python.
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
MODEL_SHARD1 = Path(r"F:\data\models\qwen4\Qwen4-35B-A3B-UD-IQ2_XXS-00001-of-00002.gguf")
DFLASH2_GGUF = Path(r"F:\data\models\qwen4\dflash2-Qwen4-35B-A3B-Q8_0.gguf")
PORT = 5001
BASE_URL = f"http://127.0.0.1:{PORT}"

OUT_JSON = Path(r"F:\data\proof_qwen4_35b_dflash2_bench.json")
OUT_LOG = Path(r"F:\data\qwen4_35b_dflash2_bench.log")
SRV_LOG_DIR = Path(r"F:\data\qwen4_logs")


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
                if r.status == 200 and json.loads(r.read().decode()).get("status") == "ok":
                    return True, round(time.perf_counter() - t0, 2), "OK"
        except Exception:
            pass
        time.sleep(0.5)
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


def query(messages: list[dict[str, str]], max_tokens: int = 160, presence_penalty: float = 0.8) -> dict[str, Any]:
    body = {
        "messages": messages,
        "temperature": 0.7,
        "min_p": 0.05,
        "presence_penalty": presence_penalty,
        "max_tokens": max_tokens,
        "stream": True,
        "stream_options": {"include_usage": True},
        "cache_prompt": False,
        "chat_template_kwargs": {"enable_thinking": False},
    }
    req = urllib.request.Request(
        f"{BASE_URL}/v1/chat/completions",
        data=json.dumps(body).encode("utf-8"),
        headers={"Content-Type": "application/json"},
    )
    t0 = time.perf_counter()
    t_first: float | None = None
    chunks = []
    pp_tps = 0.0
    tg_tps = 0.0
    comp_toks = 0
    try:
        with urllib.request.urlopen(req, timeout=150.0) as resp:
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
                    comp_toks = int(ev["usage"].get("completion_tokens") or comp_toks)
                if isinstance(ev.get("timings"), dict):
                    pp_tps = float(ev["timings"].get("prompt_per_second") or pp_tps)
                    tg_tps = float(ev["timings"].get("predicted_per_second") or tg_tps)
                ch = ev.get("choices") or []
                if ch:
                    c = (ch[0].get("delta") or {}).get("content") or ""
                    if c:
                        if t_first is None:
                            t_first = time.perf_counter()
                        chunks.append(c)
    except Exception as e:
        return {"ok": False, "error": str(e), "ttft_s": 0.0, "pp_tps": 0.0, "tg_tps": 0.0, "text": ""}

    total_s = time.perf_counter() - t0
    ttft_s = (t_first - t0) if t_first is not None else total_s
    txt = "".join(chunks).strip()
    if tg_tps <= 0 and comp_toks > 0:
        tg_tps = comp_toks / max(0.001, total_s - ttft_s)
    has_loop = bool(re.search(r"(.{18,}).{0,35}\1.{0,35}\1", re.sub(r"\s+", " ", txt.lower())))
    return {
        "ok": bool(txt),
        "ttft_s": round(ttft_s, 3),
        "pp_tps": round(pp_tps, 2),
        "tg_tps": round(tg_tps, 2),
        "has_loop": has_loop,
        "text": txt,
    }


PROMPTS = [
    ("conv_ptbr", "Cara, tô pensando em largar meu trampo atual mas tô com o pé atrás de dar ruim. O que cê faria?", 120),
    ("ironia_ptbr", "Acordei 6h num domingo com o vizinho testando furadeira na parede do meu quarto. Que paz espiritual, né?", 120),
    ("logica_math", "Quanto dá 300 dividido por 7 com duas casas decimais? Responda direto.", 60),
    ("codigo_py", "Escreva apenas uma função Python `is_pal(s)` que ignora espaços/acentos e retorna True se for palíndromo.", 140),
]

SYS = "Você é um assistente brasileiro direto, humano e preciso. Sem listas desnecessárias e sem sermão."


def run_profile(pid: str, mode: str, args: list[str], is_gpu: bool) -> dict[str, Any]:
    qlog("\n" + "=" * 84)
    qlog(f"[PERFIL] {pid} ({mode})")
    qlog(f"  RAM Livre: {psutil.virtual_memory().available/1024**3:.2f} GiB")

    SRV_LOG_DIR.mkdir(parents=True, exist_ok=True)
    srv_log = SRV_LOG_DIR / f"{pid}.log"

    env = os.environ.copy()
    if is_gpu:
        env["GGML_VK_DISABLE_HOST_VISIBLE_VIDMEM"] = "1"
        env["GGML_VK_ALLOW_SYSMEM_FALLBACK"] = "1"
        env.pop("VK_LOADER_LAYERS_DISABLE", None)
    else:
        env["VK_LOADER_LAYERS_DISABLE"] = "~all~"

    cmd = [str(LLAMA_SERVER_BIN), "-m", str(MODEL_SHARD1), "--host", "127.0.0.1", "--port", str(PORT)] + args
    t_before = datetime.datetime.now()
    with open(srv_log, "w", encoding="utf-8", errors="replace") as lf:
        proc = subprocess.Popen(cmd, stdout=lf, stderr=subprocess.STDOUT, env=env, creationflags=subprocess.CREATE_NO_WINDOW)

    try:
        ok, boot_s, reason = wait_ready(proc, timeout_s=180.0)
        if not ok:
            tail = srv_log.read_text(encoding="utf-8", errors="replace")[-600:] if srv_log.exists() else ""
            qlog(f"  [BOOT FAILED] {reason} em {boot_s}s\n{tail}")
            return {"id": pid, "mode": mode, "status": "BOOT_FAILED", "reason": reason, "boot_s": boot_s, "log_tail": tail}

        rss_mb = round(psutil.Process(proc.pid).memory_info().rss / 1024**2, 1)
        qlog(f"  [+] Online em {boot_s}s | RSS={rss_mb} MB")

        runs = []
        for pname, ptxt, mtok in PROMPTS:
            r = query([{"role": "system", "content": SYS}, {"role": "user", "content": ptxt}], max_tokens=mtok, presence_penalty=0.8)
            qlog(f"    [{pname}] ok={r['ok']} TTFT={r['ttft_s']}s | PP={r['pp_tps']} t/s | TG={r['tg_tps']} t/s | loop={r['has_loop']}")
            runs.append({"name": pname, **r})

        warm = [r for r in runs[1:] if r["ok"]] or [r for r in runs if r["ok"]]
        avg_tg = round(sum(r["tg_tps"] for r in warm) / len(warm), 2) if warm else 0.0
        avg_pp = round(sum(r["pp_tps"] for r in warm) / len(warm), 2) if warm else 0.0
        avg_ttft = round(sum(r["ttft_s"] for r in warm) / len(warm), 3) if warm else 99.0
        tdr = check_tdr_since(t_before) if is_gpu else {"display_4101_count": 0, "wer_141_count": 0}
        qlog(f"  [=] MÉDIA WARM: TG={avg_tg} t/s | PP={avg_pp} t/s | TTFT={avg_ttft}s | TDR={tdr}")
        return {
            "id": pid, "mode": mode, "status": "COMPLETED", "boot_s": boot_s, "rss_mb": rss_mb,
            "warm_avg_tg_tps": avg_tg, "warm_avg_pp_tps": avg_pp, "warm_avg_ttft_s": avg_ttft,
            "tdr_events": tdr, "runs": runs,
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
    if not MODEL_SHARD1.exists() or not DFLASH2_GGUF.exists():
        qlog("ERRO: Arquivos Qwen4 ou DFlash2 nao encontrados!")
        return 1

    kill_port(PORT)
    configs = [
        (
            "qwen4_35b_baseline_cpu_t8",
            "CPU 8T Baseline (Sem DFlash2)",
            [
                "--device", "none", "-ngl", "0", "--fit", "off", "-c", "4096", "-cb", "-np", "1",
                "-t", "8", "-tb", "14", "-C", "0x5555550", "-fa", "1", "-ctk", "q8_0", "-ctv", "f16",
                "--no-repack", "--cache-reuse", "256", "--prio", "1", "--poll", "100",
            ],
            False,
        ),
        (
            "qwen4_35b_dflash2_cpu_t8",
            "CPU 8T + DFlash2 (draft-dflash2)",
            [
                "--device", "none", "-ngl", "0", "--fit", "off", "-c", "4096", "-cb", "-np", "1",
                "-t", "8", "-tb", "14", "-C", "0x5555550", "-fa", "1", "-ctk", "f16", "-ctv", "f16",
                "-md", str(DFLASH2_GGUF), "--spec-type", "draft-dflash2", "--spec-draft-n-max", "8",
                "--no-repack", "--cache-reuse", "256", "--prio", "1", "--poll", "100",
            ],
            False,
        ),
        (
            "qwen4_35b_dflash2_gpu_rx580",
            "GPU RX580 (--n-cpu-moe 28) + DFlash2",
            [
                "-ngl", "99", "--n-cpu-moe", "28", "--fit", "off", "-c", "4096", "-cb", "-np", "1",
                "-t", "8", "-tb", "14", "-C", "0x5555550", "-fa", "1", "-ctk", "f16", "-ctv", "f16",
                "-md", str(DFLASH2_GGUF), "-ngld", "99", "--spec-type", "draft-dflash2", "--spec-draft-n-max", "8",
                "--no-repack", "--cache-reuse", "256", "--prio", "1", "--poll", "100",
            ],
            True,
        ),
    ]

    results = []
    for pid, mode, args, is_gpu in configs:
        res = run_profile(pid, mode, args, is_gpu)
        results.append(res)
        OUT_JSON.write_text(json.dumps({"benchmark": "Qwen4-35B-A3B + DFlash2", "generated_at": time.strftime("%Y-%m-%d %H:%M:%S"), "results": results}, indent=2, ensure_ascii=False), encoding="utf-8")

    return 0


if __name__ == "__main__":
    sys.exit(main())
