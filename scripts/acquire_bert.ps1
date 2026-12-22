$ErrorActionPreference = 'Stop'
$dest = Join-Path $PSScriptRoot '../artifacts/models/bert-tiny'
New-Item -ItemType Directory -Force $dest | Out-Null
$revision = '30b0a37ccaaa32f332884b96992754e246e48c5f'
foreach ($file in 'model.safetensors', 'vocab.txt', 'config.json') {
    $url = "https://huggingface.co/google/bert_uncased_L-2_H-128_A-2/resolve/$revision/$file"
    $path = Join-Path $dest $file
    Invoke-WebRequest -UseBasicParsing -Uri $url -OutFile "$path.part"
    Move-Item -LiteralPath "$path.part" -Destination $path -Force
}
