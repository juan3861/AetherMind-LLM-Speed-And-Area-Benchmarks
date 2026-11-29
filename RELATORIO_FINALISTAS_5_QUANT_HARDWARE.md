# 🏆 AetherMind — Dossiê dos 5 Finalistas: Quantizações & Tuning Hardware (CPU AVX2 vs GPU RX 580 Vulkan)

**Data:** `2026-11-29 17:02:28` | **Motor Otimizado:** `F:\AetherMind_LLM\bin\llama-server.exe` (`build 12420`) vs Baseline `KoboldCPP v1.125.1`

---

## 1. Teste A/B Hardware & Engine — `Fiendish_LLAMA_3B` (`i1-Q4_K_M`, 2.09 GiB)

| Perfil | Boot | TTFT | TG (t/s) | Total /100 | Qual. /70 | Veloc. /30 | TDR (4101 / 141 / WDG) |
| :--- | :---: | :---: | :---: | :---: | :---: | :---: | :---: |
| `kobold_v5_baseline` | 12.78s | 1.44s | **13.91** | **94.3** | 70.0 | 24.3 | 0 / 0 / 0 |
| `cpu_opt_12c_f16` | 2.29s | 1.1s | **14.39** | **86.5** | 60.8 | 25.7 | 0 / 0 / 0 |
| `cpu_opt_7c_q8k_f16v` | 2.28s | 1.27s | **13.82** | **90.0** | 65.2 | 24.8 | 0 / 0 / 0 |
| `gpu_vulkan_rx580` | 7.3s | 0.45s | **33.06** | **96.0** | 66.0 | 30.0 | 0 / 0 / 0 |

---

## 2. Placar Completo — 5 Finalistas × Quantizações × CPU/GPU (24 Execuções)

| Rank | Finalista | Quant | Tam. | Perfil | Total /100 | Qual. /70 | Veloc. /30 | TTFT | TG (t/s) | Recall | Math42 | TDR |
| :---: | :--- | :---: | :---: | :---: | :---: | :---: | :---: | :---: | :---: | :---: | :---: | :---: |
| #1 | **`5. Human-Like-Qwen2.5-1.5B-Instruct`** | `Q8_0` | 1.53 GiB | `gpu_vulkan` | **100.0** | 70.0 | 30.0 | 0.24s | **36.4** | 4/4 | SIM | 0/0/0 |
| #2 | **`2. Gemma4-E2B-Neon-Veil-RP-v2`** | `Q4_K_M (v2)` | 3.19 GiB | `gpu_vulkan` | **99.2** | 70.0 | 29.2 | 0.63s | **18.6** | 4/4 | SIM | 0/0/0 |
| #3 | **`1. Nano_Imp_1B`** | `Q8_0` | 1.49 GiB | `cpu_7c` | **98.2** | 68.2 | 30.0 | 0.57s | **24.61** | 3/4 | SIM | 0/0/0 |
| #4 | **`5. Human-Like-Qwen2.5-1.5B-Instruct`** | `F16` | 2.88 GiB | `gpu_vulkan` | **97.8** | 67.8 | 30.0 | 0.24s | **27.29** | 4/4 | SIM | 0/0/0 |
| #5 | **`1. Nano_Imp_1B`** | `i1-Q6_K` | 1.15 GiB | `gpu_vulkan` | **96.0** | 66.0 | 30.0 | 0.19s | **53.9** | 4/4 | NÃO | 0/0/0 |
| #6 | **`5. Human-Like-Qwen2.5-1.5B-Instruct`** | `i1-Q6_K` | 1.19 GiB | `gpu_vulkan` | **96.0** | 66.0 | 30.0 | 0.28s | **34.77** | 4/4 | NÃO | 0/0/0 |
| #7 | **`4. Gemma-3-1B-it-Human-Like`** | `Q4_K_M` | 0.75 GiB | `gpu_vulkan` | **94.2** | 64.2 | 30.0 | 0.37s | **30.5** | 3/4 | NÃO | 0/0/0 |
| #8 | **`1. Nano_Imp_1B`** | `Q8_0` | 1.49 GiB | `gpu_vulkan` | **93.3** | 63.3 | 30.0 | 0.17s | **53.46** | 4/4 | NÃO | 0/0/0 |
| #9 | **`3. Fiendish_LLAMA_3B`** | `i1-Q6_K` | 2.76 GiB | `gpu_vulkan` | **93.3** | 63.3 | 30.0 | 0.46s | **29.07** | 1/4 | SIM | 0/0/0 |
| #10 | **`3. Fiendish_LLAMA_3B`** | `i1-Q6_K` | 2.76 GiB | `cpu_12c` | **92.6** | 69.2 | 23.4 | 1.04s | **10.06** | 4/4 | SIM | 0/0/0 |
| #11 | **`2. Gemma4-E2B-Neon-Veil-RP-v2`** | `Q4_K_M (v2)` | 3.19 GiB | `cpu_12c` | **91.7** | 69.7 | 22.0 | 1.1s | **8.04** | 4/4 | SIM | 0/0/0 |
| #12 | **`3. Fiendish_LLAMA_3B`** | `i1-Q3_K_M` | 1.73 GiB | `cpu_12c` | **91.7** | 65.7 | 26.0 | 0.98s | **14.13** | 4/4 | NÃO | 0/0/0 |
| #13 | **`1. Nano_Imp_1B`** | `i1-Q4_K_M` | 0.89 GiB | `cpu_7c` | **91.5** | 61.5 | 30.0 | 0.43s | **27.38** | 3/4 | NÃO | 0/0/0 |
| #14 | **`1. Nano_Imp_1B`** | `i1-Q6_K` | 1.15 GiB | `cpu_7c` | **90.4** | 60.4 | 30.0 | 0.5s | **19.94** | 3/4 | NÃO | 0/1/0 |
| #15 | **`5. Human-Like-Qwen2.5-1.5B-Instruct`** | `F16` | 2.88 GiB | `cpu_12c` | **89.6** | 67.8 | 21.8 | 0.8s | **6.76** | 4/4 | SIM | 0/0/0 |
| #16 | **`3. Fiendish_LLAMA_3B`** | `i1-IQ4_XS` | 1.9 GiB | `cpu_12c` | **89.3** | 66.0 | 23.3 | 1.13s | **10.35** | 4/4 | NÃO | 0/0/0 |
| #17 | **`2. Gemma4-E2B-Neon-Veil-RP-v1`** | `Q5_K_M (v1)` | 3.38 GiB | `cpu_12c` | **89.1** | 70.0 | 19.1 | 1.23s | **5.57** | 4/4 | SIM | 0/0/0 |
| #18 | **`2. Gemma4-E2B-Neon-Veil-RP-v1`** | `Q8_0 (v1)` | 4.63 GiB | `cpu_12c` | **89.1** | 66.0 | 23.1 | 0.8s | **8.22** | 4/4 | NÃO | 0/0/0 |
| #19 | **`5. Human-Like-Qwen2.5-1.5B-Instruct`** | `i1-Q4_K_M` | 0.92 GiB | `cpu_7c` | **89.1** | 59.8 | 29.3 | 0.56s | **18.86** | 4/4 | NÃO | 0/0/0 |
| #20 | **`5. Human-Like-Qwen2.5-1.5B-Instruct`** | `i1-Q6_K` | 1.19 GiB | `cpu_7c` | **87.7** | 61.3 | 26.4 | 0.66s | **13.81** | 4/4 | SIM | 0/0/0 |
| #21 | **`5. Human-Like-Qwen2.5-1.5B-Instruct`** | `Q8_0` | 1.53 GiB | `cpu_7c` | **86.4** | 58.8 | 27.6 | 0.78s | **15.82** | 4/4 | SIM | 0/0/0 |
| #22 | **`1. Nano_Imp_1B`** | `F16` | 2.8 GiB | `cpu_12c` | **85.4** | 62.1 | 23.3 | 0.7s | **8.47** | 1/4 | SIM | 0/0/0 |
| #23 | **`1. Nano_Imp_1B`** | `F16` | 2.8 GiB | `gpu_vulkan` | **85.2** | 55.2 | 30.0 | 0.18s | **35.02** | 0/4 | NÃO | 0/0/0 |
| #24 | **`4. Gemma-3-1B-it-Human-Like`** | `Q4_K_M` | 0.75 GiB | `cpu_7c` | **83.8** | 54.6 | 29.2 | 1.03s | **23.9** | 3/4 | NÃO | 0/0/0 |