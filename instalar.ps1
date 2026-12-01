# Instalador de planos2md para Windows. Se ejecuta una vez en cada computadora.
# Todo lo del programa queda dentro de esta carpeta; fuera de ella solo se crean
# los accesos de Windows ("Enviar a" y menú Inicio) y, si falta, se instala Tesseract.
#
# Uso: doble clic en instalar.bat
#      powershell -ExecutionPolicy Bypass -File instalar.ps1 [-SinPreguntas] [-SinAccesos] [-SkillGlobal] [-Idioma en|es]
#      (en inglés: -NoPrompt, -NoShortcuts, -GlobalSkill, -Language)
#
# Idioma de los mensajes y del nombre de los accesos: -Idioma, la variable PLANOS2MD_LANG,
# el idioma elegido en la ventana (%APPDATA%\planos2md\config.json) o, si no hay nada, inglés.

param(
    [Alias("NoPrompt")][switch]$SinPreguntas,  # no preguntar: instala Tesseract si falta
    [Alias("NoShortcuts")][switch]$SinAccesos,  # no crear los accesos de "Enviar a" ni del menú Inicio
    [Alias("GlobalSkill")][switch]$SkillGlobal, # copiar además la skill a %USERPROFILE%\.claude\skills (para usarla en cualquier carpeta)
    [Alias("Language")][ValidateSet("en", "es")][string]$Idioma
)

$ErrorActionPreference = "Stop"
$Proyecto = $PSScriptRoot
$Venv = Join-Path $Proyecto ".venv"
$PythonVenv = Join-Path $Venv "Scripts\python.exe"
$Ventana = Join-Path $Venv "Scripts\planos2md-gui.exe"
$Requisitos = Join-Path $Proyecto "requisitos-probados.txt"

. (Join-Path $Proyecto "idioma.ps1")
$Idioma = Elegir-Idioma $Idioma
function M($en, $es) { if ($Idioma -eq "es") { return $es } return $en }
$NombreAcceso = Nombre-Acceso $Idioma

function Paso($texto) { Write-Host "`n== $texto" -ForegroundColor Cyan }
function Bien($texto) { Write-Host "   OK  $texto" -ForegroundColor Green }
function Aviso($texto) { Write-Host "   !   $texto" -ForegroundColor Yellow }

function Preguntar($pregunta) {
    if ($SinPreguntas) { return $true }
    $respuesta = Read-Host "   $pregunta $(M '[Y/n]' '[S/n]')"
    return ($respuesta -eq "" -or $respuesta -match "^[sSyY]")
}

function Crear-Acceso($ruta, $destino, $descripcion) {
    $shell = New-Object -ComObject WScript.Shell
    $acceso = $shell.CreateShortcut($ruta)
    $acceso.TargetPath = $destino
    $acceso.WorkingDirectory = $Proyecto
    $acceso.Description = $descripcion
    $acceso.Save()
}

function Ejecutar-Silencioso([string[]]$comando) {
    # Ejecuta un programa y devuelve su salida, o $null si falla. Un programa que
    # escribe errores no debe cortar el instalador (en PowerShell 5.1 lo haría).
    $anterior = $ErrorActionPreference
    $ErrorActionPreference = "Continue"
    try {
        $salida = & $comando[0] $comando[1..($comando.Count - 1)] 2>$null
        if ($LASTEXITCODE -eq 0) { return "$salida".Trim() }
        return $null
    } catch {
        return $null
    } finally {
        $ErrorActionPreference = $anterior
    }
}

function Buscar-Python {
    # Devuelve el comando para Python 3.13, o $null.
    $version = "import sys; print('%d.%d' % sys.version_info[:2])"
    if ((Get-Command py -ErrorAction SilentlyContinue) -and (Ejecutar-Silencioso @("py", "-3.13", "-c", $version)) -eq "3.13") {
        return @("py", "-3.13")
    }
    if ((Get-Command python -ErrorAction SilentlyContinue) -and (Ejecutar-Silencioso @("python", "-c", $version)) -eq "3.13") {
        return @("python")
    }
    return $null
}

# 1. Python y dependencias ---------------------------------------------------
Paso (M "Python and dependencies" "Python y dependencias")
# Un .venv copiado desde otra computadora no sirve (guarda rutas de la otra PC): se rehace.
if (Test-Path $PythonVenv) {
    if ($null -eq (Ejecutar-Silencioso @($PythonVenv, "-c", "print('ok')"))) {
        Aviso (M "The .venv environment comes from another computer; it will be recreated." "El entorno .venv es de otra computadora; se vuelve a crear.")
        Remove-Item -Recurse -Force $Venv
    }
} elseif (Test-Path $Venv) {
    Remove-Item -Recurse -Force $Venv
}
if (-not (Test-Path $PythonVenv)) {
    $python = Buscar-Python
    if ($null -eq $python) {
        Aviso (M "Python 3.13 was not found. Install it from https://www.python.org (check 'Add python.exe to PATH') and run this installer again." `
                 "No se encontró Python 3.13. Instálalo desde https://www.python.org (marca 'Add python.exe to PATH') y vuelve a ejecutar este instalador.")
        exit 1
    }
    if ($python.Count -gt 1) { & $python[0] $python[1] -m venv $Venv } else { & $python[0] -m venv $Venv }
    Bien (M "Environment created in .venv" "Entorno creado en .venv")
}
& $PythonVenv -m pip install --quiet --upgrade pip
& $PythonVenv -m pip install --quiet -c $Requisitos -e "$Proyecto[dev]"
if ($LASTEXITCODE -ne 0) {
    Aviso (M "Installing the dependencies failed (is there an internet connection?)." "Falló la instalación de dependencias (¿hay conexión a internet?).")
    exit 1
}
Bien (M "planos2md installed with the tested versions" "planos2md instalado con las versiones probadas")

# 2. OCR (opcional) ------------------------------------------------------------
Paso (M "OCR for scans and drawings with SHX texts" "OCR para escaneos y planos con textos SHX")
$tesseract = Get-Command tesseract -ErrorAction SilentlyContinue
if ($null -eq $tesseract -and -not (Test-Path "$env:ProgramFiles\Tesseract-OCR\tesseract.exe")) {
    if (Preguntar (M "Tesseract is not installed. Install it with winget?" "Tesseract no está instalado. ¿Instalarlo con winget?")) {
        winget install --id UB-Mannheim.TesseractOCR --source winget --exact --silent --accept-package-agreements --disable-interactivity
    }
}
if ($tesseract -or (Test-Path "$env:ProgramFiles\Tesseract-OCR\tesseract.exe")) {
    Bien (M "Tesseract found (the Spanish and English languages come in ocr\tessdata)" "Tesseract encontrado (los idiomas español e inglés vienen en ocr\tessdata)")
} else {
    Aviso (M "No Tesseract: planos2md still works, but scans will be left with a warning." "Sin Tesseract: planos2md funciona igual, pero los escaneos quedarán con un aviso.")
}

# 3. Accesos de Windows ----------------------------------------------------------
Paso (M "Windows shortcuts" "Accesos de Windows")
if ($SinAccesos) {
    Aviso (M "Skipped (-NoShortcuts)." "Omitidos (-SinAccesos).")
} else {
    $enviarA = [Environment]::GetFolderPath("SendTo")
    $inicio = [Environment]::GetFolderPath("Programs")
    # El acceso en el otro idioma (de una instalación anterior) se quita, para no tener dos.
    Quitar-Accesos @($enviarA, $inicio) | Out-Null
    Crear-Acceso (Join-Path $enviarA $NombreAcceso) $Ventana (M "Converts the chosen PDFs to Markdown for Claude" "Convierte los PDFs elegidos a Markdown para Claude")
    Bien (M "Right-click a PDF > Send to > PDF to Markdown" "Clic derecho en un PDF > Enviar a > PDF a Markdown")
    Crear-Acceso (Join-Path $inicio $NombreAcceso) $Ventana (M "Window to convert PDFs to Markdown for Claude" "Ventana para convertir PDFs a Markdown para Claude")
    Bien (M "Start menu > PDF to Markdown" "Menú Inicio > PDF a Markdown")
}

# 4. Claude Code -----------------------------------------------------------------
Paso "Claude Code"
Bien (M "The skill and the agent are already in the project's .claude folder: open Claude Code in this folder." `
        "La skill y el agente ya están en la carpeta .claude del proyecto: abre Claude Code en esta carpeta.")
if ($SkillGlobal) {
    # Copia para usar la skill desde cualquier carpeta: con rutas absolutas a este proyecto.
    $carpetaSkill = Join-Path $env:USERPROFILE ".claude\skills\planos2md"
    New-Item -ItemType Directory -Force -Path $carpetaSkill | Out-Null
    $skill = [IO.File]::ReadAllText((Join-Path $Proyecto ".claude\skills\planos2md\SKILL.md"), [Text.Encoding]::UTF8)
    $scripts = (Join-Path $Venv "Scripts").Replace("\", "/") + "/"
    $skill = $skill.Replace("./.venv/Scripts/", $scripts)
    [IO.File]::WriteAllText((Join-Path $carpetaSkill "SKILL.md"), $skill, (New-Object Text.UTF8Encoding $false))
    Bien "$(M 'Skill also copied to' 'Skill copiada también a') $carpetaSkill"
}

# 5. Comprobación ----------------------------------------------------------------
Paso (M "Check" "Comprobación")
& (Join-Path $Venv "Scripts\planos2md.exe") --version
if ($LASTEXITCODE -eq 0) {
    Bien (M "planos2md responds" "planos2md responde")
} else {
    Aviso (M "planos2md did not respond; check the messages above." "planos2md no respondió; revisa los mensajes de arriba.")
}

Paso (M "Done" "Listo")
Write-Host (M "   User guide: docs\USAGE.md   ·   To remove the shortcuts: desinstalar.bat`n" `
              "   Guía de uso: docs\USO.md   ·   Para quitar los accesos: desinstalar.bat`n")
