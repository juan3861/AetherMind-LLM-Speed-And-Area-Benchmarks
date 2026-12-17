# 🏆 Qwen4-35B-A3B-abliterated — Teto Industrial de Silício (Xeon E5-2697 v3 + DDR4-2133 Quad-Channel)

> **Pacote Canônico 100% Reprodutível (Patch C++ + Build Clang 23 ThinLTO + Cirurgia GGUF `BF16 -> Q6_0_R4` + Scripts OS Windows + Launchers + 6 Rodadas de Benchmarks + Provas Forenses Brutas).**

Este diretório consolida **todo o aparato de engenharia bare-metal** usado para levar o **`Huihui-Qwen4-35B-A3B-abliterated`** (35B parâmetros totais / 3B ativos, 256 experts com 8 ativos por token) do baseline de **`4.63 t/s`** (e **`6.35–7.57 t/s`** no `llama.cpp` padrão) até o **teto físico industrial de software** no nosso hardware: **`14.04–14.38 t/s` sustentados**, **`17.37–17.56 t/s` de pico** (`17.5 t/s` medidos em conversa real ao vivo no `Voice_Runtime_1.0`), **`0.936s–0.991s` TTFT**, **`85.06 t/s` de Prefill**, **`8/8` experts completos**, **`0` vazamento CJK**, **`0` loops** e **`0` travamentos TDR**.

---

## 1. Prova Física & Matemática do Teto Industrial (Modelo Roofline)

Inferência LLM autoregressiva (`batch=1`) é estritamente limitada por **largura de banda de memória (Memory Bandwidth Wall)** — não por FLOPS:

$$\text{TG}_{\text{teto}} = \frac{\text{Banda Efetiva DDR4 (GB/s)}}{\text{Bytes Lidos por Token (GB/tok)}}$$

### 1.1 Banda Física Real Medida em C Nativo (`scripts/stream_ddr4_bench.c`, arrays 512 MB > 14× L3)
- **Hardware:** `MACHINIST X99-MR9A PRO MAX V5.1` • `Intel Xeon E5-2697 v3` (`14C/28T`, Haswell-EP `0x306F2`, `AVX2/FMA/F16C/BMI2`, clock real sob AVX2 contínuo `~2.38 GHz`) • `31.84 GiB` (`4×8 GiB`) DDR4 Quad-Channel a **`2133 MT/s`**.
- **Teto físico de leitura pura DDR4 em C (sem computação LLM):**
  - `10T`: **`47.51 GB/s`** | `12T`: **`43.01 GB/s`** | `14T`: `43.57 GB/s` (jitter OS sobe sem cores livres).

### 1.2 Cirurgia Binária Verificada Byte-a-Byte (`scripts/03_verify_gguf_surgery_bytes.py`)
No `Huihui-Qwen4-35B-A3B-abliterated.i1-Q2_K.gguf` original (`912` tensores), descobrimos via análise binária que **`704.62 MiB`** de tensores de *Hyper-Connections* (`hc_*`) + `indexer` vinham em **`BF16` cru (16-bit)** sem aceleração de hardware no Haswell, desperdiçando quase **1/3 de todo o tráfego DDR4 por token**.

Aplicando nosso hook `IK_ONLY_QUANTIZE_FLOAT=1` no `llama-quantize.cpp` (`patches/ik_llama_7b101f5_win_largepages_and_bf16_surgery.patch`):
- **`722 / 912` tensores:** **100% bit-idênticos** (`Q2_K`, `Q3_K`, `Q4_K`, `Q6_K`, `PLE Q4_0`, `F32` routers/norms e `ssm_beta_alpha BF16`).
- **`190 / 912` tensores (`BF16` → `Q6_0_R4`, 6.50 bpw, kernel AVX2 4-row interleaved):** `704.62 MiB` → `286.25 MiB` (**`-418.37 MiB`** no arquivo / **`-405 MB` RAM RSS**).
- **Tráfego ativo por token (`8/256` experts, sem MTP):**
  - Antes (`i1-Q2_K` original): **`2,147.19 MiB/tok`** (`2.0969 GiB/tok` = `2.2515 GB/tok`)
  - Depois (`HC_Q6_0_R4`): **`1,744.63 MiB/tok`** (`1.7037 GiB/tok` = `1.8294 GB/tok` → **`-402.56 MiB/tok = -18.75%` de tráfego DDR4!**)

### 1.3 Por Que Chegamos ao Teto Físico de Software neste Hardware
- **Teto ideal sem computação/barreiras/KV/OS (`43.01 GB/s @ 12T ÷ 1.8294 GB/tok`):** `23.51 t/s` (impossível na física real porque assume `0.00 ms` de ALU AVX2, `0.00 ms` de KV-cache, `0.00 ms` de 40 barreiras entre 12 threads, `0.00 ms` de leitura PLE no SSD e `0%` de overhead do hipervisor VBS/HVCI).
- **O que alcançamos na prática com VBS/HVCI ainda LIGADO (pré-reboot):**
  - **Chat PT-BR sustentado (`R6_5`):** **`14.04 t/s`** (`+15.7%` sobre o controle `12.14 t/s` no mesmo binário ThinLTO!) = **`25.7 GB/s` efetivos**.
  - **Picos reais medidos (`R6_3` / `R6_6` / `Voice_Runtime_1.0` live):** **`17.37–17.56 t/s`** = **`31.8–32.1 GB/s` efetivos (`74.6%` da banda de leitura pura em C de `43.01 GB/s`!)**.
- **O único ganho extra restante está FORA do software do LLM (Hardware/OS/BIOS):**
  1. **Reboot do Windows** para ativar **VBS/HVCI OFF + Patch Nativo 2 MiB Large Pages** (já aplicados via UAC em `launchers/APLICAR_TURBO_WINDOWS_VBS_OFF_LARGEPAGES.ps1`) → projeção **`16.5–18+ t/s`**.
  2. **BIOS X99 (`Early Snoop`, Timings `CL13 @ 2133`) + X99 Turbo Boost Unlock (`2.38 -> 3.4 GHz`)** → projeção **`19.5–22+ t/s`**.
  3. **SSD NVMe M.2 PCIe 3.0 x4** (slot livre na `X99-MR9A PRO MAX`) → reduz latência PLE de `0.41 ms` para `~0.08 ms`.

---

## 2. Matriz de Refutação Empírica (Todas as 6 Rodadas — >50 Perfis Testados)

Nenhuma hipótese foi descartada no achismo — **todas** foram compiladas, rodadas e medidas neste PC:

| Abordagem Testada | Melhor Resultado Medido | Veredito | Prova Bruta |
| :--- | :---: | :--- | :--- |
| **`🏆 Round 6: ik_llama 7b101f5 Clang 23 ThinLTO + Cirurgia BF16→Q6_0_R4 + -ger + KV q8_0 + AboveNormal`** | **`14.04 t/s` Chat PT-BR / `17.56 t/s` pico / `0.936s` TTFT / `0` CJK** | **CAMPEÃO ABSOLUTO (`8/8` experts)** | [`proof_qwen4_round6_nuclear_surgery.json`](proofs/proof_qwen4_round6_nuclear_surgery.json) · [`qwen4_round6_phase2_surgery.log`](proofs/qwen4_round6_phase2_surgery.log) |
| Round 4: `ik_llama 20a6c52` Clang 23 `12T (0x5555550)` `i1-Q2_K` original (`T02`) | `14.38 t/s` Warm frio / `13.82 t/s` PT-BR / `0.991s` TTFT | Base campeã antes da cirurgia BF16 + ThinLTO | [`proof_qwen4_sota_2026_consolidated.json`](proofs/proof_qwen4_sota_2026_consolidated.json) |
| Round 6: Cirurgia mais agressiva `BF16 → Q5_0_R4` (`R6_6`) | `12.17 t/s` Warm / `10.55 t/s` PT-BR (`17.56` pico) | Perdeu em Chat PT-BR para `Q6_0_R4` (`14.04`) | [`qwen4_round6_phase2_surgery.log`](proofs/qwen4_round6_phase2_surgery.log) |
| Round 5C: Quant menor `Huihui i1-IQ2_XXS` (`IQ2_XXS_R4`, `21.18 GiB`) | `7.77–9.09 t/s` + vazamento CJK (`某些`) | ❌ Reprovado (lookup não-linear caro sem AVX-512/VNNI) | [`proof_qwen4_round5c_iq2xxs_vs_q2k.json`](proofs/proof_qwen4_round5c_iq2xxs_vs_q2k.json) |
| Round 5: Poda de experts `-ser 6,1` / `5,1` / `4,1` + `-gr` | `13.84` / `13.82` / `10.52 t/s` | Não supera `8/8` completos em `12T` | [`proof_qwen4_round5_consolidated.json`](proofs/proof_qwen4_round5_consolidated.json) |
| Round 5: Speculative `ngram-simple` | `13.72 t/s` (`0%` aceitação em PT-BR livre) | ❌ Zero ganho real em conversa aberta | [`proof_qwen4_round5_consolidated.json`](proofs/proof_qwen4_round5_consolidated.json) |
| Round 5 / 4: GPU RX 580 8GB (`-ngl 15`, `MoE-Cache 3GiB`, **Cirurgia ASI `-ot`** Atenção/SSM/KV/Output na VRAM) | Máx `4.48 t/s` (`-ot` ASI) / `4.16` (`-ngl 15`) / `2.75` (`MoE-Cache`) | ❌ **3.2× mais lento** (Polaris `gfx803` sem FP16/BF16/IntDot) | [`proof_qwen4_round5_consolidated.json`](proofs/proof_qwen4_round5_consolidated.json) · [`qwen4_round5_b13132_vk_surgery.log`](proofs/qwen4_round5_b13132_vk_surgery.log) |
| Round 3/4: MTP embutido (`blk.40.nextn`) & `DFlash2` | `4.24–6.91 t/s` em Chat PT-BR (`11.38–15.74` só em código/math) | ❌ Piora conversa livre (`+320 MiB` extra / baixa aceitação) | [`proof_huihui_qwen4_full_19_profiles.json`](proofs/proof_huihui_qwen4_full_19_profiles.json) · [`proof_qwen4_35b_dflash2_bench.json`](proofs/proof_qwen4_35b_dflash2_bench.json) |
| Round 2/3: `llama.cpp` upstream (`b13132 --repack` / `b13373`) | `8.54 t/s` (`b13132`) / `4.63 t/s` (`b13373` regressão `-52%`) | ❌ Superado em **`+65%` a `+210%`** pelo `ik_llama.cpp` Clang 23 | [`proof_qwen4_sota_2026_consolidated.json`](proofs/proof_qwen4_sota_2026_consolidated.json) |
| Round 1/2: `UD-IQ2_XXS`, `Q3_K_S`, `i1-IQ3_XXS` | `4.63 t/s` (`UD-IQ2_XXS`) / `5.07 t/s` (`Q3_K_S`) | ❌ Superados em **`3.1×`** pela pilha final | [`proof_qwen4_q3_models.json`](proofs/proof_qwen4_q3_models.json) · [`proof_qwen4_swift_mtp_huihui_q2k.json`](proofs/proof_qwen4_swift_mtp_huihui_q2k.json) |

---

## 3. Como Reproduzir Todo o Aparato Passo a Passo

```powershell
# 1. Compilar ik_llama.cpp 7b101f5 em Clang 23.1.2 ThinLTO + Patch Windows 2MB Large Pages + IK_ONLY_QUANTIZE_FLOAT
.\scripts\01_build_ik_llama_clang23_thinlto.ps1

# 2. Aplicar a Cirurgia Nuclear BF16 -> Q6_0_R4 no Huihui-Qwen4-35B-A3B-abliterated.i1-Q2_K.gguf (e verificar byte-a-byte)
.\scripts\02_apply_bf16_to_q6_0_r4_surgery.ps1

# 3. (Opcional — Administrador + 1 reboot, 100% reversivel via REVERTER_VBS_HVCI_WINDOWS.ps1) Desativar VBS/HVCI + Large Pages 2MB
.\launchers\APLICAR_TURBO_WINDOWS_VBS_OFF_LARGEPAGES.ps1

# 4. Subir o servidor campeao definitivo em prioridade AboveNormal na porta 5001
.\launchers\INICIAR_HUIHUI_QWEN4_IK_CLANG_14TPS.cmd
```

---

## 4. Inventário Completo dos Arquivos deste Pacote

| Pasta / Arquivo | Papel no Aparato |
| :--- | :--- |
| [`patches/ik_llama_7b101f5_win_largepages_and_bf16_surgery.patch`](patches/ik_llama_7b101f5_win_largepages_and_bf16_surgery.patch) | Diff C++ exato aplicado ao `ik_llama.cpp 7b101f5`: alocador nativo `VirtualAlloc(MEM_LARGE_PAGES)` 2 MiB no Windows (`ggml-backend.cpp`), hook cirúrgico `IK_ONLY_QUANTIZE_FLOAT=1` (`llama-quantize.cpp`) e fixes Clang 23 UCRT. |
| [`scripts/01_build_ik_llama_clang23_thinlto.ps1`](scripts/01_build_ik_llama_clang23_thinlto.ps1) | Script reprodutível de build Clang 23.1.2 + Ninja + ThinLTO (`-flto=thin -march=haswell -fomit-frame-pointer -mstackrealign -DGGML_OPENMP=OFF`). |
| [`scripts/02_apply_bf16_to_q6_0_r4_surgery.ps1`](scripts/02_apply_bf16_to_q6_0_r4_surgery.ps1) | Script reprodutível da cirurgia GGUF `BF16 -> Q6_0_R4` preservando `ssm_beta_alpha=bf16` e todos os demais 722 tensores. |
| [`scripts/03_verify_gguf_surgery_bytes.py`](scripts/03_verify_gguf_surgery_bytes.py) | Verificador binário GGUF v3 que audita os `912` tensores, o delta de `-418.37 MiB` e o tráfego ativo de `1,744.63 MiB/tok`. |
| [`scripts/stream_ddr4_bench.c`](scripts/stream_ddr4_bench.c) · [`scripts/audit_full_hardware.py`](scripts/audit_full_hardware.py) · [`scripts/probe_bandwidth_and_tensors.py`](scripts/probe_bandwidth_and_tensors.py) | Suíte bare-metal de auditoria de hardware, PCIe, DIMMs, SSD random 64K e banda real DDR4 em C AVX2. |
| [`scripts/bench_round6_phase2_surgery.py`](scripts/bench_round6_phase2_surgery.py) · [`scripts/bench_round6_nuclear_surgery.py`](scripts/bench_round6_nuclear_surgery.py) · [`scripts/bench_round5c_iqk_quants.py`](scripts/bench_round5c_iqk_quants.py) · [`scripts/bench_round5_silicon_ceiling.py`](scripts/bench_round5_silicon_ceiling.py) · [`scripts/bench_round5_b13132_vk_surgery.py`](scripts/bench_round5_b13132_vk_surgery.py) | Todos os scripts de benchmark empírico das Rodadas 1 a 6 e scripts de auditoria. |
| [`launchers/INICIAR_HUIHUI_QWEN4_IK_CLANG_14TPS.cmd`](launchers/INICIAR_HUIHUI_QWEN4_IK_CLANG_14TPS.cmd) · [`launchers/INICIAR_HUIHUI_QWEN4_ORIG_Q2K.cmd`](launchers/INICIAR_HUIHUI_QWEN4_ORIG_Q2K.cmd) | Launchers finais prontos (`AboveNormal`, `-t 12 -tb 20 -cm 0x5555550`, `-dple -rtr -mqkv -muge -ger`, KV `q8_0`, amostragem PT-BR limpa `temp=0.6`). |
| [`launchers/APLICAR_TURBO_WINDOWS_VBS_OFF_LARGEPAGES.ps1`](launchers/APLICAR_TURBO_WINDOWS_VBS_OFF_LARGEPAGES.ps1) · [`launchers/REVERTER_VBS_HVCI_WINDOWS.ps1`](launchers/REVERTER_VBS_HVCI_WINDOWS.ps1) | Otimização reversível do Windows (VBS/HVCI OFF + `SeLockMemoryPrivilege` 2 MiB Large Pages). |
| [`proofs/`](proofs/) | Todos os JSONs brutos de hardware (`hardware_full_audit_2026.json`, `hardware_tensors_and_bw_probe.json`), logs completos das Rodadas 4, 5, 5C e 6 e transcrição verificada do UAC. |
| [`../DOSSIER_HARDWARE_E_ACELERACAO_QWEN4_SOTA_2026.md`](../DOSSIER_HARDWARE_E_ACELERACAO_QWEN4_SOTA_2026.md) · [`../PAINEL_QWEN4_SOTA_2026_IK_LLAMA.html`](../PAINEL_QWEN4_SOTA_2026_IK_LLAMA.html) | Dossiê técnico completo e painel HTML consolidado de todas as 6 rodadas. |
