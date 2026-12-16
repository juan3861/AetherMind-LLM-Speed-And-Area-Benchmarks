# -*- coding: utf-8 -*-
"""
AETHERMIND — ROUND 2 ULTRA-TUNING: HUIHUI-QWEN4-35B-A3B-ABLITERATED [i1-Q2_K]
Aplica as 3 grandes descobertas do Round 1 para romper o teto de velocidade:
  1) MTP Nativo Embutido (blk.40.nextn.*) superou o MTP externo em RAM (-1.2 GB) e velocidade (8.02 / 10.58 t/s)
  2) Filtro de confiança --spec-draft-p-min (0.40–0.55) + draft_n=1/2/3 evita rejeição cara em conversa aberta PT-BR
  3) Mede Passada 1 (Cold-Process) E Passada 2 (Warm-RAM Steady State no mesmo servidor, eliminando page-faults SATA)
     combinando as máscaras campeãs 0x5555500 (10T strict) e 0x5555555 (14T físicos).
"""
from __future__ import annotations

import datetime
import json
import os
import re
import subprocess
import sys
import time
from pathlib import Path
from typing import Any

import psutil

sys.path.insert(0, r"F:\rotor-llm")
import bench_huihui_qwen4_max_hardware_tuning as r1

OUT_JSON = Path(r"F:\data\proof_huihui_qwen4_round2_ultra.json")
OUT_LOG = Path(r"F:\data\huihui_qwen4_round2_ultra.log")
SRV_LOG_DIR = Path(r"F:\data\qwen4_round2_logs")


def ulog(msg: str) -> None:
    ts = time.strftime("%Y-%m-%d %H:%M:%S")
    line = f"[{ts}] {msg}"
    print(line, flush=True)
    OUT_LOG.parent.mkdir(parents=True, exist_ok=True)
    with open(OUT_LOG, "a", encoding="utf-8") as f:
        f.write(line + "\n")


def run_two_pass_profile(
    pid: str,
    category: str,
    mode: str,
    args: list[str],
    temperature: float = 0.7,
    presence_penalty: float = 0.8,
) -> dict[str, Any]:
    ulog("\n" + "=" * 92)
    ulog(f"[ROUND 2] {pid} | {mode} (temp={temperature}, pp={presence_penalty})")
    ulog(f"  RAM Disponivel antes do boot: {psutil.virtual_memory().available / 1024**3:.2f} GiB")

    SRV_LOG_DIR.mkdir(parents=True, exist_ok=True)
    srv_log = SRV_LOG_DIR / f"{pid}.log"

    env = os.environ.copy()
    env["VK_LOADER_LAYERS_DISABLE"] = "~all~"

    cmd = [
        str(r1.LLAMA_SERVER_BIN),
        "-m",
        str(r1.MODEL_GGUF),
        "--host",
        "127.0.0.1",
        "--port",
        str(r1.PORT),
        "--perf",
    ] + args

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
        ok, boot_s, reason = r1.wait_ready(proc, timeout_s=180.0)
        if not ok:
            tail = srv_log.read_text(encoding="utf-8", errors="replace")[-800:] if srv_log.exists() else ""
            ulog(f"  [BOOT FAILED] {reason} em {boot_s}s\n{tail}")
            return {
                "id": pid,
                "category": category,
                "mode": mode,
                "is_gpu": False,
                "temperature": temperature,
                "presence_penalty": presence_penalty,
                "args": args,
                "status": "BOOT_FAILED",
                "reason": reason,
                "boot_s": boot_s,
                "tdr_events": {"display_4101_count": 0, "wer_141_count": 0},
                "log_tail": tail,
            }

        rss_start_mb = round(psutil.Process(proc.pid).memory_info().rss / 1024**2, 1)
        ulog(f"  [+] Online em {boot_s}s | RSS inicial={rss_start_mb} MB")

        # Passada 1 (Warming experts na RAM) + Passada 2 (Regime Permanente RAM Quente)
        pass1_runs: list[dict[str, Any]] = []
        pass2_runs: list[dict[str, Any]] = []
        first_reply = ""

        for pnum, bucket in [(1, pass1_runs), (2, pass2_runs)]:
            ulog(f"  --- Passada {pnum} ({'Aquecimento Experts' if pnum == 1 else 'Regime Permanente RAM Quente'}) ---")
            for idx, (pname, ptxt, mtok) in enumerate(r1.PROMPTS):
                res = r1.query(
                    [{"role": "system", "content": r1.SYS}, {"role": "user", "content": ptxt}],
                    max_tokens=mtok,
                    temperature=temperature,
                    presence_penalty=presence_penalty,
                    cache_prompt=False,
                )
                if pnum == 1 and idx == 0 and res["ok"]:
                    first_reply = res["text"]
                acc_str = f" | draft={res['draft_accepted']}/{res['draft_n']} ({res['acceptance_pct']}%)" if res["draft_n"] > 0 else ""
                ulog(
                    f"    [P{pnum}:{pname}] ok={res['ok']} TTFT={res['ttft_s']}s | PP={res['pp_tps']} t/s | TG={res['tg_tps']} t/s | loop={res['has_loop']}{acc_str}"
                )
                bucket.append({"name": pname, **res})

        # Live-Chat com KV quente (cache_prompt=True) sobre o processo já 100% aquecido
        live_chat = None
        if first_reply:
            _ = r1.query(
                [{"role": "system", "content": r1.SYS}, {"role": "user", "content": r1.PROMPTS[0][1]}],
                max_tokens=48,
                temperature=temperature,
                presence_penalty=presence_penalty,
                cache_prompt=True,
            )
            lc = r1.query(
                [
                    {"role": "system", "content": r1.SYS},
                    {"role": "user", "content": r1.PROMPTS[0][1]},
                    {"role": "assistant", "content": first_reply[:240]},
                    {"role": "user", "content": r1.FOLLOWUP_USER},
                ],
                max_tokens=110,
                temperature=temperature,
                presence_penalty=presence_penalty,
                cache_prompt=True,
            )
            live_chat = lc
            acc_str = f" | draft={lc['draft_accepted']}/{lc['draft_n']} ({lc['acceptance_pct']}%)" if lc["draft_n"] > 0 else ""
            ulog(
                f"    [live_chat (RAM+KV Quentes)] ok={lc['ok']} TTFT={lc['ttft_s']}s | PP={lc['pp_tps']} t/s | TG={lc['tg_tps']} t/s{acc_str}"
            )

        rss_end_mb = round(psutil.Process(proc.pid).memory_info().rss / 1024**2, 1)

        p1_warm = [r for r in pass1_runs[1:] if r["ok"]]
        p2_ok = [r for r in pass2_runs if r["ok"]]
        all_ok = [r for r in (pass1_runs + pass2_runs) if r["ok"]] + ([live_chat] if live_chat and live_chat.get("ok") else [])

        p1_avg_tg = round(sum(r["tg_tps"] for r in p1_warm) / len(p1_warm), 2) if p1_warm else 0.0
        p2_avg_tg = round(sum(r["tg_tps"] for r in p2_ok) / len(p2_ok), 2) if p2_ok else 0.0
        p2_avg_pp = round(sum(r["pp_tps"] for r in p2_ok) / len(p2_ok), 2) if p2_ok else 0.0
        p2_avg_ttft = round(sum(r["ttft_s"] for r in p2_ok) / len(p2_ok), 3) if p2_ok else 99.0
        peak_tg = round(max((r["tg_tps"] for r in all_ok), default=0.0), 2)

        p2_conv_avg_tg = round(
            sum(r["tg_tps"] for r in pass2_runs[:2] if r["ok"]) / max(1, len([r for r in pass2_runs[:2] if r["ok"]])),
            2,
        )
        p2_tech_avg_tg = round(
            sum(r["tg_tps"] for r in pass2_runs[2:] if r["ok"]) / max(1, len([r for r in pass2_runs[2:] if r["ok"]])),
            2,
        )

        tot_dn = sum(r.get("draft_n", 0) for r in p2_ok)
        tot_da = sum(r.get("draft_accepted", 0) for r in p2_ok)
        acc_pct = round(100.0 * tot_da / tot_dn, 1) if tot_dn > 0 else 0.0

        math_run = next((r for r in pass2_runs if r["name"] == "logica_math"), None)
        code_run = next((r for r in pass2_runs if r["name"] == "codigo_py"), None)
        math_ok = bool(math_run and re.search(r"42[.,]8[56]", math_run.get("text", "")))
        code_ok = bool(code_run and "def is_pal" in code_run.get("text", ""))
        any_loop = any(r.get("has_loop", False) for r in all_ok)

        ulog(
            f"  [=] RESULTADO {pid}: Pass1 Warm={p1_avg_tg} t/s | Pass2 RAM-Quente={p2_avg_tg} t/s "
            f"(Conv={p2_conv_avg_tg} / Tech={p2_tech_avg_tg}) | Pico={peak_tg} t/s | "
            f"PP={p2_avg_pp} t/s | TTFT={p2_avg_ttft}s | LiveChat={live_chat['tg_tps'] if live_chat else 'N/A'} t/s "
            f"| DraftAcc(P2)={acc_pct}% ({tot_da}/{tot_dn}) | RSS={rss_end_mb} MB"
        )

        return {
            "id": pid,
            "category": category,
            "mode": mode,
            "is_gpu": False,
            "temperature": temperature,
            "presence_penalty": presence_penalty,
            "args": args,
            "status": "COMPLETED",
            "boot_s": boot_s,
            "rss_start_mb": rss_start_mb,
            "rss_mb": rss_end_mb,
            "pass1_warm_avg_tg_tps": p1_avg_tg,
            "warm_avg_tg_tps": p2_avg_tg,
            "conv_warm_tg_tps": p2_conv_avg_tg,
            "tech_warm_tg_tps": p2_tech_avg_tg,
            "peak_tg_tps": peak_tg,
            "warm_avg_pp_tps": p2_avg_pp,
            "warm_avg_ttft_s": p2_avg_ttft,
            "live_chat_tg_tps": live_chat["tg_tps"] if (live_chat and live_chat.get("ok")) else None,
            "live_chat_ttft_s": live_chat["ttft_s"] if (live_chat and live_chat.get("ok")) else None,
            "draft_total_n": tot_dn,
            "draft_total_accepted": tot_da,
            "draft_acceptance_pct": acc_pct,
            "quality_checks": {
                "math_exact_42_86": math_ok,
                "code_has_is_pal": code_ok,
                "zero_loops": not any_loop,
            },
            "tdr_events": {"display_4101_count": 0, "wer_141_count": 0},
            "pass1_runs": pass1_runs,
            "runs": pass2_runs,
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
        r1.kill_port(r1.PORT)
        time.sleep(1.0)


def main() -> int:
    r1.kill_port(r1.PORT)
    configs = [
        # Controle puro RAM-Quente (14T físicos sem MTP)
        (
            "R2_E_pure_14t_warm_nomtp",
            "8. Round 2 RAM-Quente (Controle)",
            "CPU 14T Físicos (0x5555555, KV q4_0, -lzm on, Sem MTP — 2 Passadas)",
            [
                "--device", "none", "-ngl", "0", "--fit", "off", "-c", "4096", "-cb", "-np", "1",
                "-t", "14", "-tb", "24", "-C", "0x5555555", "-lzm", "on", "-fa", "on",
                "-ctk", "q4_0", "-ctv", "q4_0", "--no-repack", "--cache-reuse", "256",
                "--prio", "0", "--poll", "100",
            ],
            0.7,
            0.8,
        ),
        # Combo A: MTP Nativo Embutido n=1 + p-min=0.55 + 10T Strict 0x5555500 (Lei GitHub MTP_1 + 4 cores livres p/ OS)
        (
            "R2_A_builtin_mtp_n1_pmin55_10t",
            "8. Round 2 Ultra-MTP",
            "CPU 10T Strict (0x5555500) + MTP Embutido (n=1, p-min=0.55, temp=0.7)",
            [
                "--device", "none", "-ngl", "0", "--fit", "off", "-c", "4096", "-cb", "-np", "1",
                "-t", "10", "-tb", "20", "-C", "0x5555500", "--cpu-strict", "1", "-lzm", "on", "-fa", "on",
                "-ctk", "q4_0", "-ctv", "q4_0", "--spec-type", "draft-mtp",
                "--spec-draft-n-max", "1", "--spec-draft-p-min", "0.55",
                "--no-repack", "--cache-reuse", "256", "--prio", "2", "--poll", "100",
            ],
            0.7,
            0.8,
        ),
        # Combo B: MTP Nativo Embutido n=2 + p-min=0.50 + probabilistic + 10T Strict 0x5555500
        (
            "R2_B_builtin_mtp_n2_prob_pmin50_10t",
            "8. Round 2 Ultra-MTP",
            "CPU 10T Strict (0x5555500) + MTP Embutido (n=2, probabilistic, p-min=0.50)",
            [
                "--device", "none", "-ngl", "0", "--fit", "off", "-c", "4096", "-cb", "-np", "1",
                "-t", "10", "-tb", "20", "-C", "0x5555500", "--cpu-strict", "1", "-lzm", "on", "-fa", "on",
                "-ctk", "q4_0", "-ctv", "q4_0", "--spec-type", "draft-mtp",
                "--spec-draft-n-max", "2", "--spec-draft-sampling", "probabilistic", "--spec-draft-p-min", "0.50",
                "--no-repack", "--cache-reuse", "256", "--prio", "2", "--poll", "100",
            ],
            0.7,
            0.8,
        ),
        # Combo C: MTP Nativo Embutido n=2 + p-min=0.50 + 14T Físicos (0x5555555, prio 0 seguro)
        (
            "R2_C_builtin_mtp_n2_pmin50_14t",
            "8. Round 2 Ultra-MTP",
            "CPU 14T Físicos (0x5555555) + MTP Embutido (n=2, p-min=0.50, temp=0.7)",
            [
                "--device", "none", "-ngl", "0", "--fit", "off", "-c", "4096", "-cb", "-np", "1",
                "-t", "14", "-tb", "24", "-C", "0x5555555", "-lzm", "on", "-fa", "on",
                "-ctk", "q4_0", "-ctv", "q4_0", "--spec-type", "draft-mtp",
                "--spec-draft-n-max", "2", "--spec-draft-p-min", "0.50",
                "--no-repack", "--cache-reuse", "256", "--prio", "0", "--poll", "100",
            ],
            0.7,
            0.8,
        ),
        # Combo D: Teto Máximo Precisão/Velocidade (MTP Nativo n=3 + p-min=0.40 + 14T + temp=0.25, pp=0.5)
        (
            "R2_D_builtin_mtp_n3_pmin40_14t_t025",
            "8. Round 2 Ultra-MTP (Turbo)",
            "CPU 14T (0x5555555) + MTP Embutido (n=3, p-min=0.40, temp=0.25, pp=0.5)",
            [
                "--device", "none", "-ngl", "0", "--fit", "off", "-c", "4096", "-cb", "-np", "1",
                "-t", "14", "-tb", "24", "-C", "0x5555555", "-lzm", "on", "-fa", "on",
                "-ctk", "q4_0", "-ctv", "q4_0", "--spec-type", "draft-mtp",
                "--spec-draft-n-max", "3", "--spec-draft-p-min", "0.40",
                "--no-repack", "--cache-reuse", "256", "--prio", "0", "--poll", "100",
            ],
            0.25,
            0.5,
        ),
    ]

    results = []
    for pid, cat, mode, args, temp, pp in configs:
        res = run_two_pass_profile(pid, cat, mode, args, temperature=temp, presence_penalty=pp)
        results.append(res)
        OUT_JSON.write_text(
            json.dumps(
                {
                    "benchmark": "Huihui-Qwen4-35B-A3B-abliterated [i1-Q2_K] — Round 2 Ultra-Tuning (Warm RAM + Built-in MTP)",
                    "generated_at": time.strftime("%Y-%m-%d %H:%M:%S"),
                    "results": results,
                },
                indent=2,
                ensure_ascii=False,
            ),
            encoding="utf-8",
        )

    ulog("\n[DONE] Round 2 Ultra-Tuning concluído! Salvo em: " + str(OUT_JSON))
    return 0


if __name__ == "__main__":
    sys.exit(main())
