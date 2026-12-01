# -*- coding: utf-8 -*-
"""
AETHERMIND — BENCHMARK DE VELOCIDADE MÁXIMA (CPU AVX2 + GPU VULKAN RX 580)
Modelo alvo: Huihui-Qwen3.6-35B-A3B-abliterated.i1-IQ3_M.gguf (14.38 GiB)
Objetivo: Encontrar a maior velocidade (TG tok/s, PP tok/s, TTFT s) no hardware local
          (Xeon E5-2697 v3 14C/28T + 31.84 GiB DDR4 + RX 580 8GB Vulkan)
          SEM TRAVAR O SISTEMA E SEM TELA PRETA (TDR Guard + RAM Guard).
"""
from __future__ import annotations

import datetime
import json
import os
import subprocess
import sys
import time
import urllib.request
from pathlib import Path
from typing import Any

import psutil

LLAMA_SERVER_BIN = Path(r"F:\AetherMind_LLM\bin\llama-server.exe")
MODEL_PATH = Path(r"C:\AetherMind_Staging_C\huihui_qwen36_35b_iq3m.gguf")
MTP_HEAD_PATH = Path(r"F:\data\models\mtp-Q4_K_M.gguf")
PORT = 5001
BASE_URL = f"http://127.0.0.1:{PORT}"

OUT_JSON = Path(r"F:\data\proof_huihui_qwen36_35b_max_speed.json")
OUT_LOG = Path(r"F:\data\huihui_qwen36_35b_max_speed.log")
SERVER_LOG_DIR = Path(r"F:\data\huihui_speed_logs")

VOICE_LLM_PORT = 8082
VOICE_LLM_CMD = [
    r"D:\llama_build\llama-server.exe",
    "-m", r"C:\VoiceRuntime_Models\llm\Human-Like-DPO-Qwen3-4B-Instruct-2507.i1-Q4_K_M.gguf",
    "--host", "127.0.0.1",
    "--port", "8082",
    "-ngl", "99",
    "-fa", "on",
    "-np", "1",
    "-c", "4096",
    "-ub", "512",
    "-b", "512",
    "--cache-reuse", "64",
    "-t", "4",
    "--alias", "human-like-qwen3-4b",
]

SYSTEM_PROMPT = (
    "Você é um amigo brasileiro trocando ideia num papo informal. "
    "Responda de forma natural, direta e curta, sem listas."
)

PROMPTS = [
    "E aí cara, beleza? Tô pensando em pegar uma moto usada pra viajar no fim de semana, o que você acha da CB 500?",
    "Pois é, mas me explica rapidinho quais cuidados básicos eu tenho que olhar antes de fechar negócio numa moto usada.",
]


def log(msg: str) -> None:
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
                f"Get-CimInstance Win32_Process | Where-Object {{ $_.Name -eq 'llama-server.exe' -and $_.CommandLine -like '*--port {port}*' -or ($_.Name -eq 'llama-server.exe' -and $_.CommandLine -like '* {port} *') }} | ForEach-Object {{ taskkill /F /T /PID $_.ProcessId 2>$null | Out-Null }}",
            ],
            capture_output=True, text=True, timeout=15,
        )
    except Exception:
        pass
    time.sleep(0.8)


def pause_voice_llm() -> bool:
    """Encerra temporariamente o llama-server da porta 8082 para liberar 4.45GB RAM e 100% da RX 580."""
    chk = subprocess.run(
        [
            "powershell", "-NoProfile", "-Command",
            f"@(Get-CimInstance Win32_Process | Where-Object {{ $_.Name -eq 'llama-server.exe' -and $_.CommandLine -like '*{VOICE_LLM_PORT}*' }}).Count",
        ],
        capture_output=True, text=True, timeout=10,
    )
    count = int((chk.stdout or "0").strip() or "0")
    if count > 0:
        log(f"[RESOURCE] Pausando Voice LLM (porta {VOICE_LLM_PORT}) temporariamente para liberar RAM/VRAM...")
        kill_port(VOICE_LLM_PORT)
        time.sleep(1.5)
        return True
    return False


def restore_voice_llm() -> None:
    """Restaura o llama-server da porta 8082 ao final do benchmark."""
    log(f"[RESOURCE] Restaurando Voice LLM na porta {VOICE_LLM_PORT}...")
    try:
        subprocess.Popen(
            VOICE_LLM_CMD,
            stdout=subprocess.DEVNULL,
            stderr=subprocess.DEVNULL,
            creationflags=subprocess.CREATE_NO_WINDOW | subprocess.DETACHED_PROCESS,
        )
        time.sleep(2.0)
        log("[RESOURCE] Voice LLM restaurado com sucesso.")
    except Exception as e:
        log(f"[WARN] Falha ao restaurar Voice LLM: {e}")


def check_tdr_events_since(since_dt: datetime.datetime) -> dict[str, Any]:
    since_str = since_dt.strftime("%Y-%m-%dT%H:%M:%S")
    ps = (
        f"$t = [datetime]::Parse('{since_str}'); "
        "$d4101 = @(Get-WinEvent -FilterHashtable @{LogName='System'; Id=4101; StartTime=$t} -EA SilentlyContinue); "
        "$wer = @(Get-WinEvent -FilterHashtable @{LogName='Application'; ProviderName='Windows Error Reporting'; StartTime=$t} -EA SilentlyContinue | Where-Object { $_.Message -match '141|LiveKernel|amdkmdag|watchdog' }); "
        "@{ display_4101_count = $d4101.Count; wer_141_count = $wer.Count } | ConvertTo-Json -Compress"
    )
    try:
        r = subprocess.run(["powershell", "-NoProfile", "-Command", ps], capture_output=True, text=True, timeout=15)
        raw = (r.stdout or "").strip()
        if raw.startswith("{"):
            return json.loads(raw)
    except Exception as e:
        return {"error": str(e), "display_4101_count": -1, "wer_141_count": -1}
    return {"display_4101_count": 0, "wer_141_count": 0}


def get_free_vram_mb() -> int | None:
    try:
        r = subprocess.run([str(LLAMA_SERVER_BIN), "--list-devices"], capture_output=True, text=True, timeout=10)
        for line in (r.stdout or "").splitlines():
            if "Vulkan0" in line and "MiB free" in line:
                # Ex: Vulkan0: Radeon RX 580 Series (8192 MiB, 7367 MiB free)
                part = line.split(",")[1].strip()
                return int(part.split(" ")[0])
    except Exception:
        pass
    return None


def wait_server_ready(proc: subprocess.Popen, timeout_s: float = 150.0) -> tuple[bool, float, str]:
    t0 = time.perf_counter()
    deadline = t0 + timeout_s
    while time.perf_counter() < deadline:
        if proc.poll() is not None:
            return False, round(time.perf_counter() - t0, 2), f"PROCESS_EXITED_{proc.returncode}"
        try:
            with urllib.request.urlopen(f"{BASE_URL}/health", timeout=2.0) as resp:
                if resp.status == 200:
                    data = json.loads(resp.read().decode("utf-8", errors="replace"))
                    if data.get("status") == "ok":
                        return True, round(time.perf_counter() - t0, 2), "OK"
        except Exception:
            pass
        time.sleep(0.5)
    return False, round(time.perf_counter() - t0, 2), "TIMEOUT"


def query_stream(messages: list[dict[str, str]], max_tokens: int = 128) -> dict[str, Any]:
    body = {
        "messages": messages,
        "temperature": 0.8,
        "min_p": 0.05,
        "max_tokens": max_tokens,
        "stream": True,
        "stream_options": {"include_usage": True},
        "cache_prompt": False,  # medir prefill real sem burlar via cache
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
    prompt_toks = 0
    completion_toks = 0
    prompt_ms = 0.0
    predicted_ms = 0.0
    server_pp = 0.0
    server_tg = 0.0

    try:
        with urllib.request.urlopen(req, timeout=120.0) as resp:
            for raw_line in resp:
                line = raw_line.decode("utf-8", errors="replace").strip()
                if not line.startswith("data:"):
                    continue
                payload = line[5:].strip()
                if payload == "[DONE]":
                    break
                try:
                    ev = json.loads(payload)
                except Exception:
                    continue
                if isinstance(ev.get("usage"), dict):
                    prompt_toks = int(ev["usage"].get("prompt_tokens") or prompt_toks)
                    completion_toks = int(ev["usage"].get("completion_tokens") or completion_toks)
                if isinstance(ev.get("timings"), dict):
                    tm = ev["timings"]
                    prompt_ms = float(tm.get("prompt_ms") or prompt_ms)
                    predicted_ms = float(tm.get("predicted_ms") or predicted_ms)
                    server_pp = float(tm.get("prompt_per_second") or server_pp)
                    server_tg = float(tm.get("predicted_per_second") or server_tg)
                choices = ev.get("choices") or []
                if choices:
                    delta = choices[0].get("delta") or {}
                    c = delta.get("content") or ""
                    if c:
                        if t_first is None:
                            t_first = time.perf_counter()
                        chunks.append(c)
    except Exception as e:
        return {"ok": False, "error": str(e), "ttft_s": 0.0, "pp_tps": 0.0, "tg_tps": 0.0, "text": ""}

    total_s = time.perf_counter() - t0
    ttft_s = (t_first - t0) if t_first is not None else total_s
    gen_s = max(0.001, total_s - ttft_s)
    text = "".join(chunks).strip()
    if completion_toks == 0 and text:
        completion_toks = max(1, int(len(text.split()) * 1.35))
    client_tg = completion_toks / gen_s if completion_toks > 0 else 0.0
    final_tg = server_tg if server_tg > 0 else client_tg

    return {
        "ok": bool(text),
        "ttft_s": round(ttft_s, 3),
        "total_s": round(total_s, 3),
        "prompt_tokens": prompt_toks,
        "completion_tokens": completion_toks,
        "pp_tps": round(server_pp, 2),
        "tg_tps": round(final_tg, 2),
        "text_preview": text[:160],
    }


def build_configs() -> list[dict[str, Any]]:
    configs = [
        # --- CPU CONFIGS ---
        {
            "id": "cpu_1_arena_v8_base",
            "mode": "CPU",
            "desc": "Baseline Arena v8 (-t 12 -tb 14 -C 0x5555550 -fa 1 -ctk f16 -ctv f16 --no-repack)",
            "is_gpu": False,
            "args": [
                "--device", "none", "-ngl", "0", "--fit", "off", "-c", "4096", "-cb", "-np", "1",
                "-t", "12", "-tb", "14", "-C", "0x5555550", "-fa", "1", "-ctk", "f16", "-ctv", "f16",
                "--no-repack", "--cache-reuse", "256", "--prio", "1", "--prio-batch", "1", "--poll", "100", "--poll-batch", "1",
            ],
        },
        {
            "id": "cpu_2_haswell_asym_kv",
            "mode": "CPU",
            "desc": "Assimetria Haswell MoE (-t 12 -tb 20 -C 0x5555550 -fa 1 -ctk q8_0 -ctv f16)",
            "is_gpu": False,
            "args": [
                "--device", "none", "-ngl", "0", "--fit", "off", "-c", "4096", "-cb", "-np", "1",
                "-t", "12", "-tb", "20", "-C", "0x5555550", "-fa", "1", "-ctk", "q8_0", "-ctv", "f16",
                "--no-repack", "--cache-reuse", "256", "--prio", "1", "--prio-batch", "1", "--poll", "100", "--poll-batch", "1",
            ],
        },
        {
            "id": "cpu_3_t10_ub64_q8",
            "mode": "CPU",
            "desc": "10 Threads + L2 Micro-Batch (-t 10 -tb 20 -b 512 -ub 64 -ctk q8_0 -ctv f16)",
            "is_gpu": False,
            "args": [
                "--device", "none", "-ngl", "0", "--fit", "off", "-c", "4096", "-cb", "-np", "1",
                "-t", "10", "-tb", "20", "-C", "0x5555550", "-fa", "1", "-ctk", "q8_0", "-ctv", "f16",
                "-b", "512", "-ub", "64", "--no-repack", "--cache-reuse", "256", "--prio", "1", "--poll", "100",
            ],
        },
        {
            "id": "cpu_4_t7_low_contention",
            "mode": "CPU",
            "desc": "7 Threads Baixa Contenção DDR4 (-t 7 -tb 14 -C 0x5555550 -fa 1 -ctk q8_0 -ctv f16)",
            "is_gpu": False,
            "args": [
                "--device", "none", "-ngl", "0", "--fit", "off", "-c", "4096", "-cb", "-np", "1",
                "-t", "7", "-tb", "14", "-C", "0x5555550", "-fa", "1", "-ctk", "q8_0", "-ctv", "f16",
                "--no-repack", "--cache-reuse", "256", "--prio", "1", "--poll", "100",
            ],
        },
        {
            "id": "cpu_5_mtp_native",
            "mode": "CPU",
            "desc": "MTP Nativo Draft-2 (-t 12 -tb 20 -C 0x5555550 -fa 1 -ctk f16 -ctv f16 --spec-type draft-mtp --spec-draft-n-max 2)",
            "is_gpu": False,
            "args": [
                "--device", "none", "-ngl", "0", "--fit", "off", "-c", "4096", "-cb", "-np", "1",
                "-t", "12", "-tb", "20", "-C", "0x5555550", "-fa", "1", "-ctk", "f16", "-ctv", "f16",
                "--spec-type", "draft-mtp", "--spec-draft-n-max", "2",
                "--no-repack", "--cache-reuse", "256", "--prio", "1", "--poll", "100",
            ],
        },
        {
            "id": "cpu_6_ngram_cache",
            "mode": "CPU",
            "desc": "Speculative Ngram-Cache (-t 12 -tb 20 -C 0x5555550 -fa 1 -ctk q8_0 -ctv f16 --spec-type ngram-cache)",
            "is_gpu": False,
            "args": [
                "--device", "none", "-ngl", "0", "--fit", "off", "-c", "4096", "-cb", "-np", "1",
                "-t", "12", "-tb", "20", "-C", "0x5555550", "-fa", "1", "-ctk", "q8_0", "-ctv", "f16",
                "--spec-type", "ngram-cache", "--spec-draft-n-max", "4",
                "--no-repack", "--cache-reuse", "256", "--prio", "1", "--poll", "100",
            ],
        },
    ]

    if MTP_HEAD_PATH.exists():
        configs.append({
            "id": "cpu_7_mtp_head_q4",
            "mode": "CPU",
            "desc": "MTP Head Dedicado (-md mtp-Q4_K_M.gguf --spec-type draft-mtp --spec-draft-n-max 2 -ctk f16 -ctv f16)",
            "is_gpu": False,
            "args": [
                "--device", "none", "-ngl", "0", "--fit", "off", "-c", "4096", "-cb", "-np", "1",
                "-t", "12", "-tb", "20", "-C", "0x5555550", "-fa", "1", "-ctk", "f16", "-ctv", "f16",
                "-md", str(MTP_HEAD_PATH), "--spec-type", "draft-mtp", "--spec-draft-n-max", "2",
                "--no-repack", "--cache-reuse", "256", "--prio", "1", "--poll", "100",
            ],
        })

    # --- GPU VULKAN CONFIGS (SEGURO CONTRA TELA PRETA) ---
    configs.extend([
        {
            "id": "gpu_1_moe_attn_only",
            "mode": "GPU+CPU (MoE Split)",
            "desc": "RX 580 Atenção/KV + Experts na CPU (-ngl 99 -ot .ffn_.*_exps.=CPU -fa 1 -ctk f16 -ctv f16)",
            "is_gpu": True,
            "args": [
                "-ngl", "99", "-ot", ".ffn_.*_exps.=CPU", "--fit", "off", "-c", "4096", "-cb", "-np", "1",
                "-t", "10", "-tb", "14", "-C", "0x5555550", "-fa", "1", "-ctk", "f16", "-ctv", "f16",
                "--no-repack", "--cache-reuse", "256", "--prio", "1", "--poll", "100",
            ],
        },
        {
            "id": "gpu_2_hybrid_ngl12",
            "mode": "GPU+CPU (Híbrido)",
            "desc": "RX 580 12 Camadas Completas + CPU (-ngl 12 -fa 1 -ctk q8_0 -ctv f16 -t 10)",
            "is_gpu": True,
            "args": [
                "-ngl", "12", "--fit", "off", "-c", "4096", "-cb", "-np", "1",
                "-t", "10", "-tb", "14", "-C", "0x5555550", "-fa", "1", "-ctk", "q8_0", "-ctv", "f16",
                "--no-repack", "--cache-reuse", "256", "--prio", "1", "--poll", "100",
            ],
        },
        {
            "id": "gpu_3_hybrid_ngl16",
            "mode": "GPU+CPU (Híbrido)",
            "desc": "RX 580 16 Camadas Completas + CPU (-ngl 16 -fa 1 -ctk q8_0 -ctv f16 -t 10)",
            "is_gpu": True,
            "args": [
                "-ngl", "16", "--fit", "off", "-c", "4096", "-cb", "-np", "1",
                "-t", "10", "-tb", "14", "-C", "0x5555550", "-fa", "1", "-ctk", "q8_0", "-ctv", "f16",
                "--no-repack", "--cache-reuse", "256", "--prio", "1", "--poll", "100",
            ],
        },
        {
            "id": "gpu_4_moe_attn_fa0",
            "mode": "GPU+CPU (MoE Split)",
            "desc": "RX 580 Atenção/KV sem FlashAttn (-ngl 99 -ot .ffn_.*_exps.=CPU -fa 0 -ctk f16 -ctv f16)",
            "is_gpu": True,
            "args": [
                "-ngl", "99", "-ot", ".ffn_.*_exps.=CPU", "--fit", "off", "-c", "4096", "-cb", "-np", "1",
                "-t", "10", "-tb", "14", "-C", "0x5555550", "-fa", "0", "-ctk", "f16", "-ctv", "f16",
                "--no-repack", "--cache-reuse", "256", "--prio", "1", "--poll", "100",
            ],
        },
    ])
    return configs


def run_config(cfg: dict[str, Any]) -> dict[str, Any]:
    cid = cfg["id"]
    log("\n" + "=" * 84)
    log(f"[TESTE] {cid} ({cfg['mode']})")
    log(f"  Desc: {cfg['desc']}")
    vm = psutil.virtual_memory()
    log(f"  RAM Livre antes do boot: {vm.available / 1024**3:.2f} GiB")

    if cfg["is_gpu"]:
        vram_free = get_free_vram_mb()
        log(f"  VRAM Livre RX 580 antes do boot: {vram_free} MiB")
        if vram_free is not None and vram_free < 4500:
            log("  [ABORTADO] VRAM livre insuficiente (< 4500 MiB) — risco de tela preta evitado!")
            return {**cfg, "status": "SKIPPED_LOW_VRAM", "vram_free_mb": vram_free}

    SERVER_LOG_DIR.mkdir(parents=True, exist_ok=True)
    srv_log = SERVER_LOG_DIR / f"{cid}.log"

    env = os.environ.copy()
    if cfg["is_gpu"]:
        env["GGML_VK_DISABLE_HOST_VISIBLE_VIDMEM"] = "1"
        env["GGML_VK_ALLOW_SYSMEM_FALLBACK"] = "1"

    cmd = [
        str(LLAMA_SERVER_BIN),
        "-m", str(MODEL_PATH),
        "--host", "127.0.0.1",
        "--port", str(PORT),
    ] + cfg["args"]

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
        ok_boot, boot_s, reason = wait_server_ready(proc, timeout_s=150.0)
        if not ok_boot:
            log(f"  [FALHA BOOT] reason={reason} em {boot_s}s (ver {srv_log})")
            tail = ""
            try:
                tail = srv_log.read_text(encoding="utf-8", errors="replace")[-600:]
            except Exception:
                pass
            return {**cfg, "status": "BOOT_FAILED", "reason": reason, "boot_s": boot_s, "log_tail": tail}

        rss_mb = round(psutil.Process(proc.pid).memory_info().rss / 1024**2, 1)
        vram_after = get_free_vram_mb() if cfg["is_gpu"] else None
        log(f"  [+] Online em {boot_s}s | RSS={rss_mb} MB | VRAM livre={vram_after} MiB")

        # Turno 1: Cold/Warm-up + medida 1
        runs = []
        msgs = [{"role": "system", "content": SYSTEM_PROMPT}, {"role": "user", "content": PROMPTS[0]}]
        r1 = query_stream(msgs, max_tokens=128)
        log(f"    Run 1 (Cold-ish): ok={r1['ok']} TTFT={r1['ttft_s']}s | PP={r1['pp_tps']} t/s | TG={r1['tg_tps']} t/s")
        runs.append(r1)

        # Turno 2 e Turno 3: Warm RAM
        for idx in (2, 3):
            msgs_w = [{"role": "system", "content": SYSTEM_PROMPT}, {"role": "user", "content": PROMPTS[(idx - 1) % len(PROMPTS)]}]
            rw = query_stream(msgs_w, max_tokens=128)
            log(f"    Run {idx} (Warm):      ok={rw['ok']} TTFT={rw['ttft_s']}s | PP={rw['pp_tps']} t/s | TG={rw['tg_tps']} t/s")
            runs.append(rw)

        warm_ok = [r for r in runs[1:] if r["ok"]]
        if not warm_ok:
            warm_ok = [r for r in runs if r["ok"]]

        avg_tg = round(sum(r["tg_tps"] for r in warm_ok) / len(warm_ok), 2) if warm_ok else 0.0
        avg_pp = round(sum(r["pp_tps"] for r in warm_ok) / len(warm_ok), 2) if warm_ok else 0.0
        avg_ttft = round(sum(r["ttft_s"] for r in warm_ok) / len(warm_ok), 3) if warm_ok else 99.0

        tdr = check_tdr_events_since(t_before) if cfg["is_gpu"] else {"display_4101_count": 0, "wer_141_count": 0}
        if tdr.get("display_4101_count", 0) > 0 or tdr.get("wer_141_count", 0) > 0:
            log(f"  [ALERTA TDR] Detectado evento de driver GPU: {tdr}")

        log(f"  [=] MÉDIA WARM: TG={avg_tg} t/s | PP={avg_pp} t/s | TTFT={avg_ttft}s | TDR={tdr}")
        return {
            **cfg,
            "status": "COMPLETED",
            "boot_s": boot_s,
            "rss_mb": rss_mb,
            "vram_free_after_mb": vram_after,
            "warm_avg_tg_tps": avg_tg,
            "warm_avg_pp_tps": avg_pp,
            "warm_avg_ttft_s": avg_ttft,
            "tdr_events": tdr,
            "runs": runs,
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
    if not MODEL_PATH.exists():
        log(f"ERRO: Modelo não encontrado em {MODEL_PATH}")
        return 1

    kill_port(PORT)
    paused_voice = pause_voice_llm()
    configs = build_configs()

    results: list[dict[str, Any]] = []
    try:
        for cfg in configs:
            res = run_config(cfg)
            results.append(res)
            doc = {
                "benchmark": "Huihui-Qwen3.6-35B-A3B-abliterated (i1-IQ3_M) — Tuning Máximo CPU & GPU",
                "model_path": str(MODEL_PATH),
                "model_size_gib": round(MODEL_PATH.stat().st_size / 1024**3, 2),
                "engine": str(LLAMA_SERVER_BIN),
                "generated_at": time.strftime("%Y-%m-%d %H:%M:%S"),
                "results": results,
            }
            OUT_JSON.write_text(json.dumps(doc, indent=2, ensure_ascii=False), encoding="utf-8")
    finally:
        kill_port(PORT)
        if paused_voice:
            restore_voice_llm()

    completed = [r for r in results if r.get("status") == "COMPLETED"]
    completed.sort(key=lambda x: x.get("warm_avg_tg_tps", 0), reverse=True)
    log("\n" + "#" * 84)
    log("RANKING FINAL DE VELOCIDADE WARM (TG tok/s):")
    for idx, r in enumerate(completed, 1):
        log(f"  {idx}º [{r['mode']}] {r['id']}: TG={r['warm_avg_tg_tps']} t/s | PP={r['warm_avg_pp_tps']} t/s | TTFT={r['warm_avg_ttft_s']}s")
    log("#" * 84)
    return 0


if __name__ == "__main__":
    sys.exit(main())
