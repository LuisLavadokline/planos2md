from planos2md.optimizador import compactar_fila_tabla, extraer_comunes, limpiar, quitar_repetidos


def _pagina(n: int, cuerpo: str) -> str:
    return f"EMPRESA S.A. — Informe geotécnico\n\n{n}. SECCIÓN {n}\n{cuerpo}\n\nPágina {n} de 4"


def test_quita_encabezados_y_numeracion_de_pagina():
    paginas = [_pagina(n, f"Contenido propio de la página {n}.") for n in range(1, 5)]
    limpias, quitadas = quitar_repetidos(paginas)
    assert quitadas == ["EMPRESA S.A. — Informe geotécnico", "Página 1 de 4"]
    for n, pagina in enumerate(limpias, start=1):
        assert "EMPRESA" not in pagina and "Página" not in pagina
        assert f"{n}. SECCIÓN {n}" in pagina  # los títulos numerados no son encabezados


def test_no_quita_continuaciones_de_parrafo_repetidas():
    paginas = [f"Título {n}\nTexto distinto {n} que termina en\nla norma." for n in range(1, 5)]
    limpias, quitadas = quitar_repetidos(paginas)
    assert quitadas == []
    assert limpias == paginas


def test_pocas_paginas_no_se_tocan():
    paginas = ["A\nB", "A\nC"]
    assert quitar_repetidos(paginas) == (paginas, [])


def _lamina(numero: str, nota: str) -> str:
    return (
        "Formato de hoja: A1\n\n### Cajetín\n\n| Campo | Valor |\n|---|---|\n"
        f"| PROYECTO | Puente |\n| PLANO N° | {numero} |\n\n### Notas y textos\n\n**ARQUITECTO**\nEstudio X\n\n{nota}"
    )


def test_extrae_lo_comun_entre_laminas():
    paginas = [_lamina("E-1", "Nota uno"), _lamina("E-2", "Nota dos"), _lamina("E-3", "Nota tres")]
    limpias, comunes = extraer_comunes(paginas)
    assert comunes == "| Campo | Valor |\n|---|---|\n| PROYECTO | Puente |\n\nFormato de hoja: A1\n\n**ARQUITECTO**\nEstudio X"
    assert limpias[1] == "### Cajetín\n\n| Campo | Valor |\n|---|---|\n| PLANO N° | E-2 |\n\n### Notas y textos\n\nNota dos"


def test_lo_comun_vacia_secciones_sin_dejar_titulos_huerfanos():
    paginas = ["### Notas y textos\n\nIgual\n\n### Etiquetas\n\nA" + str(n) for n in range(3)]
    limpias, comunes = extraer_comunes(paginas)
    assert comunes == "Igual"
    assert limpias[0] == "### Etiquetas\n\nA0"


def test_con_menos_de_tres_laminas_no_hay_comunes():
    paginas = [_lamina("E-1", "x"), _lamina("E-2", "y")]
    assert extraer_comunes(paginas) == (paginas, "")


def test_compacta_tablas_sin_perder_guiones():
    assert compactar_fila_tabla("|Carga      |Valor|") == "| Carga | Valor |"
    assert compactar_fila_tabla("|-----------|-----|") == "|---|---|"
    assert compactar_fila_tabla("|Sobrecarga |-    |") == "| Sobrecarga | - |"


def test_une_lineas_y_palabras_cortadas():
    texto = "El hormigón se verifica\npor resistencia y la armadu-\nra mínima.\n\n\n\n1. Punto uno\n2. Punto dos"
    assert limpiar(texto) == "El hormigón se verifica por resistencia y la armadura mínima.\n\n1. Punto uno\n2. Punto dos"


def test_separa_tabla_del_parrafo_anterior():
    assert limpiar("Tabla de cargas\n|a|b|\n|-|-|") == "Tabla de cargas\n\n| a | b |\n|---|---|"
