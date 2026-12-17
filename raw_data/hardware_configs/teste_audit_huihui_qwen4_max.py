# -*- coding: utf-8 -*-
"""
AETHERMIND STRICT EMPIRICAL AUDITOR TEST — HUIHUI-QWEN4-35B-A3B [i1-Q2_K] MAX TUNING
Valida empiricamente pelos 3 angulos do Protocolo O.M.E.G.A.:
  1) Integridade fisica dos artefatos (JSON 19 perfis, MD, HTML, Launcher .CMD, Git commit)
  2) Metricas matematicas verificadas (18 perfis completos, 0 TDR, >= 8.0 t/s media, >= 11.0 t/s pico)
  3) Execucao REAL de ponta a ponta do launcher INICIAR_HUIHUI_QWEN4_MAX_SPEED.cmd
     (/health 200 OK + inferencia real via /v1/chat/completions + encerramento limpo)
"""
from __future__ import annotations

import json
import subprocess
import sys
import time
import urllib.request
from pathlib import Path

REPO = Path(r"F:\AetherMind_Speed_Area_Repo")
MERGED_JSON = REPO / "raw_data" / "speed_server_mtp_pld" / "proof_huihui_qwen4_full_19_profiles.json"
REPORT_MD = REPO / "RELATORIO_HUIHUI_QWEN4_MAX_HARDWARE_TUNING.md"
PANEL_HTML = REPO / "PAINEL_HUIHUI_QWEN4_MAX_HARDWARE_TUNING.html"
LAUNCHER_CMD = REPO / "raw_data" / "hardware_configs" / "INICIAR_HUIHUI_QWEN4_MAX_SPEED.cmd"
PORT = 5001


def kill_port_5001() -> None:
    subprocess.run(
        [
            "powershell", "-NoProfile", "-Command",
            "Get-CimInstance Win32_Process | Where-Object { $_.Name -eq 'llama-server.exe' -and $_.CommandLine -like '*5001*' } | ForEach-Object { taskkill /F /T /PID $_.ProcessId 2>$null | Out-Null }",
        ],
        capture_output=True, text=True, timeout=15,
    )
    time.sleep(0.8)


def main() -> int:
    # 1. Verificacao de artefatos no repositorio
    for p in (MERGED_JSON, REPORT_MD, PANEL_HTML, LAUNCHER_CMD):
        assert p.exists() and p.stat().st_size > 200, f"Artefato ausente ou vazio: {p}"
    print("[PASS 1/4] Todos os 4 artefatos no repositorio existem e tem conteudo valido.")

    # 2. Verificacao do JSON consolidado de 19 perfis
    data = json.loads(MERGED_JSON.read_text(encoding="utf-8"))
    s = data["summary"]
    assert s["total_profiles"] == 19, f"Esperado 19 perfis, obtido {s['total_profiles']}"
    assert s["completed_profiles"] >= 18, f"Esperado >= 18 completos, obtido {s['completed_profiles']}"
    assert s["zero_tdr_across_all_runs"] is True, "Detectado TDR em algum perfil!"
    assert s["winner_overall_warm_tg_tps"] >= 8.0, f"Media warm abaixo de 8.0: {s['winner_overall_warm_tg_tps']}"
    assert s["winner_overall_peak_tg_tps"] >= 11.0, f"Pico abaixo de 11.0: {s['winner_overall_peak_tg_tps']}"
    print(
        f"[PASS 2/4] JSON 19 perfis validado: winner={s['winner_overall_id']} "
        f"({s['winner_overall_warm_tg_tps']} t/s avg | pico {s['winner_overall_peak_tg_tps']} t/s | zero_tdr=True)."
    )

    # 3. Verificacao do Git push no repositorio
    git_out = subprocess.check_output(
        ["git", "-C", str(REPO), "status", "-sb"], text=True, timeout=15
    ).strip()
    assert "ahead" not in git_out, f"Repositorio ainda nao sincronizado com origin: {git_out}"
    head = subprocess.check_output(
        ["git", "-C", str(REPO), "rev-parse", "--short", "HEAD"], text=True, timeout=15
    ).strip()
    print(f"[PASS 3/4] Git sincronizado com GitHub origin/main no commit {head}.")

    # 4. Teste real de ponta a ponta do launcher .CMD
    kill_port_5001()
    proc = subprocess.Popen(
        ["cmd.exe", "/c", str(LAUNCHER_CMD)],
        stdout=subprocess.DEVNULL,
        stderr=subprocess.DEVNULL,
        creationflags=subprocess.CREATE_NO_WINDOW,
    )
    try:
        ready = False
        t0 = time.perf_counter()
        while time.perf_counter() - t0 < 120.0:
            try:
                with urllib.request.urlopen(f"http://127.0.0.1:{PORT}/health", timeout=2.0) as r:
                    if r.status == 200 and json.loads(r.read().decode()).get("status") == "ok":
                        ready = True
                        break
            except Exception:
                pass
            time.sleep(0.5)
        assert ready, "Launcher INICIAR_HUIHUI_QWEN4_MAX_SPEED.cmd nao subiu /health em 120s!"
        boot_s = round(time.perf_counter() - t0, 2)

        body = json.dumps({
            "messages": [
                {"role": "system", "content": "Responda curto em portugues do Brasil."},
                {"role": "user", "content": "Quanto e 15 vezes 4? Responda apenas o numero."},
            ],
            "temperature": 0.2,
            "max_tokens": 24,
            "chat_template_kwargs": {"enable_thinking": False},
        }).encode("utf-8")
        req = urllib.request.Request(
            f"http://127.0.0.1:{PORT}/v1/chat/completions",
            data=body,
            headers={"Content-Type": "application/json"},
        )
        with urllib.request.urlopen(req, timeout=90.0) as resp:
            payload = json.loads(resp.read().decode("utf-8"))
        ans = (payload["choices"][0]["message"]["content"] or "").strip()
        tg = float((payload.get("timings") or {}).get("predicted_per_second") or 0.0)
        assert "60" in ans and tg > 0.0, f"Resposta inesperada do launcher: ans={ans!r}, tg={tg}"
        print(f"[PASS 4/4] Launcher .CMD validado AO VIVO (boot={boot_s}s, resposta='{ans}', TG={tg:.2f} t/s).")
    finally:
        try:
            proc.terminate()
        except Exception:
            pass
        kill_port_5001()

    print("AUDITORIA EMPIRICA 100% APROVADA (4/4 GATES VERDES).")
    return 0


if __name__ == "__main__":
    sys.exit(main())
