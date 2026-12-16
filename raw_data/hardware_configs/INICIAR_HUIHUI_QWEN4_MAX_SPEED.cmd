@echo off
REM ============================================================================
REM AETHERMIND — LAUNCHER CAMPEAO HUIHUI-QWEN4-35B-A3B-ABLITERATED [i1-Q2_K]
REM Perfil Campeao Chat (temp=0.7): R2_B_builtin_mtp_n2_prob_pmin50_10t
REM Configuracao: CPU 10T Strict (0x5555500) + MTP Embutido (n=2, probabilistic, p-min=0.50)
REM Velocidade Provada: 7.76 t/s Warm Avg | 11.38 t/s Pico
REM Hardware: Intel Xeon E5-2697 v3 (14C/28T AVX2) + 32GB DDR4 + RX 580 8GB
REM ============================================================================
set VK_LOADER_LAYERS_DISABLE=~all~

"F:\tools\lc_latest\llama-server.exe" ^
  -m "F:\data\models\qwen4\Huihui-Qwen4-35B-A3B-abliterated.i1-Q2_K.gguf" ^
  --host 127.0.0.1 --port 5001 ^
  --device none -ngl 0 --fit off -c 4096 -cb -np 1 -t 10 -tb 20 -C 0x5555500 --cpu-strict 1 -lzm on -fa on -ctk q4_0 -ctv q4_0 --spec-type draft-mtp --spec-draft-n-max 2 --spec-draft-sampling probabilistic --spec-draft-p-min 0.50 --no-repack --cache-reuse 256 --prio 2 --poll 100
