# Idioma de los scripts de Windows (instalar, desinstalar, empaquetar). Se carga con:  . .\idioma.ps1
# Mismo orden que el programa: el parámetro -Idioma, la variable PLANOS2MD_LANG,
# el idioma elegido en la ventana (%APPDATA%\planos2md\config.json) y, si no hay nada, inglés.

# Nombre de los accesos de "Enviar a" y del menú Inicio en cada idioma.
$NombresAcceso = @{
    "en" = "PDF to Markdown (planos2md).lnk"
    "es" = "PDF a Markdown (planos2md).lnk"
}

function Normalizar-Idioma($codigo) {
    # "es", "ES", "es_ES" o "es-MX" -> "es"; $null si no es un idioma disponible.
    if (-not $codigo) { return $null }
    $corto = ("$codigo".Trim().ToLower() -split "[-_]")[0]
    if ($NombresAcceso.ContainsKey($corto)) { return $corto }
    return $null
}

function Elegir-Idioma($argumento) {
    $codigo = Normalizar-Idioma $argumento
    if ($codigo) { return $codigo }
    $codigo = Normalizar-Idioma $env:PLANOS2MD_LANG
    if ($codigo) { return $codigo }
    $base = if ($env:APPDATA) { $env:APPDATA } else { $env:USERPROFILE }
    $config = Join-Path $base "planos2md\config.json"
    try {
        $codigo = Normalizar-Idioma ([IO.File]::ReadAllText($config, [Text.Encoding]::UTF8) | ConvertFrom-Json).idioma
        if ($codigo) { return $codigo }
    } catch {
        # Sin preferencia guardada (o ilegible): inglés.
    }
    return "en"
}

function Nombre-Acceso($idioma) { return $NombresAcceso[$idioma] }

function Quitar-Accesos([string[]]$carpetas) {
    # Quita los accesos de planos2md en cualquier idioma y devuelve las rutas quitadas.
    foreach ($carpeta in $carpetas) {
        foreach ($nombre in $NombresAcceso.Values) {
            $acceso = Join-Path $carpeta $nombre
            if (Test-Path -LiteralPath $acceso) {
                Remove-Item -LiteralPath $acceso
                $acceso
            }
        }
    }
}
