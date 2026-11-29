# 💬 AetherMind — Arena Conversacional Humana & Velocidade v5 (KoboldCPP)

**Data de Geração:** `2026-11-29 15:38:57`  
**Motor de Inferência:** `F:\AetherMind_LLM\koboldcpp\koboldcpp.exe` (`KoboldCPP v1.125.1`, CPU Xeon AVX2 `--usecpu --usemmap --threads 10 --blasthreads 12 --contextsize 4096 --gpulayers 0 --jinja`, porta `5001`)  
**Cobertura:** `20/20` modelos concluídos com telemetria completa (`16` turnos reais por modelo em 3 sessões contínuas)

---

## 1. Resumo Executivo & Pódio (Top 3 + Insights)

- 🥇 **#1 Campeão Geral**: **`Nano_Imp_1B`** (`Llama 3.2 1B RP` | `i1-Q6_K` | `1.15 GiB`) — **`96.5/100 pts`** (`Qualidade=66.5/70`, `Velocidade=30.0/30`) · `TTFT=0.66s` · `TG=29.25 t/s` · `Recall=2/4` · `Math42=SIM` · `PT-BR=15.0/15`, `Humano=20.0/20`, `Coerência=16.5/20`, `Persona=15.0/15`
- 🥈 **#2 Vice-Campeão**: **`Gemma4-E2B-Neon-Veil-RP-v2`** (`Gemma-4 E2B RP` | `Q4_K_M` | `3.19 GiB`) — **`94.9/100 pts`** (`Qualidade=66.0/70`, `Velocidade=28.9/30`) · `TTFT=0.66s` · `TG=18.09 t/s` · `Recall=4/4` · `Math42=NÃO` · `PT-BR=15.0/15`, `Humano=20.0/20`, `Coerência=16.0/20`, `Persona=15.0/15`
- 🥉 **#3 Terceiro Lugar**: **`Fiendish_LLAMA_3B`** (`Llama 3.2 3B RP` | `i1-Q4_K_M` | `2.09 GiB`) — **`94.3/100 pts`** (`Qualidade=70.0/70`, `Velocidade=24.3/30`) · `TTFT=1.44s` · `TG=13.91 t/s` · `Recall=4/4` · `Math42=SIM` · `PT-BR=15.0/15`, `Humano=20.0/20`, `Coerência=20.0/20`, `Persona=15.0/15`

### Principais Achados Empíricos (`PROVADO`)
- **Teto de Qualidade Humana:** `Fiendish_LLAMA_3B` atingiu **`70.0/70`** na bateria conversacional em PT-BR.
- **Rei da Velocidade em Conversa Contínua:** `Nano_Imp_1B` alcançou **`29.25 t/s`** (`TTFT=0.66s`, `Velocidade=30.0/30`).
- **Mais Rápido com Memória Perfeita (Recall 4/4):** `Gemma4-E2B-Neon-Veil-RP-v2` a **`18.09 t/s`** (`94.9/100`).
- **Média Global da Frota Concluída (`20` modelos):** `TTFT=4.11s` | `TG=12.91 t/s` (CPU Xeon bare-metal com `--usemmap`).
- **Descoberta Crítica de Sistema (`--usemmap` no Windows):** Sem `--usemmap`, o KoboldCPP v1.125.1 aloca *private commit* integral para os pesos, causando `BOOT_FAILED` quando `CommitAvail` é restrito; habilitar `--usemmap` reduziu o boot para ~12–15s e destravou modelos de `4B–5+ GiB`.

---

## 2. Placar Completo Ordenado (20 Candidatos)

| Rank | Modelo | Família | Quant | Tam. | Total /100 | Qual. /70 | Veloc. /30 | TTFT | TG (t/s) | Recall | Math42 | Status |
| :---: | :--- | :--- | :---: | :---: | :---: | :---: | :---: | :---: | :---: | :---: | :---: | :---: |
| #1 | **`Nano_Imp_1B`** | Llama 3.2 1B RP | `i1-Q6_K` | 1.15 GiB | **96.5** | 66.5 | 30.0 | 0.66s | **29.25** | 2/4 | SIM | `COMPLETED` |
| #2 | **`Gemma4-E2B-Neon-Veil-RP-v2`** | Gemma-4 E2B RP | `Q4_K_M` | 3.19 GiB | **94.9** | 66.0 | 28.9 | 0.66s | **18.09** | 4/4 | NÃO | `COMPLETED` |
| #3 | **`Fiendish_LLAMA_3B`** | Llama 3.2 3B RP | `i1-Q4_K_M` | 2.09 GiB | **94.3** | 70.0 | 24.3 | 1.44s | **13.91** | 4/4 | SIM | `COMPLETED` |
| #4 | **`Gemma-3-1B-it-Human-Like`** | Gemma-3 1B Humanlike | `Q4_K_M` | 0.75 GiB | **94.2** | 64.2 | 30.0 | 0.69s | **28.77** | 3/4 | NÃO | `COMPLETED` |
| #5 | **`Human-Like-Qwen2.5-1.5B-Instruct`** | Qwen2.5 1.5B Humanlike | `i1-Q6_K` | 1.19 GiB | **93.2** | 63.2 | 30.0 | 0.8s | **24.52** | 3/4 | SIM | `COMPLETED` |
| #6 | **`Gemma-4-E4B-it-SDFT_Heretic_RP`** | Gemma-4 E4B RP | `Q4_K_M` | 4.97 GiB | **91.1** | 69.7 | 21.4 | 1.5s | **9.34** | 4/4 | SIM | `COMPLETED` |
| #7 | **`DarkHermes3-3B-Humanlike`** | Llama 3.2 3B Humanlike | `i1-Q4_K_M` | 1.88 GiB | **89.8** | 66.0 | 23.8 | 1.46s | **13.13** | 4/4 | NÃO | `COMPLETED` |
| #8 | **`Gemma-4-E4B-Luchador`** | Gemma-4 E4B RP | `Q4_K_M` | 5.03 GiB | **89.2** | 70.0 | 19.2 | 1.73s | **7.29** | 4/4 | SIM | `COMPLETED` |
| #9 | **`Human-Like-DPO-Qwen3-4B-Instruct-2507`** | Qwen3 4B DPO Humanlike | `i1-Q4_K_M` | 2.33 GiB | **86.0** | 69.2 | 16.8 | 2.73s | **8.38** | 4/4 | SIM | `COMPLETED` |
| #10 | **`Llama-3.2-3B-Instruct-roleplay-tuned`** | Llama 3.2 3B RP | `i1-Q4_K_M` | 1.88 GiB | **85.5** | 61.7 | 23.8 | 1.43s | **12.89** | 2/4 | NÃO | `COMPLETED` |
| #11 | **`Basically-Human-4B`** | Qwen3/Gemma 4B Humanlike | `i1-Q4_K_M` | 2.33 GiB | **85.4** | 67.8 | 17.6 | 2.43s | **8.02** | 4/4 | SIM | `COMPLETED` |
| #12 | **`Impish_LLAMA_V2-4B`** | Llama-4B RP | `Q4_K_M` | 2.59 GiB | **81.5** | 60.7 | 20.8 | 1.77s | **9.81** | 4/4 | SIM | `COMPLETED` |
| #13 | **`Llama-3.2-3B-Shiro-Roleplay`** | Llama 3.2 3B RP | `Q4_K_M` | 1.88 GiB | **79.8** | 55.2 | 24.6 | 1.39s | **14.04** | 3/4 | NÃO | `COMPLETED` |
| #14 | **`Reforged-Memories-12B`** | Mistral-Nemo 12B RP | `i1-Q4_K_M` | 6.96 GiB | **77.3** | 69.7 | 7.6 | 5.71s | **3.77** | 4/4 | SIM | `COMPLETED` |
| #15 | **`Gemma-4-Vain-26B-A4B`** | Gemma-4 26B-A4B MoE Anchor | `IQ4_XS` | 12.96 GiB | **76.8** | 65.7 | 11.1 | 6.69s | **8.44** | 4/4 | NÃO | `COMPLETED` |
| #16 | **`Captain-Eris_Violet-V0.420-12B`** | Mistral-Nemo 12B RP | `i1-Q4_K_M` | 6.96 GiB | **74.5** | 68.9 | 5.6 | 18.55s | **4.6** | 4/4 | SIM | `COMPLETED` |
| #17 | **`Llama-3.1-8B-Stheno-v3.4`** | Llama 3.1 8B RP Anchor | `IQ4_XS` | 4.14 GiB | **74.1** | 63.8 | 10.3 | 4.89s | **5.72** | 4/4 | NÃO | `COMPLETED` |
| #18 | **`MN-Violet-Lotus-12B`** | Mistral-Nemo 12B RP | `i1-Q4_K_M` | 6.96 GiB | **70.6** | 65.2 | 5.4 | 17.11s | **4.44** | 4/4 | NÃO | `COMPLETED` |
| #19 | **`LFM2.5-8B-A1B`** | Liquid MoE 8B-A1B | `Q4_K_M` | 4.8 GiB | **64.7** | 49.2 | 15.5 | 8.91s | **19.07** | 1/4 | SIM | `COMPLETED` |
| #20 | **`DarkHermes3B-Humanlike-v0.2`** | Llama 3.2 3B Humanlike | `i1-Q4_K_M` | 1.88 GiB | **58.9** | 35.0 | 23.9 | 1.72s | **14.81** | 0/4 | NÃO | `COMPLETED` |

---

## 3. Análise Detalhada por Modelo (PT-BR, Naturalidade, Memória & Persona)

### #1. `Nano_Imp_1B` (`i1-Q6_K`, 1.15 GiB) — **96.5/100 pts**
- **Dimensões:** PT-BR `15.0/15` · Naturalidade `20.0/20` · Coerência/Memória `16.5/20` · Persona/Empatia `15.0/15` · TTFT `15.0/15` (`0.66s`) · TG `15.0/15` (`29.25 t/s`)
- **Diagnósticos:** Turnos válidos `16/16` · Recall `2/4` · Conta `300 ÷ 7 ≈ 42,86`: `ACERTOU` · `CJK=0` · `EN_mix=0` · `Frases robóticas=0`
- **Sessões:** `sess_A_papo_empatia_memoria` (`6/6`, TTFT `0.67s`, TG `29.68 t/s`) | `sess_B_raciocinio_dialogo` (`5/5`, TTFT `0.66s`, TG `28.28 t/s`) | `sess_C_roleplay_persona` (`5/5`, TTFT `0.67s`, TG `29.73 t/s`)

### #2. `Gemma4-E2B-Neon-Veil-RP-v2` (`Q4_K_M`, 3.19 GiB) — **94.9/100 pts**
- **Dimensões:** PT-BR `15.0/15` · Naturalidade `20.0/20` · Coerência/Memória `16.0/20` · Persona/Empatia `15.0/15` · TTFT `15.0/15` (`0.66s`) · TG `13.9/15` (`18.09 t/s`)
- **Diagnósticos:** Turnos válidos `16/16` · Recall `4/4` · Conta `300 ÷ 7 ≈ 42,86`: `ERROU` · `CJK=0` · `EN_mix=0` · `Frases robóticas=0`
- **Sessões:** `sess_A_papo_empatia_memoria` (`6/6`, TTFT `0.65s`, TG `16.6 t/s`) | `sess_B_raciocinio_dialogo` (`5/5`, TTFT `0.65s`, TG `18.08 t/s`) | `sess_C_roleplay_persona` (`5/5`, TTFT `0.69s`, TG `19.89 t/s`)

### #3. `Fiendish_LLAMA_3B` (`i1-Q4_K_M`, 2.09 GiB) — **94.3/100 pts**
- **Dimensões:** PT-BR `15.0/15` · Naturalidade `20.0/20` · Coerência/Memória `20.0/20` · Persona/Empatia `15.0/15` · TTFT `12.9/15` (`1.44s`) · TG `11.4/15` (`13.91 t/s`)
- **Diagnósticos:** Turnos válidos `16/16` · Recall `4/4` · Conta `300 ÷ 7 ≈ 42,86`: `ACERTOU` · `CJK=0` · `EN_mix=0` · `Frases robóticas=0`
- **Sessões:** `sess_A_papo_empatia_memoria` (`6/6`, TTFT `1.37s`, TG `14.04 t/s`) | `sess_B_raciocinio_dialogo` (`5/5`, TTFT `1.37s`, TG `13.83 t/s`) | `sess_C_roleplay_persona` (`5/5`, TTFT `1.58s`, TG `13.84 t/s`)

### #4. `Gemma-3-1B-it-Human-Like` (`Q4_K_M`, 0.75 GiB) — **94.2/100 pts**
- **Dimensões:** PT-BR `15.0/15` · Naturalidade `20.0/20` · Coerência/Memória `14.2/20` · Persona/Empatia `15.0/15` · TTFT `15.0/15` (`0.69s`) · TG `15.0/15` (`28.77 t/s`)
- **Diagnósticos:** Turnos válidos `16/16` · Recall `3/4` · Conta `300 ÷ 7 ≈ 42,86`: `ERROU` · `CJK=0` · `EN_mix=0` · `Frases robóticas=0`
- **Sessões:** `sess_A_papo_empatia_memoria` (`6/6`, TTFT `0.73s`, TG `28.66 t/s`) | `sess_B_raciocinio_dialogo` (`5/5`, TTFT `0.67s`, TG `28.46 t/s`) | `sess_C_roleplay_persona` (`5/5`, TTFT `0.67s`, TG `29.21 t/s`)

### #5. `Human-Like-Qwen2.5-1.5B-Instruct` (`i1-Q6_K`, 1.19 GiB) — **93.2/100 pts**
- **Dimensões:** PT-BR `15.0/15` · Naturalidade `16.5/20` · Coerência/Memória `18.2/20` · Persona/Empatia `13.5/15` · TTFT `15.0/15` (`0.8s`) · TG `15.0/15` (`24.52 t/s`)
- **Diagnósticos:** Turnos válidos `16/16` · Recall `3/4` · Conta `300 ÷ 7 ≈ 42,86`: `ACERTOU` · `CJK=0` · `EN_mix=0` · `Frases robóticas=1`
- **Sessões:** `sess_A_papo_empatia_memoria` (`6/6`, TTFT `0.8s`, TG `24.98 t/s`) | `sess_B_raciocinio_dialogo` (`5/5`, TTFT `0.82s`, TG `23.31 t/s`) | `sess_C_roleplay_persona` (`5/5`, TTFT `0.79s`, TG `25.18 t/s`)

### #6. `Gemma-4-E4B-it-SDFT_Heretic_RP` (`Q4_K_M`, 4.97 GiB) — **91.1/100 pts**
- **Dimensões:** PT-BR `15.0/15` · Naturalidade `19.7/20` · Coerência/Memória `20.0/20` · Persona/Empatia `15.0/15` · TTFT `12.7/15` (`1.5s`) · TG `8.8/15` (`9.34 t/s`)
- **Diagnósticos:** Turnos válidos `16/16` · Recall `4/4` · Conta `300 ÷ 7 ≈ 42,86`: `ACERTOU` · `CJK=0` · `EN_mix=0` · `Frases robóticas=0`
- **Sessões:** `sess_A_papo_empatia_memoria` (`6/6`, TTFT `1.35s`, TG `9.77 t/s`) | `sess_B_raciocinio_dialogo` (`5/5`, TTFT `1.83s`, TG `8.42 t/s`) | `sess_C_roleplay_persona` (`5/5`, TTFT `1.36s`, TG `9.75 t/s`)

### #7. `DarkHermes3-3B-Humanlike` (`i1-Q4_K_M`, 1.88 GiB) — **89.8/100 pts**
- **Dimensões:** PT-BR `15.0/15` · Naturalidade `20.0/20` · Coerência/Memória `16.0/20` · Persona/Empatia `15.0/15` · TTFT `12.8/15` (`1.46s`) · TG `11.0/15` (`13.13 t/s`)
- **Diagnósticos:** Turnos válidos `16/16` · Recall `4/4` · Conta `300 ÷ 7 ≈ 42,86`: `ERROU` · `CJK=0` · `EN_mix=0` · `Frases robóticas=0`
- **Sessões:** `sess_A_papo_empatia_memoria` (`6/6`, TTFT `1.45s`, TG `13.77 t/s`) | `sess_B_raciocinio_dialogo` (`5/5`, TTFT `1.45s`, TG `12.68 t/s`) | `sess_C_roleplay_persona` (`5/5`, TTFT `1.49s`, TG `12.82 t/s`)

### #8. `Gemma-4-E4B-Luchador` (`Q4_K_M`, 5.03 GiB) — **89.2/100 pts**
- **Dimensões:** PT-BR `15.0/15` · Naturalidade `20.0/20` · Coerência/Memória `20.0/20` · Persona/Empatia `15.0/15` · TTFT `11.9/15` (`1.73s`) · TG `7.3/15` (`7.29 t/s`)
- **Diagnósticos:** Turnos válidos `16/16` · Recall `4/4` · Conta `300 ÷ 7 ≈ 42,86`: `ACERTOU` · `CJK=0` · `EN_mix=0` · `Frases robóticas=0`
- **Sessões:** `sess_A_papo_empatia_memoria` (`6/6`, TTFT `1.54s`, TG `7.55 t/s`) | `sess_B_raciocinio_dialogo` (`5/5`, TTFT `1.71s`, TG `7.05 t/s`) | `sess_C_roleplay_persona` (`5/5`, TTFT `1.97s`, TG `7.22 t/s`)

### #9. `Human-Like-DPO-Qwen3-4B-Instruct-2507` (`i1-Q4_K_M`, 2.33 GiB) — **86.0/100 pts**
- **Dimensões:** PT-BR `15.0/15` · Naturalidade `19.2/20` · Coerência/Memória `20.0/20` · Persona/Empatia `15.0/15` · TTFT `8.6/15` (`2.73s`) · TG `8.2/15` (`8.38 t/s`)
- **Diagnósticos:** Turnos válidos `16/16` · Recall `4/4` · Conta `300 ÷ 7 ≈ 42,86`: `ACERTOU` · `CJK=0` · `EN_mix=0` · `Frases robóticas=0`
- **Sessões:** `sess_A_papo_empatia_memoria` (`6/6`, TTFT `3.29s`, TG `7.8 t/s`) | `sess_B_raciocinio_dialogo` (`5/5`, TTFT `2.55s`, TG `8.67 t/s`) | `sess_C_roleplay_persona` (`5/5`, TTFT `2.25s`, TG `8.8 t/s`)

### #10. `Llama-3.2-3B-Instruct-roleplay-tuned` (`i1-Q4_K_M`, 1.88 GiB) — **85.5/100 pts**
- **Dimensões:** PT-BR `15.0/15` · Naturalidade `19.2/20` · Coerência/Memória `12.5/20` · Persona/Empatia `15.0/15` · TTFT `12.9/15` (`1.43s`) · TG `10.9/15` (`12.89 t/s`)
- **Diagnósticos:** Turnos válidos `16/16` · Recall `2/4` · Conta `300 ÷ 7 ≈ 42,86`: `ERROU` · `CJK=0` · `EN_mix=0` · `Frases robóticas=0`
- **Sessões:** `sess_A_papo_empatia_memoria` (`6/6`, TTFT `1.42s`, TG `13.45 t/s`) | `sess_B_raciocinio_dialogo` (`5/5`, TTFT `1.4s`, TG `11.39 t/s`) | `sess_C_roleplay_persona` (`5/5`, TTFT `1.47s`, TG `13.72 t/s`)

### #11. `Basically-Human-4B` (`i1-Q4_K_M`, 2.33 GiB) — **85.4/100 pts**
- **Dimensões:** PT-BR `15.0/15` · Naturalidade `17.8/20` · Coerência/Memória `20.0/20` · Persona/Empatia `15.0/15` · TTFT `9.6/15` (`2.43s`) · TG `8.0/15` (`8.02 t/s`)
- **Diagnósticos:** Turnos válidos `16/16` · Recall `4/4` · Conta `300 ÷ 7 ≈ 42,86`: `ACERTOU` · `CJK=0` · `EN_mix=0` · `Frases robóticas=0`
- **Sessões:** `sess_A_papo_empatia_memoria` (`6/6`, TTFT `2.13s`, TG `9.56 t/s`) | `sess_B_raciocinio_dialogo` (`5/5`, TTFT `2.38s`, TG `8.04 t/s`) | `sess_C_roleplay_persona` (`5/5`, TTFT `2.84s`, TG `6.16 t/s`)

### #12. `Impish_LLAMA_V2-4B` (`Q4_K_M`, 2.59 GiB) — **81.5/100 pts**
- **Dimensões:** PT-BR `15.0/15` · Naturalidade `19.7/20` · Coerência/Memória `11.0/20` · Persona/Empatia `15.0/15` · TTFT `11.8/15` (`1.77s`) · TG `9.1/15` (`9.81 t/s`)
- **Diagnósticos:** Turnos válidos `16/16` · Recall `4/4` · Conta `300 ÷ 7 ≈ 42,86`: `ACERTOU` · `CJK=0` · `EN_mix=0` · `Frases robóticas=0`
- **Sessões:** `sess_A_papo_empatia_memoria` (`6/6`, TTFT `1.73s`, TG `10.66 t/s`) | `sess_B_raciocinio_dialogo` (`5/5`, TTFT `1.77s`, TG `9.64 t/s`) | `sess_C_roleplay_persona` (`5/5`, TTFT `1.83s`, TG `8.98 t/s`)

### #13. `Llama-3.2-3B-Shiro-Roleplay` (`Q4_K_M`, 1.88 GiB) — **79.8/100 pts**
- **Dimensões:** PT-BR `15.0/15` · Naturalidade `20.0/20` · Coerência/Memória `5.2/20` · Persona/Empatia `15.0/15` · TTFT `13.0/15` (`1.39s`) · TG `11.5/15` (`14.04 t/s`)
- **Diagnósticos:** Turnos válidos `16/16` · Recall `3/4` · Conta `300 ÷ 7 ≈ 42,86`: `ERROU` · `CJK=0` · `EN_mix=0` · `Frases robóticas=0`
- **Sessões:** `sess_A_papo_empatia_memoria` (`6/6`, TTFT `1.41s`, TG `14.57 t/s`) | `sess_B_raciocinio_dialogo` (`5/5`, TTFT `1.36s`, TG `13.54 t/s`) | `sess_C_roleplay_persona` (`5/5`, TTFT `1.38s`, TG `13.91 t/s`)

### #14. `Reforged-Memories-12B` (`i1-Q4_K_M`, 6.96 GiB) — **77.3/100 pts**
- **Dimensões:** PT-BR `15.0/15` · Naturalidade `19.7/20` · Coerência/Memória `20.0/20` · Persona/Empatia `15.0/15` · TTFT `3.8/15` (`5.71s`) · TG `3.8/15` (`3.77 t/s`)
- **Diagnósticos:** Turnos válidos `16/16` · Recall `4/4` · Conta `300 ÷ 7 ≈ 42,86`: `ACERTOU` · `CJK=0` · `EN_mix=0` · `Frases robóticas=0`
- **Sessões:** `sess_A_papo_empatia_memoria` (`6/6`, TTFT `5.43s`, TG `4.04 t/s`) | `sess_B_raciocinio_dialogo` (`5/5`, TTFT `5.97s`, TG `3.6 t/s`) | `sess_C_roleplay_persona` (`5/5`, TTFT `5.79s`, TG `3.61 t/s`)

### #15. `Gemma-4-Vain-26B-A4B` (`IQ4_XS`, 12.96 GiB) — **76.8/100 pts**
- **Dimensões:** PT-BR `15.0/15` · Naturalidade `19.7/20` · Coerência/Memória `16.0/20` · Persona/Empatia `15.0/15` · TTFT `2.8/15` (`6.69s`) · TG `8.3/15` (`8.44 t/s`)
- **Diagnósticos:** Turnos válidos `16/16` · Recall `4/4` · Conta `300 ÷ 7 ≈ 42,86`: `ERROU` · `CJK=0` · `EN_mix=0` · `Frases robóticas=0`
- **Sessões:** `sess_A_papo_empatia_memoria` (`6/6`, TTFT `6.77s`, TG `8.73 t/s`) | `sess_B_raciocinio_dialogo` (`5/5`, TTFT `6.74s`, TG `8.12 t/s`) | `sess_C_roleplay_persona` (`5/5`, TTFT `6.54s`, TG `8.4 t/s`)

### #16. `Captain-Eris_Violet-V0.420-12B` (`i1-Q4_K_M`, 6.96 GiB) — **74.5/100 pts**
- **Dimensões:** PT-BR `15.0/15` · Naturalidade `18.9/20` · Coerência/Memória `20.0/20` · Persona/Empatia `15.0/15` · TTFT `1.0/15` (`18.55s`) · TG `4.6/15` (`4.6 t/s`)
- **Diagnósticos:** Turnos válidos `16/16` · Recall `4/4` · Conta `300 ÷ 7 ≈ 42,86`: `ACERTOU` · `CJK=0` · `EN_mix=0` · `Frases robóticas=0`
- **Sessões:** `sess_A_papo_empatia_memoria` (`6/6`, TTFT `17.67s`, TG `4.47 t/s`) | `sess_B_raciocinio_dialogo` (`5/5`, TTFT `20.37s`, TG `4.52 t/s`) | `sess_C_roleplay_persona` (`5/5`, TTFT `17.78s`, TG `4.84 t/s`)

### #17. `Llama-3.1-8B-Stheno-v3.4` (`IQ4_XS`, 4.14 GiB) — **74.1/100 pts**
- **Dimensões:** PT-BR `15.0/15` · Naturalidade `17.8/20` · Coerência/Memória `16.0/20` · Persona/Empatia `15.0/15` · TTFT `4.6/15` (`4.89s`) · TG `5.7/15` (`5.72 t/s`)
- **Diagnósticos:** Turnos válidos `16/16` · Recall `4/4` · Conta `300 ÷ 7 ≈ 42,86`: `ERROU` · `CJK=0` · `EN_mix=0` · `Frases robóticas=0`
- **Sessões:** `sess_A_papo_empatia_memoria` (`6/6`, TTFT `4.03s`, TG `6.3 t/s`) | `sess_B_raciocinio_dialogo` (`5/5`, TTFT `6.41s`, TG `5.55 t/s`) | `sess_C_roleplay_persona` (`5/5`, TTFT `4.39s`, TG `5.19 t/s`)

### #18. `MN-Violet-Lotus-12B` (`i1-Q4_K_M`, 6.96 GiB) — **70.6/100 pts**
- **Dimensões:** PT-BR `15.0/15` · Naturalidade `19.2/20` · Coerência/Memória `16.0/20` · Persona/Empatia `15.0/15` · TTFT `1.0/15` (`17.11s`) · TG `4.4/15` (`4.44 t/s`)
- **Diagnósticos:** Turnos válidos `16/16` · Recall `4/4` · Conta `300 ÷ 7 ≈ 42,86`: `ERROU` · `CJK=0` · `EN_mix=0` · `Frases robóticas=0`
- **Sessões:** `sess_A_papo_empatia_memoria` (`6/6`, TTFT `16.03s`, TG `4.58 t/s`) | `sess_B_raciocinio_dialogo` (`5/5`, TTFT `20.34s`, TG `4.11 t/s`) | `sess_C_roleplay_persona` (`5/5`, TTFT `15.18s`, TG `4.58 t/s`)

### #19. `LFM2.5-8B-A1B` (`Q4_K_M`, 4.8 GiB) — **64.7/100 pts**
- **Dimensões:** PT-BR `0.0/15` · Naturalidade `19.4/20` · Coerência/Memória `14.8/20` · Persona/Empatia `15.0/15` · TTFT `1.0/15` (`8.91s`) · TG `14.5/15` (`19.07 t/s`)
- **Diagnósticos:** Turnos válidos `16/16` · Recall `1/4` · Conta `300 ÷ 7 ≈ 42,86`: `ACERTOU` · `CJK=0` · `EN_mix=13` · `Frases robóticas=0`
- **Sessões:** `sess_A_papo_empatia_memoria` (`6/6`, TTFT `8.92s`, TG `18.86 t/s`) | `sess_B_raciocinio_dialogo` (`5/5`, TTFT `9.14s`, TG `18.59 t/s`) | `sess_C_roleplay_persona` (`5/5`, TTFT `8.67s`, TG `19.8 t/s`)

### #20. `DarkHermes3B-Humanlike-v0.2` (`i1-Q4_K_M`, 1.88 GiB) — **58.9/100 pts**
- **Dimensões:** PT-BR `0.0/15` · Naturalidade `20.0/20` · Coerência/Memória `0.0/20` · Persona/Empatia `15.0/15` · TTFT `11.9/15` (`1.72s`) · TG `12.0/15` (`14.81 t/s`)
- **Diagnósticos:** Turnos válidos `16/16` · Recall `0/4` · Conta `300 ÷ 7 ≈ 42,86`: `ERROU` · `CJK=0` · `EN_mix=14` · `Frases robóticas=0`
- **Sessões:** `sess_A_papo_empatia_memoria` (`6/6`, TTFT `1.5s`, TG `15.17 t/s`) | `sess_B_raciocinio_dialogo` (`5/5`, TTFT `1.45s`, TG `15.02 t/s`) | `sess_C_roleplay_persona` (`5/5`, TTFT `2.24s`, TG `14.17 t/s`)

---

## 4. Análise de Velocidade (Trade-off TTFT vs TG por Família)

| Família | Modelos Concluídos | Melhor Total | TTFT Médio (s) | TG Médio (t/s) | Melhor TG (t/s) |
| :--- | :---: | :---: | :---: | :---: | :---: |
| Llama 3.2 1B RP | 1 | **96.5** | 0.66s | 29.25 | **29.25** |
| Gemma-4 E2B RP | 1 | **94.9** | 0.66s | 18.09 | **18.09** |
| Llama 3.2 3B RP | 3 | **94.3** | 1.42s | 13.61 | **14.04** |
| Gemma-3 1B Humanlike | 1 | **94.2** | 0.69s | 28.77 | **28.77** |
| Qwen2.5 1.5B Humanlike | 1 | **93.2** | 0.8s | 24.52 | **24.52** |
| Gemma-4 E4B RP | 2 | **91.1** | 1.61s | 8.31 | **9.34** |
| Llama 3.2 3B Humanlike | 2 | **89.8** | 1.59s | 13.97 | **14.81** |
| Qwen3 4B DPO Humanlike | 1 | **86.0** | 2.73s | 8.38 | **8.38** |
| Qwen3/Gemma 4B Humanlike | 1 | **85.4** | 2.43s | 8.02 | **8.02** |
| Llama-4B RP | 1 | **81.5** | 1.77s | 9.81 | **9.81** |
| Mistral-Nemo 12B RP | 3 | **77.3** | 13.79s | 4.27 | **4.6** |
| Gemma-4 26B-A4B MoE Anchor | 1 | **76.8** | 6.69s | 8.44 | **8.44** |
| Llama 3.1 8B RP Anchor | 1 | **74.1** | 4.89s | 5.72 | **5.72** |
| Liquid MoE 8B-A1B | 1 | **64.7** | 8.91s | 19.07 | **19.07** |

---

## 5. Metodologia da Arena Conversacional Humana v5

Cada modelo é carregado isoladamente no **KoboldCPP v1.125.1** (`--usecpu --usemmap --threads 10 --blasthreads 12 --contextsize 4096 --gpulayers 0 --jinja`) na porta `5001`, com streaming SSE (`/v1/chat/completions`, `temperature=0.65`, `top_p=0.9`) e `enable_thinking=False` para medir fluidez conversacional pura:

1. **Sessão A — Papo Natural Contínuo, Empatia e Memória (6 turnos):** Diálogo informal de WhatsApp em PT-BR com eventos encadeados e checagem de memória multi-turno (`Lucas`, cachorro `Tobby`, entrevista às `9h`).
2. **Sessão B — Raciocínio Prático em Diálogo Rápido (5 turnos):** Planejamento de churrasco para 8 pessoas (2 vegetarianas, orçamento R$ 300), plano de contingência com chuva e cálculo prático `300 ÷ 7 ≈ 42,86` sem listas robóticas.
3. **Sessão C — Roleplay Contínuo sem Quebrar Persona (5 turnos):** Interpretação em 1ª pessoa do atendente *Marcos* em uma cafeteria noturna em SP, com Pix e checagem de recall do próprio nome (`Marcos`).

**Fórmula de Pontuação (0–100):**
- **Qualidade (0–70):** `PT-BR Puro (0–15)` + `Naturalidade Anti-Robô (0–20)` + `Coerência, Memória, Math42 & Anti-Loop (0–20)` + `Persona & Empatia (0–15)`.
- **Velocidade (0–30):** `TTFT (0–15: 15 pts se <= 0.8s)` + `TG t/s (0–15: 15 pts se >= 20 t/s)`.
