# RELATÓRIO EMPÍRICO DE VELOCIDADE MÁXIMA — Huihui-Qwen3.6-35B-A3B-abliterated (`i1-IQ3_M`)

> **Hardware:** Intel Xeon E5-2697 v3 (14C/28T AVX2) + 31.84 GiB DDR4 Quad-Channel + AMD Radeon RX 580 8GB (Vulkan)  
> **Engine:** `llama-server.exe` (build `12420`) | **Modelo:** `14.38 GiB` (`i1-IQ3_M`) | **Segurança:** Zero TDR / Zero Tela Preta (`display_4101_count = 0` em 100% dos runs)

## 1. Campeões por Modo (CPU vs GPU)

- 🥇 **Campeão Absoluto (CPU Pura AVX2):** `cpu_r2_t8_asym` — **`6.99 t/s` (TG)** | **`25.6 t/s` (PP)** | **TTFT `2.832s`**
  - Flags: `--device none -ngl 0 --fit off -c 4096 -cb -np 1 -t 8 -tb 14 -C 0x5555550 -fa 1 -ctk q8_0 -ctv f16 --no-repack --cache-reuse 256 --prio 1 --poll 100`
- 🥈 **Melhor Híbrido GPU (RX 580 Vulkan):** `gpu_r2_moe_split_t7` — **`5.1 t/s` (TG)** | **`9.91 t/s` (PP)** | **TTFT `7.266s`**
  - Flags: `GGML_VK_DISABLE_HOST_VISIBLE_VIDMEM=1` + `GGML_VK_ALLOW_SYSMEM_FALLBACK=1` + `-ngl 99 -ot .ffn_.*_exps.=CPU --fit off -c 4096 -cb -np 1 -t 7 -tb 14 -C 0x5555550 -fa 1 -ctk q8_0 -ctv f16 --no-repack --cache-reuse 256 --prio 1 --poll 100`

### Por que CPU Pura (`6.99 t/s`) venceu GPU Híbrida (`5.10 t/s`) neste modelo?
1. O modelo pesa **`14.38 GiB`**, excedendo os `7.3 GiB` úteis de VRAM da RX 580. Como o offload precisa ser parcial (híbrido ou MoE Split), o tráfego constante de ativações pela ponte **PCIe 3.0 x16 (CPU <-> GPU)** adiciona latência por token (`~27%` mais lento que CPU pura).
2. No Xeon E5-2697 v3, **8 threads (`-t 8`)** com máscara **`0x5555550`** (núcleos físicos pares, deixando 2 núcleos livres para o Windows) + KV assimétrico **`-ctk q8_0 -ctv f16 -fa 1`** atingiu o ponto ideal da banda DDR4 Quad-Channel: **+68% mais rápido** que o baseline da Arena v8 (`4.16 t/s` -> **`6.99 t/s`**, com pico de **`7.18 t/s`** no Run 3).

---

## 2. Ranking Completo de Todos os Perfis Testados (17 Configurações)

| Rank | ID do Perfil | Modo | TG Warm (t/s) | PP Warm (t/s) | TTFT Warm (s) | Boot (s) | TDR (4101/141) |
| :---: | :--- | :--- | :---: | :---: | :---: | :---: | :---: |
| 1º | **`cpu_r2_t8_asym`** | CPU | **6.99** | 25.60 | 2.832s | 7.61s | 0/0 |
| 2º | **`cpu_r2_t7_q8_q8`** | CPU | **6.62** | 25.60 | 2.830s | 4.58s | 0/0 |
| 3º | **`cpu_r2_t7_mask5555555`** | CPU | **6.57** | 27.60 | 2.630s | 4.07s | 0/0 |
| 4º | **`cpu_r2_t6_asym`** | CPU | **5.50** | 20.03 | 3.673s | 18.85s | 0/0 |
| 5º | **`cpu_4_t7_low_contention`** | CPU | **5.16** | 18.84 | 3.929s | 10.70s | 0/0 |
| 6º | **`gpu_r2_moe_split_t7`** | GPU+CPU (MoE Split) | **5.10** | 9.91 | 7.266s | 6.62s | 0/0 |
| 7º | **`cpu_3_t10_ub64_q8`** | CPU | **5.08** | 9.84 | 7.399s | 10.15s | 0/0 |
| 8º | **`cpu_2_haswell_asym_kv`** | CPU | **4.96** | 9.86 | 7.986s | 13.13s | 0/0 |
| 9º | **`gpu_1_moe_attn_only`** | GPU+CPU (MoE Split) | **4.53** | 8.59 | 8.624s | 25.45s | 0/0 |
| 10º | **`gpu_2_hybrid_ngl12`** | GPU+CPU (Híbrido) | **4.43** | 9.06 | 8.080s | 32.59s | 0/0 |
| 11º | **`cpu_1_arena_v8_base`** | CPU | **4.16** | 15.73 | 4.948s | 16.16s | 0/0 |
| 12º | **`gpu_r2_ngl8_t7`** | GPU+CPU (Híbrido) | **4.06** | 9.49 | 7.575s | 10.09s | 0/0 |
| 13º | **`gpu_3_hybrid_ngl16`** | GPU+CPU (Híbrido) | **4.03** | 7.98 | 9.840s | 32.86s | 0/0 |
| 14º | **`cpu_7_mtp_head_q4`** | CPU | **3.80** | 19.14 | 3.836s | 18.53s | 0/0 |
| 15º | **`gpu_4_moe_attn_fa0`** | GPU+CPU (MoE Split) | **3.78** | 8.76 | 8.423s | 21.36s | 0/0 |
| 16º | **`cpu_6_ngram_cache`** | CPU | **3.56** | 13.47 | 5.995s | 11.26s | 0/0 |

### Perfis que Falharam / Incompatíveis

- ❌ **`cpu_5_mtp_native`**: `PROCESS_EXITED_1` — O checkpoint `abliterated` não contém camadas MTP nativas embutidas.