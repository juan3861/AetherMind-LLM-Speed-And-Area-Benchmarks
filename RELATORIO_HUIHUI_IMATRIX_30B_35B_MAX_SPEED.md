# RELATÓRIO EMPÍRICO — MoEs 30B/35B Abliterated em Imatrix (Meta 10–15 t/s + Conversação Humana)

> **Hardware:** Intel Xeon E5-2697 v3 (14C/28T AVX2) + 31.84 GiB DDR4 Quad-Channel + AMD Radeon RX 580 8GB (Vulkan)  
> **Segurança:** Zero travamentos / Zero tela preta (`display_4101_count = 0`, `wer_141_count = 0` em 100% dos runs)

## 1. Campeão Absoluto (14,59 t/s Média / 14,84 t/s Pico)

- 🥇 **`Huihui-Qwen3-30B-A3B-Instruct-2507-abliterated [i1-Q2_K]` (`10.49 GiB`)**
  - **Velocidade CPU (`-t 8`):** **`14.59 t/s` TG** (pico **`14.84 t/s`**) | **`51.58 t/s` PP** | **TTFT `1.598s`** | Boot **`4.59s`**
  - **Conversação PT-BR:** Natural, direta, sem censura (`abliterated`), sem `<think>` lento e sem degradação de vocabulário graças ao **Imatrix (`i1-Q2_K`)**.
  - **URL HuggingFace:** `https://huggingface.co/mradermacher/Huihui-Qwen3-30B-A3B-Instruct-2507-abliterated-i1-GGUF/resolve/main/Huihui-Qwen3-30B-A3B-Instruct-2507-abliterated.i1-Q2_K.gguf`

## 2. Ranking Completo (CPU & RX 580 Vulkan)

| Rank | Modelo & Quantização | Tam | Modo | TG Warm (t/s) | PP Warm (t/s) | TTFT Warm | TDR |
| :---: | :--- | :---: | :--- | :---: | :---: | :---: | :---: |
| 1º | **Huihui-Qwen3-30B-A3B-Instruct-2507-abliterated [i1-Q2_K]** | 10.49 GiB | CPU 8T | **14.59** | 51.58 | 1.598s | 0/0 |
| 2º | **Huihui-Qwen3-30B-A3B-Instruct-2507-abliterated [i1-Q2_K]** | 10.49 GiB | CPU 10T | **14.04** | 51.27 | 1.609s | 0/0 |
| 3º | **Huihui-Qwen3.6-35B-A3B-Claude-4.7-Opus-abliterated-APEX [I-Mini]** | 12.92 GiB | CPU 10T | **10.06** | 39.21 | 1.867s | 0/0 |
| 4º | **Qwen3.6-35B-A3B-GSQ-2bit-abliterated-hybrid [2.672bpw]** | 10.79 GiB | CPU 10T | **9.84** | 43.70 | 1.676s | 0/0 |
| 5º | **Huihui-Qwen3.6-35B-A3B-Claude-4.7-Opus-abliterated-APEX [I-Mini]** | 12.92 GiB | CPU 8T | **9.80** | 40.29 | 1.832s | 0/0 |
| 6º | **Qwen3.6-35B-A3B-GSQ-2bit-abliterated-hybrid [2.672bpw]** | 10.79 GiB | CPU 8T | **9.65** | 44.26 | 1.652s | 0/0 |
| 7º | **Huihui-Qwen3-30B-A3B-Instruct-2507-abliterated [i1-IQ3_XXS]** | 11.04 GiB | CPU 10T | **9.32** | 38.84 | 2.115s | 0/0 |
| 8º | **Huihui-Qwen3-30B-A3B-Instruct-2507-abliterated [i1-IQ3_XXS]** | 11.04 GiB | CPU 8T | **9.15** | 40.08 | 2.066s | 0/0 |
| 9º | **Qwen3.6-35B-A3B-GSQ-2bit-abliterated-hybrid [2.672bpw]** | 10.79 GiB | GPU RX580 (--n-cpu-moe 28) | **7.47** | 14.14 | 5.105s | 0/0 |
| 10º | **Huihui-Qwen3.6-35B-A3B-Claude-4.7-Opus-abliterated-APEX [I-Mini]** | 12.92 GiB | CPU 8T + MTP | **7.40** | 35.92 | 2.038s | 0/0 |
| 11º | **Huihui-Qwen3-30B-A3B-Instruct-2507-abliterated [i1-Q2_K]** | 10.49 GiB | GPU RX580 (--n-cpu-moe 28) | **7.00** | 23.84 | 3.439s | 0/0 |
| 12º | **Huihui-Qwen3.6-35B-A3B-Claude-4.7-Opus-abliterated-APEX [I-Mini]** | 12.92 GiB | GPU RX580 (--n-cpu-moe 28) | **6.50** | 12.17 | 5.925s | 0/0 |
| 13º | **Huihui-Qwen3-30B-A3B-Instruct-2507-abliterated [i1-IQ3_XXS]** | 11.04 GiB | GPU RX580 (--n-cpu-moe 28) | **6.19** | 24.12 | 3.399s | 0/0 |