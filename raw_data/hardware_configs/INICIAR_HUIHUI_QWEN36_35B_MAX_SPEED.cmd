@echo off
chcp 65001 >nul
title [AetherMind] Huihui-Qwen3.6-35B-A3B-abliterated (i1-IQ3_M) - MAX SPEED (6.99 - 7.18 t/s)
color 0A

echo ======================================================================
echo    AETHERMIND - HUIHUI QWEN 3.6 35B MoE (PERFIL MAX SPEED CPU)
echo    VELOCIDADE EMPIRICA: 6.99 t/s (pico 7.18 t/s) | PP: 25.6 t/s
echo    CONFIG: -t 8 -tb 14 -C 0x5555550 -fa 1 -ctk q8_0 -ctv f16 --no-repack
echo ======================================================================
echo.

"F:\AetherMind_LLM\bin\llama-server.exe" ^
  -m "%~1" ^
  --device none -ngl 0 --fit off ^
  --host 127.0.0.1 --port 8080 ^
  -c 4096 -cb -np 1 ^
  -t 8 -tb 14 -C 0x5555550 ^
  -fa 1 -ctk q8_0 -ctv f16 ^
  --no-repack --cache-reuse 256 ^
  --prio 1 --poll 100
