"""Sello de aseguradora dibujado en la página del PDF (spec 002).

Imita el sello de hule que Caja estampaba en la factura: recuadro, rótulos en mayúsculas y lo que
se escribe en azul sobre una línea. Se dibuja con operadores PDF (texto y líneas), no como imagen:
queda nítido al ampliarlo y no agrega dependencias (``reportlab`` sería una más solo para esto).

Fuente Helvetica estándar con ``WinAnsiEncoding``: todo visor la trae y cubre tildes y eñes. Para
achicar un valor que no cabe se mide con la tabla de anchos de Helvetica (AFM estándar), sin
depender de fuentes del sistema.

La posición llega como fracción de la página **tal como se ve** (esquina superior izquierda del
sello), así sirve igual para un escaneo carta, oficio o girado.
"""
from __future__ import annotations

import io
import math
import unicodedata
from dataclasses import dataclass
from typing import Mapping, Sequence

LETRA_ROTULO = 8.0
LETRA_VALOR = 11.0
LETRA_MINIMA = 6.0
ALTO_FILA = 24.0
MARGEN = 7.0
AZUL_TINTA = "0 0.2 0.7"
FRACCION_ANCHO = {1: 0.46, 2: 0.62}
ANCHO_CARTA = 612.0

# Anchos de Helvetica (milésimas de em) del AFM estándar, para ASCII imprimible. Las letras con
# tilde miden lo mismo que su letra base.
_ANCHOS = dict(zip(
    " !\"#$%&'()*+,-./0123456789:;<=>?@ABCDEFGHIJKLMNOPQRSTUVWXYZ[\\]^_`abcdefghijklmnopqrstuvwxyz{|}~",
    (278, 278, 355, 556, 556, 889, 667, 191, 333, 333, 389, 584, 278, 333, 278, 278,
     556, 556, 556, 556, 556, 556, 556, 556, 556, 556, 278, 278, 584, 584, 584, 556, 1015,
     667, 667, 722, 722, 667, 611, 778, 722, 278, 500, 667, 556, 833, 722, 778, 667, 778, 722, 667, 611,
     722, 667, 944, 667, 667, 611, 278, 278, 278, 469, 556, 333,
     556, 556, 500, 556, 556, 278, 556, 556, 222, 222, 500, 222, 833, 556, 556, 556, 556, 333, 500, 278,
     556, 500, 722, 500, 500, 500, 334, 260, 334, 584),
))
_ANCHOS.update({"…": 1000, "¿": 611, "¡": 333, "°": 400, "º": 365, "ª": 370})


@dataclass(frozen=True)
class Sello:
    x: float                  # 0..1 desde la izquierda de la página como se ve
    y: float                  # 0..1 desde arriba
    valores: Sequence[str]    # en el orden de los campos del sello


def ancho_texto(texto: str, tamano: float) -> float:
    total = 0
    for letra in texto:
        base = unicodedata.normalize("NFD", letra)[0]
        total += _ANCHOS.get(letra, _ANCHOS.get(base, 556))
    return total * tamano / 1000


def ajustar(texto: str, ancho: float, tamano: float = LETRA_VALOR) -> tuple[str, float]:
    """Achica la letra hasta que el texto quepa en ``ancho``; si ni con la mínima cabe, lo corta
    con «…». Nunca se sale de su casilla."""
    while tamano > LETRA_MINIMA and ancho_texto(texto, tamano) > ancho:
        tamano = max(LETRA_MINIMA, tamano - 0.5)
    if ancho_texto(texto, tamano) <= ancho:
        return texto, tamano
    while texto and ancho_texto(texto + "…", tamano) > ancho:
        texto = texto[:-1]
    return texto.rstrip() + "…", tamano


def _cadena(texto: str) -> str:
    """Literal de cadena PDF en WinAnsi; lo que no existe en esa codificación sale como «?»."""
    crudo = texto.encode("cp1252", errors="replace")
    escapado = crudo.replace(b"\\", b"\\\\").replace(b"(", b"\\(").replace(b")", b"\\)")
    return "(" + escapado.decode("latin-1") + ")"


def escala(ancho_pagina: float) -> float:
    """Las medidas del sello están pensadas para carta (612 pt de ancho). En una hoja más ancha
    (oficio apaisado, escaneo girado) crecen en proporción: así coincide con lo que Caja ve en
    pantalla, donde el sello se dibuja como fracción del ancho de la imagen."""
    return ancho_pagina / ANCHO_CARTA


def medidas(campos: Sequence[str], columnas: int, ancho_pagina: float) -> tuple[float, float]:
    columnas = 2 if columnas == 2 else 1
    filas = math.ceil(len(campos) / columnas) or 1
    k = escala(ancho_pagina)
    return ancho_pagina * FRACCION_ANCHO[columnas], (filas * ALTO_FILA + 2 * MARGEN) * k


def operadores(campos: Sequence[str], columnas: int, sello: Sello, izquierda: float, abajo: float,
               ancho_pagina: float, alto_pagina: float, fuente: str = "/FSello") -> str:
    """Contenido PDF del sello en coordenadas de la página (origen abajo a la izquierda)."""
    columnas = 2 if columnas == 2 else 1
    k = escala(ancho_pagina)
    ancho, alto = medidas(campos, columnas, ancho_pagina)
    x0 = izquierda + min(max(sello.x, 0.0), 1.0) * ancho_pagina
    y_arriba = abajo + alto_pagina - min(max(sello.y, 0.0), 1.0) * alto_pagina
    x0 = max(min(x0, izquierda + ancho_pagina - ancho), izquierda)
    y_arriba = min(max(y_arriba, abajo + alto), abajo + alto_pagina)
    margen, alto_fila, rotulo_pt = MARGEN * k, ALTO_FILA * k, LETRA_ROTULO * k
    ancho_celda = (ancho - 2 * margen) / columnas

    ops = ["q", "0.15 0.15 0.15 RG", f"{k:.3f} w", f"{x0:.2f} {y_arriba - alto:.2f} {ancho:.2f} {alto:.2f} re S"]
    for i, campo in enumerate(campos):
        fila, col = divmod(i, columnas)
        cx = x0 + margen + col * ancho_celda
        base = y_arriba - margen - (fila + 1) * alto_fila + 6 * k
        rotulo = campo.upper()
        inicio = cx + ancho_texto(rotulo, rotulo_pt) + 4 * k
        fin = cx + ancho_celda - 6 * k
        valor = sello.valores[i] if i < len(sello.valores) else ""
        texto, tamano = ajustar(" ".join(str(valor).split()), max(fin - inicio - 2 * k, 10 * k) / k)
        tamano *= k
        ops += [
            "0.15 0.15 0.15 rg", "BT", f"{fuente} {rotulo_pt:.2f} Tf", f"{cx:.2f} {base:.2f} Td", f"{_cadena(rotulo)} Tj", "ET",
            f"{0.5 * k:.3f} w", f"{inicio:.2f} {base - 2 * k:.2f} m {fin:.2f} {base - 2 * k:.2f} l S",
        ]
        if texto:
            ops += [f"{AZUL_TINTA} rg", "BT", f"{fuente} {tamano:.2f} Tf", f"{inicio + k:.2f} {base:.2f} Td",
                    f"{_cadena(texto)} Tj", "ET"]
    ops.append("Q")
    return "\n".join(ops)


def estampar_hoja(hoja, campos: Sequence[str], columnas: int, sello: Sello) -> None:
    """Dibuja el sello sobre ``hoja`` (página de pypdf), que se modifica: debe ser la copia que va
    al paquete, nunca el original. El giro se pasa antes al contenido para que la posición
    corresponda a lo que se ve."""
    from pypdf import PageObject
    from pypdf.generic import DecodedStreamObject, DictionaryObject, NameObject

    if hoja.rotation:
        hoja.transfer_rotation_to_content()
    caja = hoja.mediabox
    izquierda, abajo = float(caja.left), float(caja.bottom)
    ancho, alto = float(caja.width), float(caja.height)

    capa = PageObject.create_blank_page(width=ancho, height=alto)
    fuente = DictionaryObject({
        NameObject("/Type"): NameObject("/Font"), NameObject("/Subtype"): NameObject("/Type1"),
        NameObject("/BaseFont"): NameObject("/Helvetica"), NameObject("/Encoding"): NameObject("/WinAnsiEncoding"),
    })
    capa[NameObject("/Resources")] = DictionaryObject({
        NameObject("/Font"): DictionaryObject({NameObject("/FSello"): fuente})})
    contenido = DecodedStreamObject()
    contenido.set_data(operadores(campos, columnas, sello, izquierda, abajo, ancho, alto).encode("latin-1"))
    capa[NameObject("/Contents")] = contenido
    hoja.merge_page(capa)


def estampar(datos: bytes, sellos: Mapping[int, tuple[Sequence[str], int, Sello]]) -> bytes:
    """Copia de ``datos`` con cada sello en su página (1-based). ``datos`` no se modifica."""
    from pypdf import PdfReader, PdfWriter

    escritor = PdfWriter(clone_from=PdfReader(io.BytesIO(datos)))
    for numero, (campos, columnas, sello) in sellos.items():
        estampar_hoja(escritor.pages[numero - 1], campos, columnas, sello)
    salida = io.BytesIO()
    escritor.write(salida)
    return salida.getvalue()
