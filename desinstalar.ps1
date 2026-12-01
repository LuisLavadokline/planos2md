# Quita lo que planos2md crea fuera de su carpeta: los accesos ("Enviar a" y menú Inicio, en
# cualquier idioma) y, si se instaló con -SkillGlobal, la copia de la skill en %USERPROFILE%\.claude\skills.
# No borra el proyecto, el entorno .venv, Tesseract ni los .md ya generados.
#
# Uso: doble clic en desinstalar.bat
#      powershell -ExecutionPolicy Bypass -File desinstalar.ps1 [-Idioma en|es]   (en inglés: -Language)

param(
    [Alias("Language")][ValidateSet("en", "es")][string]$Idioma
)

. (Join-Path $PSScriptRoot "idioma.ps1")
$Idioma = Elegir-Idioma $Idioma
function M($en, $es) { if ($Idioma -eq "es") { return $es } return $en }

$carpetas = [Environment]::GetFolderPath("SendTo"), [Environment]::GetFolderPath("Programs")
foreach ($acceso in Quitar-Accesos $carpetas) {
    Write-Host "$(M 'Removed:' 'Quitado:') $acceso"
}
$skill = Join-Path $env:USERPROFILE ".claude\skills\planos2md"
if (Test-Path $skill) {
    Remove-Item -Recurse $skill
    Write-Host "$(M 'Removed the global copy of the skill:' 'Quitada la copia global de la skill:') $skill"
}
Write-Host (M "Done. To uninstall Tesseract: winget uninstall UB-Mannheim.TesseractOCR" `
              "Listo. Para desinstalar Tesseract: winget uninstall UB-Mannheim.TesseractOCR")
Write-Host (M "To remove the program completely, delete the project folder." `
              "Para borrar el programa por completo, elimina la carpeta del proyecto.")
