# Desarrollo

[English](DEVELOPMENT.md) · **Español**

Guía para mantener o ampliar planos2md.

## Flujo de una conversión

```
PDF ─► conversor.convertir_pdf
        │  por cada página:
        ├─ clasificador.medir_pagina + clasificar ─► texto | plano | plano sin texto | escaneada | vacía
        ├─ texto            ─► ruta_texto  (MarkItDown sobre esa sola página)
        ├─ plano            ─► ruta_plano  (posición de cada texto: cajetín, notas, tablas, etiquetas, cotas)
        ├─ sin texto + OCR  ─► ocr.reconocer ─► ruta_plano (planos) o texto limpio (documentos)
        │
        ├─ optimizador.quitar_repetidos   encabezados y pies que se repiten (páginas de texto)
        ├─ optimizador.extraer_comunes    lo repetido en 3 o más láminas (planos)
        └─ ensamblar: encabezado YAML + «Común a todas las láminas» + «## Página N» …
```

## Módulos (`planos2md/`)

| Módulo | Responsabilidad |
|---|---|
| `modelo.py` | Tipos compartidos: `TipoPagina`, `MetricasPagina`, `ResultadoPagina`, `ResultadoDocumento`, `ErrorConversion` (mensajes para el usuario final). |
| `i18n.py` | Idiomas de la interfaz (inglés por defecto, español): `t("clave")`, `Mensaje` (avisos y errores que se traducen al mostrarlos) y el idioma guardado en `%APPDATA%\planos2md\config.json`. También el idioma del `.md` (`idioma_md()`, `elegir_idioma_md`), que va aparte, y los dos nombres de cada opción de la consola (`opcion("--salida", "--output")`). |
| `locales/` | Catálogos de textos: `en.py` y `es.py`, con las mismas claves. |
| `clasificador.py` | Mide cada página (caracteres, trazos, cobertura de imágenes, formato de hoja) y decide su tipo. |
| `ruta_texto.py` | Páginas de documento: MarkItDown, de a una página para conservar el número de página. |
| `ruta_plano.py` | Planos: líneas de texto a partir de palabras, cajetín (campos, tablas de texto, título sin etiqueta), tablas dibujadas, notas (con sangría francesa), etiquetas y cotas. |
| `ocr.py` | Busca Tesseract y los idiomas; reconoce una página con `tesseract.exe` (o, si no está, con el motor de PyMuPDF). |
| `optimizador.py` | Reducción de tokens: repetidos, espacios, tablas compactas, párrafos cortados, datos comunes entre láminas, estimación de tokens. |
| `conversor.py` | Orquesta una conversión y arma el Markdown final. |
| `lote.py` | Lotes: qué PDFs convertir, dónde guardar, `INDEX.md`/`INDICE.md`, `--solo-nuevos`. Lo usan la consola y la ventana. |
| `cli.py` | Comando `planos2md`. Mensajes en el idioma de `i18n.elegir_idioma` (`--idioma`, `PLANOS2MD_LANG`, preferencia de la ventana, inglés). |
| `gui.py` | Ventana `planos2md-gui` (Tkinter + tkinterdnd2). Convierte en un hilo aparte y avisa a la ventana por una cola. Cambia de idioma al instante: guarda la clave de cada texto y el estado de cada fila para repintarlos. |
| `recorte.py` | Comando `planos2md-recorte`: PNG de una zona o alrededor de un texto. |

Scripts de Windows en la raíz: `instalar.ps1`, `desinstalar.ps1`, `empaquetar.ps1` e `idioma.ps1`, que comparten los tres: elige el idioma de los mensajes y el nombre de los accesos en cada idioma.

Integración con Claude Code: `.claude/skills/planos2md/SKILL.md` (procedimiento), `.claude/agents/lector-planos.md` (agente para lecturas grandes) y `CLAUDE.md` (contexto del proyecto).

## Decisiones técnicas y por qué

Cada una salió de probar con planos reales; conviene no revertirlas sin volver a probar.

| Decisión | Motivo |
|---|---|
| MarkItDown solo para páginas de texto, de a una | MarkItDown procesa el PDF entero sin marcar páginas, y en planos da una «sopa» de cotas sin contexto. |
| `find_tables(use_layout=False)` | Con `pymupdf_layout` instalado (lo trae MarkItDown), `find_tables` ejecuta un modelo de IA de diseño de página que tarda ~28 s por plano y no sirve para dibujos técnicos. Requiere PyMuPDF 2.x. |
| Descartar tablas > 25 % de la hoja o < 100×40 pt | Sin el modelo, el marco de la hoja se detecta como una tabla gigante, y las burbujas de ejes como tablas diminutas. |
| Texto de las celdas por el centro de cada palabra | `tabla.extract()` y `get_textbox()` mezclan letras de la fila vecina («Z-1» salía «Z 1 -»). |
| Líneas armadas desde palabras, cortadas por huecos grandes | El OCR une en una línea textos que solo comparten la altura, en extremos opuestos de la hoja. |
| `tesseract.exe --psm 11` para planos y `--psm 3` para documentos | El OCR incorporado en PyMuPDF (modo de documento) descarta las zonas con recuadros: se perdían el cajetín y las tablas. |
| Coordenadas «visibles» (con `rotation_matrix`) | Muchos PDFs de AutoCAD vienen con la hoja rotada 90°. `get_text`/`search_for` dan coordenadas sin rotar; `find_tables` y `get_pixmap(clip=…)` usan las visibles. |
| Tablas de texto en el cajetín por el encabezado `NO. … DATE` | Los registros de emisiones y revisiones suelen no tener líneas dibujadas. |
| Título de lámina sin etiqueta: el texto grande más bajo del cajetín | Varias oficinas no ponen «SHEET TITLE»; arriba suele ir el nombre del proyecto. |
| Datos comunes por párrafo y por fila de campos | En un juego de planos el rótulo y los consultores se repiten idénticos en cada hoja. |
| Recortes ≤ 1568 px y ≤ 1,15 MP | Es lo que Claude aprovecha: más resolución no mejora la lectura y solo gasta. |
| Idiomas del OCR en `ocr/tessdata` | Viajan con el proyecto: no hay que descargarlos en cada computadora. |
| Versiones fijas en `requisitos-probados.txt` | PyMuPDF cambia su API entre versiones mayores (p. ej. `use_layout`). |
| El idioma del `.md` va como argumento (`convertir_pdf(..., idioma=)`) | La ventana puede mostrarse en un idioma y escribir el `.md` en otro; el motor nunca usa el idioma de la interfaz para el `.md`. |

## Pruebas

```bash
.venv\Scripts\python.exe -m pytest
```

- Unas 130 pruebas, unos 30 s. Las de OCR se omiten si falta Tesseract y las de la ventana si no hay pantalla.
- `tests/muestras.py` genera PDFs sintéticos que reproducen los problemas encontrados en planos reales:
  - memoria con encabezados y pies;
  - plano A1 con marco, cajetín, notas con sangría francesa, tabla de armado y etiqueta tipo «PROJECT NUMBER»;
  - el mismo plano rotado;
  - juego de 3 láminas;
  - escaneo;
  - plano SHX (textos convertidos en trazos);
  - documento mixto y PDF con contraseña.
- **Cada fallo encontrado en un PDF real se convierte en una muestra o en una prueba**, para que no vuelva.
- `tests/conftest.py` fija el español para la interfaz y el `.md`, y usa un `config.json` temporal: las pruebas nunca cambian la preferencia real del usuario.

Para ver las muestras:

```bash
.venv\Scripts\python.exe -m tests.muestras muestras
```

## Probar con PDFs reales

Convierte en `pruebas_reales/`, sin escribir junto a los originales:

```bash
.venv\Scripts\planos2md.exe "C:\ruta\juego.pdf" -o pruebas_reales
```

Compara el `.md` con el plano; un recorte (`planos2md-recorte`) ayuda a ver cada zona. `pruebas_reales/` contiene datos de clientes: `empaquetar.bat` la excluye.

## Tareas habituales

**Actualizar dependencias.** Instala las versiones nuevas en `.venv` y corre las pruebas; si pasan, regenera el archivo de versiones:

```bash
.venv\Scripts\python.exe -m pip freeze --exclude-editable > requisitos-probados.txt
```

Después borra la línea de `planos2md` si aparece y vuelve a poner el comentario inicial.

**Agregar un idioma al OCR.** Copia `xxx.traineddata` de [tessdata_fast](https://github.com/tesseract-ocr/tessdata_fast) a `ocr/tessdata/`. Para que sea el valor por defecto, cambia `IDIOMAS_POR_DEFECTO` en `ocr.py`.

**Reconocer más etiquetas de cajetín.** Agrega la palabra clave (en mayúsculas y sin tildes) a `_CLAVES_CAJETIN` en `ruta_plano.py`. Si puede ir en medio de la etiqueta («HKS PROJECT NUMBER»), agrégala también a `_RE_CLAVE_INTERNA`.

**Agregar o cambiar un texto de la ventana.** Agrega la clave en `planos2md/locales/en.py` y en `es.py`, con los mismos `{marcadores}`, y úsala con `t("clave", dato=valor)`. En la consola, la ayuda se arma con `i18n.crear_parser()` después de `i18n.preparar_consola(argv)`, para que salga en el idioma elegido; los textos de ayuda no pueden llevar `%` (argparse lo interpreta). Una opción nueva lleva sus dos nombres con `*i18n.opcion("--nombre-es", "--name-en")` y un `dest` explícito. Los avisos y errores del motor se crean como `Mensaje("clave", dato=valor)`: se traducen recién al mostrarlos, y en el `.md` se escriben con `mensaje.texto(idioma)`. Los textos que van dentro del `.md` llevan prefijo `md.` y se piden con `traducir("md.clave", idioma, datos)`, con el `idioma` que recibe `convertir_pdf` (nunca con `t()`, que usa el idioma de la interfaz). `tests/test_i18n.py` revisa que las dos listas tengan las mismas claves y que todas las claves usadas en el código existan.

**Cambiar un mensaje de los scripts de Windows.** Cada mensaje va en los dos idiomas: `M "English text" "Texto en español"`. Los `.ps1` se guardan en UTF-8 **con BOM**: sin él, PowerShell 5.1 los lee como ANSI y rompe los acentos.

**Documentación.** La principal está en inglés (`README.md`, `docs/INSTALL.md`, `USAGE.md`, `DEVELOPMENT.md`) y cada guía tiene su versión en español (`README.es.md`, `INSTALACION.md`, `USO.md`, `DESARROLLO.md`). Un cambio en una se hace también en la otra.

**Cambiar la skill.** Edita `.claude/skills/planos2md/SKILL.md`. Usa rutas relativas al proyecto (`./.venv/Scripts/…`): el instalador las cambia a absolutas solo para la copia global (`-SkillGlobal`).

## Pendientes conocidos

- Tablas escritas como texto dentro de las notas (recubrimientos): salen desarmadas.
- Notas a dos columnas: el orden puede mezclarse.
- Tablas dibujadas en planos SHX (con OCR) no se reconocen.
- Conversión de juegos grandes: se podría paralelizar por página (hoy unos 4 s por lámina).
- Falta probar con memorias, escaneos y planos reales en español.
