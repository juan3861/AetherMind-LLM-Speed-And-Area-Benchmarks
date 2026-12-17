# ==============================================================================
# AETHERMIND — REPRODUCIBLE BUILD: ik_llama.cpp 7b101f5 (Clang 23.1.2 ThinLTO)
# Target Hardware: Intel Xeon E5-2697 v3 (Haswell-EP AVX2/FMA/F16C/BMI2)
# Patches Included:
#   1. Native Windows 2 MiB Hardware Large Pages (VirtualAlloc MEM_LARGE_PAGES)
#   2. Surgical IK_ONLY_QUANTIZE_FLOAT=1 hook in llama-quantize.cpp
#   3. Clang 23 / LLVM-MinGW UCRT Windows header fixes
# ==============================================================================
param(
    [string]$SrcDir   = "F:\tools\ik_llama_src",
    [string]$BuildDir = "F:\tools\ik_llama_clang_lto_build",
    [string]$LlvmBin  = "F:\tools\llvm-mingw-20260922-ucrt-x86_64\bin",
    [string]$PatchPath = "$PSScriptRoot\..\patches\ik_llama_7b101f5_win_largepages_and_bf16_surgery.patch",
    [int]$Jobs = 12
)

$ErrorActionPreference = "Stop"
$env:PATH = "$LlvmBin;$env:PATH"

if (-not (Test-Path $SrcDir)) {
    git clone https://github.com/ikawrakow/ik_llama.cpp.git $SrcDir
    git -C $SrcDir checkout 7b101f5
}

Write-Host "=== [1/3] Aplicando patch AetherMind (Large Pages 2MB + IK_ONLY_QUANTIZE_FLOAT) ==="
$check = git -C $SrcDir apply --check $PatchPath 2>&1
if ($LASTEXITCODE -eq 0) {
    git -C $SrcDir apply $PatchPath
    Write-Host "Patch aplicado com sucesso."
} else {
    Write-Host "Patch ja aplicado ou arvore modificada: $check"
}

Write-Host "=== [2/3] Configurando CMake (Clang 23.1.2 + Ninja + ThinLTO + Haswell AVX2 + OpenMP OFF) ==="
# Nota critica no Windows: -DGGML_OPENMP=OFF + -mstackrealign elimina 0xC0000005 por desalinhamento AVX2 do libgomp!
$cFlags = "-D_WIN32_WINNT=0x0A00 -DWINVER=0x0A00 -mstackrealign -march=haswell -fomit-frame-pointer -flto=thin"
$ldFlags = "-flto=thin -fuse-ld=lld"

cmake -S $SrcDir -B $BuildDir -G Ninja `
    -DCMAKE_BUILD_TYPE=Release `
    -DCMAKE_C_COMPILER="$LlvmBin\clang.exe" `
    -DCMAKE_CXX_COMPILER="$LlvmBin\clang++.exe" `
    -DCMAKE_C_FLAGS="$cFlags" `
    -DCMAKE_CXX_FLAGS="$cFlags" `
    -DCMAKE_EXE_LINKER_FLAGS="$ldFlags" `
    -DCMAKE_SHARED_LINKER_FLAGS="$ldFlags" `
    -DGGML_OPENMP=OFF `
    -DGGML_NATIVE=ON `
    -DGGML_AVX2=ON `
    -DGGML_FMA=ON `
    -DGGML_F16C=ON `
    -DGGML_BMI2=ON `
    -DGGML_IQK_FA_ALL_QUANTS=ON `
    -DGGML_VULKAN=OFF `
    -DLLAMA_BUILD_SERVER=ON `
    -DLLAMA_BUILD_EXAMPLES=ON

Write-Host "=== [3/3] Compilando llama-server e llama-quantize ($Jobs jobs) ==="
cmake --build $BuildDir --target llama-server llama-quantize -j $Jobs
Write-Host "BUILD_OK: $BuildDir\bin\llama-server.exe"
