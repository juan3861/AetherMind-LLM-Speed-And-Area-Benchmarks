# 🏆 AetherMind — Master Pipeline v6: Duelo 7B, Quantizações 4B/7B & Grande Duelo Lógico-Humanizado (1.5B–7B)

**Data:** `2026-11-29 19:43:53` | **Motor:** `F:\AetherMind_LLM\bin\llama-server.exe`

---

## 🥇 Etapa 4 — Grande Duelo Final Lógico & Humanizado (`0%` peso velocidade, `0–100 pts`)

| Rank | Tier | Modelo | Quant | Modo | Nota /100 | Humano /25 | Lógica /25 | Memória /25 | Persona Anti-IA /25 | TTFT | TG (t/s) |
| :---: | :---: | :--- | :---: | :---: | :---: | :---: | :---: | :---: | :---: | :---: | :---: |
| #1 | `4B` | **`Human-Like-DPO-Qwen3-4B-Instruct-2507`** | `i1-Q6_K` | `cpu_12c_fallback` | **95.9** | 22.4 | 25.0 | 25.0 | 23.5 | 1.48s | 9.55 |
| #2 | `7B` | **`Kunoichi-DPO-v2-7B`** | `Q4_K_M-imatrix` | `cpu_12c_fallback` | **89.5** | 24.5 | 25.0 | 25.0 | 15.0 | 3.14s | 7.83 |
| #3 | `2B` | **`Gemma4-E2B-Neon-Veil-RP-v2`** | `Q4_K_M` | `cpu_12c_fallback` | **88.6** | 23.6 | 25.0 | 25.0 | 15.0 | 0.51s | 15.95 |
| #4 | `3B` | **`Fiendish_LLAMA_3B`** | `i1-Q4_K_M` | `cpu_12c_fallback` | **84.3** | 23.8 | 18.8 | 18.2 | 23.5 | 1.02s | 14.85 |
| #5 | `1.5B` | **`Human-Like-Qwen2.5-1.5B-Instruct`** | `Q8_0` | `gpu_vulkan_f16` | **15.3** | 0.0 | 6.2 | 9.1 | 0.0 | 0.8s | 33.55 |

---

## Etapa 1 — Duelo 7B (`Q4_K_M`)

| Modelo | Quant | Tam. | Modo | Total /100 | Qual. /70 | TG (t/s) |
| :--- | :---: | :---: | :---: | :---: | :---: | :---: |
| `Human-Like-Qwen2.5-7B-Instruct` | `Q4_K_M` | 4.36 GiB | `gpu_vulkan_f16` | **99.2** | 69.2 | 21.87 |
| `Kunoichi-DPO-v2-7B` | `Q4_K_M-imatrix` | 4.07 GiB | `gpu_vulkan_q8kv` | **97.4** | 70.0 | 18.29 |
| `OpenHermes-2.5-Mistral-7B` | `Q4_K_M-imatrix` | 4.07 GiB | `gpu_vulkan_f16` | **91.7** | 61.7 | 21.68 |

---

## Etapa 2 — Quantizações do Campeão 7B

| Modelo | Quant | Tam. | Modo | Total /100 | Qual. /70 | TG (t/s) |
| :--- | :---: | :---: | :---: | :---: | :---: | :---: |
| `Kunoichi-DPO-v2-7B` | `Q4_K_S-imatrix` | 3.86 GiB | `gpu_vulkan_f16` | **97.8** | 69.2 | 21.82 |
| `Kunoichi-DPO-v2-7B` | `Q4_K_M-imatrix` | 4.07 GiB | `gpu_vulkan_q8kv` | **97.4** | 70.0 | 18.29 |
| `Kunoichi-DPO-v2-7B` | `Q5_K_M-imatrix` | 4.78 GiB | `gpu_vulkan_f16` | **95.8** | 68.5 | 18.43 |

---

## Etapa 3 — Varredura de Quantizações 4B

| Modelo | Quant | Tam. | Modo | Total /100 | Qual. /70 | TG (t/s) |
| :--- | :---: | :---: | :---: | :---: | :---: | :---: |
| `Human-Like-DPO-Qwen3-4B-Instruct-2507` | `i1-Q6_K` | 3.08 GiB | `gpu_vulkan_f16` | **99.4** | 70.0 | 18.94 |
| `Human-Like-DPO-Qwen3-4B-Instruct-2507` | `i1-Q4_K_M` | 2.33 GiB | `gpu_vulkan_f16` | **98.5** | 68.5 | 21.66 |
| `Human-Like-DPO-Qwen3-4B-Instruct-2507` | `Q8_0` | 3.99 GiB | `gpu_vulkan_f16` | **98.1** | 68.5 | 19.24 |
| `Gemma-4-E4B-it-SDFT_Heretic_RP` | `Q4_K_M` | 4.97 GiB | `gpu_vulkan_f16` | **96.3** | 69.2 | 15.1 |
| `Gemma-4-E4B-it-SDFT_Heretic_RP` | `Q5_K_M` | 5.37 GiB | `gpu_vulkan_q8kv` | **92.2** | 67.3 | 12.97 |