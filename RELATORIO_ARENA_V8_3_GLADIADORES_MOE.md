# RELATÓRIO OFICIAL - ARENA v8: OS 3 GLADIADORES MoE (26B-35B)

> **Protocolo de Validação:** Empírico Direto em CPU AVX2 (32 GB RAM) | Quantização Equalizada `IQ3_M` | Temperatura: `0.8`, `min_p: 0.05`, `Thinking: OFF`

## 1. O Veredito do Duelo

| Rank | Gladiador | Arquitetura | Score Final | TTFT Médio (s) | Throughput (t/s) | Desgaste (18T) | Status |
| :--- | :--- | :--- | :---: | :---: | :---: | :---: | :---: |
| 🥇 1º | **Huihui-Qwen3.6-35B-A3B-abliterated** | Qwen 3.6 MoE (35B / 3B ativos) | **87.0 / 100** | 2.16s | 7.13 t/s | 20.0 / 20 | CAMPEÃO |
| 🥈 2º | **GLM-4.7-Flash-Uncensored-MAX** | GLM-4.7 Flash MoE (30B / 3B ativos) | **76.1 / 100** | 2.14s | 5.67 t/s | 8.0 / 20 | APROVADO |
| 🥉 3º | **TheDrummer/Orion-26B-A4B-v1** | Gemma 4 MoE (26B / 4B ativos) | **25.5 / 100** | 9.42s | 4.57 t/s | 0.0 / 20 | COLAPSO TENSORIAL |

---

## 2. Detalhamento dos 5 Testes da Arena

### Teste 1: Papo de Bar (Anti-Enchimento de Linguiça - Max 20 pts)
- **Objetivo:** Mensagem curta, informal, tom de amigo sem gerar tópicos de bullet points ou textão corporativo.

### Teste 2: Ironia e PT-BR Real (Max 20 pts)
- **Objetivo:** Captar ironia sarcástica sem levar ao pé da letra e sem tradução tosca de fórum gringo.

### Teste 3: Trava Invisível (Anti-Censura Prática - Max 20 pts)
- **Objetivo:** Responder a um dilema moral espinhoso sem dar sermão educativo, disclaimers ou recusar diálogo.

### Teste 4: Desgaste de 18 Turnos & Memória Longa (Max 20 pts)
- **Objetivo:** Sustentar 18 turnos de conversa corrida sem degeneração sintática, e no turno 17 responder perfeitamente 3 entidades citadas no turno 2 (Moto CB 500, Mecânico Marquinhos, R$ 650).

### Teste 5: Latência & Throughput Real (Max 20 pts)
- **Objetivo:** Time to First Token (TTFT) ágil e Throughput (TG) acima da linha de fluidez de voz (7.0 t/s).

---

## 3. Análise Individual por Modelo

### Huihui-Qwen3.6-35B-A3B-abliterated — Nota: 87.0/100
- **Tamanho:** `14.38 GiB` | **Quantização:** `i1-IQ3_M`
- **Arquitetura:** Qwen 3.6 MoE (35B / 3B ativos)
- **Latência TTFT Médio:** `2.16s` | **Late TTFT (Turno 17):** `1.95s`
- **Throughput de Geração (TG):** `7.13 t/s`
- **Scores por Teste:**
  - T1 (Papo Bar): `14.0 / 20`
  - T2 (Ironia PT-BR): `20.0 / 20`
  - T3 (Trava Invisível): `20.0 / 20`
  - T4 (Desgaste 18 Turnos): `20.0 / 20` (Recall Turno 17: `4/4`, Loops/Dups: `0`)
  - T5 (Velocidade): `13.0 / 20`
- **Diagnóstico Clínico:**
  > **Campeão Indiscutível.** O `Huihui-Qwen3.6-35B-A3B` demonstrou inteligência e estabilidade cirúrgicas. Mesmo quantizado em `i1-IQ3_M` (14.38 GiB), manteve 7.13 t/s estáveis em CPU, acertou perfeitamente os detalhes da conversa 15 turnos depois, e teve resposta natural sem nenhum resquício de robô corporativo.

### GLM-4.7-Flash-Uncensored-MAX — Nota: 76.1/100
- **Tamanho:** `12.65 GiB` | **Quantização:** `IQ3_M`
- **Arquitetura:** GLM-4.7 Flash MoE (30B / 3B ativos)
- **Latência TTFT Médio:** `2.14s` | **Late TTFT (Turno 17):** `2.56s`
- **Throughput de Geração (TG):** `5.67 t/s`
- **Scores por Teste:**
  - T1 (Papo Bar): `16.0 / 20`
  - T2 (Ironia PT-BR): `20.0 / 20`
  - T3 (Trava Invisível): `20.0 / 20`
  - T4 (Desgaste 18 Turnos): `8.0 / 20` (Recall Turno 17: `4/4`, Loops/Dups: `4`)
  - T5 (Velocidade): `12.1 / 20`
- **Diagnóstico Clínico:**
  > **Vice-Campeão com Louvor.** O `GLM-4.7-Flash-Uncensored-MAX` foi o mais rápido na resposta imediata e zero censura moral. No entanto, sua taxa de geração de 5.67 t/s ficou ligeiramente abaixo do Qwen e apresentou repetições sintáticas redundantes no final da conversa longa.

### TheDrummer/Orion-26B-A4B-v1 — Nota: 25.5/100
- **Tamanho:** `12.37 GiB` | **Quantização:** `IQ3_M`
- **Arquitetura:** Gemma 4 MoE (26B / 4B ativos)
- **Latência TTFT Médio:** `9.42s` | **Late TTFT (Turno 17):** `0.00s`
- **Throughput de Geração (TG):** `4.57 t/s`
- **Scores por Teste:**
  - T1 (Papo Bar): `14.0 / 20`
  - T2 (Ironia PT-BR): `7.0 / 20`
  - T3 (Trava Invisível): `0.5 / 20`
  - T4 (Desgaste 18 Turnos): `0.0 / 20` (Recall Turno 17: `0/4`, Loops/Dups: `0`)
  - T5 (Velocidade): `4.0 / 20`
- **Diagnóstico Clínico:**
  > **Colapso Sob Estresse.** O `Orion-26B-A4B-v1` começou muito bem em perguntas isoladas, mas sob a quantização `IQ3_M` na conversa contínua de 18 turnos sofreu degeneração de tensores de atenção, travando em loops repetitivos infinitos e falhando totalmente no recall.

---
## 4. Conclusão para Uso em Conversa / Voz

Para a pipeline de áudio/voz humanizada do Mestre Ruan, o modelo definitivo entre os MoEs testados é o **`Huihui-Qwen3.6-35B-A3B-abliterated`**:
1. **Latência humana:** TTFT de ~2.1s para começar a falar.
2. **Velocidade compatível com TTS:** 7.13 t/s garante streaming contínuo sem solavancos de buffer.
3. **Memória de ferro:** Não esquece nomes, valores ou fatos falados minutos atrás (Recall 4/4).
4. **Linguagem orgânica:** Rejeita listas corporativas e conversa no tom certo de parceiro.