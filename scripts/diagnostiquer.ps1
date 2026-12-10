[CmdletBinding()]
param([ValidateRange(1024,65535)][int]$Port = 8000, [string]$Reprise = '')
. (Join-Path $PSScriptRoot 'commun-kit.ps1')
try {
    $contexte = Get-ContexteAtelier $Reprise
    Invoke-KitAtelier -ArgumentsKit @('diagnostic','--database',$contexte.Database,'--base',$contexte.Base,'--port',"$Port")
    Write-Host 'Diagnostic terminé. Python, dépendances, schéma, build et port vérifiés.'
    Write-Host 'Chemin du kit :' $script:RacineAtelier
    if (Get-Command node -ErrorAction SilentlyContinue) { & node --version }
    else { Write-Host 'Node absent : inutile au démarrage du build déjà préparé.' }
    exit 0
} catch { Write-Error $_ -ErrorAction Continue; exit 1 }
