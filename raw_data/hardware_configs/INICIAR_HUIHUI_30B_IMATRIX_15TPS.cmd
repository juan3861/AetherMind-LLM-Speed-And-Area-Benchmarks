@echo off
chcp 65001 >nul
title [AetherMind] Huihui-Qwen3-30B-A3B-Instruct-2507-abliterated [i1-Q2_K] - 14.59 t/s
color 0A

echo ======================================================================
echo    AETHERMIND - HUIHUI 30B-A3B INSTRUCT-2507 ABLITERATED (i1-Q2_K)
echo    VELOCIDADE EMPIRICA: 14.59 t/s (pico 14.84 t/s) | PP: 51.58 t/s
echo    TTFT: 1.60s | ZERO TELA PRETA | PORTUGUES NATURAL
echo ======================================================================
echo.

set VK_LOADER_LAYERS_DISABLE=~all~

"F:\AetherMind_LLM\bin\llama-server.exe" ^
  -m "%~1" ^
  --device none -ngl 0 --fit off ^
  --host 127.0.0.1 --port 8080 ^
  -c 4096 -cb -np 1 ^
  -t 8 -tb 14 -C 0x5555550 ^
  -fa 1 -ctk q8_0 -ctv f16 ^
  --no-repack --cache-reuse 256 ^
  --prio 1 --poll 100
