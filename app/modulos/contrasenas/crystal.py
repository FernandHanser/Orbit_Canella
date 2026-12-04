"""PDF con los formatos Crystal de STOD: la contraseña oficial y el reporte por gerente autorizador.

Traslado de ``pdf_contrasena_service.py`` del prototipo. Los dos ayudantes .NET (fuente en ``crystal_pdf/``) hacen lo
mismo que las pantallas ``CPRO_Contrasenas.aspx`` y «Rep. Diario de Contraseña» de STOD: leen el procedimiento del
reporte dentro de una transacción que siempre se revierte, llenan el ``.rpt`` y exportan el PDF. No escriben en STOD
y se niegan a correr si la conexión no es STOD de pruebas.

Los ``.rpt`` se abren siempre desde la copia local (``CONTRASENAS_CRYSTAL_DIR``). Si
``CONTRASENAS_STOD_FORMATOS_DIR`` apunta a la carpeta de formatos de STOD, de allí se trae el que cambió: así,
cuando STOD cambia un formato, ORBIT usa el nuevo. Esa carpeta solo se lee.
"""
from __future__ import annotations

import os
import shutil
import subprocess
from datetime import date, datetime
from pathlib import Path
from typing import Protocol

from app.core.logs import get_logger

from .configuracion import ConfiguracionCrystal, ConfiguracionStod

log = get_logger("contrasenas")

AYUDANTE_CONTRASENA = "GenerarPdfContrasena.exe"
AYUDANTE_DIARIO = "GenerarReporteDiario.exe"
FORMATO_CONTRASENA = "CPRO_Contrasenas03.rpt"
# El formato y el procedimiento del reporte cambian según la moneda, como en STOD.
FORMATOS_DIARIO = {"Q": "CPRO_Contrasenas02.rpt", "$": "CPRO_Contrasenas022.rpt"}
ESPERA_SEGUNDOS = 180


class CrystalNoDisponible(RuntimeError):
    """No se pudo generar el PDF. El mensaje se puede mostrar."""


class GeneradorPdf(Protocol):
    def pdf_contrasena(self, contrasena_id: int, id_empresa: int, salida: Path) -> Path: ...

    def reporte_diario(self, moneda: str, desde: date, hasta: date, autorizador: int, id_empresa: int,
                       usuario: str, salida: Path) -> Path: ...


class CrystalStod:
    def __init__(self, stod: ConfiguracionStod, crystal: ConfiguracionCrystal):
        self.stod, self.carpeta, self.formatos_stod = stod, Path(crystal.carpeta), crystal.formatos_stod

    def pdf_contrasena(self, contrasena_id: int, id_empresa: int, salida: Path) -> Path:
        salida = Path(salida)
        formato = self._formato(FORMATO_CONTRASENA)
        salida.parent.mkdir(parents=True, exist_ok=True)
        # Quien abra el PDF mientras se genera ve el anterior, no uno a medias.
        temporal = salida.with_name(salida.name + ".gen.pdf")
        try:
            self._ejecutar(AYUDANTE_CONTRASENA, [str(int(contrasena_id)), str(int(id_empresa)), str(formato),
                                                 str(temporal)], temporal)
            try:
                subtotal_en_hojas_intermedias(temporal)
            except Exception as exc:   # el PDF sigue siendo válido con la etiqueta original
                log.warning("No se pudo poner 'Sub-Total Contraseña' en %s: %s", salida.name, exc)
            os.replace(temporal, salida)
        finally:
            if temporal.exists():
                temporal.unlink()
        log.info("PDF de la contraseña generado", extra={"evento": "contrasenas.crystal.contrasena",
                                                         "datos": {"contrasena": contrasena_id, "archivo": salida.name}})
        return salida

    def reporte_diario(self, moneda: str, desde: date, hasta: date, autorizador: int, id_empresa: int,
                       usuario: str, salida: Path) -> Path:
        salida = Path(salida)
        formato = self._formato(FORMATOS_DIARIO["$" if moneda == "$" else "Q"])
        salida.parent.mkdir(parents=True, exist_ok=True)
        self._ejecutar(AYUDANTE_DIARIO, ["USD" if moneda == "$" else "Q", desde.isoformat(), hasta.isoformat(),
                                         str(int(autorizador)), str(int(id_empresa)), usuario, str(formato),
                                         str(salida)], salida)
        return salida

    def _formato(self, nombre: str) -> Path:
        local = formato_vigente(self.carpeta / nombre, self.formatos_stod)
        if not local.is_file():
            raise CrystalNoDisponible(f"No se encontró el formato {nombre} en la carpeta de Crystal.")
        return local

    def _ejecutar(self, ayudante: str, argumentos: list[str], salida: Path) -> None:
        programa = self.carpeta / ayudante
        if not programa.is_file():
            raise CrystalNoDisponible(f"No se encontró el ayudante de PDF {ayudante} en la carpeta de Crystal.")
        conexion = (f"Data Source={self.stod.servidor};Initial Catalog={self.stod.base};"
                    f"User ID={self.stod.usuario};Password={self.stod.contrasena};")
        try:
            proceso = _ejecutar_programa([str(programa), *argumentos], {**os.environ, "STOD_CONN": conexion})
        except subprocess.TimeoutExpired as exc:
            raise CrystalNoDisponible("Crystal tardó demasiado en generar el PDF.") from exc
        except OSError as exc:
            raise CrystalNoDisponible(f"No se pudo ejecutar el ayudante de PDF: {exc}") from exc
        if proceso.returncode != 0 or not Path(salida).is_file():
            raise CrystalNoDisponible((proceso.stderr or proceso.stdout or "sin detalle").strip()[:500])


def _ejecutar_programa(comando: list[str], entorno: dict) -> subprocess.CompletedProcess:
    return subprocess.run(comando, env=entorno, capture_output=True, text=True, encoding="utf-8", errors="replace",
                          timeout=ESPERA_SEGUNDOS)


def formato_vigente(local: Path, carpeta_stod: str) -> Path:
    """Trae de STOD el formato si cambió (tamaño o fecha distintos) y guarda la copia anterior en ``respaldos``.
    Si STOD no responde se sigue usando la última copia."""
    if not carpeta_stod:
        return local
    origen = Path(carpeta_stod) / local.name
    try:
        datos = origen.stat()
        if local.is_file():
            actual = local.stat()
            if actual.st_size == datos.st_size and int(actual.st_mtime) == int(datos.st_mtime):
                return local
            respaldos = local.parent / "respaldos"
            respaldos.mkdir(exist_ok=True)
            shutil.copy2(local, respaldos / f"{local.stem}.{datetime.now():%Y%m%d-%H%M%S}{local.suffix}")
        local.parent.mkdir(parents=True, exist_ok=True)
        temporal = local.with_name(local.name + ".nuevo")
        shutil.copy2(origen, temporal)
        os.replace(temporal, local)
        log.info("Formato %s actualizado desde STOD", local.name)
    except OSError as exc:
        log.warning("No se pudo revisar el formato %s en STOD (%s); se usa la copia local", local.name, exc)
    return local


# Anchos de Helvetica-Bold (AFM, milésimas del tamaño de letra); Arial Bold mide prácticamente igual.
_ANCHOS = {" ": 278, ":": 333, "-": 333, "C": 722, "M": 833, "S": 667, "T": 611, "a": 556, "b": 611,
           "e": 556, "l": 278, "n": 611, "o": 611, "r": 389, "s": 556, "t": 333, "u": 611, "ñ": 611}
_ETIQUETA_TOTAL = "Monto Total Contraseña :"
_ETIQUETA_SUBTOTAL = "Sub-Total Contraseña:"


def _ancho(texto: str, tamano: float) -> float:
    return sum(_ANCHOS[c] for c in texto) * tamano / 1000


def subtotal_en_hojas_intermedias(ruta: Path) -> None:
    """CPRO_Contrasenas03.rpt imprime «Monto Total Contraseña» con el acumulado en todas las hojas. Si la contraseña
    ocupa más de una, en las intermedias se tapa esa etiqueta y se escribe «Sub-Total Contraseña» en el mismo lugar;
    la última hoja se queda con «Monto Total»."""
    from pypdf import PageObject, PdfReader, PdfWriter
    from pypdf.generic import DecodedStreamObject, DictionaryObject, NameObject

    lector = PdfReader(str(ruta))
    if len(lector.pages) < 2:
        return
    cambios = 0
    escritor = PdfWriter()
    for numero, pagina in enumerate(lector.pages):
        posicion: dict = {}
        if numero < len(lector.pages) - 1:
            def antes(op, args, cm, tm):
                if op == b"BT":
                    posicion["bt"] = None
                elif op == b"Tm" and posicion.get("bt") is None:
                    posicion["bt"] = (float(args[4]) + float(cm[4]), float(args[5]) + float(cm[5]))

            def texto(t, cm, tm, fuente, tamano):
                if "Monto Total Contrase" in t and "etiqueta" not in posicion and posicion.get("bt"):
                    posicion["etiqueta"] = (*posicion["bt"], tamano)
            pagina.extract_text(visitor_operand_before=antes, visitor_text=texto)

        if "etiqueta" in posicion:
            x, y, tamano = posicion["etiqueta"]
            derecha = x + _ancho(_ETIQUETA_TOTAL, tamano)
            x_nuevo = derecha - _ancho(_ETIQUETA_SUBTOTAL + " ", tamano)   # mismo espacio antes del monto
            etiqueta = _ETIQUETA_SUBTOTAL.replace("ñ", "\\361")   # WinAnsiEncoding: la ñ es el byte 0xF1
            contenido = (f"q 1 1 1 rg {x - 2:.2f} {y - tamano * 0.3:.2f} {derecha - x + 4:.2f} {tamano * 1.3:.2f} re f Q "
                         f"BT 0 0 0 rg /SubT {tamano} Tf {x_nuevo:.2f} {y:.2f} Td ({etiqueta}) Tj ET")
            capa = PageObject.create_blank_page(width=pagina.mediabox.width, height=pagina.mediabox.height)
            flujo = DecodedStreamObject()
            flujo.set_data(contenido.encode("latin-1"))
            capa[NameObject("/Contents")] = escritor._add_object(flujo)
            capa[NameObject("/Resources")] = DictionaryObject({NameObject("/Font"): DictionaryObject({
                NameObject("/SubT"): DictionaryObject({
                    NameObject("/Type"): NameObject("/Font"), NameObject("/Subtype"): NameObject("/Type1"),
                    NameObject("/BaseFont"): NameObject("/Helvetica-Bold"),
                    NameObject("/Encoding"): NameObject("/WinAnsiEncoding")})})})
            pagina.merge_page(capa)
            cambios += 1
        escritor.add_page(pagina)

    if cambios:
        temporal = Path(str(ruta) + ".tmp")
        with open(temporal, "wb") as archivo:
            escritor.write(archivo)
        os.replace(temporal, ruta)
