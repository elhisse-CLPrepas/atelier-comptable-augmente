[CmdletBinding()]
param()
$ErrorActionPreference = 'Stop'
$racine = Split-Path -Parent $PSScriptRoot
$env:PYTHONIOENCODING = 'utf-8'
Push-Location $racine
try {
    & uv sync --locked
    if ($LASTEXITCODE -ne 0) { throw 'Préparation Python interrompue' }
    & npm.cmd --prefix frontend ci
    if ($LASTEXITCODE -ne 0) { throw 'Préparation frontend interrompue' }
    & npm.cmd --prefix frontend run typecheck
    if ($LASTEXITCODE -ne 0) { throw 'Typecheck interrompu' }
    & npm.cmd --prefix frontend run build
    if ($LASTEXITCODE -ne 0) { throw 'Build interrompu' }
    & .venv\Scripts\python.exe scripts/preparer_supports_m1.py
    if ($LASTEXITCODE -ne 0) { throw 'Supports interrompus' }
    & .venv\Scripts\python.exe scripts/preparer_livraison_a5.py
    if ($LASTEXITCODE -ne 0) { throw 'Livraison interrompue' }
    Write-Host 'Copie préparée. Première base vide : scripts\demarrer-atelier.ps1 -Initialiser'
} finally { Pop-Location }
