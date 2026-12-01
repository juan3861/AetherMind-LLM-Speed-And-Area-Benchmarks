# RELATÓRIO EMPÍRICO DE VELOCIDADE MÁXIMA — Huihui-Qwen3.6-35B-A3B-abliterated (Multi-Quantização + MTP + RX 580)

> **Hardware:** Intel Xeon E5-2697 v3 (14C/28T AVX2) + 31.84 GiB DDR4 Quad-Channel + AMD Radeon RX 580 8GB (Vulkan)  
> **Engine:** `llama-server.exe` (build `12420`) | **Segurança:** Zero TDR / Zero Tela Preta (`display_4101_count = 0`, `wer_141_count = 0` em 100% dos runs)

## 1. Veredito Executivo (10 a 12+ t/s Sem Travar)

- 🥇 **Maior Média Constante (CPU AVX2):** **`Huihui-Qwen3.6-35B-A3B-abliterated-MTP [Q2_K]`** (`huihui_mtp_q2k__cpu_t8_asym_norepack`) -> **`10.34 t/s` (TG)** | **`45.32 t/s` (PP)** | **TTFT `1.627s`** | Boot **`4.57s`**
- ⚡ **Pico Absoluto Registrado (MTP Draft-2):** **`12.11 t/s`** (`huihui_mtp_q2k__cpu_t8_mtp_n2_f16`)
- 🥈 **Melhor Equilíbrio 3-bit (`i1-IQ3_XXS`, 12.69 GiB):** **`8.40 t/s` TG** | `30.49 t/s` PP | `TTFT 2.383s` (`+20%` sobre `i1-IQ3_M`)
- 🎮 **Melhor GPU RX 580 (`--n-cpu-moe 28`):** **`6.75 t/s` TG** (`Huihui-Qwen3.6-35B-A3B-abliterated-MTP [Q2_K]`) | `13.06 t/s` PP | Zero TDR

---

## 2. Ranking Unificado (33 Configurações Testadas — CPU & GPU)

| Rank | Quantização | Perfil | Modo | TG Warm (t/s) | PP Warm (t/s) | TTFT Warm | TDR |
| :---: | :--- | :--- | :--- | :---: | :---: | :---: | :---: |
| 1º | Huihui-Qwen3.6-35B-A3B-abliterated-MTP [Q2_K] | `huihui_mtp_q2k__cpu_t8_asym_norepack` | CPU | **10.34** | 45.32 | 1.627s | 0/0 |
| 2º | Huihui-Qwen3.6-35B-A3B-abliterated-MTP [Q2_K] | `huihui_mtp_q2k__cpu_t8_mtp_n1_f16` | CPU + MTP | **10.11** | 36.52 | 2.024s | 0/0 |
| 3º | Huihui-Qwen3.6-35B-A3B-abliterated-MTP [Q2_K] | `huihui_mtp_q2k__cpu_t10_asym_norepack` | CPU | **10.00** | 42.05 | 1.748s | 0/0 |
| 4º | Huihui-Qwen3.6-35B-A3B-abliterated [i1-IQ2_M] | `mradermacher_i1_iq2m__cpu_t10_asym_norepack` | CPU | **9.56** | 36.00 | 2.027s | 0/0 |
| 5º | Huihui-Qwen3.6-35B-A3B-abliterated [i1-IQ2_M] | `mradermacher_i1_iq2m__cpu_t8_asym_norepack` | CPU | **9.05** | 35.19 | 2.071s | 0/0 |
| 6º | Huihui-Qwen3.6-35B-A3B-abliterated-MTP [Q2_K] | `huihui_mtp_q2k__cpu_t8_mtp_n2_f16` | CPU + MTP | **8.97** | 39.13 | 1.879s | 0/0 |
| 7º | Huihui-Qwen3.6-35B-A3B-abliterated [i1-IQ2_M] | `mradermacher_i1_iq2m__cpu_t8_repack` | CPU (REPACK) | **8.97** | 34.15 | 2.135s | 0/0 |
| 8º | Huihui-Qwen3.6-35B-A3B-abliterated [i1-IQ3_XXS] | `mradermacher_i1_iq3xxs__cpu_t10_asym_norepack` | CPU | **8.40** | 30.49 | 2.383s | 0/0 |
| 9º | Huihui-Qwen3.6-35B-A3B-abliterated [i1-IQ3_XXS] | `mradermacher_i1_iq3xxs__cpu_t8_asym_norepack` | CPU | **8.29** | 32.06 | 2.281s | 0/0 |
| 10º | Huihui-Qwen3.6-35B-A3B-abliterated-MTP [Q2_K] | `huihui_mtp_q2k__cpu_t10_mtp_n2_q8` | CPU + MTP | **7.15** | 36.00 | 2.043s | 0/0 |
| 11º | Huihui-Qwen3.6-35B-A3B-abliterated [i1-IQ3_M] (14.38 GiB) | `cpu_r2_t8_asym` | CPU | **6.99** | 25.60 | 2.832s | 0/0 |
| 12º | Huihui-Qwen3.6-35B-A3B-abliterated-MTP [Q2_K] | `huihui_mtp_q2k__gpu_rx580_ncmoe28_t8` | GPU RX580 (--n-cpu-moe 28) | **6.75** | 13.06 | 5.531s | 0/0 |
| 13º | Huihui-Qwen3.6-35B-A3B-abliterated [i1-IQ2_M] | `mradermacher_i1_iq2m__gpu_rx580_ncmoe28_t8` | GPU RX580 (--n-cpu-moe 28) | **6.68** | 12.54 | 5.748s | 0/0 |
| 14º | Huihui-Qwen3.6-35B-A3B-abliterated [i1-IQ3_M] (14.38 GiB) | `cpu_r2_t7_q8_q8` | CPU | **6.62** | 25.60 | 2.830s | 0/0 |
| 15º | Huihui-Qwen3.6-35B-A3B-abliterated [i1-IQ3_M] (14.38 GiB) | `cpu_r2_t7_mask5555555` | CPU | **6.57** | 27.60 | 2.630s | 0/0 |
| 16º | Huihui-Qwen3.6-35B-A3B-abliterated [i1-IQ3_XXS] | `mradermacher_i1_iq3xxs__gpu_rx580_ncmoe28_t8` | GPU RX580 (--n-cpu-moe 28) | **6.33** | 12.83 | 5.623s | 0/0 |
| 17º | Huihui-Qwen3.6-35B-A3B-abliterated [i1-IQ3_M] (14.38 GiB) | `cpu_r2_t6_asym` | CPU | **5.50** | 20.03 | 3.673s | 0/0 |
| 18º | Huihui-Qwen3.6-35B-A3B-abliterated [i1-IQ3_M] (14.38 GiB) | `cpu_4_t7_low_contention` | CPU | **5.16** | 18.84 | 3.929s | 0/0 |
| 19º | Huihui-Qwen3.6-35B-A3B-abliterated [i1-IQ3_M] (14.38 GiB) | `gpu_r2_moe_split_t7` | GPU+CPU (MoE Split) | **5.10** | 9.91 | 7.266s | 0/0 |
| 20º | Huihui-Qwen3.6-35B-A3B-abliterated [i1-IQ3_M] (14.38 GiB) | `cpu_3_t10_ub64_q8` | CPU | **5.08** | 9.84 | 7.399s | 0/0 |
| 21º | Huihui-Qwen3.6-35B-A3B-abliterated [i1-IQ3_M] (14.38 GiB) | `cpu_2_haswell_asym_kv` | CPU | **4.96** | 9.86 | 7.986s | 0/0 |
| 22º | Huihui-Qwen3.6-35B-A3B-abliterated [i1-IQ3_M] (14.38 GiB) | `gpu_1_moe_attn_only` | GPU+CPU (MoE Split) | **4.53** | 8.59 | 8.624s | 0/0 |
| 23º | Huihui-Qwen3.6-35B-A3B-abliterated [i1-IQ3_M] (14.38 GiB) | `gpu_2_hybrid_ngl12` | GPU+CPU (Híbrido) | **4.43** | 9.06 | 8.080s | 0/0 |
| 24º | Huihui-Qwen3.6-35B-A3B-abliterated [i1-IQ3_M] (14.38 GiB) | `cpu_1_arena_v8_base` | CPU | **4.16** | 15.73 | 4.948s | 0/0 |
| 25º | Huihui-Qwen3.6-35B-A3B-abliterated [i1-IQ2_M] | `mradermacher_i1_iq2m__gpu_rx580_cmoe_cache1024_t8` | GPU RX580 (--cpu-moe + cache 1G) | **4.15** | 9.45 | 7.618s | 0/0 |
| 26º | Huihui-Qwen3.6-35B-A3B-abliterated [i1-IQ3_M] (14.38 GiB) | `gpu_r2_ngl8_t7` | GPU+CPU (Híbrido) | **4.06** | 9.49 | 7.575s | 0/0 |
| 27º | Huihui-Qwen3.6-35B-A3B-abliterated [i1-IQ3_M] (14.38 GiB) | `gpu_3_hybrid_ngl16` | GPU+CPU (Híbrido) | **4.03** | 7.98 | 9.840s | 0/0 |
| 28º | Huihui-Qwen3.6-35B-A3B-abliterated [i1-IQ3_XXS] | `mradermacher_i1_iq3xxs__gpu_rx580_cmoe_cache1024_t8` | GPU RX580 (--cpu-moe + cache 1G) | **3.90** | 9.23 | 7.796s | 0/0 |
| 29º | Huihui-Qwen3.6-35B-A3B-abliterated [i1-IQ3_M] (14.38 GiB) | `cpu_7_mtp_head_q4` | CPU | **3.80** | 19.14 | 3.836s | 0/0 |
| 30º | Huihui-Qwen3.6-35B-A3B-abliterated [i1-IQ3_M] (14.38 GiB) | `gpu_4_moe_attn_fa0` | GPU+CPU (MoE Split) | **3.78** | 8.76 | 8.423s | 0/0 |
| 31º | Huihui-Qwen3.6-35B-A3B-abliterated-MTP [Q2_K] | `huihui_mtp_q2k__gpu_rx580_cmoe_cache1024_t8` | GPU RX580 (--cpu-moe + cache 1G) | **3.71** | 9.01 | 7.979s | 0/0 |
| 32º | Huihui-Qwen3.6-35B-A3B-abliterated [i1-IQ3_M] (14.38 GiB) | `cpu_6_ngram_cache` | CPU | **3.56** | 13.47 | 5.995s | 0/0 |