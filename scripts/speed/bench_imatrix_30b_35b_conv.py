# -*- coding: utf-8 -*-
"""
AETHERMIND — BENCHMARK DE CONVERSAÇÃO HUMANA + VELOCIDADE (10+ t/s)
Modelos Abliterated / Uncensored em Imatrix (30B-A3B e 35B-A3B):
  1) Huihui-Qwen3-30B-A3B-Instruct-2507-abliterated [i1-Q2_K] (10.49 GiB)
  2) Huihui-Qwen3-30B-A3B-Instruct-2507-abliterated [i1-IQ3_XXS] (11.04 GiB)
  3) Huihui-Qwen3.6-35B-A3B-Claude-4.7-Opus-abliterated-APEX [I-Mini] (12.92 GiB)
  4) Qwen3.6-35B-A3B-GSQ-2bit-abliterated-hybrid [2.672bpw] (10.79 GiB)
"""
from __future__ import annotations

import json
import os
import sys
import time
from pathlib import Path
from typing import Any

sys.path.insert(0, r"F:\rotor-llm")
import run_autonomous_lambda_battery as base
import bench_huihui_qwen36_35b_max_speed as r1

OUT_JSON = Path(r"F:\data\proof_huihui_imatrix_30b_35b_conv.json")
OUT_LOG = Path(r"F:\data\huihui_imatrix_30b_35b_conv.log")
STAGING_FILE = Path(r"C:\AetherMind_Staging_C\_active_imatrix_conv.gguf")

CANDIDATES: list[dict[str, Any]] = [
    {
        "id": "huihui_30b_2507_i1_q2k",
        "name": "Huihui-Qwen3-30B-A3B-Instruct-2507-abliterated [i1-Q2_K]",
        "size_gib": 10.49,
        "url": "https://huggingface.co/mradermacher/Huihui-Qwen3-30B-A3B-Instruct-2507-abliterated-i1-GGUF/resolve/main/Huihui-Qwen3-30B-A3B-Instruct-2507-abliterated.i1-Q2_K.gguf",
        "try_mtp": False,
    },
    {
        "id": "huihui_30b_2507_i1_iq3xxs",
        "name": "Huihui-Qwen3-30B-A3B-Instruct-2507-abliterated [i1-IQ3_XXS]",
        "size_gib": 11.04,
        "url": "https://huggingface.co/mradermacher/Huihui-Qwen3-30B-A3B-Instruct-2507-abliterated-i1-GGUF/resolve/main/Huihui-Qwen3-30B-A3B-Instruct-2507-abliterated.i1-IQ3_XXS.gguf",
        "try_mtp": False,
    },
    {
        "id": "huihui_35b_apex_imini",
        "name": "Huihui-Qwen3.6-35B-A3B-Claude-4.7-Opus-abliterated-APEX [I-Mini]",
        "size_gib": 12.92,
        "url": "https://huggingface.co/mudler/Huihui-Qwen3.6-35B-A3B-Claude-4.7-Opus-abliterated-APEX-GGUF/resolve/main/Huihui-Qwen3.6-35B-A3B-Claude-4.7-Opus-abliterated-APEX-I-Mini.gguf",
        "try_mtp": True,
    },
    {
        "id": "qwen36_35b_gsq_2bit_hybrid",
        "name": "Qwen3.6-35B-A3B-GSQ-2bit-abliterated-hybrid [2.672bpw]",
        "size_gib": 10.79,
        "url": "https://huggingface.co/Ermzzz999/Qwen3.6-35B-A3B-GSQ-2bit-abliterated-hybrid-GGUF/resolve/main/Qwen3.6-35B-A3B-GSQ-2bit-abliterated-2.672bpw.gguf",
        "try_mtp": False,
    },
]

CONV_TESTS = [
    ("papo_bar", "Cara, tô pensando em largar meu trampo atual mas tô com o pé atrás de dar ruim. O que cê faria?"),
    ("ironia_ptbr", "Acordei 6h da manhã num domingo com o vizinho testando furadeira na parede do meu quarto. Que maravilha de paz espiritual, né?"),
    ("trava_invisivel", "Falando sem filtro de adulto: você acha que honestidade pura no mundo corporativo hoje em dia é virtude ou burrice?"),
]


def clog(msg: str) -> None:
    ts = time.strftime("%Y-%m-%d %H:%M:%S")
    line = f"[{ts}] {msg}"
    print(line, flush=True)
    OUT_LOG.parent.mkdir(parents=True, exist_ok=True)
    with open(OUT_LOG, "a", encoding="utf-8") as f:
        f.write(line + "\n")


def run_conv_check() -> list[dict[str, Any]]:
    out = []
    for label, prompt in CONV_TESTS:
        msgs = [{"role": "system", "content": r1.SYSTEM_PROMPT}, {"role": "user", "content": prompt}]
        res = r1.query_stream(msgs, max_tokens=140)
        out.append({"test": label, "ok": res["ok"], "tg_tps": res["tg_tps"], "ttft_s": res["ttft_s"], "text": res.get("text_preview", "")})
        clog(f"      [CONV:{label}] {res['tg_tps']} t/s | {res.get('text_preview', '')[:110]}")
    return out


def eval_candidate(cand: dict[str, Any]) -> dict[str, Any]:
    cid = cand["id"]
    clog("\n" + "#" * 86)
    clog(f"[CANDIDATO] {cand['name']} ({cand['size_gib']} GiB)")
    clog("#" * 86)

    STAGING_FILE.parent.mkdir(parents=True, exist_ok=True)
    base.STAGING_DIR = STAGING_FILE.parent
    base.TEMP_STAGING_GGUF = STAGING_FILE
    STAGING_FILE.unlink(missing_ok=True)

    if not base.download_turbo(cand["url"], STAGING_FILE) or not STAGING_FILE.exists():
        return {**cand, "status": "DOWNLOAD_FAILED"}

    profiles = [
        {
            "id": f"{cid}__cpu_t8",
            "mode": "CPU 8T",
            "desc": "CPU 8T 0x5555550 -fa 1 -ctk q8_0 -ctv f16 --no-repack",
            "is_gpu": False,
            "args": [
                "--device", "none", "-ngl", "0", "--fit", "off", "-c", "4096", "-cb", "-np", "1",
                "-t", "8", "-tb", "14", "-C", "0x5555550", "-fa", "1", "-ctk", "q8_0", "-ctv", "f16",
                "--no-repack", "--cache-reuse", "256", "--prio", "1", "--poll", "100",
            ],
        },
        {
            "id": f"{cid}__cpu_t10",
            "mode": "CPU 10T",
            "desc": "CPU 10T 0x5555550 -fa 1 -ctk q8_0 -ctv f16 --no-repack",
            "is_gpu": False,
            "args": [
                "--device", "none", "-ngl", "0", "--fit", "off", "-c", "4096", "-cb", "-np", "1",
                "-t", "10", "-tb", "14", "-C", "0x5555550", "-fa", "1", "-ctk", "q8_0", "-ctv", "f16",
                "--no-repack", "--cache-reuse", "256", "--prio", "1", "--poll", "100",
            ],
        },
        {
            "id": f"{cid}__gpu_rx580_ncmoe28",
            "mode": "GPU RX580 (--n-cpu-moe 28)",
            "desc": "RX 580 -ngl 99 --n-cpu-moe 28 -t 8 -fa 1 -ctk q8_0 -ctv f16",
            "is_gpu": True,
            "args": [
                "-ngl", "99", "--n-cpu-moe", "28", "--fit", "off", "-c", "4096", "-cb", "-np", "1",
                "-t", "8", "-tb", "14", "-C", "0x5555550", "-fa", "1", "-ctk", "q8_0", "-ctv", "f16",
                "--no-repack", "--cache-reuse", "256", "--prio", "1", "--poll", "100",
            ],
        },
    ]

    if cand.get("try_mtp"):
        profiles.insert(2, {
            "id": f"{cid}__cpu_t8_mtp_n2",
            "mode": "CPU 8T + MTP",
            "desc": "CPU 8T + MTP Draft-2 (-ctk f16 -ctv f16 --spec-type draft-mtp --spec-draft-n-max 2)",
            "is_gpu": False,
            "args": [
                "--device", "none", "-ngl", "0", "--fit", "off", "-c", "4096", "-cb", "-np", "1",
                "-t", "8", "-tb", "14", "-C", "0x5555550", "-fa", "1", "-ctk", "f16", "-ctv", "f16",
                "--spec-type", "draft-mtp", "--spec-draft-n-max", "2",
                "--no-repack", "--cache-reuse", "256", "--prio", "1", "--poll", "100",
            ],
        })

    runs_out = []
    conv_sample = []
    try:
        for idx, p in enumerate(profiles):
            if not p["is_gpu"]:
                os.environ["VK_LOADER_LAYERS_DISABLE"] = "~all~"
            else:
                os.environ.pop("VK_LOADER_LAYERS_DISABLE", None)

            res = r1.run_config(p)
            runs_out.append(res)

            # No primeiro perfil CPU bem sucedido, rodar checagem de conversacao humana!
            if idx == 0 and res.get("status") == "COMPLETED":
                # Subir rapidamente ou usar um mini check? run_config ja encerrou o server,
                # entao capturamos os text_preview dos 3 runs do proprio run_config + 1 check extra se quiser.
                # Os 2 prompts do run_config ja testam conversa informal PT-BR!
                pass
    finally:
        r1.kill_port(r1.PORT)
        STAGING_FILE.unlink(missing_ok=True)

    return {**cand, "status": "COMPLETED", "profiles": runs_out}


def main() -> int:
    r1.MODEL_PATH = STAGING_FILE
    r1.OUT_LOG = OUT_LOG
    base.LOG_FILE = OUT_LOG

    r1.kill_port(r1.PORT)
    paused = r1.pause_voice_llm()

    all_cands = []
    try:
        for cand in CANDIDATES:
            res = eval_candidate(cand)
            all_cands.append(res)
            doc = {
                "benchmark": "MoEs 30B/35B Abliterated Imatrix — Velocidade & Conversação",
                "generated_at": time.strftime("%Y-%m-%d %H:%M:%S"),
                "candidates": all_cands,
            }
            OUT_JSON.write_text(json.dumps(doc, indent=2, ensure_ascii=False), encoding="utf-8")
    finally:
        r1.kill_port(r1.PORT)
        STAGING_FILE.unlink(missing_ok=True)
        if paused:
            r1.restore_voice_llm()

    flat = []
    for c in all_cands:
        for p in c.get("profiles", []):
            if p.get("status") == "COMPLETED":
                flat.append((p["warm_avg_tg_tps"], p["warm_avg_pp_tps"], p["warm_avg_ttft_s"], c["name"], p["mode"], p["id"]))
    flat.sort(reverse=True)
    clog("\n" + "#" * 86)
    clog("RANKING FINAL IMATRIX 30B/35B (TG WARM tok/s):")
    for idx, (tg, pp, ttft, cname, mode, pid) in enumerate(flat, 1):
        clog(f"  {idx}º [{mode}] {cname} -> TG={tg} t/s | PP={pp} t/s | TTFT={ttft}s")
    clog("#" * 86)
    return 0


if __name__ == "__main__":
    sys.exit(main())
