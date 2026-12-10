[CmdletBinding()]
param(
    [ValidateRange(1024,65535)][int]$Port = 8000,
    [string]$Reprise = '',
    [switch]$Initialiser,
    [switch]$SansNavigateur,
    [ValidateRange(0,86400)][int]$ArretApresSecondes = 0
)
. (Join-Path $PSScriptRoot 'commun-kit.ps1')
$processusAtelier = $null
$nomsEnvironnement = @('ATELIER_DATABASE_URL','ATELIER_STATIC_DIR','ATELIER_IDENTITY_DIR')
$ancienEnvironnement = @{}
foreach ($nom in $nomsEnvironnement) { $ancienEnvironnement[$nom] = [Environment]::GetEnvironmentVariable($nom,'Process') }
try {
    $contexte = Get-ContexteAtelier $Reprise
    if ($Initialiser) {
        if ($Reprise -or (Test-Path -LiteralPath $contexte.Database)) { throw '-Initialiser est réservé à une nouvelle base de la copie préparée.' }
        New-Item -ItemType Directory -Force (Split-Path -Parent $contexte.Database) | Out-Null
        $env:ATELIER_DATABASE_URL = 'sqlite:///' + $contexte.Database.Replace('\','/')
        Push-Location $script:RacineAtelier
        try {
            & $script:PythonAtelier -m alembic upgrade head
            if ($LASTEXITCODE -ne 0) { throw 'Initialisation refusée ; consulter la migration.' }
        } finally { Pop-Location }
    }
    Invoke-KitAtelier -ArgumentsKit @('diagnostic','--database',$contexte.Database,'--base',$contexte.Base,'--port',"$Port")
    $env:ATELIER_DATABASE_URL = 'sqlite:///' + $contexte.Database.Replace('\','/')
    $env:ATELIER_STATIC_DIR = Join-Path $contexte.Base 'frontend\dist'
    $env:ATELIER_IDENTITY_DIR = Join-Path $contexte.Base 'frontend\public\identite'
    $journaux = Join-Path $script:RacineAtelier 'data\journaux'
    New-Item -ItemType Directory -Force $journaux | Out-Null
    $identifiant = [guid]::NewGuid().ToString('N')
    $sortie = Join-Path $journaux "$identifiant-sortie.log"
    $erreurs = Join-Path $journaux "$identifiant-erreurs.log"
    # Chemins avec espaces : la liste Start-Process exige les guillemets dans les arguments.
    $arguments = @('-m','uvicorn','app.main:app','--app-dir',('"'+(Join-Path $script:RacineAtelier 'backend')+'"'),'--host','127.0.0.1','--port',"$Port")
    $processusAtelier = Start-Process -FilePath $script:PythonAtelier -ArgumentList $arguments -WorkingDirectory $script:RacineAtelier -WindowStyle Hidden -PassThru -RedirectStandardOutput $sortie -RedirectStandardError $erreurs
    $url = "http://127.0.0.1:$Port"
    $pret = $false
    for ($essai=0; $essai -lt 80; $essai++) {
        if ($processusAtelier.HasExited) { break }
        try {
            $sante = Invoke-RestMethod -Uri "$url/api/v1/sante" -TimeoutSec 1
            if ($sante.schema -eq '0002') { $pret = $true; break }
        } catch { Start-Sleep -Milliseconds 150 }
    }
    if (-not $pret) { throw "Le serveur ne démarre pas. Consulter $erreurs" }
    Write-Host "Atelier prêt : $url — PID $($processusAtelier.Id)"
    Write-Host 'Arrêt : Ctrl+C dans cette fenêtre. Cette instance uniquement sera arrêtée.'
    if (-not $SansNavigateur) { Start-Process -FilePath $url -WindowStyle Hidden | Out-Null }
    if ($ArretApresSecondes -gt 0) { Start-Sleep -Seconds $ArretApresSecondes }
    else { while (-not $processusAtelier.HasExited) { Start-Sleep -Milliseconds 500 } }
    if ($processusAtelier.HasExited -and $processusAtelier.ExitCode -ne 0) { throw "Serveur interrompu ; consulter $erreurs" }
} catch { Write-Error $_ -ErrorAction Continue; exit 1 }
finally {
    if ($null -ne $processusAtelier -and -not $processusAtelier.HasExited) {
        # Inclut le processus Python enfant du redirecteur venv Windows, uniquement notre arbre.
        & taskkill.exe /PID $processusAtelier.Id /T /F | Out-Null
        $processusAtelier.WaitForExit()
    }
    foreach ($nom in $nomsEnvironnement) { [Environment]::SetEnvironmentVariable($nom,$ancienEnvironnement[$nom],'Process') }
}
