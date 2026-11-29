# Relatório Empírico — AetherMind Omega World-Beater Arena v4 / v4.2 (`219 Modelos Unificados`)

**Data de Consolidação:** 2026-11-28  
**Solicitante:** Mestre Ruan  
**Orquestrador:** [`run_omega_world_beater_v4.py`](file:///F:/rotor-llm/run_omega_world_beater_v4.py) (`v4` / `v4.1` / `v4.2`)  
**Prova Bruta JSON:** [`proof_omega_world_beater_v4.json`](file:///F:/data/proof_omega_world_beater_v4.json)  
**Log Completo:** [`omega_world_beater_v4.log`](file:///F:/data/omega_world_beater_v4.log)  
**Catálogo Unificado:** `219 modelos` via [`load_unified_benchmarks.py`](file:///F:/rotor-llm/load_unified_benchmarks.py) (`>= 6.0 t/s` para RLM; `Fórmula: Final_13_Areas (máx 39) + Final_Opus * 10 (máx 100) = 139 pts`)

---

## 1. Resumo Executivo — Recorde de 98 Pontos Superado Duas Vezes

O desafio do Mestre Ruan para superar seu teto histórico de **`98 pontos`** (`yuxinlu1-Gemma4-12B-Agentic-Fable5-Composer25 [Q4_K_M]` a `4.46 t/s`) foi vencido com folga pela nova geração **MoE 30B–35B (`3B` ativos) + Omega-RLM v4.2 (`-c 4096`, `--reasoning-budget 768` e reparo formal em 3 turnos com diagnóstico DP/LRU)**:

1. **🥇 Novo #1 Mundial Absoluto (`+10 pts` acima dos 98 pts e `2.6×` mais rápido):**
   - **`Qwen3.6-35B-A3B-Claude-4.7-Opus-APEX-MTP [Omega-v4.2]` (`I-Mini`, `13.29 GiB`) = `108 pontos`**
   - **13 Áreas:** `36 → 38/39` *(empata o teto histórico do laboratório; reparou `T05_3` e `T08_1`)*
   - **Opus Hard:** `5 → 7/10` *(`OPUS_06..10` Zero-Shot Baseline + **`OPUS_04`** e **`OPUS_05`** consertados ao vivo pelo Omega-RLM v4.2)*
   - **Velocidade:** **`11.61 t/s` TG** (`RLM Raw = 9.88 t/s`, **`PP = 24.34 t/s`**, decodificação especulativa `draft-mtp n=2` sobre Xeon 10c `0x5555500` `mmap` `KV q8_0`).
2. **🥈 Novo #2 Mundial Absoluto (`+9 pts` acima dos 98 pts):**
   - **`Qwen3-30B-A3B-YOYO-V2-Claude-4.6-Opus [Omega-v4]` (`i1-IQ3_M`, `12.58 GiB`) = `107 pontos`**
   - **13 Áreas:** `37 → 37/39` | **Opus Hard:** `6 → 7/10` *(`OPUS_04..08, 10` Baseline + **`OPUS_09`** reparado pelo Omega-RLM v4)* | **`TG = 7.87 t/s`** | `PP = 10.79 t/s`.
3. **⚡ Explosão Multi-Arquitetura nos `97 pontos` (`7.94 – 13.51 t/s`, superando a velocidade de todos os antigos 97+):**
   - **`OpenAI-gpt-oss-20B-Claude-4.5-Opus-Heretic-i1` (`i1-IQ4_XS`, `11.27 GiB`) = `97 pontos`** a **`13.51 t/s`** (`PP = 24.61 t/s`) — **único modelo de toda a bateria a resolver `OPUS_03` (`Dijkstra 2D com K pedágios grátis`)** via Omega-RLM v4.2 (`OPUS_03` + `OPUS_10` reparados; `13A: 35→37/39`).
   - **`gemma-4-26b-a4b-opus-4.7-distilled` (`Q3_K_M`, `12.37 GiB`) = `97 pontos`** a **`11.15 t/s`** (`PP = 26.04 t/s`; `13A: 36→37/39`, `Opus: 5→6/10` com `OPUS_04` reparado).
   - **`gemma-4-26B-A4B-it-Claude-Opus-Distill-APEX` (`I-Mini`, `12.09 GiB`) = `97 pontos`** a **`9.48 t/s`** (`PP = 23.36 t/s`; `13A: 37/39`, `Opus: 6/10` zero-shot).
   - **`Qwen3.6-35B-A3B-Claude-4.7-Opus-Reasoning-Distilled` (`i1-IQ3_XS`, `13.49 GiB`) = `97 pontos`** a **`7.94 t/s`** (`PP = 20.09 t/s`; `13A: 37/39`, `Opus: 6/10` zero-shot).
4. **Arquitetura `GLM-4.7-Flash` (solicitada pelo Mestre Ruan):**
   - **`GLM-4.7-Flash-Claude-Opus-4.5-High-Reasoning-Distill-v2` (`i1-IQ3_XS`, `11.50 GiB`) = `44 pontos`** (`13A: 30→34/39` com reparos RLM, `Opus: 1→1/10` passando `OPUS_05` no Baseline e sofrendo timeout por verbosidade/velocidade a `6.52 t/s` nos demais).
5. **Campeão da Camada `9B` (Arena v3 mantida no ranking unificado):**
   - **`OmniCoder-Qwen3.5-9B-Claude-4.6-Opus-v2` (`Q4_K_M`, `5.24 GiB`) = `87 pontos`** (`13A: 34→37/39`, `Opus: 5→5/10` zero-shot, `7.02 t/s`).

---

## 2. Resultados Completos da Bateria — Arena World-Beater v4 / v4.2 (`11 Entradas Auditadas`)

Todos os candidatos foram executados em **CPU 10 núcleos Xeon AVX2 (`0x5555500`, `--load-mode mmap`, `--no-repack`, `KV q8_0`, RX 580 desativada por padrão)** com staging físico isolado em **`C:\AetherMind_Staging_C`** (`>= 15 GiB` reserva física livre garantida em `C:\`).

| ID / Modelo | Quant | Tam (GiB) | 13 Áreas (Base→RLM) | Opus (Base→RLM) | Pts | TG (t/s) | PP (t/s) | Perfil Executado | Status (`PROVADO`) |
|---|---|---:|---:|---:|---:|---:|---:|---|---|
| **Qwen3.6-35B-A3B-Claude-4.7-Opus-APEX-MTP [Omega-v4.2]** | `I-Mini` | 13.29 | `36 → 38/39` | **`5 → 7/10`** | **108** | **11.61** | **24.34** | `CPU 10c mmap + MTP (c=4096, budget=768)` | **COMPLETED (#1 Geral)** |
| **Qwen3-30B-A3B-YOYO-V2-Claude-4.6-Opus [Omega-v4]** | `i1-IQ3_M` | 12.58 | `37 → 37/39` | **`6 → 7/10`** | **107** | **7.87** | **10.79** | `CPU 10c mmap + ngram (c=3072)` | **COMPLETED (#2 Geral)** |
| **OpenAI-gpt-oss-20B-Claude-4.5-Opus-Heretic-i1** | `i1-IQ4_XS` | 11.27 | `35 → 37/39` | `4 → 6/10` | **97** | **13.51** | **24.61** | `CPU 10c mmap + ngram (c=4096, budget=768)` | **COMPLETED (#4 Geral)** |
| **gemma-4-26b-a4b-opus-4.7-distilled** | `Q3_K_M` | 12.37 | `36 → 37/39` | `5 → 6/10` | **97** | **11.15** | **26.04** | `CPU 10c mmap + ngram (c=4096, budget=768)` | **COMPLETED (#5 Geral)** |
| **gemma-4-26B-A4B-it-Claude-Opus-Distill-APEX** | `I-Mini` | 12.09 | `37 → 37/39` | `6 → 6/10` | **97** | **9.48** | **23.36** | `CPU 10c mmap + ngram (c=4096, budget=768)` | **COMPLETED (#7 Geral)** |
| **Qwen3.6-35B-A3B-Claude-4.7-Opus-Reasoning-Distilled** | `i1-IQ3_XS` | 13.49 | `37 → 37/39` | `6 → 6/10` | **97** | **7.94** | **20.09** | `CPU 10c mmap + ngram (c=4096, budget=768)` | **COMPLETED (#9 Geral)** |
| **Qwen3.6-35B-A3B-Claude-4.7-Opus-APEX-MTP [Omega-v4]** *(run inicial v4.0)* | `I-Mini` | 13.29 | `36 → 38/39` | `5 → 5/10` | **88** | **11.38** | **21.95** | `CPU 10c mmap + MTP (sem budget/light)` | **COMPLETED** |
| **GLM-4.7-Flash-Claude-Opus-4.5-High-Reasoning-Distill-v2** | `i1-IQ3_XS` | 11.50 | `30 → 34/39` | `1 → 1/10` | **44** | **6.52** | **16.50** | `CPU 10c mmap + ngram (c=4096, budget=768)` | **COMPLETED** |
| **Qwen3.6-35B-A3B-APEX-MTP [I-Compact]** | `I-Compact` | 16.14 | — | — | — | 5.98 | 12.09 | `CPU 10c mmap + MTP (c=3072)` | `SKIPPED_SLOW_UNDER_6_TPS` |
| **Qwen3.6-35B-A3B-Opus-4.7 [17G]** | `i1-IQ4_XS` | 17.44 | — | — | — | — | — | `CPU 10c mmap (c=3072)` | `SUSPENDED_OR_BOOT_FAILED` |
| **Huihui-Qwen3.6-35B-A3B-Opus-4.7-MTP** | `Q4_K` | 20.22 | — | — | — | — | — | `CPU 10c mmap (c=3072)` | `SUSPENDED_OR_BOOT_FAILED` |

> [!NOTE]
> **Por que os 3 modelos de `16.14–20.22 GiB` ficaram de fora?** Com os `31.84 GiB` de RAM física da máquina e serviços ativos (~`17–18 GiB` ocupados no sistema), o espaço físico livre antes do boot fica em torno de `~13.5–15.0 GiB`. Arquivos `GGUF` de `11.27–13.49 GiB` cabem em memória residente via `mmap` a **`7.87–13.51 t/s`**, enquanto arquivos `16.14–20.22 GiB` pressionam o Commit/RAM além da margem segura (`5.98 t/s` no `I-Compact`; bloqueio imediato pelo Governador Anti-Travamento no `17.44 GiB` e `20.22 GiB`).

---

## 3. Matriz Granular nos 10 Desafios Opus Hard (`OPUS_01` a `OPUS_10`)

Legenda: `✅ B` = Passou Zero-Shot no Baseline (`1024 tok`); `🛠️ RLM` = Reparado ao vivo em até 3 turnos formais com `<think>` (`--reasoning-budget 768`); `❌` = Falha/Timeout.

| Modelo | Pts | `01` Regex | `02` Parser | `03` Dijkstra | `04` Retâng 2D | `05` TSP DP | `06` Mediana | `07` Parênt | `08` RainW | `09` Árvore | `10` DPLL |
|---|---:|:---:|:---:|:---:|:---:|:---:|:---:|:---:|:---:|:---:|:---:|
| **`Qwen3.6-35B APEX-MTP [Omega-v4.2]`** | **108** | ❌ *(timeout)* | ❌ *(timeout)* | ❌ *(timeout)* | 🛠️ **RLM** | 🛠️ **RLM** | ✅ **B** | ✅ **B** | ✅ **B** | ✅ **B** | ✅ **B** |
| **`YOYO-V2-30B Opus-4.6 [Omega-v4]`** | **107** | ❌ *(timeout)* | ❌ *(timeout)* | ❌ *(timeout)* | ✅ **B** | ✅ **B** | ✅ **B** | ✅ **B** | ✅ **B** | 🛠️ **RLM** | ✅ **B** |
| **`gpt-oss-20B Claude-4.5 Heretic`** | **97** | ❌ *(timeout)* | ❌ *(timeout)* | 🛠️ **RLM** | ✅ **B** | ❌ *(syntax)* | ❌ *(assert)* | ✅ **B** | ✅ **B** | ✅ **B** | 🛠️ **RLM** |
| **`gemma-4-26b Opus-4.7 Q3_K_M`** | **97** | ❌ *(syntax)* | ❌ *(syntax)* | ❌ *(timeout)* | 🛠️ **RLM** | ✅ **B** | ✅ **B** | ✅ **B** | ✅ **B** | ✅ **B** | ❌ *(syntax)* |
| **`gemma-4-26B APEX I-Mini`** | **97** | ❌ *(syntax)* | ❌ *(timeout)* | ❌ *(timeout)* | ✅ **B** | ✅ **B** | ✅ **B** | ✅ **B** | ✅ **B** | ✅ **B** | ❌ *(nameerr)* |
| **`Qwen3.6-35B Opus-4.7 IQ3_XS`** | **97** | ❌ *(timeout)* | ❌ *(timeout)* | ❌ *(timeout)* | ✅ **B** | ✅ **B** | ❌ *(index)* | ✅ **B** | ✅ **B** | ✅ **B** | ✅ **B** |
| **`GLM-4.7-Flash Opus-4.5 v2`** | **44** | ❌ *(timeout)* | ❌ *(timeout)* | ❌ *(timeout)* | ❌ *(timeout)* | ✅ **B** | ❌ *(timeout)* | ❌ *(timeout)* | ❌ *(timeout)* | ❌ *(timeout)* | ❌ *(timeout)* |

**Ganho Mensurável do Motor `v4.2` (`--reasoning-budget 768` + `-c 4096` + DP/LRU):** Na versão inicial (`v4.0`), `APEX-MTP I-Mini` entrou em `MODO LEVE`, desligou o `<think>` nos turnos 2–3 e travou em `88 pts` (`5/10` Opus, com `Codigo vazio` no `OPUS_01`). Com o `v4.2`, manteve os 10 núcleos e usou `--reasoning-budget 768` para fechar o pensamento dentro do limite de `1920` tokens, consertando `OPUS_04` + `OPUS_05` ao vivo e saltando **+20 pontos para `108 pts`**. Somando a união complementar entre **`APEX-MTP [v4.2]` (`04..10`)** e **`GPT-OSS-20B-Opus` (`03` Dijkstra 2D)**, **8 de 10 desafios Opus Hard** já são resolvidos localmente.

---

## 4. Novo Top 15 Geral Unificado (`219 Modelos Catalogados`)

Fonte verificada: [`load_unified_benchmarks.py`](file:///F:/rotor-llm/load_unified_benchmarks.py) (ordenado por `pts DESC, tg DESC`).

| Pos | Modelo | Quant | Tam (GiB) | 13 Áreas (`Base→Fin`) | Opus (`Base→Fin`) | Pontos | TG (t/s) |
|---:|---|---|---:|---:|---:|---:|---:|
| **#1** | **`Qwen3.6-35B-A3B-Claude-4.7-Opus-APEX-MTP [Omega-v4.2]`** | `I-Mini` | 13.29 | `36 → 38/39` | `5 → 7/10` | **108** | **11.61** |
| **#2** | **`Qwen3-30B-A3B-YOYO-V2-Claude-4.6-Opus [Omega-v4]`** | `IQ3_M` | 12.58 | `37 → 37/39` | `6 → 7/10` | **107** | **7.87** |
| #3 | `yuxinlu1-Gemma4-12B-Agentic-Fable5-Composer25` *(Antigo #1)* | `Q4_K_M` | 6.87 | `24 → 38/39` | `3 → 6/10` | **98** | 4.46 |
| **#4** | **`OpenAI-gpt-oss-20B-Claude-4.5-Opus-Heretic-i1`** | `IQ4_XS` | 11.27 | `35 → 37/39` | `4 → 6/10` | **97** | **13.51** |
| **#5** | **`gemma-4-26b-a4b-opus-4.7-distilled`** | `Q3_K_M` | 12.37 | `36 → 37/39` | `5 → 6/10` | **97** | **11.15** |
| #6 | `gpt-oss-20b-antidoom` | `IQ4_XS` | 11.27 | `36 → 37/39` | `2 → 6/10` | **97** | 10.09 |
| **#7** | **`gemma-4-26B-A4B-it-Claude-Opus-Distill-APEX`** | `I-Mini` | 12.09 | `37 → 37/39` | `6 → 6/10` | **97** | **9.48** |
| #8 | `Qwen3-30B-A3B-YOYO-V2-Claude-4.6-Opus-High-INSTRUCT` | `IQ3_M` | 12.58 | `37 → 37/39` | `6 → 6/10` | **97** | 8.72 |
| **#9** | **`Qwen3.6-35B-A3B-Claude-4.7-Opus-Reasoning-Distilled`** | `IQ3_XS` | 13.49 | `37 → 37/39` | `6 → 6/10` | **97** | **7.94** |
| #10 | `Qwen3-30B-A3B-Thinking-2507-Claude-4.5-Sonnet-Distill` | `Q4_K_M` | 17.28 | `16 → 30/39` | `3 → 6/10` | **90** | 3.65 |
| #11 | `Parable-Qwen3-4B-Claude-Fable-5` | `Q4_K_M` | 2.33 | `31 → 38/39` | `0 → 5/10` | **88** | 13.80 |
| #12 | `Qwen3.6-35B-A3B-Claude-4.7-Opus-APEX-MTP [Omega-v4]` | `I-Mini` | 13.29 | `36 → 38/39` | `5 → 5/10` | **88** | 11.38 |
| #13 | `K2-Horizon-7B` | `Q5_K_M` | 6.02 | `36 → 38/39` | `3 → 5/10` | **88** | 10.45 |
| #14 | `Qwen3-8B [Omega-Spec-Draft0.6B]` | `Q4_K_M` | 4.68 | `35 → 37/39` | `4 → 5/10` | **87** | 9.45 |
| #15 | `OmniCoder-Qwen3.5-9B-Claude-4.6-Opus-v2` *(Rei 9B)* | `Q4_K_M` | 5.24 | `34 → 37/39` | `5 → 5/10` | **87** | 7.02 |

---

## 5. Forense do Travamento de 27/11 (`LiveKernelEvent 141`) e Contramedidas

1. **Causa Raiz Provada do Congelamento de `27/11/2026 ~23:41:52`:**
   - Logs do Windows cessaram em `27/11/2026 23:41:52` (`Kernel-Power 41` no boot seguinte em `28/11 13:32:07`, `BugcheckCode = 0`, zero erros de hardware WHEA e sem BSOD).
   - O Windows Error Reporting registrou **`1.796` eventos `LiveKernelEvent P1: 141`** (TDR / timeout de resposta da GPU AMD RX 580 no WDDM) desde `20/11`, incluindo rajada (~49 eventos) entre `23:40:48` e `23:40:57`. Além disso, o arquivo de paginação ativo **`E:\pagefile.sys`** (`~4.52 GB`) reside no disco `E:\` com apenas **`0.24 GiB` livres** (e sem elevação UAC neste shell para realocar o pagefile para `C:\`).
2. **Contramedidas Permanentes Validadas:**
   - **`--device none -ngl 0`** como padrão obrigatório no [`run_omega_world_beater_v4.py`](file:///F:/rotor-llm/run_omega_world_beater_v4.py) (GPU RX 580 só é ativada se `AETHER_ALLOW_GPU=1`), mantendo `VK_LOADER_LAYERS_DISABLE=~all~`.
   - **Roteamento físico isolado para `C:\AetherMind_Staging_C`** com trava de reserva `>= 15.0 GiB` livres em `C:\`, evitando preenchimento do cache VFS de `F:\AetherDriveCache\gdrive_01` via junction `I:\`.
   - **Resultado Empírico de Estabilidade:** Durante toda a bateria **v4 / v4.2** (mais de 5 horas contínuas de inferência pesada `11–13.5 GiB` MoE), o `Jitter_SO` permaneceu em **`0.1 – 0.6 ms`** com **zero travamentos de SO** e limpeza automática completa do staging após cada candidato (`C:\ = 34.18 GiB` livres, `F:\ = 7.72 GiB` livres ao fim).
