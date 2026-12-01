# Instalación

[English](INSTALL.md) · **Español**

planos2md vive entero en su carpeta: el programa, los idiomas del OCR, la skill y el agente de Claude Code. Fuera de ella solo se instalan **Python** y **Tesseract**, y se crean dos accesos de Windows. La instalación se hace **una vez en cada computadora**.

## Requisitos

| Requisito | Para qué | Cómo conseguirlo |
|---|---|---|
| Windows 10 u 11 | Sistema donde se probó | — |
| **Python 3.13** | Ejecutar el programa | [python.org/downloads](https://www.python.org/downloads/). Al instalar, marca **«Add python.exe to PATH»**. |
| Tesseract 5 *(opcional)* | Leer escaneos y planos con textos SHX | El instalador lo ofrece con `winget`. Sin él, planos2md funciona igual, pero esas páginas quedan con un aviso. |
| Internet *(solo al instalar)* | Descargar las librerías de Python y Tesseract | Después todo funciona sin conexión. |
| Claude Code *(opcional)* | Que Claude lea los PDFs con planos2md | [claude.com/claude-code](https://claude.com/claude-code) |

Espacio: unos 350 MB, casi todo del entorno `.venv`.

## Instalar en una computadora

1. Copia la carpeta del proyecto donde quieras, por ejemplo `D:\Herramientas\planos2md`. Ver [Llevar el proyecto a otra computadora](#llevar-el-proyecto-a-otra-computadora).
2. Haz doble clic en **`instalar.bat`**.
3. Responde **S** si pregunta por Tesseract.

El instalador hace esto:

| Paso | Qué hace |
|---|---|
| Python y dependencias | Crea el entorno `.venv` dentro de la carpeta e instala planos2md con las versiones de `requisitos-probados.txt`. Si encuentra un `.venv` copiado de otra computadora, lo rehace. |
| OCR | Si falta Tesseract, ofrece instalarlo. Los idiomas (español e inglés) ya vienen en `ocr\tessdata`. |
| Accesos de Windows | Crea **Enviar a → PDF a Markdown** y **Menú Inicio → PDF a Markdown**. |
| Claude Code | Nada que instalar: la skill y el agente están en `.claude\`, dentro del proyecto. |
| Comprobación | Ejecuta `planos2md --version`. |

Al final debe aparecer `== Listo`. Si algo falla, el mensaje dice qué falta. Ver también [Solución de problemas](#solución-de-problemas).

**Idioma del instalador.** Sus mensajes y el nombre de los accesos salen en inglés o en español, elegidos en el mismo orden que el programa: la opción `-Idioma`, la variable de entorno `PLANOS2MD_LANG`, el idioma elegido en la ventana y, si no hay nada, inglés. En inglés, los accesos se llaman **PDF to Markdown**. Volver a instalar en el otro idioma reemplaza los accesos: nunca quedan dos.

### Opciones del instalador

Desde PowerShell, en la carpeta del proyecto:

```bash
powershell -ExecutionPolicy Bypass -File instalar.ps1 -SinPreguntas -SinAccesos
```

| Opción | Efecto |
|---|---|
| `-SinPreguntas` | No pregunta nada: instala Tesseract si falta. |
| `-SinAccesos` | No crea los accesos de Windows (útil en servidores o para pruebas). |
| `-SkillGlobal` | Copia además la skill a `%USERPROFILE%\.claude\skills\planos2md`, para que Claude Code la use **en cualquier carpeta**, no solo en la del proyecto. Es la única opción que escribe fuera del proyecto, aparte de los accesos. |
| `-Idioma en` / `-Idioma es` | Idioma de los mensajes y del nombre de los accesos. |

Cada opción tiene también nombre en inglés: `-NoPrompt`, `-NoShortcuts`, `-GlobalSkill` y `-Language`. `desinstalar.ps1` y `empaquetar.ps1` también aceptan `-Idioma`.

## Llevar el proyecto a otra computadora

1. En la computadora original, doble clic en **`empaquetar.bat`**. Crea `dist\planos2md-AAAA-MM-DD.zip` (unos 3 MB). El paquete **no incluye**:
   - `.venv`: no funciona en otra PC y el instalador lo rehace;
   - `pruebas_reales`: son conversiones de planos de clientes;
   - `.git`: el historial del repositorio;
   - las cachés.
2. Lleva el `.zip` a la otra computadora y descomprímelo.
3. Instala Python 3.13 y haz doble clic en `instalar.bat`.

También puedes copiar la carpeta a mano (USB, OneDrive, red). Si copias el `.venv` no pasa nada: el instalador lo detecta y lo rehace. Lo que sí conviene es no copiar `pruebas_reales` si la otra computadora no es tuya.

## Usar Claude Code con el proyecto

La skill (`.claude/skills/planos2md/SKILL.md`) y el agente (`.claude/agents/lector-planos.md`) se activan solos al **abrir Claude Code en la carpeta del proyecto**:

- **Aplicación de escritorio:** abre la carpeta del proyecto como carpeta de trabajo.
- **Terminal:**

```bash
cd D:\Herramientas\planos2md
```

```bash
claude
```

Los PDFs pueden estar en cualquier lugar: indícale a Claude la ruta completa.

### Evitar que Claude pida permiso cada vez (opcional)

Claude Code pide confirmación antes de ejecutar un programa. Para que no la pida con planos2md, crea el archivo `.claude\settings.json` dentro del proyecto con este contenido:

```json
{
  "permissions": {
    "allow": [
      "Bash(./.venv/Scripts/planos2md.exe:*)",
      "Bash(./.venv/Scripts/planos2md-recorte.exe:*)",
      "PowerShell(./.venv/Scripts/planos2md.exe:*)",
      "PowerShell(./.venv/Scripts/planos2md-recorte.exe:*)"
    ]
  }
}
```

Solo autoriza esos dos programas del proyecto. Es una decisión tuya: el proyecto no trae este archivo.

## Agregar otros idiomas al OCR

1. Descarga el modelo del idioma desde [github.com/tesseract-ocr/tessdata_fast](https://github.com/tesseract-ocr/tessdata_fast). Por ejemplo, `por.traineddata` (portugués) o `fra.traineddata` (francés).
2. Cópialo en `ocr\tessdata\`. Viajará con el proyecto.
3. Úsalo con `--ocr spa+eng+por` en la consola. La ventana usa `spa+eng`.

## Actualizar

1. Reemplaza los archivos del proyecto por la versión nueva, conservando tu carpeta `pruebas_reales` si la usas.
2. Vuelve a ejecutar `instalar.bat`: actualiza las dependencias y los accesos.

## Desinstalar

1. Doble clic en **`desinstalar.bat`**: quita los accesos de Windows (en cualquier idioma) y, si se instaló con `-SkillGlobal`, la copia global de la skill.
2. Borra la carpeta del proyecto.
3. *(Opcional)* Quita Tesseract:

```bash
winget uninstall UB-Mannheim.TesseractOCR
```

Los `.md` que generaste quedan donde están.

## Solución de problemas

| Síntoma | Causa probable | Qué hacer |
|---|---|---|
| «No se encontró Python 3.13» | Python no instalado o no está en el PATH | Instálalo marcando «Add python.exe to PATH» y vuelve a ejecutar `instalar.bat`. |
| «Falló la instalación de dependencias» | Sin internet, o un proxy | Conéctate y repite. Con proxy: configura `pip` (`pip config set global.proxy …`). |
| La ventana no se abre al usar «Enviar a» | Se movió la carpeta del proyecto después de instalar | Ejecuta de nuevo `instalar.bat` desde la nueva ubicación. |
| No aparece «PDF a Markdown» en «Enviar a» | El Explorador no recargó la lista | Cierra y vuelve a abrir el Explorador. |
| «Tesseract no instalado» en la ventana | Falta Tesseract | `winget install UB-Mannheim.TesseractOCR`, o ejecuta `instalar.bat` y responde S. |
| Las páginas escaneadas dicen «Sin texto (requiere OCR)» | OCR desactivado o sin Tesseract | Activa la casilla de OCR en la ventana, o no uses `--sin-ocr` (`--no-ocr`). |
| «está protegido con contraseña» | El PDF tiene contraseña de apertura | Ábrelo en tu visor, guárdalo sin contraseña y conviértelo. |
| Claude Code no usa planos2md | Claude Code no se abrió en la carpeta del proyecto | Ábrelo en esta carpeta, o instala con `-SkillGlobal`. |
| Claude dice que no existe `./.venv/Scripts/planos2md.exe` | El proyecto no está instalado en esa computadora | Ejecuta `instalar.bat`. |
| La ventana se ve borrosa o muy chica | Escala de pantalla poco común | Avísalo con una captura; la ventana se ajusta a 100–200 %. |

Para comprobar la instalación a mano, en la carpeta del proyecto:

```bash
.venv\Scripts\planos2md.exe --version
```

```bash
.venv\Scripts\python.exe -m pytest
```
