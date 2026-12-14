"""Documentos e impresión de una solicitud (spec 004, RF-13 a RF-20).

Traslado de ``api/archivos``, ``api/descargar`` y del paquete de impresión de ``panel_views.py`` del prototipo
(``_paquete_impresion``, ``_paginas_elegidas``, ``_notas_elegidas``, ``_escribir_notas``). Con las librerías que
ya usa el hub: pypdf arma el PDF y pypdfium2 dibuja las miniaturas (sin Poppler); fpdf2 escribe las notas del
lápiz. Solo lee la carpeta del trámite: el PDF impreso se arma en memoria y las miniaturas se guardan en la
carpeta temporal del equipo.

Si la contraseña oficial no tiene su PDF en la carpeta, la pantalla lo genera con Crystal (``pdf_oficial``); si
Crystal no está disponible, el paquete se arma sin ella y se avisa.
"""
from __future__ import annotations

import hashlib
import io
import json
import os
import re
import tempfile
import threading
from pathlib import Path

from . import reglas

ARCHIVO_HOJAS_OC = "_paginas_oc.json"   # OC y tipo de cada hoja, que el robot guarda al procesar el correo
CARPETAS_DE_ESTADO = ("aceptadas", "rechazadas")   # primer nivel bajo CONTRASENAS_CARPETA (robot/correo.py)
EXTENSIONES_IMAGEN = {".jpg", ".jpeg", ".png", ".gif", ".bmp", ".tif", ".tiff", ".webp", ".heic", ".svg"}
# Notas del lápiz: tamaño en puntos y tinta azul, iguales a las de la vista ampliada (contrasenas.js).
NOTA_PT = 12
NOTA_COLOR = (29, 63, 154)
DPI_MINIATURA, DPI_AMPLIADA = 45, 130
_PDFIUM = threading.Lock()   # pypdfium2 no admite varios hilos a la vez


class CarpetaNoDisponible(RuntimeError):
    """La carpeta del trámite no existe o no se puede leer. El mensaje se puede mostrar."""


def es_imagen(nombre: str) -> bool:
    """Firmas y logos de los correos: no se muestran ni se imprimen."""
    return os.path.splitext(str(nombre or ""))[1].lower() in EXTENSIONES_IMAGEN


def ubicar_carpeta(guardada: str | None) -> Path | None:
    """Carpeta del trámite en este equipo, o ``None``.

    La ruta guardada es la del equipo donde corrió el robot: ``E:\\…`` en el .70 no existe en la PC, y la ruta de
    red que guardaba la PC puede no abrirse desde el .70. Si la guardada no existe aquí, se busca el mismo trámite,
    desde «Aceptadas» o «Rechazadas», dentro de ``CONTRASENAS_CARPETA`` de este equipo; nunca fuera de esa raíz."""
    if not guardada:
        return None
    candidatas = [Path(guardada)]
    raiz = (os.environ.get("CONTRASENAS_CARPETA") or "").strip()
    partes = [p for p in re.split(r"[\\/]+", guardada) if p]
    inicio = next((i for i, p in enumerate(partes) if p.lower() in CARPETAS_DE_ESTADO), None)
    if raiz and inicio is not None and ".." not in partes[inicio:]:
        candidatas.append(Path(raiz).joinpath(*partes[inicio:]))
    for carpeta in candidatas:
        try:
            if carpeta.is_dir():
                return carpeta
        except OSError:
            continue
    return None


def carpeta_de(solicitud) -> Path:
    carpeta = ubicar_carpeta(solicitud.carpeta)
    if carpeta is None:
        raise CarpetaNoDisponible("No se encontraron los archivos de esta solicitud.")
    return carpeta


def archivos(solicitud) -> list[str]:
    carpeta = carpeta_de(solicitud)
    try:
        return sorted(f.name for f in carpeta.iterdir()
                      if f.is_file() and not es_imagen(f.name) and f.name != ARCHIVO_HOJAS_OC)
    except OSError as exc:
        raise CarpetaNoDisponible("No se pudo leer la carpeta de esta solicitud.") from exc


def ruta_archivo(solicitud, nombre: str) -> Path | None:
    """Solo un archivo que aparece en la lista de la solicitud: un nombre con «..» o una ruta absoluta no sale
    de su carpeta (spec 004, RF-19)."""
    return carpeta_de(solicitud) / nombre if nombre in archivos(solicitud) else None


def pdf_contrasena(solicitud) -> Path | None:
    """PDF oficial de la contraseña generada, si ya está en la carpeta (``Contrasena_STOD_<serie>-<número>.pdf``)."""
    numero = reglas.numero_contrasena(solicitud.validacion)
    if solicitud.estado_contrasena != "GENERADA" or not numero:
        return None
    ruta = carpeta_de(solicitud) / f"Contrasena_STOD_{numero}.pdf"
    return ruta if ruta.is_file() else None


def pdf_oficial(solicitud, obtener_generador, reutilizar: bool = True) -> Path:
    """Genera con Crystal el PDF oficial de la contraseña grabada, en la carpeta del trámite (o en la temporal del
    equipo si no la tiene), como ``pdf_oficial`` del prototipo. Con ``reutilizar`` usa el que ya esté: Crystal
    tarda unos segundos. Lanza ``CrystalNoDisponible`` con un mensaje que se puede mostrar."""
    from .crystal import CrystalNoDisponible
    validacion = reglas.json_cargar(solicitud.validacion) or {}
    stod = validacion.get("stod") or {}
    numero = reglas.numero_contrasena(solicitud.validacion)
    if solicitud.estado_contrasena != "GENERADA" or not stod.get("contrasena") or not numero:
        raise CrystalNoDisponible("Esta contraseña todavía no está grabada en STOD.")
    try:
        carpeta = carpeta_de(solicitud)
    except CarpetaNoDisponible:
        carpeta = Path(tempfile.gettempdir()) / "orbit_contrasenas"
    salida = carpeta / f"Contrasena_STOD_{numero}.pdf"
    if reutilizar and salida.is_file():
        return salida
    generador = obtener_generador()
    id_empresa = (((validacion.get("propuesta_validada") or {}).get("encabezado") or {}).get("id_empresa")
                  or ((reglas.json_cargar(solicitud.propuesta) or {}).get("encabezado") or {}).get("id_empresa"))
    if not id_empresa:
        raise CrystalNoDisponible("La solicitud no tiene la empresa de la contraseña.")
    return generador.pdf_contrasena(int(stod["contrasena"]), int(id_empresa), salida)


def _hojas_guardadas(carpeta: Path) -> dict:
    try:
        return json.loads((carpeta / ARCHIVO_HOJAS_OC).read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return {}


def paquete(solicitud, compaginar: bool = True) -> tuple[list[dict], list[str]]:
    """Hojas a imprimir en el orden de Tesorería y los avisos. Cada hoja: ``{ruta, nombre, tipo, i, total, oc}``.

    Compaginado (lo normal): la contraseña, luego por cada OC sus facturas seguidas de la OC y al final las hojas
    sin OC. Sin compaginar: contraseña, facturas, órdenes de compra y demás PDF."""
    from pypdf import PdfReader
    carpeta = carpeta_de(solicitud)
    avisos = []
    contrasena = pdf_contrasena(solicitud)
    if solicitud.estado_contrasena == "GENERADA" and not contrasena:
        avisos.append("La contraseña oficial todavía no tiene su PDF en la carpeta: el paquete se arma sin ella.")

    def orden(nombre: str):
        return (0 if nombre.upper().startswith("FAC") else 1 if nombre.upper().startswith("OC") else 2, nombre.lower())
    otros = sorted((n for n in archivos(solicitud)
                    if n.lower().endswith(".pdf") and not n.startswith(("Comprobante_STOD", "Contrasena_STOD"))), key=orden)
    guardadas = _hojas_guardadas(carpeta) if compaginar else {}
    ocs_registro = [oc.strip() for oc in (solicitud.ordenes_compra or "").split("/") if oc.strip()]
    propuesta = (reglas.json_cargar(solicitud.validacion) or {}).get("propuesta_validada") \
        or reglas.json_cargar(solicitud.propuesta) or {}
    oc_de_factura = {str(l.get("referencia")): str(l.get("orden_compra")) for l in propuesta.get("lineas") or []
                     if l.get("referencia") and l.get("orden_compra")}
    tipos = {"OC": "Orden de compra", "FAC": "Factura"}
    paginas = []
    for ruta in ([contrasena] if contrasena else []) + [carpeta / n for n in otros]:
        nombre = ruta.name
        tipo = "Contraseña" if ruta == contrasena else {0: "Factura", 1: "Orden de compra", 2: "Documento"}[orden(nombre)[0]]
        try:
            lector = PdfReader(ruta)
            total = len(lector.pages)
        except Exception:
            avisos.append(f"No se pudo leer {nombre}: no entra en el paquete.")
            continue
        hojas = guardadas.get(nombre) if len(guardadas.get(nombre) or []) == total else None
        for i in range(total):
            oc, tipo_hoja = None, tipo
            if compaginar and ruta != contrasena:
                if hojas:
                    oc, clase = hojas[i].get("oc"), hojas[i].get("tipo")
                else:
                    try:
                        texto = " ".join((lector.pages[i].extract_text() or "").split())
                    except Exception:
                        texto = ""
                    oc, clase = reglas.oc_de_hoja(texto, nombre, ocs_registro, oc_de_factura)
                tipo_hoja = tipos.get(clase, tipo)
                if oc == "OC_DESCONOCIDA":
                    oc = None
            paginas.append({"ruta": ruta, "nombre": nombre, "tipo": tipo_hoja, "i": i, "total": total, "oc": oc})
    if compaginar:
        ocs = list(dict.fromkeys(ocs_registro + [p["oc"] for p in paginas if p["oc"]]))
        primera = [p for p in paginas if p["tipo"] == "Contraseña"]
        por_oc = [h for oc in ocs for h in sorted((p for p in paginas if p["oc"] == oc and p["tipo"] != "Contraseña"),
                                                  key=lambda p: p["tipo"] == "Orden de compra")]
        sin_oc = [p for p in paginas if not p["oc"] and p["tipo"] != "Contraseña"]
        paginas = primera + por_oc + sin_oc
    return paginas, avisos


def paginas_elegidas(texto: str | None, total: int) -> list[int]:
    """«1-3, 5» → ``[0, 1, 2, 4]`` (base 0, sin repetir, en el orden escrito). Sin texto: todas."""
    if not (texto or "").strip():
        return list(range(total))
    elegidas: list[int] = []
    for parte in texto.replace(";", ",").split(","):
        parte = parte.strip()
        if not parte:
            continue
        desde, _, hasta = parte.partition("-")
        if not desde.strip().isdigit() or (hasta and not hasta.strip().isdigit()):
            raise ValueError(f"«{parte}» no es una página ni un rango válido.")
        desde, hasta = int(desde), int(hasta or desde)
        if not 1 <= desde <= hasta <= total:
            raise ValueError(f"«{parte}» está fuera de las páginas del paquete (1 a {total}).")
        elegidas += [i - 1 for i in range(desde, hasta + 1) if i - 1 not in elegidas]
    if not elegidas:
        raise ValueError("No se indicó ninguna página.")
    return elegidas


def notas_elegidas(texto: str | None) -> dict[int, list[tuple[float, float, str]]]:
    """``{"<n>": [[x, y, "texto"], ...]}`` (x, y de 0 a 1 sobre la hoja) → ``{n: [(x, y, texto)]}``."""
    if not texto:
        return {}
    try:
        datos = json.loads(texto)
        return {int(n): [(min(max(float(x), 0), 1), min(max(float(y), 0), 1), str(t)[:80])
                         for x, y, t in notas if str(t).strip()]
                for n, notas in datos.items()}
    except (ValueError, TypeError, AttributeError) as exc:
        raise ValueError("Las anotaciones de las hojas no son válidas.") from exc


def _escribir_notas(pagina, notas) -> None:
    """Escribe las notas sobre el área visible de la hoja ya agregada al PDF nuevo (pypdf exige que la hoja sea
    del escritor para cambiar su contenido; el original no se toca)."""
    from fpdf import FPDF
    from pypdf import PdfReader, Transformation
    if pagina.rotation:
        pagina.transfer_rotation_to_content()
    caja = pagina.cropbox
    ancho, alto = float(caja.width), float(caja.height)
    capa = FPDF(unit="pt", format=(ancho, alto))
    capa.set_auto_page_break(False)
    capa.add_page()
    capa.set_font("helvetica", "B", NOTA_PT)
    capa.set_text_color(*NOTA_COLOR)
    for x, y, texto in notas:
        # (x, y) es el inicio de la línea a media altura del texto
        capa.text(x * ancho, y * alto + NOTA_PT * 0.35, texto.encode("latin-1", "replace").decode("latin-1"))
    hoja = PdfReader(io.BytesIO(bytes(capa.output()))).pages[0]
    pagina.merge_transformed_page(hoja, Transformation().translate(float(caja.left), float(caja.bottom)))


def armar_pdf(paginas: list[dict], elegidas: list[int], notas: dict) -> bytes:
    from pypdf import PdfReader, PdfWriter
    escritor, lectores = PdfWriter(), {}
    for n in elegidas:
        ruta, i = paginas[n]["ruta"], paginas[n]["i"]
        lectores.setdefault(ruta, PdfReader(ruta))
        copia = escritor.add_page(lectores[ruta].pages[i])
        if notas.get(n + 1):
            _escribir_notas(copia, notas[n + 1])
    salida = io.BytesIO()
    escritor.write(salida)
    return salida.getvalue()


def miniatura(hoja: dict, grande: bool = False) -> bytes:
    """PNG de una hoja del paquete, pequeña o ampliada. Se guarda en la carpeta temporal del equipo."""
    import pypdfium2 as pdfium
    ruta, i = Path(hoja["ruta"]), hoja["i"]
    dpi = DPI_AMPLIADA if grande else DPI_MINIATURA
    cache = Path(tempfile.gettempdir()) / "orbit_contrasenas_miniaturas" / \
        f"{hashlib.sha1(str(ruta).encode()).hexdigest()[:16]}_{int(ruta.stat().st_mtime)}_{i + 1}_{dpi}.png"
    if not cache.exists():
        cache.parent.mkdir(parents=True, exist_ok=True)
        with _PDFIUM:
            documento = pdfium.PdfDocument(str(ruta))
            try:
                imagen = documento[i].render(scale=dpi / 72).to_pil().convert("RGB")
            finally:
                documento.close()
        imagen.save(cache, "PNG")
    return cache.read_bytes()


def _latin(texto) -> str:
    """Las fuentes base del PDF solo tienen latin-1: lo demás se reemplaza en vez de fallar."""
    return str(texto if texto is not None else "").encode("latin-1", "replace").decode("latin-1")


def vista_previa_pdf(propuesta: dict, leyenda: str) -> bytes:
    """PDF con los datos exactos de la contraseña, con el formato de la pantalla de STOD (``generar_vista_previa_pdf``
    del prototipo). Se arma en memoria."""
    from fpdf import FPDF
    e = propuesta.get("encabezado") or {}
    simbolo = e.get("moneda") or "Q"
    pdf = FPDF()
    pdf.set_auto_page_break(True, margin=15)
    pdf.add_page()
    pdf.set_font("helvetica", "B", 15)
    pdf.cell(0, 10, "Contrasenas de Pago para Proveedores", align="C", new_x="LMARGIN", new_y="NEXT")
    pdf.ln(4)
    pdf.set_font("helvetica", "B", 10)
    pdf.set_text_color(200, 30, 30)
    pdf.cell(0, 8, _latin(leyenda), align="C", new_x="LMARGIN", new_y="NEXT")
    pdf.set_text_color(0, 0, 0)
    filas = [
        ("Empresa", e.get("empresa")),
        ("Codigo Proveedor", e.get("codigo_proveedor")),
        ("NIT", e.get("proveedor_nit")),
        ("Nombre", e.get("proveedor_nombre")),
        ("Autorizador", f"{e.get('autorizador_codigo') or 'SIN CODIGO'} - {e.get('autorizador_nombre') or ''}"),
        ("Fecha Cheque", e.get("fecha_cheque")),
        ("Condiciones de pago", e.get("condiciones_pago")),
        ("Forma de pago", e.get("forma_pago")),
        ("Moneda", "Quetzales" if simbolo == "Q" else "Dolares"),
    ]
    for etiqueta, valor in filas:
        pdf.set_font("helvetica", "B", 10)
        pdf.cell(50, 9, etiqueta)
        pdf.set_font("helvetica", "", 10)
        pdf.cell(140, 9, _latin(valor or "--Seleccione una opcion--"), border=1, new_x="LMARGIN", new_y="NEXT")
        pdf.ln(2)
    pdf.ln(6)
    pdf.set_fill_color(83, 192, 222)
    pdf.set_text_color(255, 255, 255)
    pdf.set_font("helvetica", "B", 11)
    pdf.cell(50, 8, "Listado de Facturas", align="C", fill=True, new_x="LMARGIN", new_y="NEXT")
    pdf.set_text_color(0, 0, 0)
    pdf.ln(3)
    pdf.set_font("helvetica", "B", 9)
    for texto, ancho in (("Referencia", 60), ("Total", 60), ("Orden_De_Compra", 70)):
        pdf.cell(ancho, 8, texto, border="B", align="C")
    pdf.ln(8)
    pdf.set_font("helvetica", "", 9)
    suma = 0.0
    for l in propuesta.get("lineas") or []:
        total = reglas.monto(l.get("total"))
        suma += total
        pdf.cell(60, 9, _latin(l.get("referencia_stod") or l.get("referencia")), border="B", align="C")
        pdf.cell(60, 9, f"{total:,.2f}", border="B", align="C")
        pdf.cell(70, 9, _latin(l.get("orden_compra")), border="B", align="C", new_x="LMARGIN", new_y="NEXT")
    pdf.set_font("helvetica", "B", 9)
    pdf.cell(60, 8, "Totales:", align="R")
    pdf.cell(60, 8, _latin(f"{simbolo}{suma:,.2f}"), align="C", new_x="LMARGIN", new_y="NEXT")
    return bytes(pdf.output())
