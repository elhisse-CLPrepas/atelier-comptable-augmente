[CmdletBinding()]
param([Parameter(Mandatory=$true)][string]$Source, [Parameter(Mandatory=$true)][string]$Destination)
. (Join-Path $PSScriptRoot 'commun-kit.ps1')
try {
    Invoke-KitAtelier -ArgumentsKit @('restore','--source',$Source,'--destination',$Destination)
    Write-Host 'Restauration vérifiée dans un nouvel emplacement. Démarrer avec -Reprise et ce chemin.'
    exit 0
} catch { Write-Error $_ -ErrorAction Continue; exit 1 }
