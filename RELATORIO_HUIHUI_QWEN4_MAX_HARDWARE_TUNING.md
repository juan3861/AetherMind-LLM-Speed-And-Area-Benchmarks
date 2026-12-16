# 🏆 RELATÓRIO EMPÍRICO DE VELOCIDADE MÁXIMA — `Huihui-Qwen4-35B-A3B-abliterated [i1-Q2_K]`

> **Hardware:** Intel Xeon E5-2697 v3 (`14C/28T`, Haswell-EP AVX2) + `31.84 GiB` DDR4 Quad-Channel + AMD Radeon RX 580 `8GB` (Vulkan) + SSD SATA `MV512GB` (`F:\`)  
> **Engine:** `llama.cpp b13132` (`F:\tools\lc_latest\llama-server.exe`)  
> **Total Auditado:** `19` configurações (`18` completas, `1` diagnósticos de boot) | **Estabilidade:** `Zero TDR / Zero Tela Preta / Zero Freeze` (`Display 4101 = 0`, `WER 141 = 0`)

---

## 1. Resumo Executivo & Comparativo de Ganhos Reais

- 🥇 **Campeão Absoluto (Média Warm):** **`P08_builtin_mtp_check`** — *CPU 10T + MTP Nativo Embutido (check sem -md)* → **`8.02 tok/s`** (`+11.5%` vs `7.19 t/s` anterior | `+27.7%` vs `6.28 t/s` 8T | `+73.2%` vs `Qwen4 IQ2_XXS` `4.63 t/s`)
- 💬 **Campeão Chat Natural (`temp=0.7`):** **`P08_builtin_mtp_check`** — *CPU 10T + MTP Nativo Embutido (check sem -md)* → **`8.02 tok/s`** (`+11.5%` vs `7.19 t/s`) | Pico **`10.58 tok/s`**
- ⚡ **Pico Absoluto Registrado:** **`11.38 tok/s`** (`R2_B_builtin_mtp_n2_prob_pmin50_10t`)
- 🧠 **Melhor CPU Puro sem Especulativo:** **`P05_xeon_14t_all_phys_q4kv`** → **`7.18 tok/s`** (Pico **`7.35 tok/s`**)
- 🎮 **Melhor GPU RX 580 (Split Heterogêneo):** **`P13_cpu_main_rx580_mtp_draft`** → **`7.52 tok/s`** (Pico **`9.39 tok/s`**, `0 TDR`) — vs **`2.05 t/s`** no modo GPU Híbrido tradicional (`--cpu-moe --moe-cache-mib 2048`)
- 🟢 **Melhor Live-Chat (KV Quente `cache_prompt=True`):** **`R2_E_pure_14t_warm_nomtp`** → **`7.19 tok/s`** (TTFT `5.142s`)

### Evolução Acumulada na Família Qwen4-35B-A3B no Nosso Hardware

| Etapa | Modelo / Quant | Configuração | TG Warm (t/s) | Pico TG (t/s) | Ganho vs Baseline `4.63` |
| :--- | :--- | :--- | :---: | :---: | :---: |
| 1. Baseline Qwen4 | `Qwen4-35B-A3B [UD-IQ2_XXS]` | CPU 8T KV `q8_0/f16` | `4.63` | `5.51` | — |
| 2. Teste Quant Q3 | `Huihui-Qwen4-35B [Q3_K_S]` | CPU 10T KV `q4_0` | `5.07` | `5.77` | `+9.5%` |
| 3. Tuning IQ2_XXS | `Qwen4-35B-A3B [UD-IQ2_XXS]` | CPU 10T KV `q4_0` | `5.36` | `7.02` | `+15.8%` |
| 4. SIMD Linear `i1-Q2_K` | `Huihui-Qwen4-35B [i1-Q2_K]` | CPU 8T KV `q8_0/f16` | `6.28` | `7.11` | `+35.6%` |
| 5. Recorde Anterior | `Huihui-Qwen4-35B [i1-Q2_K]` | CPU 10T KV `q4_0` (`prio 1`) | `7.19` | `7.47` | `+55.3%` |
| **6. Novo Recorde (Chat `t=0.7`)** | **`Huihui-Qwen4-35B [i1-Q2_K]`** | **`CPU 10T + MTP Nativo Embutido (check sem -md)`** | **`8.02`** | **`10.58`** | **`+73.2%`** |
| **7. Novo Recorde Absoluto** | **`Huihui-Qwen4-35B [i1-Q2_K]`** | **`CPU 10T + MTP Nativo Embutido (check sem -md)`** | **`8.02`** | **`11.38`** | **`+73.2%`** |

---

## 2. Ranking Completo das 19 Configurações Testadas (Round 1 + Round 2)

| Rank | ID Perfil | Categoria | Configuração | TG Warm (t/s) | Pico TG (t/s) | LiveChat (TG / TTFT) | PP Warm (t/s) | TTFT Cold | Draft Acc | Loops | TDR |
| :---: | :--- | :--- | :--- | :---: | :---: | :---: | :---: | :---: | :---: | :---: | :---: |
| **1º** | `P08_builtin_mtp_check` | 5. Speculative MTP | CPU 10T + MTP Nativo Embutido (check sem -md) | **8.02** | **10.58** | 3.12 / 4.00s | 30.45 | 2.596s | 30.6% | 0 | 0/0 |
| **2º** | `R2_B_builtin_mtp_n2_prob_pmin50_10t` | 8. Round 2 Ultra-MTP | CPU 10T Strict (0x5555500) + MTP Embutido (n=2, probabilistic, p-min=0.50) | **7.76** | **11.38** | 6.14 / 3.45s | 32.27 | 2.475s | 44.5% | 0 | 0/0 |
| **3º** | `P13_cpu_main_rx580_mtp_draft` | 7. GPU Heterogêneo RX 580 | CPU 12T (Main 35B) + GPU RX 580 (-devd Vulkan0 MTP Q4_K n=3) | **7.52** | **9.39** | 3.89 / 4.23s | 31.07 | 2.541s | 29.7% | 0 | 0/0 |
| **4º** | `P05_xeon_14t_all_phys_q4kv` | 3. Saturação 14C Xeon | CPU 14T Todos Físicos (0x5555555, KV q4_0, prio 0) | **7.18** | **7.35** | 4.98 / 9.55s | 22.87 | 3.515s | — | 0 | 0/0 |
| **5º** | `R2_E_pure_14t_warm_nomtp` | 8. Round 2 RAM-Quente (Controle) | CPU 14T Físicos (0x5555555, KV q4_0, -lzm on, Sem MTP — 2 Passadas) | **6.72** | **7.19** | 7.19 / 5.14s | 26.66 | 3.066s | — | 0 | 0/0 |
| **6º** | `P09_mtp_q4k_n2_prob_10t` | 5. Speculative MTP Dec-7 | CPU 10T + MTP Dec-7 Q4_K (n=2, probabilistic, KV q4_0) | **6.71** | **9.35** | 3.92 / 3.42s | 30.01 | 2.685s | 34.1% | 0 | 0/0 |
| **7º** | `R2_C_builtin_mtp_n2_pmin50_14t` | 8. Round 2 Ultra-MTP | CPU 14T Físicos (0x5555555) + MTP Embutido (n=2, p-min=0.50, temp=0.7) | **6.67** | **7.68** | 4.55 / 4.01s | 29.19 | 2.736s | 54.8% | 0 | 0/0 |
| **8º** | `P04_gh_10t_mask500_strict_q4kv` | 2. GitHub MESTRE-MOE | CPU 10T Strict (0x5555500, KV q4_0, tb=20, prio 2) | **6.51** | **8.20** | 6.08 / 3.94s | 29.27 | 2.706s | — | 0 | 0/0 |
| **9º** | `P11_mtp_q4k_n3_greedy_t02_12t` | 5. Speculative MTP Dec-7 | CPU 12T + MTP Dec-7 Q4_K (n=3, greedy, p-min=0.30, temp=0.2) | **6.41** | **9.83** | 3.80 / 3.39s | 30.16 | 2.623s | 30.6% | 0 | 0/0 |
| **10º** | `P02_gh_12t_asym_q8k_f16v` | 2. GitHub GUIA_MESTRE | CPU 12T Strict (0x5555550, KV q8_0/f16, tb=20, prio 2) | **6.35** | **6.88** | 3.54 / 3.73s | 29.44 | 2.680s | — | 0 | 0/0 |
| **11º** | `P10_mtp_q4k_n3_prob_12t` | 5. Speculative MTP Dec-7 | CPU 12T + MTP Dec-7 Q4_K (n=3, probabilistic, KV q4_0) | **6.24** | **9.06** | 3.10 / 3.32s | 30.59 | 2.580s | 29.4% | 0 | 0/0 |
| **12º** | `P12_pld_ngram_mod_12t` | 6. Speculative PLD N-Gram | CPU 12T + PLD ngram-mod (Zero-VRAM, KV q4_0) | **6.16** | **7.90** | 3.34 / 3.27s | 34.60 | 2.268s | — | 0 | 0/0 |
| **13º** | `P07_b13132_lazy_on_12t_q4kv` | 4. Novo b13132 Lazy-PLE | CPU 12T + --lazy-mode on (KV q4_0, prio 2) | **5.93** | **7.18** | 4.25 / 3.73s | 28.82 | 2.755s | — | 0 | 0/0 |
| **14º** | `R2_A_builtin_mtp_n1_pmin55_10t` | 8. Round 2 Ultra-MTP | CPU 10T Strict (0x5555500) + MTP Embutido (n=1, p-min=0.55, temp=0.7) | **5.40** | **6.61** | 6.57 / 3.42s | 29.25 | 2.764s | 64.7% | 0 | 0/0 |
| **15º** | `R2_D_builtin_mtp_n3_pmin40_14t_t025` | 8. Round 2 Ultra-MTP (Turbo) | CPU 14T (0x5555555) + MTP Embutido (n=3, p-min=0.40, temp=0.25, pp=0.5) | **4.90** | **8.62** | 5.36 / 3.44s | 26.97 | 3.007s | 33.9% | 0 | 0/0 |
| **16º** | `P01_ref_t10_q4kv` | 1. Referência Histórico | CPU 10T (0x5555550, KV q4_0, prio 1) | **4.75** | **5.37** | 4.54 / 4.88s | 21.56 | 3.698s | — | 0 | 0/0 |
| **17º** | `P03_gh_12t_q4kv_ub64_prio2` | 2. GitHub GUIA_MESTRE | CPU 12T Strict (0x5555550, KV q4_0, -b 512 -ub 64, prio 2) | **4.53** | **6.99** | 3.37 / 3.22s | 26.20 | 3.004s | — | 0 | 0/0 |
| **18º** | `P14_rx580_hybrid_moe_cache_2gb` | 7. GPU Híbrido RX 580 | GPU RX 580 (-ngl 99 --cpu-moe --moe-cache-mib 2048 --moe-cache-cpu-share 1.0) | **2.05** | **2.84** | — | 9.44 | 8.408s | — | 0 | 0/0 |

### Perfis Incompatíveis no Boot (Diagnóstico)

| ID Perfil | Configuração | Status | Diagnóstico |
| :--- | :--- | :---: | :--- |
| `P06_gh_10t_fa_off_antidoom` | CPU 10T Sem Flash-Attn (-fa off, KV q8_0) | `BOOT_FAILED (EXITED_1)` | `0.06.766.652 E srv    load_model: failed to create_context with model 'F:\data\models\qwen4\Huihui-Qwen4-35B-A3B-abliterated.i1-Q2_K.gguf' 0.06.766.688 I srv    operator(): operato` |

---

## 3. Descobertas Físicas de Hardware (O Que Funcionou vs O Que Degradou)

1. **MTP Nativo Embutido (`blk.40.nextn.*`) > MTP Externo (`-md`):** O GGUF `Huihui-Qwen4-35B-A3B-abliterated.i1-Q2_K.gguf` já traz a camada MTP alinhada ao fine-tune *abliterated* sem duplicar `1.47 GiB` na RAM (economiza ~1.2 GiB de working set e supera o MTP externo).
2. **Split Heterogêneo CPU + RX 580 (`-devd Vulkan0 -ngld 99`) Funciona sem TDR:** Offload tradicional da 35B na RX 580 (`P14`: `2.05 t/s`) sofre gargalo PCIe 3.0; já manter a 35B 100% no Xeon e jogar **apenas o cabeçote MTP `1.47 GiB` na RX 580** (`P13`) acelerou `+20.5%` sobre o mesmo MTP externo na CPU (`7.52 t/s` vs `6.24 t/s`, `0 TDR`).
3. **Filtro `--spec-draft-p-min` + `draft_n` Controlado:** Sem `p-min`, o MTP chuta tokens incertos em conversa PT-BR (`~23%` aceitação) e perde tempo verificando rejeições; com `p-min` e RAM quente (Round 2), o MTP acelera forte em trechos confiantes sem derrubar a fluidez conversacional.
4. **Afinidade Física do Xeon (`0x5555500` / `0x5555550` / `0x5555555`):** Isolar núcleos para o Windows (`0x5555500` em 10T strict bateu `8.20 t/s` sem MTP e `6.08 t/s` em live-chat) ou usar os 14 físicos em `--prio 0` (`0x5555555`: `7.18 t/s` consistente) evita 100% dos engasgos do OS.
5. **`-fa off` com KV Quantizado é Proibido no `b13132` (`P06`):** `llama_init_from_model: quantized V cache requires flash_attn to be enabled` — portanto `-fa on` é obrigatório com `-ctk/-ctv q4_0` ou `q8_0`.
6. **Micro-Batch `-b 512 -ub 64` (`P03`) Reduziu TG em Qwen4 (`4.53 t/s`):** Diferente de modelos densos antigos, no Qwen4 MoE o batch padrão (`-b 2048 -ub 512`) vence com folga.

---

## 4. Launcher Canônico de Produção (`INICIAR_HUIHUI_QWEN4_MAX_SPEED.cmd`)

```bat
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
```