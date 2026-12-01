# Installation

**English** · [Español](INSTALACION.md)

planos2md lives entirely in its folder: the program, the OCR languages, and the Claude Code skill and agent. Outside it, only **Python** and **Tesseract** are installed, and two Windows shortcuts are created. Installation is done **once on each computer**.

## Requirements

| Requirement | What for | How to get it |
|---|---|---|
| Windows 10 or 11 | System it was tested on | — |
| **Python 3.13** | Running the program | [python.org/downloads](https://www.python.org/downloads/). When installing, check **"Add python.exe to PATH"**. |
| Tesseract 5 *(optional)* | Reading scans and drawings with SHX texts | The installer offers it through `winget`. Without it, planos2md still works, but those pages are left with a warning. |
| Internet *(only when installing)* | Downloading the Python libraries and Tesseract | Afterwards everything works offline. |
| Claude Code *(optional)* | Having Claude read the PDFs with planos2md | [claude.com/claude-code](https://claude.com/claude-code) |

Disk space: about 350 MB, almost all of it the `.venv` environment.

## Installing on a computer

1. Copy the project folder wherever you like, for example `D:\Tools\planos2md`. See [Moving the project to another computer](#moving-the-project-to-another-computer).
2. Double-click **`instalar.bat`**.
3. Answer **Y** if it asks about Tesseract.

The installer does the following:

| Step | What it does |
|---|---|
| Python and dependencies | Creates the `.venv` environment inside the folder and installs planos2md with the versions in `requisitos-probados.txt`. If it finds a `.venv` copied from another computer, it rebuilds it. |
| OCR | If Tesseract is missing, it offers to install it. The languages (Spanish and English) already come in `ocr\tessdata`. |
| Windows shortcuts | Creates **Send to → PDF to Markdown** and **Start menu → PDF to Markdown**. |
| Claude Code | Nothing to install: the skill and the agent are in `.claude\`, inside the project. |
| Check | Runs `planos2md --version`. |

At the end you should see `== Done`. If something fails, the message says what is missing. See also [Troubleshooting](#troubleshooting).

**Language of the installer.** Its messages and the name of the shortcuts are in English or Spanish, chosen in the same order as the program: the `-Language` option, the `PLANOS2MD_LANG` environment variable, the language chosen in the window, and English if there is nothing else. In Spanish, the shortcuts are called **PDF a Markdown**. Running the installer again in the other language replaces the shortcuts, so you never end up with two.

### Installer options

From PowerShell, in the project folder:

```bash
powershell -ExecutionPolicy Bypass -File instalar.ps1 -NoPrompt -NoShortcuts
```

| Option | Effect |
|---|---|
| `-NoPrompt` | Asks nothing: installs Tesseract if it is missing. |
| `-NoShortcuts` | Does not create the Windows shortcuts (useful on servers or for testing). |
| `-GlobalSkill` | Also copies the skill to `%USERPROFILE%\.claude\skills\planos2md`, so Claude Code uses it **in any folder**, not just the project's. Apart from the shortcuts, it is the only option that writes outside the project. |
| `-Language en` / `-Language es` | Language of the messages and of the shortcut names. |

Each option also has a Spanish name: `-SinPreguntas`, `-SinAccesos`, `-SkillGlobal` and `-Idioma`. `desinstalar.ps1` and `empaquetar.ps1` accept `-Language` too.

## Moving the project to another computer

1. On the original computer, double-click **`empaquetar.bat`**. It creates `dist\planos2md-YYYY-MM-DD.zip` (about 3 MB). The package **does not include**:
   - `.venv`: it does not work on another PC and the installer rebuilds it;
   - `pruebas_reales`: it holds conversions of client drawings;
   - `.git`: the repository history;
   - the caches.
2. Take the `.zip` to the other computer and unzip it.
3. Install Python 3.13 and double-click `instalar.bat`.

You can also copy the folder by hand (USB, OneDrive, network). Copying the `.venv` does no harm: the installer detects it and rebuilds it. Do avoid copying `pruebas_reales` if the other computer is not yours.

## Using Claude Code with the project

The skill (`.claude/skills/planos2md/SKILL.md`) and the agent (`.claude/agents/lector-planos.md`) turn on by themselves when you **open Claude Code in the project folder**:

- **Desktop app:** open the project folder as the working folder.
- **Terminal:**

```bash
cd D:\Tools\planos2md
```

```bash
claude
```

The PDFs can be anywhere: give Claude the full path.

### Stop Claude from asking for permission every time (optional)

Claude Code asks for confirmation before running a program. To stop it asking for planos2md, create the file `.claude\settings.json` inside the project with this content:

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

It only authorizes those two programs of the project. It is your decision: the project does not ship this file.

## Adding other OCR languages

1. Download the language model from [github.com/tesseract-ocr/tessdata_fast](https://github.com/tesseract-ocr/tessdata_fast). For example, `por.traineddata` (Portuguese) or `fra.traineddata` (French).
2. Copy it into `ocr\tessdata\`. It will travel with the project.
3. Use it with `--ocr spa+eng+por` in the console. The window uses `spa+eng`.

## Updating

1. Replace the project files with the new version, keeping your `pruebas_reales` folder if you use it.
2. Run `instalar.bat` again: it updates the dependencies and the shortcuts.

## Uninstalling

1. Double-click **`desinstalar.bat`**: it removes the Windows shortcuts (in either language) and, if it was installed with `-GlobalSkill`, the global copy of the skill.
2. Delete the project folder.
3. *(Optional)* Remove Tesseract:

```bash
winget uninstall UB-Mannheim.TesseractOCR
```

The `.md` files you generated stay where they are.

## Troubleshooting

| Symptom | Likely cause | What to do |
|---|---|---|
| "Python 3.13 was not found" | Python is not installed or not on the PATH | Install it checking "Add python.exe to PATH" and run `instalar.bat` again. |
| "Installing the dependencies failed" | No internet, or a proxy | Connect and try again. With a proxy: configure `pip` (`pip config set global.proxy …`). |
| The window does not open from "Send to" | The project folder was moved after installing | Run `instalar.bat` again from the new location. |
| "PDF to Markdown" does not appear in "Send to" | Explorer did not reload the list | Close and reopen Explorer. |
| "Tesseract not installed" in the window | Tesseract is missing | `winget install UB-Mannheim.TesseractOCR`, or run `instalar.bat` and answer Y. |
| Scanned pages say "No text (OCR required)" | OCR turned off or no Tesseract | Check the OCR box in the window, or do not use `--no-ocr`. |
| "is password-protected" | The PDF has an opening password | Open it in your viewer, save it without a password and convert it. |
| Claude Code does not use planos2md | Claude Code was not opened in the project folder | Open it in this folder, or install with `-GlobalSkill`. |
| Claude says `./.venv/Scripts/planos2md.exe` does not exist | The project is not installed on that computer | Run `instalar.bat`. |
| The window looks blurry or very small | Unusual display scaling | Report it with a screenshot; the window adapts to 100–200 %. |

To check the installation by hand, in the project folder:

```bash
.venv\Scripts\planos2md.exe --version
```

```bash
.venv\Scripts\python.exe -m pytest
```
