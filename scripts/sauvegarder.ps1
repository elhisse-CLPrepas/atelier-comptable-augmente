[CmdletBinding()]
param([Parameter(Mandatory=$true)][string]$Destination, [string]$Reprise = '')
. (Join-Path $PSScriptRoot 'commun-kit.ps1')
try {
    $contexte = Get-ContexteAtelier $Reprise
    Invoke-KitAtelier -ArgumentsKit @('backup','--database',$contexte.Database,'--base',$contexte.Base,'--destination',$Destination)
    Write-Host 'Sauvegarde complète vérifiée. Conserver tout le répertoire et sauvegarde.json.'
    exit 0
} catch { Write-Error $_ -ErrorAction Continue; exit 1 }
