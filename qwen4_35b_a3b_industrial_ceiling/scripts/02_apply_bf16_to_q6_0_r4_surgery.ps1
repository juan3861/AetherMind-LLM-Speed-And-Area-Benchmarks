# ==============================================================================
# AETHERMIND — CIRURGIA NUCLEAR DE SILICIO (BF16 -> Q6_0_R4) NO GGUF QWEN4-35B-A3B
# Converte SOMENTE os 190 tensores BF16 de Hyper-Connections (hc_*) + indexer
# para Q6_0_R4 (6.50 bpw, 4-row AVX2 interleaved):
#   - 722 / 912 tensores permanecem 100% bit-identicos (Q2_K, Q3_K, Q4_K, Q6_K, PLE, F32, ssm_beta_alpha BF16)
#   - Economia no arquivo: -418.37 MiB (23.824 GiB -> 23.416 GiB) / -405 MB RAM RSS
#   - Economia de trafego ativo DDR4 por token: -402.56 MiB/tok (-18.75% de 2147.19 -> 1744.63 MiB/tok)
#   - Ganho real medido em Chat PT-BR: +15.7% (12.14 -> 14.04 t/s) com 0 CJK e 8/8 experts!
# ==============================================================================
param(
    [string]$BinDir   = "F:\tools\ik_llama_clang_lto_build\bin",
    [string]$LlvmBin  = "F:\tools\llvm-mingw-20260922-ucrt-x86_64\bin",
    [string]$InputGguf  = "F:\data\models\qwen4\Huihui-Qwen4-35B-A3B-abliterated.i1-Q2_K.gguf",
    [string]$OutputGguf = "F:\data\models\qwen4\Huihui-Qwen4-35B-A3B-abliterated.i1-Q2_K-HC_Q6_0_R4.gguf",
    [int]$Threads = 12
)

$ErrorActionPreference = "Stop"
$env:PATH = "$BinDir;$LlvmBin;$env:PATH"
$env:IK_ONLY_QUANTIZE_FLOAT = "1"

$quantBin = Join-Path $BinDir "llama-quantize.exe"
if (-not (Test-Path $quantBin)) { throw "llama-quantize.exe nao encontrado em $quantBin. Rode 01_build_ik_llama_clang23_thinlto.ps1 primeiro." }
if (-not (Test-Path $InputGguf)) { throw "GGUF original nao encontrado em $InputGguf." }

Write-Host "=== Executando Cirurgia BF16 -> Q6_0_R4 (IK_ONLY_QUANTIZE_FLOAT=1, ssm_beta_alpha=bf16) ==="
& $quantBin --custom-q "ssm_beta_alpha=bf16" $InputGguf $OutputGguf Q6_0_R4 $Threads
if ($LASTEXITCODE -ne 0) { exit $LASTEXITCODE }

Write-Host "=== Verificando diferenca byte-a-byte entre GGUF original e cirurgico ==="
python "$PSScriptRoot\03_verify_gguf_surgery_bytes.py" $InputGguf $OutputGguf
