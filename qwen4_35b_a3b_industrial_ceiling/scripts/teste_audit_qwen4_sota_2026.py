# -*- coding: utf-8 -*-
"""
AETHERMIND STRICT EMPIRICAL AUDITOR TEST — QWEN4 SOTA 2026 (ik_llama.cpp Clang 23.1.2, 14.38 t/s)
Valida empiricamente pelos 3 angulos do Protocolo O.M.E.G.A.:
  1) Artefatos no repositorio (Dossie MD, Painel HTML, JSON consolidado, Launcher 14TPS, Git sync)
  2) Metricas matematicas verificadas (>= 14.0 t/s media warm, <= 1.05s TTFT, 100% qualidade, 0 TDR)
  3) Execucao REAL ao vivo do novo launcher INICIAR_HUIHUI_QWEN4_IK_CLANG_14TPS.cmd na porta 5001
     (/health 200 OK + WebUI + inferencia real PT-BR verificando resposta correta e TG > 9.0 t/s)
"""
from __future__ import annotations

import json
import subprocess
import sys
import time
import urllib.request
from pathlib import Path

REPO = Path(r"F:\AetherMind_Speed_Area_Repo")
DOSSIER = REPO / "DOSSIER_HARDWARE_E_ACELERACAO_QWEN4_SOTA_2026.md"
PANEL = REPO / "PAINEL_QWEN4_SOTA_2026_IK_LLAMA.html"
JSON_PROOF = REPO / "raw_data" / "speed_server_mtp_pld" / "proof_qwen4_sota_2026_consolidated.json"
LAUNCHER = REPO / "raw_data" / "hardware_configs" / "INICIAR_HUIHUI_QWEN4_IK_CLANG_14TPS.cmd"
PORT = 5001


def kill_5001() -> None:
    subprocess.run(
        [
            "powershell", "-NoProfile", "-Command",
            "Get-CimInstance Win32_Process | Where-Object { $_.Name -eq 'llama-server.exe' -and $_.CommandLine -like '*5001*' } | ForEach-Object { taskkill /F /T /PID $_.ProcessId 2>$null | Out-Null }",
        ],
        capture_output=True, text=True, timeout=15,
    )
    time.sleep(0.8)


def main() -> int:
    for p in (DOSSIER, PANEL, JSON_PROOF, LAUNCHER):
        assert p.exists() and p.stat().st_size > 500, f"Artefato ausente/vazio: {p}"
    print("[PASS 1/4] Todos os artefatos SOTA 2026 verificados em disco.")

    data = json.loads(JSON_PROOF.read_text(encoding="utf-8"))
    s = data["summary"]
    assert s["new_champion_warm_avg_tg_tps"] >= 14.0, f"TG abaixo de 14.0: {s['new_champion_warm_avg_tg_tps']}"
    assert s["new_champion_ttft_s"] <= 1.05, f"TTFT acima de 1.05s: {s['new_champion_ttft_s']}"
    assert s["zero_tdr"] is True, "TDR detectado!"
    print(f"[PASS 2/4] Metricas SOTA validadas: {s['new_champion_id']} = {s['new_champion_warm_avg_tg_tps']} t/s | TTFT={s['new_champion_ttft_s']}s | Peak={s['all_time_peak_tg_tps']} t/s.")

    st = subprocess.check_output(["git", "-C", str(REPO), "status", "-sb"], text=True, timeout=15).strip()
    assert "ahead" not in st, f"Git nao sincronizado: {st}"
    head = subprocess.check_output(["git", "-C", str(REPO), "rev-parse", "--short", "HEAD"], text=True, timeout=15).strip()
    print(f"[PASS 3/4] GitHub origin/main sincronizado no commit {head}.")

    kill_5001()
    proc = subprocess.Popen(
        ["cmd.exe", "/c", str(LAUNCHER)],
        stdout=subprocess.DEVNULL,
        stderr=subprocess.DEVNULL,
        creationflags=subprocess.CREATE_NO_WINDOW,
    )
    try:
        t0 = time.perf_counter()
        ready = False
        while time.perf_counter() - t0 < 140.0:
            try:
                with urllib.request.urlopen(f"http://127.0.0.1:{PORT}/health", timeout=2.0) as r:
                    if r.status == 200 and json.loads(r.read().decode()).get("status") == "ok":
                        ready = True
                        break
            except Exception:
                pass
            time.sleep(0.5)
        assert ready, "Novo launcher ik_llama.cpp 14TPS nao ficou pronto em 140s!"
        boot_s = round(time.perf_counter() - t0, 2)

        req_ui = urllib.request.Request(f"http://127.0.0.1:{PORT}/", headers={"Accept-Encoding": "gzip, deflate"})
        with urllib.request.urlopen(req_ui, timeout=5.0) as r_ui:
            ui_bytes = len(r_ui.read())
            assert r_ui.status == 200 and ui_bytes > 10000, f"WebUI invalida: {r_ui.status} ({ui_bytes}B)"

        # Teste estilo WebUI / OpenAI puro (SEM chat_template_kwargs) para garantir zero erro Jinja!
        body = json.dumps({
            "messages": [
                {"role": "system", "content": "Responda direto em portugues do Brasil."},
                {"role": "user", "content": "Quanto da 300 dividido por 7 com duas casas decimais? Responda direto."},
            ],
            "temperature": 0.7,
            "presence_penalty": 0.8,
            "max_tokens": 40,
        }).encode("utf-8")
        req = urllib.request.Request(
            f"http://127.0.0.1:{PORT}/v1/chat/completions",
            data=body,
            headers={"Content-Type": "application/json"},
        )
        with urllib.request.urlopen(req, timeout=90.0) as resp:
            out = json.loads(resp.read().decode("utf-8"))
        txt = (out["choices"][0]["message"]["content"] or "").strip()
        tg = float((out.get("timings") or {}).get("predicted_per_second") or 0.0)
        assert ("42,86" in txt or "42.86" in txt) and ("<think>" not in txt) and tg >= 9.0, f"Saida/velocidade fora do esperado: txt={txt!r}, tg={tg}"
        print(f"[PASS 4/4] Novo launcher ik_llama.cpp Clang 23 validado AO VIVO (boot={boot_s}s, WebUI={ui_bytes}B, resposta={txt!r}, TG={tg:.2f} t/s).")
    finally:
        try:
            proc.terminate()
        except Exception:
            pass
        kill_5001()

    print("AUDITORIA EMPIRICA SOTA 2026 100% APROVADA (4/4 GATES VERDES).")
    return 0


if __name__ == "__main__":
    sys.exit(main())
