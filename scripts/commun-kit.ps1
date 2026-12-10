Set-StrictMode -Version Latest
$ErrorActionPreference = 'Stop'
$script:RacineAtelier = Split-Path -Parent $PSScriptRoot
$script:PythonAtelier = Join-Path $script:RacineAtelier '.venv\Scripts\python.exe'
if (-not (Test-Path -LiteralPath $script:PythonAtelier -PathType Leaf)) {
    throw 'Environnement absent. Préparer cette copie avec uv sync --locked avant la séance.'
}
$env:PYTHONIOENCODING = 'utf-8'
[Console]::OutputEncoding = New-Object System.Text.UTF8Encoding($false)

function Get-ContexteAtelier([string]$Reprise) {
    $base = $script:RacineAtelier
    if ($Reprise) { $base = (Resolve-Path -LiteralPath $Reprise).Path }
    return @{ Base = $base; Database = (Join-Path $base 'data\atelier.sqlite3') }
}

function Invoke-KitAtelier([string[]]$ArgumentsKit) {
    & $script:PythonAtelier (Join-Path $PSScriptRoot 'kit_atelier.py') @ArgumentsKit
    if ($LASTEXITCODE -ne 0) { throw "Opération arrêtée (code $LASTEXITCODE). Voir le message précédent." }
}
