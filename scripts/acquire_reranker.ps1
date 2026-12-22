# Quantized Apache-2.0 MS MARCO MiniLM-L6 cross encoder, for local CPU inference.
$ErrorActionPreference = 'Stop'
$root = Join-Path $PSScriptRoot '../artifacts/models/reranker'
New-Item -ItemType Directory -Force $root | Out-Null
$revision = '233902d25c440f23af6f7d6e94d2946bac0bee0a'
foreach ($name in 'onnx/model_quint8_avx2.onnx', 'tokenizer.json') {
    $file = Join-Path $root (Split-Path -Leaf $name)
    $url = "https://huggingface.co/cross-encoder/ms-marco-MiniLM-L6-v2/resolve/$revision/$name"
    Invoke-WebRequest -Uri $url -OutFile "$file.part" -UseBasicParsing
    Move-Item -LiteralPath "$file.part" -Destination $file -Force
}
