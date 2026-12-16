@echo off
REM ============================================================================
REM AETHERMIND — LAUNCHER CAMPEAO ABSOLUTO ROUND 6 (CIRURGIA NUCLEAR DE SILICIO)
REM Modelo: Huihui-Qwen4-35B-A3B-abliterated.i1-Q2_K-HC_Q6_0_R4.gguf (23.416 GiB)
REM Motor:  ik_llama.cpp 7b101f5 Clang 23.1.2 ThinLTO + Windows Hardware Large Pages
REM ============================================================================
set PATH=F:\tools\ik_llama_clang_lto_build\bin;F:\tools\llvm-mingw-20260922-ucrt-x86_64\bin;%PATH%

start "" /abovenormal /b /wait "F:\tools\ik_llama_clang_lto_build\bin\llama-server.exe" ^
  -m "F:\data\models\qwen4\Huihui-Qwen4-35B-A3B-abliterated.i1-Q2_K-HC_Q6_0_R4.gguf" ^
  --host 127.0.0.1 --port 5001 ^
  -t 12 -tb 20 -cm 0x5555550 ^
  -c 4096 -cb -np 1 -b 512 -ub 256 --cache-ram 0 ^
  --jinja --reasoning off --reasoning-budget 0 ^
  --temp 0.6 --top-p 0.85 --min-p 0.08 --presence-penalty 0.6 ^
  -dple -rtr -mqkv -muge -ger ^
  -fa on -ctk q8_0 -ctv q8_0 -ictk q8_0
