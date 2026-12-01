# Reproduces Experiment 3 on a local machine (Windows PowerShell). Requirements:
#   - the .venv of this repository (pip install -e ".[dev]") and tools/opa.exe (compliance-auditor setup-opa)
#   - Ollama with qwen3:4b-instruct (ollama pull qwen3:4b-instruct)
# Optional: a dedicated Ollama server with flash attention and an 8-bit KV cache is ~1.3x faster on 4 GB GPUs:
#   $env:OLLAMA_HOST="127.0.0.1:11435"; $env:OLLAMA_FLASH_ATTENTION="1"; $env:OLLAMA_KV_CACHE_TYPE="q8_0"; ollama serve
param(
    [string]$Model = "ollama:qwen3:4b-instruct",
    [string]$Tag = "qwen3-4b",
    [string[]]$Runs = @("offline", "heldout-agentic", "heldout-pipeline", "dev-subset-agentic", "dev-subset-offline", "heldout-no-critic")
)
$ErrorActionPreference = "Stop"
$py = ".\.venv\Scripts\python.exe"
$out = "evaluation\results"
New-Item -ItemType Directory -Force -Path $out, "reports\transcripts" | Out-Null

function Invoke-Eval([string]$Name, [string]$Suite, [string]$Llm, [string[]]$Extra) {
    Write-Host "=== $Name ($(Get-Date -Format HH:mm:ss))"
    $transcript = @()
    if ($Llm -ne "none") { $transcript = @("--transcript", "reports\transcripts\$Name.jsonl") }
    & $py -u -m compliance_auditor evaluate --suite $Suite --llm $Llm --out "$out\$Name" --label $Name @transcript @Extra
    if ($LASTEXITCODE -ne 0) { throw "evaluation $Name failed" }
}

foreach ($run in $Runs) {
    switch ($run) {
        "offline" {
            Invoke-Eval "dev_offline" "evaluation\suite.yaml" "none" @()
            Invoke-Eval "heldout_offline" "evaluation\suite_heldout.yaml" "none" @()
        }
        "heldout-agentic" { Invoke-Eval "heldout_$($Tag)_agentic" "evaluation\suite_heldout.yaml" $Model @() }
        # Experiment-2-style single pass: seed retrieval -> judge, no tool loop, no retries, no critic.
        "heldout-pipeline" { Invoke-Eval "heldout_$($Tag)_pipeline" "evaluation\suite_heldout.yaml" $Model @("--max-steps", "0", "--max-attempts", "1", "--no-critic") }
        "heldout-no-critic" { Invoke-Eval "heldout_$($Tag)_no-critic" "evaluation\suite_heldout.yaml" $Model @("--no-critic") }
        "dev-agentic" { Invoke-Eval "dev_$($Tag)_agentic" "evaluation\suite.yaml" $Model @() }
        # A 4-audit subset of the development suite (the full suite takes hours on a 4 GB GPU).
        "dev-subset-agentic" { Invoke-Eval "devsubset_$($Tag)_agentic" "evaluation\suite_dev_llm.yaml" $Model @() }
        "dev-subset-offline" { Invoke-Eval "devsubset_offline" "evaluation\suite_dev_llm.yaml" "none" @() }
    }
}
& $py -m compliance_auditor compare (Get-ChildItem "$out\*\metrics.json" | ForEach-Object FullName) --out "$out\comparison.md"
