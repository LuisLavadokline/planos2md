# Quita lo que planos2md crea fuera de su carpeta: los accesos ("Enviar a" y menú Inicio)
# y, si se instaló con -SkillGlobal, la copia de la skill en %USERPROFILE%\.claude\skills.
# No borra el proyecto, el entorno .venv, Tesseract ni los .md ya generados.

$NombreAcceso = "PDF a Markdown (planos2md).lnk"
foreach ($carpeta in [Environment]::GetFolderPath("SendTo"), [Environment]::GetFolderPath("Programs")) {
    $acceso = Join-Path $carpeta $NombreAcceso
    if (Test-Path $acceso) {
        Remove-Item $acceso
        Write-Host "Quitado: $acceso"
    }
}
$skill = Join-Path $env:USERPROFILE ".claude\skills\planos2md"
if (Test-Path $skill) {
    Remove-Item -Recurse $skill
    Write-Host "Quitada la copia global de la skill: $skill"
}
Write-Host "Listo. Para desinstalar Tesseract: winget uninstall UB-Mannheim.TesseractOCR"
Write-Host "Para borrar el programa por completo, elimina la carpeta del proyecto."
