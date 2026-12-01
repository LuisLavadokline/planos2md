# planos2md

Convierte PDFs de ingeniería civil (planos, memorias, especificaciones) a Markdown compacto para que Claude los lea con menos tokens. Todo local: nada se envía a servicios en la nube.

## Leer PDFs técnicos

- Usa la skill `planos2md` (`.claude/skills/planos2md/SKILL.md`): convertir con `./.venv/Scripts/planos2md.exe "<pdf>" --solo-nuevos`, leer el `.md` y recortar con `./.venv/Scripts/planos2md-recorte.exe` solo si hace falta ver el dibujo. Nunca abras el PDF con Read.
- Para juegos grandes o carpetas, delega en el agente `lector-planos` (`.claude/agents/lector-planos.md`).
- Si falta `.venv`, el proyecto no está instalado en esta computadora: ver `docs/INSTALACION.md`.

## Desarrollo

- Código en `planos2md/`, pruebas en `tests/` (generan PDFs sintéticos con `tests/muestras.py`).
- Pruebas: `./.venv/Scripts/python.exe -m pytest`
- Código, comentarios y nombres en español; documentación en inglés y español (ver abajo); valores por defecto que funcionen sin configurar.
- La ventana está en inglés (por defecto) y español: sus textos y los avisos del motor van en `planos2md/locales/en.py` y `es.py` (siempre los dos) y se piden con `t("clave")` o `Mensaje("clave", ...)`; nunca texto fijo en el código. La consola (`planos2md`, `planos2md-recorte`) también: `--idioma`, `PLANOS2MD_LANG` o el idioma de la ventana; inglés si no hay nada. El `.md` generado tiene su propio idioma, aparte del de la interfaz: `--idioma-md`, `PLANOS2MD_MD_LANG` o el elegido en la ventana; inglés si no hay nada. Las opciones de la consola tienen nombre en español y en inglés (`i18n.opcion`). La documentación principal está en inglés (`README.md`, `docs/INSTALL.md`, `USAGE.md`, `DEVELOPMENT.md`) con su versión en español (`README.es.md`, `docs/INSTALACION.md`, `USO.md`, `DESARROLLO.md`): al cambiar una, cambia también la otra. Los mensajes de los `.ps1` van en los dos idiomas (`idioma.ps1`). Plan por fases: `docs/proposals/desktop-app-languages.md`.
- Versiones probadas en `requisitos-probados.txt`: PyMuPDF 2.x es necesario (`find_tables(use_layout=False)`).
- Arquitectura y decisiones: `docs/DESARROLLO.md` (en inglés: `docs/DEVELOPMENT.md`).
- `pruebas_reales/` guarda conversiones de planos de clientes: no se versiona ni se comparte.
