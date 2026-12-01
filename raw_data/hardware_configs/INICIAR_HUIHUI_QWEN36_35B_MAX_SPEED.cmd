@echo off
chcp 65001 >nul
title [AetherMind] Huihui-Qwen3.6-35B-A3B-abliterated-MTP [Q2_K] - 10.34 t/s (pico 12.11 t/s)
color 0A

echo ======================================================================
echo    AETHERMIND - HUIHUI QWEN 3.6 35B MoE (CAMPEAO MULTI-QUANT: 10.34 t/s)
echo    RECOMENDADO: Huihui-Qwen3.6-35B-A3B-abliterated-ggml-model-Q2_K.gguf
echo    CONFIG: -t 8 -tb 14 -C 0x5555550 -fa 1 -ctk q8_0 -ctv f16 --no-repack
echo    PP: 45.32 t/s | TTFT: 1.63s | ZERO TRAVAMENTO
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
