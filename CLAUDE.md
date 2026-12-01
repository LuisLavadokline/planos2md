# planos2md

Convierte PDFs de ingeniería civil (planos, memorias, especificaciones) a Markdown compacto para que Claude los lea con menos tokens. Todo local: nada se envía a servicios en la nube.

## Leer PDFs técnicos

- Usa la skill `planos2md` (`.claude/skills/planos2md/SKILL.md`): convertir con `./.venv/Scripts/planos2md.exe "<pdf>" --solo-nuevos`, leer el `.md` y recortar con `./.venv/Scripts/planos2md-recorte.exe` solo si hace falta ver el dibujo. Nunca abras el PDF con Read.
- Para juegos grandes o carpetas, delega en el agente `lector-planos` (`.claude/agents/lector-planos.md`).
- Si falta `.venv`, el proyecto no está instalado en esta computadora: ver `docs/INSTALACION.md`.

## Desarrollo

- Código en `planos2md/`, pruebas en `tests/` (generan PDFs sintéticos con `tests/muestras.py`).
- Pruebas: `./.venv/Scripts/python.exe -m pytest`
- Mensajes, comentarios y documentación en español; valores por defecto que funcionen sin configurar.
- Versiones probadas en `requisitos-probados.txt`: PyMuPDF 2.x es necesario (`find_tables(use_layout=False)`).
- Arquitectura y decisiones: `docs/DESARROLLO.md`.
- `pruebas_reales/` guarda conversiones de planos de clientes: no se versiona ni se comparte.
