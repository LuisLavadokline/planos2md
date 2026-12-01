# Crea un .zip del proyecto para llevarlo a otra computadora.
# Deja fuera lo que no sirve en otra PC o no debe compartirse:
#   .venv (se rehace con instalar.bat), cachés, y pruebas_reales (conversiones de planos de clientes).
# El .zip queda en la carpeta "dist" dentro del proyecto.

$ErrorActionPreference = "Stop"
$Proyecto = $PSScriptRoot
$Excluir = @(".venv", ".pytest_cache", "dist", "pruebas_reales", "__pycache__", "planos2md.egg-info")

$destino = Join-Path $Proyecto "dist"
New-Item -ItemType Directory -Force -Path $destino | Out-Null
$zip = Join-Path $destino ("planos2md-" + (Get-Date -Format "yyyy-MM-dd") + ".zip")
if (Test-Path $zip) { Remove-Item $zip }

$temporal = Join-Path ([IO.Path]::GetTempPath()) ("planos2md-" + [Guid]::NewGuid())
$copia = Join-Path $temporal "planos2md"
New-Item -ItemType Directory -Force -Path $copia | Out-Null
try {
    Get-ChildItem -Path $Proyecto -Recurse -Force -File | Where-Object {
        $relativa = $_.FullName.Substring($Proyecto.Length + 1)
        -not ($relativa.Split([IO.Path]::DirectorySeparatorChar) | Where-Object { $Excluir -contains $_ })
    } | ForEach-Object {
        $relativa = $_.FullName.Substring($Proyecto.Length + 1)
        $nuevo = Join-Path $copia $relativa
        New-Item -ItemType Directory -Force -Path (Split-Path $nuevo -Parent) | Out-Null
        Copy-Item $_.FullName $nuevo
    }
    Compress-Archive -Path $copia -DestinationPath $zip
} finally {
    Remove-Item -Recurse -Force $temporal
}
$mb = [Math]::Round((Get-Item $zip).Length / 1MB, 1)
Write-Host "Listo: $zip ($mb MB)"
Write-Host "En la otra computadora: descomprimir, instalar Python 3.13 y hacer doble clic en instalar.bat."
