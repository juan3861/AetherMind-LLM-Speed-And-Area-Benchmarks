@echo off
REM ============================================================================
REM AETHERMIND — LAUNCHER CAMPEAO ABSOLUTO SOTA 2026 (14.38 t/s | TTFT 0.991s!)
REM Modelo: Huihui-Qwen4-35B-A3B-abliterated [i1-Q2_K] (23.824 GiB, 8/8 Experts)
REM Motor:  ik_llama.cpp (commit 20a6c52) compilado nativamente em Clang 23.1.2
REM         (-march=native Haswell-EP AVX2+FMA+IQK, -DGGML_OPENMP=OFF)
REM Perfil: T02_v01_12t_mask550_nomtp
REM         14.38 t/s Media Warm | 14.00 t/s Chat PT-BR | 13.51 t/s Live-Chat
REM         85.01 t/s Prefill | 0.991s TTFT | 16.30 t/s Pico | Zero TDR / Zero Loop
REM ============================================================================
set PATH=F:\tools\ik_llama_clang_build\bin;F:\tools\llvm-mingw-20260922-ucrt-x86_64\bin;%PATH%

start "" /abovenormal /b /wait "F:\tools\ik_llama_clang_build\bin\llama-server.exe" ^
  -m "F:\data\models\qwen4\Huihui-Qwen4-35B-A3B-abliterated.i1-Q2_K.gguf" ^
  --host 127.0.0.1 --port 5001 ^
  -t 12 -tb 20 -cm 0x5555550 ^
  -c 4096 -cb -np 1 -b 512 -ub 256 --cache-ram 0 ^
  --jinja --reasoning off --reasoning-budget 0 ^
  --temp 0.6 --top-p 0.85 --min-p 0.08 --presence-penalty 0.6 ^
  -dple -rtr -mqkv -muge -rcache ^
  -fa on -ctk q4_0 -ctv q4_0 -ictk q8_0
