"""Lectura de los PDF del correo: texto directo y, en las hojas escaneadas, OCR con EasyOCR; clasificación de cada
hoja (OC o factura) y los datos de la OC y de cada factura.

Copia de ``ocr_service.py`` del prototipo. Diferencias: EasyOCR se carga la primera vez que una hoja lo necesita
(no al iniciar el hub, porque tarda y necesita torch); Poppler y la caché del OCR salen de ``CONTRASENAS_POPPLER_DIR``
y ``CONTRASENAS_OCR_CACHE``; las tablas son las del módulo (``Autorizador``, ``ReglaProveedor``).
"""
import io
import os
import re
import tempfile

from app.core.logs import get_logger
from app.extensions import db

from .. import reglas
from ..models import Autorizador, DepartamentoGerente, ReglaProveedor

log = get_logger("contrasenas")


class PdfNoLeido(RuntimeError):
    """No se pudieron dibujar las hojas de un PDF para el OCR. El correo no se procesa a medias: se reintenta."""


def _convertir_con_poppler(pdf_path, **kwargs):
    from pdf2image import convert_from_path as convertir
    return convertir(pdf_path, **kwargs)


def _convertir_con_pdfium(pdf_path, dpi=200, first_page=None, last_page=None, **_):
    import pypdfium2 as pdfium
    pdf = pdfium.PdfDocument(pdf_path)
    try:
        desde, hasta = (first_page or 1) - 1, min(last_page or len(pdf), len(pdf))
        return [pdf[i].render(scale=dpi / 72).to_pil().convert("RGB") for i in range(desde, hasta)]
    finally:
        pdf.close()


def convert_from_path(pdf_path, **kwargs):
    """Imágenes de las hojas de un PDF. Poppler falla a veces de forma pasajera: el 10/12/2026, con el OCR pesado
    corriendo, dio "Unable to get page count" en 16 de los 20 PDF del correo de Compro, que después abrían bien, y el
    correo pasó con 4 facturas de 16. Se reintenta y luego se dibujan con pdfium; si nada funciona, PdfNoLeido."""
    import time
    errores = []
    for intento, convertir in enumerate((_convertir_con_poppler, _convertir_con_poppler, _convertir_con_pdfium)):
        try:
            return convertir(pdf_path, **kwargs)
        except Exception as e:
            errores.append(str(e).strip() or type(e).__name__)
            if intento == 0:
                time.sleep(2)
    log.warning(f"No se pudieron dibujar las hojas de {os.path.basename(pdf_path)}: {' | '.join(errores)}")
    raise PdfNoLeido(f"No se pudo leer el PDF {os.path.basename(pdf_path)}: {errores[-1]}")


class _LectorOcr:
    """El lector de EasyOCR en español e inglés, cargado una sola vez y solo cuando hace falta."""

    def __init__(self):
        self._lector, self._intentado = None, False

    def _cargar(self):
        if not self._intentado:
            self._intentado = True
            try:
                import easyocr
                self._lector = easyocr.Reader(['es', 'en'], gpu=False)
            except Exception as e:
                log.warning(f"No se pudo inicializar EasyOCR (probablemente falten dependencias): {e}")
        return self._lector

    def __bool__(self):
        return self._cargar() is not None

    def readtext(self, *args, **kwargs):
        return self._cargar().readtext(*args, **kwargs)


reader = _LectorOcr()


def _get_poppler_path() -> str | None:
    """Carpeta ``bin`` de Poppler (``CONTRASENAS_POPPLER_DIR``), o None para usar el que esté en el PATH."""
    poppler_path = (os.environ.get('CONTRASENAS_POPPLER_DIR') or '').strip()
    return poppler_path if poppler_path and os.path.exists(poppler_path) else None


# Una página escaneada se considera ilegible si el OCR casi no saca texto o lo lee con poca confianza
OCR_MIN_CARACTERES = 40
OCR_MIN_CONFIANZA = 0.45

# Texto ya leído de cada página escaneada, por la huella de su imagen: el OCR tarda hasta 2 minutos por hoja
# y da el mismo texto, así que recalcular o reprocesar un registro no lo vuelve a pasar. La huella es de la
# imagen, no del archivo, para que sirva aunque el PDF se haya renombrado o separado por OC.
# ``CONTRASENAS_OCR_CACHE`` puede apuntar a la caché del prototipo para no volver a leer lo que ya leyó.
OCR_CACHE_FOLDER = None


def _carpeta_cache() -> str:
    return (OCR_CACHE_FOLDER or (os.environ.get('CONTRASENAS_OCR_CACHE') or '').strip()
            or os.path.join(tempfile.gettempdir(), 'orbit_contrasenas_ocr'))


def _ocr_de_imagen(img_np) -> tuple:
    """(texto, confianza) de una página escaneada, desde la caché o con EasyOCR (y se guarda en la caché)."""
    import json
    archivo = _huella_cache(img_np)
    try:
        with open(archivo, encoding='utf-8') as f:
            guardado = json.load(f)
        return guardado["texto"], guardado["confianza"]
    except (OSError, ValueError, KeyError):
        pass
    result = reader.readtext(img_np, detail=1)
    texto = " ".join(r[1] for r in result)
    # Confianza promedio ponderada por la longitud de cada fragmento leído
    largo = sum(len(r[1]) for r in result)
    confianza = float(sum(r[2] * len(r[1]) for r in result) / largo) if largo else 0.0
    _guardar_cache(archivo, {"texto": texto, "confianza": confianza, "cajas": _cajas(result)})
    return texto, confianza


def _huella_cache(img_np) -> str:
    import hashlib
    return os.path.join(_carpeta_cache(), hashlib.sha1(str(img_np.shape).encode() + img_np.tobytes()).hexdigest() + ".json")


def _guardar_cache(archivo, datos):
    import json
    try:
        os.makedirs(_carpeta_cache(), exist_ok=True)
        with open(archivo, 'w', encoding='utf-8') as f:
            json.dump(datos, f, ensure_ascii=False)
    except OSError as e:
        log.warning(f"No se pudo guardar el OCR en la caché: {e}")


def _cajas(result) -> list:
    """[x0, y0, x1, y1, texto] de cada fragmento que leyó EasyOCR (para volver a leer una zona de la hoja)."""
    return [[int(min(p[0] for p in r[0])), int(min(p[1] for p in r[0])), int(max(p[0] for p in r[0])),
             int(max(p[1] for p in r[0])), r[1]] for r in result if r[0]]


# Segunda lectura de la línea del Número de Autorización FEL en hojas escaneadas. El escaneo (muchas veces a 150 dpi)
# deja borrosa esa letra pequeña y el OCR confunde 9/B/8, A/4 y 9/1. Se vuelve a leer solo esa franja, ampliada y
# aceptando solo los caracteres que pueden ir en ella. Lo leído se AGREGA al texto de la hoja: el número de factura
# solo se acepta si su Número de Autorización lo confirma, así que una segunda lectura mala no cambia nada.
# Prueba con 20 facturas EEGSA escaneadas (#6007): corrigió 3 de las 4 series mal leídas.
_RELECTURA_CARACTERES = "0123456789ABCDEFabcdef-:. SerioNumAtzcón"
_RELECTURA_ALTO_LETRA = 55   # alto en píxeles al que se amplía la letra antes de volver a leerla
_lector_relectura = None


def _lector_fel():
    """Lector para la segunda lectura: el modelo en inglés confunde menos 9/B/8 en esa línea que el de español
    (prueba EEGSA #6007). Se carga solo la primera vez que se necesita; si no se puede, se usa el lector general."""
    global _lector_relectura
    if _lector_relectura is None:
        try:
            import easyocr
            _lector_relectura = easyocr.Reader(['en'], gpu=False, verbose=False)
        except Exception as e:
            log.warning(f"No se pudo cargar el lector en inglés para la segunda lectura FEL: {e}")
            _lector_relectura = reader
    return _lector_relectura


def _necesita_relectura(texto: str) -> bool:
    """True si la hoja es una factura FEL cuyo número no se pudo confirmar con su Número de Autorización, o cuya
    serie no coincide con la del Número de Autorización."""
    if not re.search(r'AUTORIZACI[OÓ0]N|' + RE_AUTORIZACION_FEL, texto or '', re.IGNORECASE):
        return False
    if _classify_page(texto) == 'OC':
        return False
    return _numero_de_autorizacion(texto) is None or not _leer_serie_dte(texto)[1]


def _releer_autorizacion(img_np) -> str:
    """Texto de la segunda lectura de la línea del Número de Autorización (vacío si no se pudo)."""
    import json
    if not reader:
        return ""
    archivo = _huella_cache(img_np)
    try:
        with open(archivo, encoding='utf-8') as f:
            guardado = json.load(f)
    except (OSError, ValueError):
        guardado = {}
    if "relectura_fel" in guardado:
        return guardado["relectura_fel"]
    cajas = guardado.get("cajas")
    if cajas is None:
        # Hoja leída antes de guardar las posiciones: se vuelve a leer una vez para saber dónde está cada texto.
        # El texto guardado de la hoja no se cambia.
        result = reader.readtext(img_np, detail=1)
        cajas = _cajas(result)
        if not guardado:
            guardado = {"texto": " ".join(r[1] for r in result), "confianza": 0.0}
        guardado["cajas"] = cajas
    import cv2
    gris = cv2.cvtColor(img_np, cv2.COLOR_RGB2GRAY) if img_np.ndim == 3 else img_np
    alto, ancho = gris.shape[:2]
    patron = re.compile(r'AUTORIZACI|[0-9A-Z]{4,}[-\s][0-9A-Z]{4}[-\s][0-9A-Z]{4}', re.IGNORECASE)
    franjas = []
    for x0, y0, x1, y1, txt in cajas:
        if not patron.search(txt):
            continue
        h = max(y1 - y0, 1)
        y_a, y_b = max(0, int(y0 - 0.6 * h)), min(alto, int(y1 + 0.6 * h))
        if any(a <= (y_a + y_b) / 2 <= b for a, b, _ in franjas):
            continue   # misma línea que otra franja
        franjas.append((y_a, y_b, h))
    partes = []
    for y_a, y_b, h in franjas[:3]:
        escala = min(max(_RELECTURA_ALTO_LETRA / h, 1.0), 4.0)
        recorte = cv2.resize(gris[y_a:y_b, 0:ancho], None, fx=escala, fy=escala, interpolation=cv2.INTER_CUBIC)
        try:
            partes.append(" ".join(r[1] for r in _lector_fel().readtext(recorte, allowlist=_RELECTURA_CARACTERES)))
        except Exception as e:
            log.warning(f"No se pudo volver a leer la línea del Número de Autorización: {e}")
    texto = " ".join(p for p in partes if p)
    guardado["relectura_fel"] = texto
    _guardar_cache(archivo, guardado)
    return texto


def _ocr_de_pagina(pdf_path: str, idx: int) -> str:
    """Texto por OCR de UNA página (base 0) de un PDF, aunque tenga texto digital: hay PDF cuyo encabezado del
    emisor (nombre y NIT) es una imagen pegada (#6057, Eco Tecnología Ambiental). Usa la caché del OCR."""
    import numpy as np
    if not reader:
        return ""
    imagenes = convert_from_path(pdf_path, dpi=200, first_page=idx + 1, last_page=idx + 1, poppler_path=_get_poppler_path())
    return _ocr_de_imagen(np.array(imagenes[0]))[0] if imagenes else ""


def _nit_emisor_de_la_hoja(texto: str, nit_proveedor: str, pdf_path: str | None, idx: int | None) -> tuple:
    """(estado, nit_leido) del NIT del emisor (ver _verificar_nit_emisor). Si el texto no lo trae, puede estar en una
    imagen (encabezado pegado, #6057): se lee la hoja con OCR y solo se acepta si CONFIRMA el NIT del proveedor; un NIT
    distinto leído por OCR no cambia nada (no se rechaza una factura por una lectura dudosa)."""
    resultado = _verificar_nit_emisor(texto, nit_proveedor)
    if resultado[0] != "ILEGIBLE" or not pdf_path or idx is None:
        return resultado
    try:
        con_ocr = _verificar_nit_emisor(_ocr_de_pagina(pdf_path, idx), nit_proveedor)
    except Exception as e:
        log.warning(f"  No se pudo leer con OCR la hoja {idx + 1} de {os.path.basename(pdf_path)} para buscar el NIT del emisor: {e}")
        return resultado
    if con_ocr[0] == "COINCIDE":
        log.info(f"  NIT del emisor confirmado con OCR de la hoja {idx + 1} de {os.path.basename(pdf_path)} (estaba en una imagen)")
        return con_ocr
    return resultado


_GUIONES_UNICODE = re.compile('[‐-―−]')
_UUID_CON_GUION_SUAVE = re.compile('[0-9A-F]{8}­[0-9A-F]{4}­[0-9A-F]{4}­[0-9A-F]{4}­[0-9A-F]{12}',
                                   re.IGNORECASE)


def _guiones_normales(texto: str) -> str:
    """Algunos PDF (Intcomex, #7185) separan los bloques de la autorización FEL con guiones suaves (U+00AD):
    "DEB2E32A­E47B­4101…", y sin "-" la autorización no se reconoce. Fuera de una autorización el guion
    suave solo marca dónde cortar una palabra ("Certi­ficación"): se quita para no partirla."""
    texto = _GUIONES_UNICODE.sub('-', texto or '')
    texto = _UUID_CON_GUION_SUAVE.sub(lambda m: m.group(0).replace('­', '-'), texto)
    return texto.replace('­', '')


_H = '[0-9A-F]'
# Cada bloque admite un espacio entre sus caracteres; el bloque 5 se toma hasta sus 12 caracteres aunque el último
# haya quedado en la línea siguiente ("…EEDC7\nD")
_UUID_PARTIDO = re.compile(rf'(?<![0-9A-Z]){_H}{{8}}-(?:(?:{_H} ?){{3}}{_H}-){{3}}(?:{_H} ?){{7}}{_H}(?: ?{_H}){{0,4}}',
                           re.IGNORECASE)


def _juntar_autorizacion_partida(texto: str) -> str:
    """El texto de algunos PDF parte el Número de Autorización FEL con un espacio dentro de un bloque (Rosmo/DINSA,
    #7391: "BE1A006A-6E95-45D0-BA 11-…", "54E8E7D7-2E 11-4F6C-…") y la autorización no se reconoce: la factura
    queda sin serie y con «FEL no legible». Se juntan; el número sigue aceptándose solo si está escrito en la hoja."""
    return _UUID_PARTIDO.sub(lambda m: m.group(0).replace(' ', ''), texto or '')


def _juntar_letras_espaciadas(texto: str) -> str:
    """Algunos PDF (DIGIFACT, #7059) traen cada carácter separado por un espacio: "N Ú M E R O : 2 0 2 9 ...".
    Las tiradas de 8 o más caracteres sueltos se juntan; las palabras normales no se tocan."""
    return re.sub(r'(?<!\S)(?:\S ){7,}\S(?!\S)', lambda m: m.group(0).replace(' ', ''), texto or '')


def _sin_glifos_ilegibles(texto: str | None) -> str | None:
    """Quita los caracteres de uso privado y de control que algunos PDF dan como texto (la fuente no dice qué letra
    es cada glifo). Sin esto una hoja así cuenta como texto digital y no se lee con OCR: la OC de Autoselect
    (#7590) era 2,100 caracteres U+F020… sin una letra, y el trámite se rechazó por «falta la Orden de Compra»."""
    import unicodedata
    if not texto:
        return texto
    return "".join(c for c in texto if c in "\n\r\t" or unicodedata.category(c) not in ("Co", "Cc"))


_RE_PALABRA = re.compile(r'[^\W\d_]{3,}')


def _tiene_palabras(texto: str) -> bool:
    """True si el texto trae al menos 3 palabras de 3 letras o más. Hay PDF cuya fuente da cada glifo como un signo
    común en vez de su letra: la factura de Trans Express (rechazada N.º 174 del 30/12/2026) traía 1,268 caracteres
    como «!"#$ %%" &'()*%+,» y ninguna palabra; contaba como texto digital, no se leía con OCR y la factura no
    aparecía. En 819 hojas digitales reales la que menos palabras tenía traía 7."""
    return len(_RE_PALABRA.findall(texto or "")) >= 3


_RE_ETIQUETA_DTE = r'N(?:o\.?|[uú]mero)\s*(?:de\s+)?DTE'


def _numero_dte_de_tabla(pdf_path: str, idx: int, texto: str) -> str:
    """« Serie: X Número de DTE: N» si la factura trae su serie y su número en una tabla, con las etiquetas en una fila
    y los valores debajo (#7736, Autoselect: «Serie   No. de DTE» / «23EEA42D   402148585»). En el texto normal del
    PDF las columnas salen desordenadas y el número queda lejos de su etiqueta; se lee la hoja respetando las
    columnas (pypdf; PyPDF2 no sabe) y se toma el valor que está debajo de cada etiqueta. Vacío si el número ya está
    junto a su etiqueta."""
    if not re.search(_RE_ETIQUETA_DTE, texto, re.IGNORECASE) or \
            re.search(_RE_ETIQUETA_DTE + r'\s*[:.]?\s*[0-9]{5,}', texto, re.IGNORECASE):
        return ""
    try:
        from pypdf import PdfReader
        lineas = PdfReader(pdf_path).pages[idx].extract_text(extraction_mode="layout").splitlines()
    except Exception as e:
        log.warning(f"Página {idx + 1}: no se pudo leer por columnas: {e}")
        return ""
    for i, linea in enumerate(lineas):
        m_dte = re.search(_RE_ETIQUETA_DTE, linea, re.IGNORECASE)
        m_serie = re.search(r'\bSerie\b', linea, re.IGNORECASE)
        valores = next((l for l in lineas[i + 1:i + 3] if l.strip()), "")
        if not (m_dte and m_serie and valores):
            continue
        celdas = [(m.start() + len(m.group()) / 2, m.group()) for m in re.finditer(r'\S+', valores)]

        def debajo(etiqueta):
            centro = etiqueta.start() + len(etiqueta.group()) / 2
            return min(celdas, key=lambda c: abs(c[0] - centro))[1]
        serie, numero = debajo(m_serie), debajo(m_dte)
        if re.fullmatch(r'[0-9A-F]{8}', serie, re.IGNORECASE) and re.fullmatch(r'[0-9]{5,20}', numero):
            return f" Serie: {serie} Número de DTE: {numero}"
    return ""


_IDENTIDAD = (1.0, 0.0, 0.0, 1.0, 0.0, 0.0)
_RELLENOS = {b"f", b"F", b"f*", b"b", b"B", b"b*", b"B*"}
_MUESTRAN_TEXTO = {b"Tj", b"TJ", b"'", b'"'}
_COMPONENTES_COLOR = {"/DeviceGray": 1, "/G": 1, "/DeviceRGB": 3, "/RGB": 3, "/DeviceCMYK": 4, "/CMYK": 4}


def _por(m, n):
    a, b, c, d, e, f = m
    A, B, C, D, E, F = n
    return a * A + b * C, a * B + b * D, c * A + d * C, c * B + d * D, e * A + f * C + E, e * B + f * D + F


def _punto(x, y, m):
    return x * m[0] + y * m[2] + m[4], x * m[1] + y * m[3] + m[5]


def _es_blanco(valores, componentes) -> bool:
    if not componentes or len(valores) != componentes:
        return False
    return all(v <= 0.01 for v in valores) if componentes == 4 else all(v >= 0.99 for v in valores)


def _componentes_de(nombre, recursos):
    """Componentes del espacio de color; None si no se sabe qué color es (Indexed, Pattern, Separation)."""
    if str(nombre) in _COMPONENTES_COLOR:
        return _COMPONENTES_COLOR[str(nombre)]
    try:
        espacio = recursos["/ColorSpace"][nombre].get_object()
        if str(espacio[0]) == "/ICCBased":
            return int(espacio[1].get_object()["/N"])
    except Exception:
        pass
    return None


def _sigue_opaco(nombre, recursos, actual) -> bool:
    try:
        estado = recursos["/ExtGState"][nombre].get_object()
    except Exception:
        return actual
    if "/ca" in estado:
        actual = float(estado["/ca"]) >= 0.99
    if str(estado.get("/BM", "/Normal")) not in ("/Normal", "/Compatible"):
        actual = False
    return actual


def _tiene_letras(args) -> bool:
    partes = args[-1] if args else ""
    partes = partes if isinstance(partes, list) else [partes]
    return any((p.decode("latin-1") if isinstance(p, bytes) else p).strip() for p in partes if isinstance(p, (str, bytes)))


def _caja_de_trazo(puntos):
    """(x0, y0, x1, y1) si el trazo es un rectángulo recto de 4 esquinas, o None."""
    esquinas = []
    for x, y in puntos:
        if not esquinas or abs(x - esquinas[-1][0]) > 0.01 or abs(y - esquinas[-1][1]) > 0.01:
            esquinas.append((x, y))
    if len(esquinas) == 5 and abs(esquinas[0][0] - esquinas[4][0]) <= 0.01 and abs(esquinas[0][1] - esquinas[4][1]) <= 0.01:
        esquinas.pop()
    if len(esquinas) != 4 or any(abs(a[0] - b[0]) > 0.01 and abs(a[1] - b[1]) > 0.01
                                 for a, b in zip(esquinas, esquinas[1:] + esquinas[:1])):
        return None
    xs, ys = [x for x, _ in esquinas], [y for _, y in esquinas]
    return min(xs), min(ys), max(xs), max(ys)


def _textos_tapados(operaciones, recursos) -> set:
    """Índices de las operaciones de texto que un rectángulo blanco opaco, dibujado después, tapa por completo (la
    base y la mitad de la altura de la letra: un subrayado blanco bajo un texto blanco no lo tapa). El rectángulo puede
    venir con «re» o trazado con cuatro líneas rectas (Revtec). La posición es la del inicio de cada tramo de texto;
    los dibujos dentro de un Form XObject no se miran."""
    tapados, textos = set(), []
    estado = {"ctm": _IDENTIDAD, "componentes": 1, "blanco": False, "opaco": True}
    pila, rectangulos, otra_figura, trazo = [], [], False, []
    tm = tlm = _IDENTIDAD
    interlineado = tamano = 0.0

    def cerrar_trazo():
        nonlocal trazo, otra_figura
        if trazo:
            caja = _caja_de_trazo(trazo)
            if caja:
                rectangulos.append(caja)
            else:
                otra_figura = True
        trazo = []

    for i, (args, op) in enumerate(operaciones):
        if op == b"q":
            pila.append(dict(estado))
        elif op == b"Q":
            estado = pila.pop() if pila else estado
        elif op == b"cm" and len(args) == 6:
            estado["ctm"] = _por(tuple(float(a) for a in args), estado["ctm"])
        elif op == b"g" and len(args) == 1:
            estado.update(componentes=1, blanco=_es_blanco([float(args[0])], 1))
        elif op == b"rg" and len(args) == 3:
            estado.update(componentes=3, blanco=_es_blanco([float(a) for a in args], 3))
        elif op == b"k" and len(args) == 4:
            estado.update(componentes=4, blanco=_es_blanco([float(a) for a in args], 4))
        elif op == b"cs" and args:
            estado.update(componentes=_componentes_de(args[0], recursos), blanco=False)
        elif op in (b"sc", b"scn"):
            try:
                valores = [float(a) for a in args]
            except (TypeError, ValueError):
                valores = []
            estado["blanco"] = _es_blanco(valores, estado["componentes"])
        elif op == b"gs" and args:
            estado["opaco"] = _sigue_opaco(args[0], recursos, estado["opaco"])
        elif op == b"re" and len(args) == 4:
            cerrar_trazo()
            x, y, w, h = (float(a) for a in args)
            esquinas = [_punto(px, py, estado["ctm"]) for px, py in ((x, y), (x + w, y), (x, y + h), (x + w, y + h))]
            xs, ys = [p[0] for p in esquinas], [p[1] for p in esquinas]
            rectangulos.append((min(xs), min(ys), max(xs), max(ys)))
        elif op == b"m" and len(args) == 2:
            cerrar_trazo()
            trazo = [_punto(float(args[0]), float(args[1]), estado["ctm"])]
        elif op == b"l" and len(args) == 2 and trazo:
            trazo.append(_punto(float(args[0]), float(args[1]), estado["ctm"]))
        elif op in (b"l", b"c", b"v", b"y"):
            trazo, otra_figura = [], True
        elif op in _RELLENOS or op in (b"n", b"S", b"s"):
            cerrar_trazo()
            if op in _RELLENOS and estado["blanco"] and estado["opaco"] and not otra_figura:
                for x0, y0, x1, y1 in rectangulos:
                    tapados.update(j for j, puntos in textos
                                   if all(x0 - 1 <= x <= x1 + 1 and y0 - 1 <= y <= y1 + 1 for x, y in puntos))
            rectangulos, otra_figura = [], False
        elif op == b"BT":
            tm = tlm = _IDENTIDAD
        elif op == b"Tm" and len(args) == 6:
            tm = tlm = tuple(float(a) for a in args)
        elif op in (b"Td", b"TD") and len(args) == 2:
            if op == b"TD":
                interlineado = -float(args[1])
            tm = tlm = _por((1.0, 0.0, 0.0, 1.0, float(args[0]), float(args[1])), tlm)
        elif op == b"Tf" and len(args) == 2:
            tamano = float(args[1])
        elif op == b"TL" and args:
            interlineado = float(args[0])
        elif op in (b"T*", b"'", b'"'):
            tm = tlm = _por((1.0, 0.0, 0.0, 1.0, 0.0, -interlineado), tlm)
        if op in _MUESTRAN_TEXTO and _tiene_letras(args):
            matriz = _por(tm, estado["ctm"])
            textos.append((i, (_punto(0.0, 0.0, matriz), _punto(0.0, tamano * 0.4, matriz))))
    return tapados


def _pdf_sin_texto_tapado(pdf_path) -> bytes | None:
    """El PDF sin el texto que no se ve, o None si ninguna hoja lo tiene. Gastech (OC 26014306, 28/12/2026) arma su
    factura sobre otra vieja: la tapa con rectángulos blancos y escribe encima la nueva. En la hoja solo se ve la
    nueva (Q43.79, a Canella), pero el texto del PDF trae las dos y el robot leyó la vieja (Q17,904.69, de 2022, a
    otra empresa) y rechazó el trámite por sobremonto (rechazada N.º 158). Revtec (OC 32001871, 18/12/2026) tapa un
    documento de prueba de 2019 con rectángulos trazados con líneas, y el robot tomó su número (814500411) en vez del
    de la factura (3689303479). En 969 PDF guardados hasta el 28/12/2026 solo cambian las hojas de esos dos casos."""
    try:
        from pypdf import PdfWriter
        escritor = PdfWriter(clone_from=pdf_path)
        hojas = 0
        for pagina in escritor.pages:
            contenido = pagina.get_contents()
            tapados = (_textos_tapados(contenido.operations, pagina.get("/Resources") or {})
                       if contenido is not None else set())
            if not tapados:
                continue
            nuevas = []
            for i, (args, op) in enumerate(contenido.operations):
                # ' y " también bajan de renglón (" además fija espacios): se conserva eso para no mover lo que sigue
                if i not in tapados:
                    nuevas.append((args, op))
                elif op == b"'":
                    nuevas.append(([], b"T*"))
                elif op == b'"':
                    nuevas.extend([([args[0]], b"Tw"), ([args[1]], b"Tc"), ([], b"T*")])
            contenido.operations = nuevas
            pagina.replace_contents(contenido)
            hojas += 1
        if not hojas:
            return None
        salida = io.BytesIO()
        escritor.write(salida)
        log.info(f"{os.path.basename(str(pdf_path))}: se quitó el texto tapado de {hojas} hoja(s)")
        return salida.getvalue()
    except Exception:
        return None   # el PDF se lee tal cual y, si está dañado, la lectura normal lo reporta


def _extract_pages_from_pdf(pdf_path: str, ilegibles: list | None = None) -> list:
    """
    Intenta extraer el texto digitalmente primero (1 milisegundo por página).
    Si la página es una imagen escaneada o está vacía, enciende el motor
    de Inteligencia Artificial (EasyOCR) como Plan de Respaldo.
    Si se pasa `ilegibles`, se le agregan los índices de las páginas que no se pudieron leer bien.
    """
    pages_text = []
    
    import PyPDF2
    import numpy as np
    
    limpio = _pdf_sin_texto_tapado(pdf_path)

    def origen():
        return io.BytesIO(limpio) if limpio else pdf_path

    try:
        reader_pdf = PyPDF2.PdfReader(origen())
        total_pages = len(reader_pdf.pages)
        
        # Generar las imágenes de antemano SÓLO si hay lector OCR disponible
        # por si alguna página lo necesita.
        images = None
        
        for i in range(total_pages):
            page = reader_pdf.pages[i]
            extracted_text = _sin_glifos_ilegibles(page.extract_text())

            # Limpiar texto base
            text_limpio = (_juntar_autorizacion_partida(_juntar_letras_espaciadas(
                               _guiones_normales(" ".join(extracted_text.split()))))
                           if extracted_text else "")
            
            # Si el texto digital es válido y abundante, lo usamos al instante.
            if len(text_limpio) > 100 and _tiene_palabras(text_limpio):
                pages_text.append(text_limpio + _numero_dte_de_tabla(origen(), i, text_limpio))
                log.info(f"Página {i+1} leída digitalmente en milisegundos.")
            else:
                # PLAN DE RESPALDO: La página no tiene texto digital (es una imagen)
                sin_palabras = len(text_limpio) > 100
                log.info(f"Página {i+1} {'trae texto digital sin palabras' if sin_palabras else 'no tiene texto digital'}. "
                         "Iniciando OCR pesado...")
                if reader:
                    if images is None:
                        images = convert_from_path(pdf_path, dpi=200, poppler_path=_get_poppler_path())
                    
                    if i < len(images):
                        imagen = np.array(images[i])
                        texto_ocr, confianza = _ocr_de_imagen(imagen)
                        if _necesita_relectura(texto_ocr):
                            try:
                                relectura = _releer_autorizacion(imagen)
                            except Exception as e:
                                relectura = ""
                                log.warning(f"Página {i+1}: no se pudo hacer la segunda lectura FEL: {e}")
                            if relectura:
                                log.info(f"Página {i+1}: segunda lectura de la línea del Número de Autorización")
                                texto_ocr = f"{texto_ocr} {relectura}"
                        pages_text.append(texto_ocr)
                        if len(texto_ocr.strip()) < OCR_MIN_CARACTERES or confianza < OCR_MIN_CONFIANZA:
                            log.warning(f"Página {i+1} poco legible: {len(texto_ocr.strip())} caracteres, "
                                        f"confianza {confianza:.2f}")
                            if ilegibles is not None:
                                ilegibles.append(i)
                    else:
                        pages_text.append("")
                        if ilegibles is not None:
                            ilegibles.append(i)
                else:
                    pages_text.append(text_limpio)
                    if ilegibles is not None and len(text_limpio) < OCR_MIN_CARACTERES:
                        ilegibles.append(i)
                    
    except PdfNoLeido:
        raise   # sin sus hojas el trámite queda incompleto: el correo se reintenta en la siguiente corrida
    except Exception as e:
        log.error(f"Error procesando extracción del PDF {pdf_path}: {e}")

    return pages_text


# Número de OC de Canella (8 dígitos) tras "Orden de compra número". Tolera hasta 4 caracteres
# de ruido del OCR antes del número (ej. "númerol.44021176", "número : 44020975"). En algunas OCs
# el texto sale pegado a la palabra siguiente ("número: 44021347Código de Proveedor").
# Letras que el escaneo lee mal en la etiqueta y que si no se toleran dejan la OC sin reconocer (su factura se
# suma a otra OC del correo: SOBREMONTO falso, #5734). Vistas en las OC leídas: "0rden" (O por cero), "Order"
# (n por r), "Orden ce / ae / do compra" (el "de"), "csmpra", "núnero" (m por n), "númcro" (e por c), y el
# "número" pegado ("compranúmero").
RE_ETIQUETA_OC = r"[O0]rde[nr]\s?[a-z]{2}\s?c[A-Za-z]{1,3}pra\s?n.?[mn][eéc]r[o0]"
RE_NUMERO_OC = rf'(?:{RE_ETIQUETA_OC}|ORDEN DE COMPRA)[^0-9]{{0,4}}?([0-9]{{8}})(?![0-9])'
# Respaldo para OCs escaneadas con más ruido (#5321): "0rden de csmpra número: 260'1 3894". Acepta UN carácter
# suelto (apóstrofo, espacio, punto o coma) entre los dígitos; siguen siendo 8 dígitos exactos, sin otro dígito
# después. Si el número saliera mal, la validación contra SAP (total y NIT) lo rechaza.
RE_NUMERO_OC_RUIDO = (rf"{RE_ETIQUETA_OC}[^0-9]{{0,4}}?((?:[0-9][’'`´ .,]?){{7}}[0-9])"
                      r"(?![’'`´ .,]?[0-9])")


def numero_oc(texto: str) -> str | None:
    """Número de OC de Canella (8 dígitos) en el texto de una OC, o None."""
    m = re.search(RE_NUMERO_OC, texto, re.IGNORECASE) or re.search(RE_NUMERO_OC_RUIDO, texto, re.IGNORECASE)
    return re.sub(r'\D', '', m.group(1)) if m else None

# Número de factura en escaneos donde el OCR lee "No.:" como "No.=" o "No.;" (ej. "No.= 16991698"). Sin esta
# regla se toma el primer "No." de la página, que puede ser de la descripción ("Arrendamiento No. 202859").
# No toma "Orden de Compra No: 32001948" (cartas del proveedor que citan la OC). Los dos puntos también salen como
# comillas: 'No." 2925283377' (SILSA, rechazada N.º 127 del 22/12/2026, que se descartó por no tener número).
RE_FACTURA_NO_OCR = r'(?<!COMPRA\s)(?<!COMPRA)\bN[oº°]\s*\.?\s*[:=;"\'”“]\s*([0-9]{8,20})'
# Número de factura con la etiqueta "No. DTE:" (ecofactura). En un escaneo es el único lugar donde queda escrito: si
# la autorización sale mal leída no hay otra forma de obtenerlo (Perinola, rechazadas N.º 65 y 70 del 18/12/2026).
# Las comprobaciones con la autorización se hacen igual que con cualquier número leído.
RE_FACTURA_NO_DTE = r'\bN[oº°]\s*\.?\s*(?:DE\s+)?DTE\s*[:.;=]?\s*([0-9]{8,20})'

_UNIDADES = {"CERO": 0, "UN": 1, "UNO": 1, "UNA": 1, "DOS": 2, "TRES": 3, "CUATRO": 4, "CINCO": 5, "SEIS": 6,
             "SIETE": 7, "OCHO": 8, "NUEVE": 9, "DIEZ": 10, "ONCE": 11, "DOCE": 12, "TRECE": 13, "CATORCE": 14,
             "QUINCE": 15, "DIECISEIS": 16, "DIECISIETE": 17, "DIECIOCHO": 18, "DIECINUEVE": 19, "VEINTE": 20,
             "VEINTIUN": 21, "VEINTIUNO": 21, "VEINTIDOS": 22, "VEINTITRES": 23, "VEINTICUATRO": 24,
             "VEINTICINCO": 25, "VEINTISEIS": 26, "VEINTISIETE": 27, "VEINTIOCHO": 28, "VEINTINUEVE": 29,
             "TREINTA": 30, "CUARENTA": 40, "CINCUENTA": 50, "SESENTA": 60, "SETENTA": 70, "OCHENTA": 80,
             "NOVENTA": 90, "CIEN": 100, "CIENTO": 100, "DOSCIENTOS": 200, "TRESCIENTOS": 300,
             "CUATROCIENTOS": 400, "QUINIENTOS": 500, "SEISCIENTOS": 600, "SETECIENTOS": 700,
             "OCHOCIENTOS": 800, "NOVECIENTOS": 900}


def _segmento_en_letras(texto: str) -> tuple:
    """(texto sin tildes en mayúsculas, coincidencia cuyo grupo 1 son las palabras del total en letras, o None)."""
    import unicodedata
    plano = unicodedata.normalize("NFKD", texto.upper().replace("¡", "I")).encode("ascii", "ignore").decode()
    # «Valor en letras: DIEZ MIL CUATROCIENTOS TREINTA 00/100 QUETZALES» (Disatel, rechazada N.º 126 del 22/12/2026)
    m = re.search(r'(?:TOTAL|VALOR)\s+EN\s+LETRAS\W*(.{5,200}?)(?:\bQUETZAL|\bDOLAR|\bCON\b|/100|\bEXACTOS?\b|$)', plano)
    if not m:
        m = re.search(r'([A-Z ]{5,200}?)\s+(?:QUETZAL|DOLAR)', plano)
    if not m:
        # "TOTAL EN GTQ: CUATRO MIL ... CON 00/100", sin la palabra LETRAS ni QUETZALES (Guatefacturas, #7845)
        m = re.search(r'TOTAL\s+EN\s+(?:GTQ|USD)\W*([A-Z][A-Z ]{4,200}?)(?:\bCON\b|/100|$)', plano)
    return plano, m


_PALABRAS_DE_GRUPO = ("MIL", "MILLON", "MILLONES", "Y")


def _palabras_en_letras(segmento: str) -> list[str]:
    """Palabras del total en letras, con lo que el escaneo deforma corregido solo cuando no hay duda."""
    palabras = []
    for n_palabra, palabra in enumerate(re.findall(r'[A-Z]+', segmento)):
        # El OCR suele anteponer una "I" o "L" por un borde de tabla ("ISETECIENTOS")
        if palabra not in _UNIDADES and palabra[1:] in _UNIDADES and palabra[0] in "IL":
            palabra = palabra[1:]
        # En PDFs con texto desordenado la PRIMERA palabra queda pegada a lo anterior
        # (ej. el código de autorización "...FCAESETECIENTOS"): se reconoce por su terminación.
        if n_palabra == 0 and palabra not in _UNIDADES and palabra != "MIL":
            sufijos = [p for p in list(_UNIDADES) + ["MIL"] if palabra.endswith(p)]
            if sufijos:
                palabra = max(sufijos, key=len)
        # Palabra partida por el escaneo con una coma o un espacio ("CUARE,NTA", Globustek, 18/12/2026): se junta
        # solo si los dos pedazos no son palabras y juntos forman exactamente una
        anterior = palabras[-1] if palabras else None
        if anterior and anterior not in _UNIDADES and anterior not in _PALABRAS_DE_GRUPO \
                and palabra not in _UNIDADES and anterior + palabra in _UNIDADES:
            palabras[-1] = anterior + palabra
            continue
        palabras.append(palabra)
    return palabras


def _valor_de_palabras(palabras: list[str]) -> tuple:
    """(monto sin centavos, palabras de número reconocidas) de las palabras del total en letras."""
    total, grupo, reconocidas = 0, 0, 0
    for palabra in palabras:
        if palabra in _UNIDADES:
            grupo += _UNIDADES[palabra]
            reconocidas += 1
        elif palabra == "MIL":
            total += (grupo or 1) * 1000
            grupo, reconocidas = 0, reconocidas + 1
        elif palabra in ("MILLON", "MILLONES"):
            total += (grupo or 1) * 1_000_000
            grupo, reconocidas = 0, reconocidas + 1
    return total + grupo, reconocidas


def _centavos_en_letras(plano: str, m) -> float:
    # "CON 50/100", "QUETZALES 68/100" (sin CON, #6986), "CON 23" (sin /100, #7021) o "CON 88/00" (valor en letras)
    centavos = re.search(r'(?:CON\s*)?([0-9OIl]{2})\s*/\s*100|CON\s*([0-9]{2})(?:\s*/\s*00)?(?![0-9/])',
                         plano[m.end() - 6:m.end() + 40])
    if centavos:
        return int((centavos.group(1) or centavos.group(2)).replace("O", "0").replace("I", "1").replace("l", "1")) / 100
    # Centavos escritos en palabras: "... QUETZALES CON NOVENTA CENTAVOS" (Perinola #5406)
    en_palabras = re.search(r'\bCON\s+([A-Z ]{3,40}?)\s+CENTAVO', plano[m.end() - 6:m.end() + 80])
    if en_palabras:
        valores = [_UNIDADES[p] for p in en_palabras.group(1).split() if p in _UNIDADES]
        if valores and sum(valores) < 100:
            return sum(valores) / 100
    return 0.0


def _total_en_letras(texto: str) -> float | None:
    """Lee el "TOTAL EN LETRAS" de una factura electrónica (FEL):
    'CIENTO CINCUENTA Y CUATRO MIL OCHENTA QUETZALES CON 50/100' -> 154080.50.
    Sirve de respaldo cuando el OCR no puede leer el total en números."""
    plano, m = _segmento_en_letras(texto)
    if not m:
        return None
    total, reconocidas = _valor_de_palabras(_palabras_en_letras(m.group(1)))
    if not reconocidas or total <= 0:
        return None
    return round(float(total + _centavos_en_letras(plano, m)), 2)


def _vocabulario_tolerante() -> dict:
    """Palabras de número, y las decenas pegadas a su unidad («TREINTAYCINCO»), con las palabras que representan."""
    vocabulario = {p: [p] for p in list(_UNIDADES) + ["MIL"]}
    for decena in [p for p, v in _UNIDADES.items() if v in (30, 40, 50, 60, 70, 80, 90)]:
        for unidad in [p for p, v in _UNIDADES.items() if 1 <= v <= 9]:
            vocabulario[decena + "Y" + unidad] = [decena, unidad]
    return vocabulario


def _palabras_parecidas(tramo: str, margen: float = 0.15) -> list[str] | None:
    """Palabras de número que representa un tramo ilegible, o None si no se parece con claridad a una sola: la que
    más se le parece debe ganar por ``margen`` a cualquiera de otro valor (SESENTA y SETENTA no se separan)."""
    from difflib import SequenceMatcher
    vocabulario = _vocabulario_tolerante()
    puntajes = sorted(((SequenceMatcher(None, tramo, v).ratio(), v) for v in vocabulario), reverse=True)
    puntaje, mejor = puntajes[0]
    valor = _valor_de_palabras(vocabulario[mejor])[0]
    rival = next((p for p, v in puntajes[1:] if _valor_de_palabras(vocabulario[v])[0] != valor), 0.0)
    return vocabulario[mejor] if puntaje >= 0.7 and puntaje - rival >= margen else None


def total_en_letras_confirma(texto: str, esperado: float) -> bool:
    """True si el total en letras de la factura da ``esperado`` (un monto que viene de otra fuente, el total de la
    OC en SAP) cambiando cada tramo ilegible por la palabra de número que más se le parece. Solo confirma: una
    palabra legible nunca se cambia, los centavos deben coincidir y basta un tramo dudoso para no confirmar (si se
    saltara, el monto quedaría corto sin que nadie lo note). Globustek, rechazada N.º 71 del 18/12/2026: «TRES MIL
    SEISC/E/VIOS CINCUENTA Y UNO» con la OC en Q3,651.00. Basta un margen menor que al deducir, porque el monto debe
    salir igual al de la otra fuente: FERCA, rechazada N.º 125 del 22/12/2026, «UN MIL CIENTO IRIINTA Y SEIS» (TREINTA
    gana por 0.13 a TREINTA Y UN) con la OC en Q1,136.00."""
    plano, m = _segmento_en_letras(texto or "")
    if not m or not esperado:
        return False
    palabras, tramo = [], ""
    for palabra in _palabras_en_letras(m.group(1)) + [None]:
        if palabra is not None and palabra not in _UNIDADES and palabra not in _PALABRAS_DE_GRUPO:
            tramo += palabra
            continue
        if len(tramo) >= 2:
            parecidas = _palabras_parecidas(tramo, margen=0.1)
            if parecidas is None:
                return False
            palabras += parecidas
        tramo = ""
        if palabra is not None:
            palabras.append(palabra)
    total, reconocidas = _valor_de_palabras(palabras)
    return bool(reconocidas) and abs(total + _centavos_en_letras(plano, m) - float(esperado)) < 0.005


def total_sin_punto_confirma(texto: str, esperado: float) -> bool:
    """True si la fila TOTAL o TOTALES de la factura trae ``esperado`` (un monto de otra fuente, el total de la OC en
    SAP) con el punto decimal leído como espacio: «TOTALES: 0.00 0 00 12,527 53» (Marcelo Ardón, rechazadas N.º 59 y
    64 del 18/12/2026; sin el punto, el total se tomó de la hora de emisión «15.52.30»). Entre la etiqueta y el monto
    solo pueden ir otros montos, nunca texto."""
    if not esperado or esperado <= 0:
        return False
    entero, centavos = f"{float(esperado):,.2f}".split(".")
    patron = (r'\bTOTAL(?:ES)?\b[^A-Za-z]{0,40}?(?<![0-9,.])' + re.escape(entero) + r'\s' + centavos
              + r'(?![0-9])')
    return re.search(patron, texto or '', re.IGNORECASE) is not None


_MONTO_CON_CENTAVOS = re.compile(r'(?<![0-9.,])[0-9]{1,3}(?:,[0-9]{3})+\.[0-9]{2}(?![0-9])|(?<![0-9.,])[0-9]+\.[0-9]{2}(?![0-9])')


def total_con_iva_confirma(texto: str, esperado: float) -> bool:
    """True si la factura trae escritos ``esperado`` (un monto de otra fuente, lo que falta en la OC según SAP) y su
    IVA (12/112, a un centavo): el total y el impuesto incluido en él. Disatel escaneada (rechazada N.º 169 del
    28/12/2026): «GT01,117.50 GTQ 10,430.00» sin la palabra TOTAL, con el total en letras destrozado («DIEZ VIL
    cuaTROCIEHTOS TRENTA») y el de números tomado de una línea de Q250. Una factura de pequeño contribuyente no
    desglosa el IVA y no se confirma así."""
    if not esperado or esperado <= 0:
        return False
    montos = {round(float(m.group().replace(',', '')), 2) for m in _MONTO_CON_CENTAVOS.finditer(texto or '')}
    iva = round(float(esperado) * 12 / 112, 2)
    return round(float(esperado), 2) in montos and any(abs(m - iva) <= 0.01 for m in montos)


# NIT que aparecen en las facturas pero NO son del emisor: comprador (Canella) y certificadores FEL
_NITS_NO_EMISOR = {"325619", "60010207", "98978802", "12521337", "774548",
                   "16693949",   # SAT, cuando certifica la factura ("Datos del certificador: SAT")
                   "50510231"}   # MEGAPRINT: su NIT no siempre va junto a «Certificador» (CUIDARE, #7201)
# Etiqueta del NIT: "NIT:", "Nit Emisor:", "NIT del Vendedor:", "NIT Proveedor:", "NITDPI:" (Cofiño)... (el OCR lee "Nlt Emlsor")
_ETIQUETA_NIT = r'N[I1L]T(?:\s*(?:/|O\s)?\s*DP[I1L])?(?:\s*(?:DEL\s+)?(?:EM[I1L]SOR|VENDEDOR|PROVEEDOR))?\W{0,4}'
_TITULO_FACTURA = re.compile(r'FACTURA\s+ELECTR')


def _verificar_nit_emisor(texto: str, nit_proveedor_oc: str) -> tuple:
    """Compara el NIT del EMISOR de la factura con el NIT del proveedor de la OC.
    Devuelve (estado, nit_leido):
      'COINCIDE'    -> el NIT del proveedor de la OC aparece como NIT en la factura
      'NO_COINCIDE' -> la factura trae claramente el NIT de otro emisor
      'ILEGIBLE'    -> no se pudo leer ningún NIT de emisor (o lo leído parece un error del OCR)"""
    from difflib import SequenceMatcher
    nit_oc = re.sub(r'[^0-9K]', '', str(nit_proveedor_oc or '').upper())
    if not nit_oc or nit_oc == "NITDESCONOCIDO":
        return "ILEGIBLE", None
    # Une los dígitos separados por guion o espacio ("5596357-9" -> "55963579") y tolera "NlT"/"N1T"
    compacto = re.sub(r'(?<=[0-9])[\s-]+(?=[0-9Kk])', '', texto.upper())
    if re.search(_ETIQUETA_NIT + nit_oc, compacto):
        return "COINCIDE", nit_oc     # incluye el caso de NIT pegado a otro número (PDFs de INFILE)
    candidatos = []
    for m in re.finditer(_ETIQUETA_NIT + r'([0-9]{5,12}K?)', compacto):
        nit = m.group(1)
        if any(nit.startswith(x) for x in _NITS_NO_EMISOR):
            continue
        # NIT del certificador FEL ("Certificador: MEGAPRINT, S.A.  NIT: 5051023-1"): no es el emisor. Si entre
        # «Certificador» y el NIT está el título «Factura Electrónica», ya es el bloque del emisor (KRAS, N.º 52 del
        # 18/12/2026: «CERTIFICADOR:Factura Electrónica NIT: 995390391659126540» salía «no se pudo confirmar»)
        antes = compacto[max(0, m.start() - 50):m.start()]
        if 'CERTIFICADOR' in antes and not _TITULO_FACTURA.search(antes.rsplit('CERTIFICADOR', 1)[1]):
            continue
        candidatos.append(nit)
    # Sin etiqueta: el NIT completo como número aparte (hay facturas que lo imprimen solo, bajo el nombre del emisor)
    # (nit_oc ya trae el dígito verificador: una "K" pegada después es otra palabra, p. ej. "4887387KM. 36")
    sin_etiqueta = len(nit_oc) >= 6 and re.search(r'(?<![0-9])' + nit_oc + r'(?![0-9])', compacto)
    if not candidatos:
        return ("COINCIDE", nit_oc) if sin_etiqueta else ("ILEGIBLE", None)
    for nit in candidatos:
        # Muy parecido al de la OC: probablemente un error del OCR, no otro proveedor
        if SequenceMatcher(None, nit[:len(nit_oc) + 1], nit_oc).ratio() >= 0.8:
            return ("COINCIDE", nit_oc) if sin_etiqueta else ("ILEGIBLE", nit)
    return "NO_COINCIDE", candidatos[0]


# Serie FEL: 8 caracteres hexadecimales (0-9 y A-F). El OCR a veces lee un número como una letra que no puede
# estar en una serie: "O"/"Q" por 0, "I"/"L" por 1, "S" por 5, "Z" por 2 ("D4OC1139" es D40C1139).
# No se incluyen letras que podrían ser dos números distintos (G = 6 o 9, T = 7 o 1): esas quedan para revisión.
_SERIE_LETRA_A_NUMERO = str.maketrans({'O': '0', 'Q': '0', 'I': '1', 'L': '1', 'S': '5', 'Z': '2'})
# "ISERIE": el OCR lee el borde del recuadro como una I pegada a la etiqueta (facturas de COMPRO)
# La etiqueta puede venir pegada al número de la factura ("20263431485355Serie:3124C02F", #5347)
_RE_SERIE_ETIQUETA = re.compile(r'(?<![A-Z])I?SERIE\s*[:.;,]?\s*([0-9A-Z]{8})(?![0-9A-Z])', re.IGNORECASE)
# Número de Autorización: su primer bloque es la serie. Se toleran letras mal leídas y un espacio en lugar de guion.
# Sin límites de palabra: en muchos PDF el texto sale pegado ("NIT: 44029101A36FE4AD-45E7-...", "interna32C9CDA0-...",
# "...5678FECHA"); la serie son siempre los 8 caracteres justo antes del primer guion. El último bloque puede venir
# cortado por un salto de línea ("497F3C3F126 C"): se piden al menos 8 de sus 12 caracteres.
# Separador entre bloques: guion, guion + espacio (autorización partida en dos renglones, "9293- 1038C355838E", #6066)
# o un espacio (el escaneo a veces lee un espacio en lugar del guion)
_SEP_FEL = r'(?:-\s?|\s)'
_RE_SERIE_AUTORIZACION = re.compile(
    r'([0-9A-Z]{8})-\s?([0-9A-Z]{4})' + _SEP_FEL + r'([0-9A-Z]{4})' + _SEP_FEL + r'[0-9A-Z]{4}' + _SEP_FEL + r'[0-9A-Z]{8}',
    re.IGNORECASE)


def _es_serie_fel(serie: str | None) -> bool:
    return bool(serie) and re.fullmatch(r'[0-9A-F]{8}', serie) is not None


def _corregir_serie(texto: str) -> str:
    return texto.upper().translate(_SERIE_LETRA_A_NUMERO)


def _leer_serie_dte(texto: str, numero: str | None = None) -> tuple:
    """(serie, confiable) de la factura electrónica (FEL).
    La serie viene dos veces en la factura: en el campo "Serie" y en el primer bloque del Número de Autorización.
    - Las dos lecturas coinciden (después de cambiar las letras imposibles por su número): confiable.
    - No coinciden: se toma la que tenga formato válido, pero no es confiable (una persona la revisa).
    - Solo hay una: confiable si tiene formato válido; si no, se deja tal cual se leyó (sin corregir) y no es
      confiable: una letra imposible solo se cambia cuando la otra lectura confirma el cambio.
    Con `numero` (el número de la factura): en FEL los bloques 2 y 3 del Número de Autorización son ese número en
    hexadecimal. Si hay Número de Autorización y ninguno da el número de la factura, quedó mal leído (el escaneo
    confunde 8/B, 4/A... en todo el bloque) o es de otro documento: la serie no es confiable.
    Sin serie: (None, True); el aviso de serie faltante lo da la validación cuando la empresa la usa."""
    texto = texto or ''
    # Puede haber más de una lectura de la etiqueta (la segunda lectura de la línea FEL se agrega al texto): se usa la
    # que coincide con una autorización; si ninguna coincide, la primera
    etiquetas = [m.group(1).upper() for m in _RE_SERIE_ETIQUETA.finditer(texto)]
    etiqueta = etiquetas[0] if etiquetas else None
    autorizaciones = []   # (serie leída, número de factura que da la autorización o None)
    for a in _RE_SERIE_AUTORIZACION.finditer(texto):
        bloques = _corregir_serie(a.group(2) + a.group(3))
        autorizaciones.append((a.group(1).upper(), int(bloques, 16) if re.fullmatch(r'[0-9A-F]{8}', bloques) else None))
    digitos = re.sub(r'\D', '', numero or '')
    numero_confirmado = True
    if digitos and autorizaciones:
        # Algunos emisores anteponen el año al número ("20262773303430" = 2026 + 2773303430)
        de_la_factura = [a for a in autorizaciones if a[1] is not None and
                         (a[1] == int(digitos) or (len(digitos) > 10 and digitos.endswith(str(a[1]))))]
        numero_confirmado = bool(de_la_factura)
        autorizaciones = de_la_factura or autorizaciones
    series_autorizacion = [a[0] for a in autorizaciones]
    corregidas = {_corregir_serie(s) for s in series_autorizacion}
    etiqueta = next((e for e in etiquetas if _corregir_serie(e) in corregidas), etiqueta)
    if etiqueta and series_autorizacion:
        # Si hay varios Números de Autorización en la página, se usa el que corresponde a la etiqueta
        autorizacion = next((a for a in series_autorizacion if _corregir_serie(a) == _corregir_serie(etiqueta)),
                            series_autorizacion[0])
        if _corregir_serie(etiqueta) == _corregir_serie(autorizacion) and _es_serie_fel(_corregir_serie(etiqueta)):
            return _corregir_serie(etiqueta), numero_confirmado
        # La autorización da el número de la factura y la "Serie:" leída es otro dato (difiere en 4+ caracteres):
        # en el texto del PDF la etiqueta quedó separada de su valor y se tomó la serie de un equipo de la descripción
        # ("Serie: 1A296675" de un montacargas; la FEL es FEF33721, #MG Rental). Manda la autorización.
        distintos = sum(a != b for a, b in zip(_corregir_serie(etiqueta), _corregir_serie(autorizacion)))
        if digitos and numero_confirmado and _es_serie_fel(_corregir_serie(autorizacion)) and distintos >= 4:
            return _corregir_serie(autorizacion), True
        valida = next((s for s in (etiqueta, autorizacion) if _es_serie_fel(s)), None)
        return valida or etiqueta, False
    serie = etiqueta or (series_autorizacion[0] if series_autorizacion else None)
    if not serie:
        return None, True
    return serie, _es_serie_fel(serie) and numero_confirmado


_CONFUSIONES_HEX = {"B": "8", "8": "B", "D": "0", "0": "D"}


def _cuadra_con_confusiones(bloques: str, digitos: str) -> bool:
    """True si los bloques 2 y 3 de la autorización dan ``digitos`` al corregir lo que el escaneo confunde entre
    caracteres que sí son hexadecimales (B↔8, D↔0): #7239 leyó «BBD7-43FB» en una factura que dice «B8D7-43FB» =
    3101115387, el número impreso. Las letras imposibles (G, I, O, S) ya las corrige _corregir_serie."""
    from itertools import product
    if not digitos or len(digitos) > 10:
        return False
    objetivo = int(digitos)
    opciones = [(c, _CONFUSIONES_HEX[c]) if c in _CONFUSIONES_HEX else (c,) for c in bloques.upper()]
    if sum(len(o) > 1 for o in opciones) > 8:
        return False
    return any(int("".join(v), 16) == objetivo for v in product(*opciones))


def _numero_segun_autorizacion(texto: str, numero: str | None) -> int | None:
    """Número de factura que da el Número de Autorización FEL de la página (bloques 2 y 3 en hexadecimal), solo
    cuando NO coincide con `numero`; None si coincide o si no hay un Número de Autorización legible.
    Ej. #5940: el número se tomó de "según factura No. 410207805" (otra factura citada en la descripción) y la
    autorización da 3618065641; #5634: "Número :42853510991ra. calle" (el 1 de "1ra." quedó pegado)."""
    digitos = re.sub(r'\D', '', numero or '')
    numeros = []
    for a in _RE_SERIE_AUTORIZACION.finditer(texto or ''):
        bloques = _corregir_serie(a.group(2) + a.group(3))
        if re.fullmatch(r'[0-9A-F]{8}', bloques):
            numeros.append(int(bloques, 16))
    if not digitos or not numeros:
        return None
    if any(n == int(digitos) or (len(digitos) > 10 and digitos.endswith(str(n))) for n in numeros):
        return None
    if any(_cuadra_con_confusiones(f"{n:08X}", digitos) for n in numeros):
        return None
    return numeros[0]


def _numero_verificado_fel(texto: str, numero: str | None) -> bool:
    """True si un Número de Autorización FEL legible de la página da exactamente `numero` (bloques 2 y 3 en
    hexadecimal). Son dos lecturas independientes del mismo dato (el número escrito y la autorización): si coinciden,
    el número está comprobado. Algunos emisores anteponen el año ("20262773303430" = 2026 + 2773303430)."""
    digitos = re.sub(r'\D', '', numero or '')
    if not digitos:
        return False
    for a in _RE_SERIE_AUTORIZACION.finditer(texto or ''):
        bloques = _corregir_serie(a.group(2) + a.group(3))
        if re.fullmatch(r'[0-9A-F]{8}', bloques):
            n = int(bloques, 16)
            if (n == int(digitos) or (len(digitos) > 10 and digitos.endswith(str(n)))
                    or _cuadra_con_confusiones(bloques, digitos)):
                return True
    return False


# Número de Autorización FEL completo hasta el bloque 4 (para distinguir un documento de otro)
_RE_UUID_FEL = re.compile(r'([0-9A-Z]{8})-\s?([0-9A-Z]{4})' + _SEP_FEL + r'([0-9A-Z]{4})' + _SEP_FEL + r'([0-9A-Z]{4})'
                          + _SEP_FEL + r'[0-9A-Z]{8}', re.IGNORECASE)


def _documentos_fel(texto: str) -> list:
    """Números de Autorización FEL distintos de la página (bloques 1 a 4, ya corregidos). La misma autorización leída
    dos veces con alguna letra distinta (escaneo, segunda lectura de la línea FEL) cuenta como una: dos documentos
    distintos difieren en casi todos sus 20 caracteres. Más de uno: la hoja trae dos facturas (#1304)."""
    distintos = []
    for m in _RE_UUID_FEL.finditer(texto or ''):
        clave = _corregir_serie(''.join(m.group(i) for i in (1, 2, 3, 4)))
        if not any(sum(a != b for a, b in zip(clave, otra)) <= 6 for otra in distintos):
            distintos.append(clave)
    return distintos


def _serie_dte(texto: str) -> str | None:
    """Serie de la factura electrónica (FEL); ver _leer_serie_dte."""
    return _leer_serie_dte(texto)[0]


def _ocs_que_nombran_factura(texto_por_oc: dict, numero: str | None, serie: str | None) -> list:
    """OCs cuyo texto menciona la factura por su número (8+ dígitos) o su serie FEL, como palabra completa.
    Ej. Tropigas: la OC trae "Comentarios:4EDC85AC-3110159251" y la factura no menciona su OC.
    El texto del PDF puede traer espacios dentro de la serie ("FAC AC 48DBAD-180242607"): se toleran."""
    claves = [c for c in (re.sub(r'\D', '', numero or ''), serie or '') if len(c) >= 8]
    if not claves:
        return []
    con_espacios = [r'\s?'.join(map(re.escape, c)) for c in claves]
    patron = re.compile(r'(?<![0-9A-Z])(?:' + '|'.join(con_espacios) + r')(?![0-9A-Z])', re.IGNORECASE)
    return [oc for oc, texto in texto_por_oc.items() if patron.search(texto)]


def _es_numero_de_nit(texto: str, numero: str) -> bool:
    """True si `numero` aparece en el texto justo después de una etiqueta NIT ("NIT: 77454820SERIE")."""
    digitos = re.sub(r'\D', '', numero or '')
    return bool(digitos) and re.search(r'\bNIT\s*[:;.,]?\s*' + digitos + r'(?![0-9])', texto, re.IGNORECASE) is not None


# El primer bloque puede venir pegado a una palabra ("desde tu celular3124C02F-CC88-...", #5347): entonces se toman
# sus 8 caracteres hexadecimales. El escaneo a veces lee un espacio en lugar de guion entre los bloques 2, 3 y 4.
RE_AUTORIZACION_FEL = (r'(?:(?<![0-9A-Z])[0-9A-Z]{6,10}|[0-9A-F]{8})-\s?([0-9A-F]{4})' + _SEP_FEL + r'([0-9A-F]{4})'
                       + _SEP_FEL + r'[0-9A-Z]{4}' + _SEP_FEL + r'[0-9A-Z]{12}')


def _escrito_en(texto: str, numero: str) -> bool:
    """True si `numero` está escrito en el texto: como número completo o, si tiene 8 dígitos o más, pegado a otro
    dato, como el texto de muchos PDF:
    - detrás de otros dígitos: el NIT ("NIT: 78809954275913701Serie", #5346), la hora ("-06:00367415071", #9)
      o el año ("20263431485355", #5347);
    - delante de una fecha ("NÚMERO: 175035549212/11/2026", #1319).
    Con 8 dígitos o más, que una autorización mal leída dé por casualidad un número así escrito es improbable."""
    n = re.escape(numero)
    if re.search(r'(?<![0-9])' + n + r'(?![0-9])', texto or ''):
        return True
    if len(numero) < 8:
        return False
    return (re.search(n + r'(?![0-9])', texto or '') is not None or
            re.search(r'(?<![0-9])' + n + r'(?=[0-9]{1,2}/[0-9]{1,2}/[0-9]{2,4})', texto or '') is not None)


def _pegado_a_su_serie(texto: str, leido: str | None, numero: str) -> bool:
    """True si `leido` es `numero` con el inicio de su propia serie pegado detrás. El Ébano (INFILE, 14/12/2026)
    escribe «No.3031780333408B1841»: la serie 408B1841 empieza con dígitos y la regla del «No.» toma hasta la primera
    letra (3031780333408). Solo cuenta si el texto trae el número seguido de esa serie completa y la serie es la de
    la autorización que da ese número: dos lecturas del mismo dato."""
    digitos = re.sub(r'\D', '', leido or '')
    if not numero or digitos == numero or not digitos.startswith(numero):
        return False
    resto = digitos[len(numero):]
    for m in re.finditer(RE_AUTORIZACION_FEL, texto or '', re.IGNORECASE):
        serie = m.group(0).split('-')[0][-8:]
        if (str(int(m.group(1) + m.group(2), 16)) == numero and serie.upper().startswith(resto)
                and re.search(re.escape(numero) + re.escape(serie), texto, re.IGNORECASE)):
            return True
    return False


def _tiene_autorizacion_fel(texto: str) -> bool:
    """True si el texto trae algo con forma de Número de Autorización (UUID) FEL."""
    return re.search(RE_AUTORIZACION_FEL, texto, re.IGNORECASE) is not None


def _numero_de_autorizacion(texto: str) -> str | None:
    """Número de la factura según el estándar FEL de la SAT: los bloques 2 y 3 del Número de Autorización
    leídos en hexadecimal. Ej. E1E694B4-4063-49B4-... -> 0x406349B4 = 1080248756.
    Los bloques 4 y 5 no se usan: se aceptan con letras mal leídas por el OCR ("91EACO2DIGDD"), y el primero
    puede traer un carácter de más o de menos ("1B8589639-6BEB-469D-...", #5342).

    SOLO se acepta si ese número también está escrito en la factura: una letra mal leída en los bloques 2-3
    da otro número válido sin ninguna alerta (Globustek #5343: 64B9 leído 6489 -> 1686718818 en lugar de
    1689864546). Si no está escrito, devuelve None y la hoja se marca para revisar.

    También vale escrito pegado a su propia serie ("7140976503F4B3E06", Accesorios Ilimitados/INFILE): si la serie
    empieza con un dígito, el número no queda suelto; número y serie salen de la misma autorización y se confirman.
    Delante puede ir la fecha ("2026-12-0319550877530C4FDC2A", #7080)."""
    numeros = _numeros_de_autorizacion(texto)
    return numeros[0] if numeros else None


def _numero_fel_con_un_digito_mal_leido(texto: str) -> tuple | None:
    """(número según la autorización FEL, número escrito) si el número escrito en la factura difiere en un solo dígito
    del que da la autorización (bloques 2 y 3) y la serie de esa autorización también está escrita aparte. FERCA,
    rechazada N.º 125 del 22/12/2026: «No 4136549683» y la autorización 923F028A-F690-43D3 = 4136649683. El dígito mal
    leído es el del número escrito: una letra mal leída en la autorización cambia el número en varios dígitos, salvo
    en las unidades o las decenas, que por eso no se aceptan."""
    for a in _RE_SERIE_AUTORIZACION.finditer(texto or ''):
        bloques = _corregir_serie(a.group(2) + a.group(3))
        if not re.fullmatch(r'[0-9A-F]{8}', bloques):
            continue
        numero, serie = str(int(bloques, 16)), a.group(1)
        if len(numero) < 8 or len(re.findall(re.escape(serie), texto, re.IGNORECASE)) < 2:
            continue
        for escrito in sorted(set(re.findall(r'(?<![0-9])[0-9]{%d}(?![0-9])' % len(numero), texto))):
            distintos = [i for i, (a, b) in enumerate(zip(escrito, numero)) if a != b]
            if len(distintos) == 1 and distintos[0] < len(numero) - 2:
                return numero, escrito
    return None


def _factura_que_continua(texto: str, entrada: dict, entradas: list) -> dict | None:
    """Factura de una hoja anterior del mismo PDF cuyo número es el que da una autorización FEL de esta hoja: esta
    hoja es su continuación. Sin exigir que el número esté escrito (_numero_de_autorizacion): coincide con una
    factura ya leída en el mismo archivo, que es otra lectura del mismo dato."""
    numeros = {str(int(m.group(1) + m.group(2), 16)) for m in re.finditer(RE_AUTORIZACION_FEL, texto or '', re.IGNORECASE)}
    if not numeros:
        return None
    return next((e["factura"] for e in entradas
                 if e.get("factura") and e["pdf"] == entrada["pdf"] and e["idx"] < entrada["idx"]
                 and re.sub(r'\D', '', str(e["factura"].get("referencia") or '')) in numeros), None)


def _factura_a_la_que_sigue(texto: str, entrada: dict, entradas: list, hojas_de_oc) -> dict | None:
    """Factura de la hoja anterior del mismo PDF, sin una hoja de OC (``hojas_de_oc``: (pdf, índice)) en medio, para
    una hoja de factura sin número ni autorización FEL. Disatel escaneada (rechazada N.º 169 del 28/12/2026): el total
    va en la tercera hoja, sin número y con la autorización ilegible. Como no se sabe con certeza que sea la misma
    factura, la hoja solo le aporta su texto para confirmar el monto de SAP (correo._confirmar_totales_con_letras)."""
    if _tiene_autorizacion_fel(texto):
        return None
    previas = [e for e in entradas if e.get("factura") and e["pdf"] == entrada["pdf"] and e["idx"] < entrada["idx"]]
    if not previas:
        return None
    previa = max(previas, key=lambda e: e["idx"])
    if any((entrada["pdf"], i) in hojas_de_oc for i in range(previa["idx"] + 1, entrada["idx"])):
        return None
    return previa["factura"]


def texto_completo(factura: dict) -> str:
    """Texto de la factura con el de sus hojas de continuación (_factura_que_continua)."""
    return f"{factura.get('texto') or ''} {factura.get('texto_continuacion') or ''}".strip()


def _oc_de_su_pareja(entrada: dict, oc_de_hoja: dict, paginas: list, total_fac: str | None, totales: dict) -> str | None:
    """OC de una factura en un PDF de parejas intercaladas (tantas facturas como OC): la OC vecina (hoja anterior o
    siguiente) con el mismo total que la factura; si no hay una sola, la del orden del PDF: OC y después su factura
    (Accesorios Ilimitados) o, si el PDF empieza con una factura, factura y después su OC (Claro, rechazada N.º 124
    del 22/12/2026: cada factura quedó con la OC de la factura anterior)."""
    anterior = oc_de_hoja.get((entrada["pdf"], entrada["idx"] - 1))
    siguiente = oc_de_hoja.get((entrada["pdf"], entrada["idx"] + 1))
    try:
        monto = float(str(total_fac).replace(',', '')) if total_fac else None
    except ValueError:
        monto = None
    por_monto = {oc for oc in (anterior, siguiente) if oc and monto and abs((totales.get(oc) or 0) - monto) <= 0.05}
    if len(por_monto) == 1:
        return por_monto.pop()
    del_pdf = [e for e in paginas if e["pdf"] == entrada["pdf"]]
    return siguiente if del_pdf and del_pdf[0]["tipo"] == 'FAC' else anterior


_RE_FECHA_FEL = re.compile(r'(?<![0-9])(?:([0-9]{2})/([0-9]{2})/([0-9]{4})|([0-9]{4})-([0-9]{2})-([0-9]{2}))(?![0-9])')


def _fechas_de_autorizaciones(texto: str) -> dict:
    """{número de factura: fecha de certificación} de las autorizaciones FEL confirmadas de la hoja. La fecha es la
    más cercana a la autorización (antes o después, a menos de 250 caracteres), en dd/mm/aaaa o aaaa-mm-dd."""
    from datetime import date
    fechas = []
    for f in _RE_FECHA_FEL.finditer(texto or ''):
        try:
            d = (date(int(f.group(3)), int(f.group(2)), int(f.group(1))) if f.group(1)
                 else date(int(f.group(4)), int(f.group(5)), int(f.group(6))))
        except ValueError:
            continue
        fechas.append((f.start(), d))
    confirmados = set(_numeros_de_autorizacion(texto))
    resultado = {}
    for m in re.finditer(RE_AUTORIZACION_FEL, texto or '', re.IGNORECASE):
        numero = str(int(m.group(1) + m.group(2), 16))
        cercanas = [(min(abs(pos - m.start()), abs(pos - m.end())), d) for pos, d in fechas]
        cercanas = [c for c in cercanas if c[0] <= 250]
        if numero in confirmados and numero not in resultado and cercanas:
            resultado[numero] = min(cercanas, key=lambda c: c[0])[1]
    return resultado


def _fel_vigente_por_fecha(texto: str, numeros: list[str]) -> str | None:
    """De varias facturas FEL en la hoja, la única certificada a menos de 90 días de la más reciente; las demás son
    viejas (#7201: un PDF de 2026 armado sobre uno de 2021 conservaba la factura vieja en su texto). None si falta
    alguna fecha o si queda más de una: dos facturas legítimas de fechas cercanas no se tocan."""
    fechas = _fechas_de_autorizaciones(texto)
    if len(numeros) < 2 or any(n not in fechas for n in numeros):
        return None
    reciente = max(fechas[n] for n in numeros)
    vigentes = [n for n in numeros if (reciente - fechas[n]).days <= 90]
    return vigentes[0] if len(vigentes) == 1 else None


_MESES_ABREVIADOS = {"ENE": 1, "FEB": 2, "MAR": 3, "ABR": 4, "MAY": 5, "JUN": 6, "JUL": 7, "AGO": 8, "SEP": 9,
                     "SET": 9, "OCT": 10, "NOV": 11, "DIC": 12}
# "2026-11-20", "09/11/2026", "3-11-2026", "04.11.2026", "02-NOV-2026", "11/nov/2026", "12 de diciembre de 2026". El
# sistema de Megaprint de algunos emisores escribe el año con coma de miles: "14/12/2,026", "17/Dic/2,026" (Isuzu,
# Cofiño Stahl y Hino, 17-22/12/2026)
_FECHA_FACTURA = (r'(?:(?P<a1>20[0-9]{2})-(?P<m1>[0-9]{1,2})-(?P<d1>[0-9]{1,2})'
                  r'|(?P<d2>[0-9]{1,2})[/.-](?P<m2>[0-9]{1,2})[/.-](?P<a2>2,?0[0-9]{2})'
                  r'|(?P<d3>[0-9]{1,2})[-/. ]\s?(?:DE\s+)?(?P<m3>ENE|FEB|MAR|ABR|MAY|JUN|JUL|AGO|SEP|SET|OCT|NOV|DIC)'
                  r'[A-Z]*\.?[-/. ]\s?(?:DEL?\s+)?(?P<a3>2,?0[0-9]{2}))(?![0-9])')
# La «Fecha de emisión del documento origen» de las notas y abonos es de otra factura
_RE_FECHA_EMISION = re.compile(r'FECHA\s*(?:Y\s*HORA\s*)?(?:DE\s*)?EMISI[OÓ]N(?!\s*(?:DOC|DEL\s*DOC|DE\s*LA\s*MISMA))'
                               r'\s*[:.]?\s*' + _FECHA_FACTURA, re.IGNORECASE)
_RE_FECHA_CERTIFICACION = re.compile(r'FECHA\s*(?:Y\s*|/\s*)?(?:HORA\s*)?(?:DE\s*)?CERTIFICACI[OÓ]N\s*[:.]?\s*'
                                     + _FECHA_FACTURA, re.IGNORECASE)
# Sello de certificación FEL ("2026-11-03T12:15:09-06:00"), sin etiqueta en muchos certificadores. En el escaneo la
# «T» sale como 7, 1, I o | (o como espacio) y la hora con puntos o comas: "2026-12-10715.21.49" (SILSA, 22/12/2026)
_RE_SELLO_FEL = re.compile(r'(?<![0-9])(20[0-9]{2})-([0-9]{2})-([0-9]{2})(?:T[0-9]{2}:[0-9]{2}'
                           r'|\s?[T71Il|]\s?[0-2][0-9]\s?[:.,]?\s?[0-5][0-9]\s?[:.,]'
                           r'|\s[0-2][0-9][:.,][0-5][0-9][:.,])')
_RE_FECHA_CON_HORA = re.compile(_FECHA_FACTURA + r'\s+[0-9]{1,2}:[0-9]{2}', re.IGNORECASE)
# Fecha en casillas «DÍA MES AÑO»: día, mes y año separados por espacios ("15 12 2026", "21 / 12 2026", "22 DICIEMBRE
# 2026"; SILSA, GRETECA, Crowley, Ocean Network Express, 22/12/2026). Solo detrás de su etiqueta, de «Fecha» o de la
# ciudad: tres números sueltos pueden ser cualquier cosa. Entre la etiqueta y la fecha puede ir el NIT del emisor, y
# entre la ciudad y la fecha el NIT del cliente sin la palabra NIT (DHL escaneado: "GUATEMALA 325619 09 12 2026")
_FECHA_EN_CASILLAS = (r'(?P<d>[0-3]?[0-9])\s*[/.-]?\s+(?P<m>1[0-2]|0?[1-9]|(?:ENE|FEB|MAR|ABR|MAY|JUN|JUL|AGO|SEP|SET|'
                      r'OCT|NOV|DIC)[A-Z]*)\s*[/.-]?\s*(?P<a>20[0-9]{2})(?![0-9])')
_RE_EMISION_EN_CASILLAS = re.compile(
    r'(?:MES\s*A[ÑN]O|FECHA\s*(?:Y\s*HORA\s*)?(?:DE\s*)?(?:EMISI[OÓ]N|FACTURA)?\s*[:.]?'
    r'|GUATEMALA\s*[,.;:_]?(?:\s*[0-9]{5,9}(?=\s+[0-3]?[0-9]\s))?)'
    r'\s*(?:NI[TlI1]\s*[:;.]?\s*[0-9Kk-]{5,14}\s*)?' + _FECHA_EN_CASILLAS, re.IGNORECASE)
_RE_CERTIFICACION_EN_CASILLAS = re.compile(r'FECHA\s*(?:Y\s*|/\s*)?(?:HORA\s*)?(?:DE\s*)?CERTIFICACI[OÓ]N\s*[:.]?\s*'
                                           + _FECHA_EN_CASILLAS, re.IGNORECASE)
# Etiqueta de emisión sin la fecha pegada: encabezado de tabla con los valores más adelante ("Serie: No. DTE: Fecha
# Emisión: … [autorización] 21/12/2026", N.º 136 del 22/12/2026), el lugar en medio ("Fecha de Emisión:
# Guatemala,19-12-2026") o «Emisión» mal escaneado ("Emlslón"). «Fecha:» sola y «Fecha de factura»: Disatel y DHL
_RE_ETIQUETA_EMISION = re.compile(r'FECHA\s*(?:Y\s*HORA\s*)?(?:DE\s*)?(?:EM[IL1]S[IL1][OÓ0]N|FACTURA)'
                                  r'(?!\s*(?:DOC|DEL\s*DOC|DE\s*LA\s*MISMA))|(?<![A-Z])FECHA\s*:', re.IGNORECASE)
# La fecha que sigue a estas etiquetas no es la de emisión aunque venga después de la de emisión
_RE_ANTES_DE_OTRA_FECHA = re.compile(r'(?:VENC\w*|L[IÍ]MITE\s*DE\s*PAGO|ARRIBO|PERIODO\s*FACTURADO\s*AL|CIERRE)\W{0,25}$',
                                     re.IGNORECASE)
# Encabezado con varias fechas y sus valores en el mismo orden: "PERIODO FACTURADO AL  FECHA DE EMISIÓN  FECHA LÍMITE
# DE PAGO  01/DIC/2026 08/DIC/2026 31/DIC/2026" (Claro, 22/12/2026)
_RE_ETIQUETA_DE_FECHA = re.compile(r'PERIODO\s*FACTURADO(?:\s*AL)?|FECHA\s*(?:DE\s*)?(?:EMISI[OÓ]N|L[IÍ]MITE\s*DE\s*PAGO|'
                                   r'VENCIMIENTO|CORTE)', re.IGNORECASE)
_RE_FECHA_SUELTA = re.compile(_FECHA_FACTURA, re.IGNORECASE)


def _fecha_de_coincidencia(m):
    from datetime import date
    try:
        if m.group('a1'):
            return date(int(m.group('a1')), int(m.group('m1')), int(m.group('d1')))
        if m.group('a2'):
            return date(int(m.group('a2').replace(',', '')), int(m.group('m2')), int(m.group('d2')))
        return date(int(m.group('a3').replace(',', '')), _MESES_ABREVIADOS[m.group('m3').upper()[:3]], int(m.group('d3')))
    except (ValueError, KeyError):
        return None


def _fecha_en_casillas(m):
    from datetime import date
    mes = m.group('m')
    try:
        return date(int(m.group('a')), int(mes) if mes.isdigit() else _MESES_ABREVIADOS[mes.upper()[:3]],
                    int(m.group('d')))
    except (ValueError, KeyError):
        return None


def _emision_por_encabezado(texto: str, etiqueta) -> object:
    """Fecha de emisión de un encabezado con varias fechas (_RE_ETIQUETA_DE_FECHA): la que ocupa el lugar de su
    etiqueta entre las fechas que siguen a la última etiqueta. None si no es un encabezado así."""
    etiquetas = list(_RE_ETIQUETA_DE_FECHA.finditer(texto, max(0, etiqueta.start() - 80), etiqueta.end() + 80))
    if len(etiquetas) < 2:
        return None
    fechas = list(_RE_FECHA_SUELTA.finditer(texto[etiquetas[-1].end():etiquetas[-1].end() + 120]))
    lugar = next((i for i, e in enumerate(etiquetas) if e.start() >= etiqueta.start() - 2), None)
    if lugar is None or len(fechas) < len(etiquetas):
        return None
    return _fecha_de_coincidencia(fechas[lugar])


def _emision_lejos_de_su_etiqueta(texto: str) -> list:
    """Fechas de emisión cuya etiqueta no trae la fecha pegada (_RE_ETIQUETA_EMISION): la primera fecha de los 250
    caracteres siguientes que no sigue a «vencimiento», «límite de pago» o «arribo», o la de su lugar en un
    encabezado con varias fechas."""
    fechas = []
    for etiqueta in _RE_ETIQUETA_EMISION.finditer(texto):
        por_encabezado = _emision_por_encabezado(texto, etiqueta)
        if por_encabezado:
            fechas.append(por_encabezado)
            continue
        ventana = texto[etiqueta.end():etiqueta.end() + 250]
        for f in _RE_FECHA_SUELTA.finditer(ventana):
            if not _RE_ANTES_DE_OTRA_FECHA.search(ventana[:f.start()][-40:]):
                fechas.append(_fecha_de_coincidencia(f))
                break
    return fechas


def fecha_emision_factura(texto: str, hasta=None):
    """Fecha de emisión de la factura (date) o None si no se puede leer. En orden: la etiquetada «Fecha de emisión»
    (pegada a su etiqueta, en casillas «DÍA MES AÑO» o, si no hay ninguna, más adelante en el encabezado), la de
    certificación (etiquetada o el sello FEL) y una fecha seguida de su hora. De cada fuente se toma la más reciente,
    y si la emisión no cae en los 5 días antes de la certificación, la más reciente de las dos: con ella se rechaza
    la factura de un mes anterior, y una mala lectura (el vencimiento, otra factura vieja dentro del PDF, #7201) nunca
    debe dar una fecha más antigua que la real. ``hasta`` (el día en que llegó el correo) descarta las fechas
    posteriores: ninguna factura se emite después de llegar, y el vencimiento tomado por emisión (Galma, rechazada
    N.º 128 del 22/12/2026: 08/01/2027) ocultaba la fecha real. La fecha más cercana a la autorización
    (_fechas_de_autorizaciones) no sirve aquí: en muchas facturas es la de vencimiento. Sin ninguna de esas fuentes,
    con ``hasta`` vale cualquier fecha de la hoja, pero solo si todas las de hasta ese día son de su mes: una fecha
    suelta de otro mes puede ser cualquier otra y rechazaría la factura."""
    from datetime import date
    texto = texto or ''

    # Infile en Cemaco escribe la certificación mes/día ("12/1/2026 9:40:42AM", emitida el 01/12/2026; 16/12/2026):
    # leída día/mes es el 12 de enero y la factura se rechazaría por vieja. Una fecha que se lee de las dos formas se
    # lee al revés si así es otra fecha de la hoja, y solo hacia una fecha más reciente: nunca causa un rechazo
    sueltas = [(m, _fecha_de_coincidencia(m)) for m in _RE_FECHA_SUELTA.finditer(texto)]
    leidas = [f for _, f in sueltas if f]
    al_reves = {f: date(f.year, f.day, f.month) for m, f in sueltas
                if f and m.group('a2') and f.month < f.day <= 12 and leidas.count(f) == 1
                and date(f.year, f.day, f.month) in leidas}

    def mas_reciente(fechas):
        fechas = [al_reves.get(f, f) for f in fechas if f]
        fechas = [f for f in fechas if hasta is None or f <= hasta]
        return max(fechas) if fechas else None

    sellos = []
    for a, m, d in _RE_SELLO_FEL.findall(texto):
        try:
            sellos.append(date(int(a), int(m), int(d)))
        except ValueError:
            continue
    emision = mas_reciente([_fecha_de_coincidencia(m) for m in _RE_FECHA_EMISION.finditer(texto)]
                           + [_fecha_en_casillas(m) for m in _RE_EMISION_EN_CASILLAS.finditer(texto)])
    certificacion = mas_reciente([_fecha_de_coincidencia(m) for m in _RE_FECHA_CERTIFICACION.finditer(texto)]
                                 + [_fecha_en_casillas(m) for m in _RE_CERTIFICACION_EN_CASILLAS.finditer(texto)]) \
        or mas_reciente(sellos)
    if not emision:
        # La fecha lejos de su etiqueta puede ser otra del encabezado: no se impone a la certificación (factura del
        # 19/11 con «FECHA:» seguida de otra fecha del 19/12), solo vale sin ella o si cuadra con ella
        lejos = mas_reciente(_emision_lejos_de_su_etiqueta(texto))
        if lejos and (not certificacion or 0 <= (certificacion - lejos).days <= 5):
            emision = lejos
    if emision and certificacion and not 0 <= (certificacion - emision).days <= 5:
        return max(emision, certificacion)
    fecha = emision or certificacion or mas_reciente(_fecha_de_coincidencia(m) for m in _RE_FECHA_CON_HORA.finditer(texto))
    if fecha or hasta is None:
        return fecha
    # Fecha sin etiqueta ni hora: Baco («GUATEMALA : 23/12/2026», la etiqueta en otra columna), Oropín («17 de
    # Diciembre de 2026») o una factura de Megaprint con «FECHA:» después de su fecha
    previas = [f for f in (al_reves.get(f, f) for f in leidas) if f <= hasta]
    if previas and all((f.year, f.month) == (hasta.year, hasta.month) for f in previas):
        return max(previas)
    return None


def _numeros_de_autorizacion(texto: str) -> list[str]:
    """Todos los números de factura que dan las autorizaciones FEL de la página y que están escritos en ella, en
    orden y sin repetir (ver _numero_de_autorizacion)."""
    numeros = []
    for m in re.finditer(RE_AUTORIZACION_FEL, texto, re.IGNORECASE):
        numero = str(int(m.group(1) + m.group(2), 16))
        serie = m.group(0).split('-')[0][-8:]
        if numero not in numeros and (_escrito_en(texto, numero) or re.search(numero + re.escape(serie),
                                                                              texto, re.IGNORECASE)):
            numeros.append(numero)
    return numeros


def _moneda_factura(texto: str) -> str | None:
    """Código de moneda de STOD según la factura: 'Q' (quetzales) o '$' (dólares).
    Se busca por orden de confiabilidad, ignorando menciones de cuentas bancarias del pie
    ("Cuenta Dólares No. ..."), que no indican la moneda de la factura."""
    def codigo(palabra):
        palabra = palabra.upper()
        if palabra.startswith(("Q", "GTQ")):
            return "Q"
        if palabra.startswith(("D", "USD", "US")) or palabra == "$":
            return "$"
        return None
    limpio = re.sub(r'CUENTAS?\s+(?:MONETARIA\s+|DE\s+AHORRO\s+)?(?:EN\s+)?(?:D[OÓ]LARES|QUETZALES|USD|GTQ)', ' ', texto, flags=re.IGNORECASE)
    # 1. Campo "Moneda:" de la factura
    m = re.search(r'MONEDA\W{0,3}(QUETZAL\w*|GTQ|Q\b|D[OÓ]LAR\w*|USD|US\s?\$)', limpio, re.IGNORECASE)
    if m:
        return codigo(m.group(1))
    # 2. Moneda del total en letras ("... QUETZALES EXACTOS")
    m = re.search(r'TOTAL\s+EN\s+LETRAS.{0,160}?\b(QUETZAL\w*|D[OÓ]LAR\w*)', limpio, re.IGNORECASE | re.DOTALL)
    if m:
        return codigo(m.group(1))
    # 3. Símbolo que acompaña a los montos: "Q 1,000.00" frente a "US$ 1,000.00" / "$1,000.00"
    en_q = len(re.findall(r'(?<![A-Z])Q\s?[0-9]', limpio))
    en_usd = len(re.findall(r'(?:US\s?)?\$\s?[0-9]', limpio))
    if en_q or en_usd:
        return "Q" if en_q >= en_usd else "$"
    if re.search(r'\bGTQ\b|QUETZAL', limpio, re.IGNORECASE):
        return "Q"
    if re.search(r'\bUSD\b|D[OÓ]LAR', limpio, re.IGNORECASE):
        return "$"
    return None


def _a_numero(texto: str) -> float | None:
    """Convierte un monto leído por OCR a número aceptando punto o coma como decimal:
    '2,036.80' -> 2036.80 ; '799,83' -> 799.83 ; '1.354,64' -> 1354.64."""
    t = re.sub(r'[^0-9.,]', '', texto or '')
    m = re.match(r'^(.*)[.,]([0-9]{2})$', t)
    if not m:
        return None
    entero = re.sub(r'[.,]', '', m.group(1))
    return float(f"{entero or 0}.{m.group(2)}")


def _total_estructurado(texto: str) -> tuple:
    """Lee el pie de una OC de Canella: 'Sub Total Sin IVA GTQ X  IVA Y  TOTAL GTQ Z'.
    Devuelve (total_etiquetado, subtotal + iva); cualquiera puede ser None."""
    monto = r'([0-9][0-9.,]*[.,][0-9]{2})'
    # Pie sin moneda, con las tres etiquetas antes de sus montos: "Sub Total Sin IVA IVA TOTAL 117.84 11.14 128.98".
    # Sin leerlo se tomaba el mayor monto de la hoja, y una línea "IVA Sobre el valor CIF de Q207.98" (Transexpress,
    # rechazada N.º 66 del 18/12/2026) pasaba por el total de la OC
    m_columnas = re.search(r'Sub\s*-?\s*Total\s*Sin\s*IVA\s*IVA\s*TOTAL\s*' + monto + r'\s+' + monto + r'\s+' + monto,
                           texto, re.IGNORECASE)
    if m_columnas:
        sub, iva, total = (_a_numero(x) for x in m_columnas.groups())
        if None not in (sub, iva, total) and abs(sub + iva - total) <= 0.01:
            return total, total
    m_sub = re.search(r'Sub\s*-?\s*Total[^0-9]{0,25}?' + monto, texto, re.IGNORECASE)
    m_iva = re.search(r'(?<![A-Za-z])\[?IVA\b[^0-9]{0,10}?' + monto, texto[m_sub.end():] if m_sub else '', re.IGNORECASE)
    m_tot = re.search(r'(?<!Sub )(?<!Sub)(?<!Sub-)\bTOTAL\s*(?:GTQ|USD|Q|\$)\s*' + monto, texto, re.IGNORECASE)
    etiquetado = _a_numero(m_tot.group(1)) if m_tot else None
    pegados = re.fullmatch(r'([0-9]{1,3}(?:,[0-9]{3})*\.[0-9]{2})([0-9]{1,3}(?:,[0-9]{3})*\.[0-9]{2})',
                           m_tot.group(1)) if m_tot else None
    if pegados:
        # "IVA TOTAL GTQ 3,196.00342.43" (#7062): TOTAL e IVA pegados. Vale el que sea Subtotal + el otro o, si el
        # subtotal no se leyó ("2,853"57"), el que tenga al otro como su IVA del 12 %
        sub = _a_numero(m_sub.group(1)) if m_sub else None
        a, b = (_a_numero(x) for x in pegados.groups())
        for total, iva in ((a, b), (b, a)):
            if (sub is not None and abs(sub + iva - total) <= 0.01) or abs(total * 12 / 112 - iva) <= 0.02:
                return total, total
    calculado = None
    if m_sub and m_iva:
        sub, iva = _a_numero(m_sub.group(1)), _a_numero(m_iva.group(1))
        if sub is not None and iva is not None:
            calculado = round(sub + iva, 2)
    return etiquetado, calculado


def _total_fila_totales(texto: str) -> float | None:
    """Total de la fila resumen de una factura FEL: 'TOTALES: 0.00 0.00 2,000.00' -> 2000.0.
    Es el mayor de los montos seguidos a la etiqueta TOTALES; None si no hay fila o todo es 0.

    Con columna de descuento la fila puede empezar por el subtotal antes del descuento, que es el mayor
    ('TOTALES 4,860.00 524.00 4,336.00', Roble Blanco #7845: sobremonto igual al descuento). Si la factura tiene esa
    columna y el primero menos un descuento de la fila da exacto el último, el total es el último. Sin la columna no:
    'total con IVA, IVA, base' también resta exacto y ahí el total es el mayor."""
    m = re.search(r'\bTOTALES\s*:?\s*((?:Q\s*)?[0-9][0-9,]*\.[0-9]{2}(?:\s+(?:Q\s*)?[0-9][0-9,]*\.[0-9]{2})*)(?![0-9])',
                  texto or '', re.IGNORECASE)
    if not m:
        return None
    montos = [float(v.replace(',', '')) for v in re.findall(r'[0-9][0-9,]*\.[0-9]{2}', m.group(1))]
    if len(montos) >= 3 and montos[-1] > 0 and re.search(r'\bDESCUENTOS?\b', texto, re.IGNORECASE) and any(
            d > 0 and abs(montos[0] - d - montos[-1]) <= 0.02 for d in montos[1:-1]):
        return montos[-1]
    mayor = max(montos)
    return mayor if mayor > 0 else None


_MONTO_PIE = r'(?:Q\.?\s*)?([0-9]{1,3}(?:,[0-9]{3})*\.[0-9]{2})(?![0-9])'
_RE_PIE_CON_DESCUENTO = re.compile(
    r'(?<![A-Z])SUB\s*-?\s*TOTAL\s*:?\s*' + _MONTO_PIE   # "00347138Sub-total": pegado al número de caja
    + r'\s*DESCUENTO\b\s*:?\s*(?:[0-9]{1,2}(?:\.[0-9]+)?\s*%\s*)?' + _MONTO_PIE
    + r'.{0,60}?(?<![A-Z-])TOTAL\s*:?\s*' + _MONTO_PIE, re.IGNORECASE)


def _total_con_descuento(texto: str) -> float | None:
    """Total de una factura con descuento al pie (Megaprint: 'Sub-total 1,054.93 Descuento 15.0% 158.26 TOTAL
    896.67'). Solo si la resta cuadra; si no, None. Hace falta porque el subtotal, mayor, queda en la misma línea
    que el TOTAL y se tomaba como total (#7580, #7585: rechazadas por un sobremonto que no existía)."""
    for m in _RE_PIE_CON_DESCUENTO.finditer(texto or ''):
        subtotal, descuento, total = (float(v.replace(',', '')) for v in m.groups())
        if descuento > 0 and abs(subtotal - descuento - total) <= 0.02:
            return total
    return None


def _total_con_cuenta_ajena(texto: str) -> float | None:
    """Total a cancelar de la factura de un agente aduanal (Transexpress): el FEL es solo su servicio y el IVA de la
    importación, que pagó por Canella, va aparte como «TOTAL CUENTA AJENA». Se paga la suma, que es el total de la OC
    y como lo graba Tesorería (A-96227: 222.52 + 728.38 = 950.90). Solo si esa suma está escrita en la factura; si no,
    None. Sin esto se tomaba el mayor monto de la hoja, que puede ser el valor CIF de la póliza (rechazada N.º 66 del
    18/12/2026: «CIF de Q207.98» en lugar de «Q 128.98»)."""
    m = re.search(r'TOTAL\s+CUENTA\s+AJENA\s*:?\s*Q\.?\s*([0-9][0-9,]*\.[0-9]{2})', texto or '', re.IGNORECASE)
    servicio = _total_en_letras(texto or '') if m else None
    if not servicio:
        return None
    total = round(servicio + float(m.group(1).replace(',', '')), 2)
    escrito = r'(?<![0-9,.])(?:' + re.escape(f"{total:,.2f}") + '|' + re.escape(f"{total:.2f}") + r')(?![0-9])'
    return total if re.search(escrito, texto) else None


_CAMBIOS_EN_CHASIS = str.maketrans("IOQ", "100")


def _chasis_de_oc(texto: str) -> set:
    """Números de chasís (VIN de 17 caracteres) escritos en una OC, p. ej. en Comentarios. El VIN no usa I, O ni Q:
    las que lea el escaneo son 1 y 0 («MPATFS87JVTOO1829»). Se exigen letras y dígitos y que termine en 4 dígitos,
    como todo VIN, para no tomar otra palabra larga."""
    vins = set()
    for v in re.findall(r'(?<![A-Z0-9])[A-Z0-9]{17}(?![A-Z0-9])', (texto or '').upper()):
        v = v.translate(_CAMBIOS_EN_CHASIS)
        if v[-4:].isdigit() and sum(c.isalpha() for c in v) >= 3:
            vins.add(v)
    return vins


def _ocs_con_chasis_de_factura(chasis_por_oc: dict, texto_factura: str) -> list:
    """OCs cuyo chasís está escrito en la factura. Sirve cuando varias OC del trámite tienen el mismo total y la factura
    no dice su OC, pero cada una es de un vehículo (Auto Select, rechazada N.º 69 del 18/12/2026: tres tapicerías
    iguales). En la factura el chasís puede venir pegado a un monto («4,633.20MPATFS87JVT001829»)."""
    texto = (texto_factura or '').upper().translate(_CAMBIOS_EN_CHASIS)
    return [oc for oc, vins in chasis_por_oc.items() if any(v in texto for v in vins)]


def _normal_nombre(t):
    import unicodedata
    t = unicodedata.normalize("NFKD", str(t or "")).encode("ascii", "ignore").decode().lower()
    return " " + re.sub(r"[^a-z0-9]+", " ", t).strip() + " "


def _clave_persona(t):
    """Nombre de un empleado sin espacios ni signos, para reconocer a la misma persona escrita distinto."""
    return _normal_nombre(t).replace(" ", "")


# Otra empresa del grupo (Tesorería, 23/11/2026): si la OC o su factura dicen "Mauto" o "Mantenimiento
# Automotriz" (en la descripción, el departamento, un listado de flotas...), la contraseña NO se genera.
_OTRA_EMPRESA_GRUPO = re.compile(r"\bMAUTO\b|\bMANTENIMIENTO\s+AUTOMOTRI[ZS]\b")


# Áreas que gestionan sus propias contraseñas (minuta con Tesorería del 27/11/2026): sus OC se rechazan sin
# avisar al proveedor. Se reconocen por el centro de beneficio de las líneas de la OC en SAP (POR1.OcrCode, el
# "Centro de Beneficio" impreso en la OC). La serie no sirve: la 1603 "TALLER CANELLA" también es de las agencias.
AREAS_GESTION_PROPIA = {
    "GRAFIPRONTO": {str(c) for c in range(1301, 1314)},          # GRAFI-20 CALLE (I) ... GRAFI-DECO CITY
    "TALLER ZONA 13": {"1602", "1603"},                           # Servicios Auto Taller Pintura / Mecánica
    "TALLER ISUZU PERIFÉRICO": {"2202"},                          # Isuzu Servicios Periférico
}
# Si la OC no se encuentra en SAP (número mal leído) se usa lo impreso en la OC: departamento o bodega
_AREA_GESTION_PROPIA_TEXTO = (
    ("GRAFIPRONTO", re.compile(r"\bGRAFI\s?PRONTO\b|\bIDENTIFICACI[OÓ]N\s*[:;]?\s*1301\b")),
    ("TALLER ZONA 13", re.compile(r"\bTALLER\s+Z(?:ONA)?\s?13\b")),
    ("TALLER ISUZU PERIFÉRICO", re.compile(r"\bTALLER\s+ISUZU\s+PERIFERICO\b|\bISUZU\s+SERVICIOS\s+PERIFERICO\b")),
)


def area_gestion_propia(centros):
    """(área, parte) según los centros de beneficio de las líneas de una OC ({centro: monto}, o una lista de
    centros con el mismo peso), o None si ninguna línea es de un área con gestión propia. `parte` es la fracción
    del monto de la OC que es de esas áreas: 1.0 si toda la OC es suya."""
    if not isinstance(centros, dict):
        centros = {c: 1.0 for c in centros or ()}
    centros = {str(c).strip(): float(m or 0) for c, m in centros.items() if str(c or "").strip()}
    areas = [a for a, codigos in AREAS_GESTION_PROPIA.items() if set(centros) & codigos]
    if not areas:
        return None
    propios = set().union(*(AREAS_GESTION_PROPIA[a] for a in areas))
    total = sum(centros.values())
    if set(centros) <= propios:
        parte = 1.0
    else:
        parte = sum(m for c, m in centros.items() if c in propios) / total if total else 0.0
    return " / ".join(areas), round(parte, 4)


def area_gestion_propia_en_texto(texto):
    """Área con gestión propia nombrada en el texto de una OC ("Departamento: GRAFIPRONTO", bodega
    "Taller Z13 Compras Pintura"...), o None."""
    import unicodedata
    plano = re.sub(r"\s+", " ", unicodedata.normalize("NFKD", str(texto or "")).encode("ascii", "ignore").decode().upper())
    return next((area for area, patron in _AREA_GESTION_PROPIA_TEXTO if patron.search(plano)), None)


def mencion_otra_empresa(texto):
    """Fragmento del texto donde se nombra a Mauto / Mantenimiento Automotriz (para mostrarlo en el panel),
    o None si no se nombra."""
    import unicodedata
    plano = re.sub(r"\s+", " ", unicodedata.normalize("NFKD", str(texto or "")).encode("ascii", "ignore").decode().upper())
    m = _OTRA_EMPRESA_GRUPO.search(plano)
    if not m:
        return None
    return plano[max(0, m.start() - 40):m.end() + 25].strip()


# Empresas del grupo con contraseñas en STOD, con el NIT y la razón social de su base de SAP (OADM, 23/12/2026):
# NIT → (empresa en STOD, razón social, nombre en la factura). Tesorería hace la contraseña de una factura a su
# nombre en esa empresa (MQ-1125, IP-322, D-207 y D-208 de nov-dic 2026), no en Canella
EMPRESAS_DEL_GRUPO = {
    '3454118': ('TALLER', 'Mantenimiento Automotriz, S.A.', r'MANTENIMIENTO\s*AUTOMOTRI[ZS]'),
    '97256110': ('Soluciones en Colocación y Recuperación, S.A.', 'Soluciones en Colocación y Recuperación, S.A.',
                 r'SOLUCIONES\s*EN\s*COLOCACI'),
    '335924': ('MAQUIPOS', 'Maquinaria y Equipos, S.A.', r'MAQUINARIA\s*Y\s*EQUIPOS'),
    '45587000': ('VESA', 'Vehículos Económicos, S.A.', r'VEH[IÍ]CULOS\s*ECON[OÓ]MICOS'),
    '574872': ('INVERCA', 'Inverca, S.A.', r'INVERCA'),
}
_RE_NIT_RECEPTOR = re.compile(r'NI[TlI1]\s*(?:DEL\s*)?(?:RECEPTOR|COMPRADOR|ADQUIRIENTE|CLIENTE)\s*[:.;]?\s*'
                              r'([0-9][0-9 -]{3,11}[0-9Kk])(?![0-9])', re.IGNORECASE)
_RE_NOMBRE_CANELLA = re.compile(r'C\s?A\s?N\s?[EI]\s?L\s?L?\s?A', re.IGNORECASE)
_RE_NIT_CANELLA = re.compile(r'(?<![0-9])0*3\s?2\s?5\s?6\s?[1Il]\s?-?\s?[9g](?![0-9])')


def _es_nit_canella(digitos: str) -> bool:
    """True si los dígitos son el NIT de Canella (325619), recortado o con un dígito mal leído."""
    digitos = digitos.lstrip('0')
    return (len(digitos) >= 5 and '325619'.startswith(digitos)) or (
        len(digitos) == 6 and sum(a != b for a, b in zip(digitos, '325619')) <= 1)


def receptor_de_otro(texto: str) -> dict | None:
    """{nit, empresa_stod, nombre} si la factura está a nombre de otro y no de Canella, o None. Vale el NIT del
    receptor etiquetado («NIT Receptor», «NIT del cliente»…) y, sin él, que una factura FEL no nombre a Canella ni
    su NIT en ninguna parte; entonces se busca el NIT o el nombre de otra empresa del grupo. ``empresa_stod`` y
    ``nombre`` solo para las empresas del grupo. En 2,157 facturas FEL de nov-dic 2026 marca 1 de 1,134 aceptadas
    (la A-96149, a nombre de Grupo Los Tres: el proveedor la cambió por otra a nombre de Canella y la contraseña
    quedó duplicada) y 58 de 1,023 rechazadas y escaneos, 47 de ellas a nombre de otra empresa del grupo."""
    texto = texto or ''
    nits = [re.sub(r'[^0-9K]', '', m.group(1).upper()).lstrip('0') for m in _RE_NIT_RECEPTOR.finditer(texto)]
    if nits:
        if any(_es_nit_canella(n) for n in nits):
            return None
        nit = nits[0]
    elif _RE_NOMBRE_CANELLA.search(texto) or _RE_NIT_CANELLA.search(texto) or not _tiene_autorizacion_fel(texto):
        return None
    else:
        nit = next((n for n, (_, _, nombre) in EMPRESAS_DEL_GRUPO.items()
                    if re.search(r'(?<![0-9])%s\s?-?\s?%s(?![0-9])' % (n[:-1], n[-1]), texto)
                    or re.search(nombre, texto, re.IGNORECASE)), None)
    empresa = EMPRESAS_DEL_GRUPO.get(nit)
    return {"nit": f"{nit[:-1]}-{nit[-1]}" if nit else None,
            "empresa_stod": empresa[0] if empresa else None, "nombre": empresa[1] if empresa else None}


def gerentes_de_persona(texto, nombre_oc, autorizadores_db):
    """Gerentes autorizadores (tabla Autorizadores) de quien realizó la OC, en el orden del panel; [] si no
    está registrado. Una persona puede tener varios (Excel de Tesorería): el de cada OC lo decide elegir_gerente.
    `texto`: texto donde buscar al empleado; `nombre_oc`: lo que dice "OC realizada por" (o el usuario de SAP)."""
    from difflib import SequenceMatcher
    elegida = None
    # 1. El empleado aparece, sin importar mayúsculas, acentos ni signos ("Laura Gomar" en "...OC realizada
    #    por: COMPRAS - LAURA GÓMAR..."). Primero en "OC realizada por" y después en todo el texto.
    for donde in (nombre_oc, texto):
        donde_n = _normal_nombre(donde)
        elegida = next((map_db for map_db in autorizadores_db
                        if _normal_nombre(map_db.persona).strip() and _normal_nombre(map_db.persona) in donde_n), None)
        if elegida:
            break
    # El usuario de SAP escrito con otros separadores ("RRHHLicet Esquivel" vs "RRHH-Licet Esquivel"). Solo el
    # nombre completo: juntar letras dentro de un texto haría de "Ana Lopez" parte de "Juana Lopez".
    if not elegida and _clave_persona(nombre_oc):
        elegida = next((map_db for map_db in autorizadores_db
                        if _clave_persona(map_db.persona) == _clave_persona(nombre_oc)), None)
    # 2. Diferencias pequeñas de escritura u OCR ("Melisa Rubio" vs "Melissa Rubio"): cada
    #    palabra del empleado debe parecerse (>= 80%) a una palabra de "OC realizada por".
    if not elegida and nombre_oc:
        palabras_oc = _normal_nombre(nombre_oc).split()
        mejor_puntaje = 0.0
        for map_db in autorizadores_db:
            palabras_p = _normal_nombre(map_db.persona).split()
            if len(palabras_p) < 2:  # un solo nombre ("Ana") es ambiguo para comparar aproximado
                continue
            puntajes = [max((SequenceMatcher(None, p, o).ratio() for o in palabras_oc), default=0) for p in palabras_p]
            if min(puntajes) >= 0.8 and sum(puntajes) / len(puntajes) > mejor_puntaje:
                elegida, mejor_puntaje = map_db, sum(puntajes) / len(puntajes)
        if elegida:
            log.info(f"Empleado '{elegida.persona}' reconocido de forma aproximada en '{nombre_oc}'")
    if not elegida:
        return []
    # Las filas de la misma persona escrita con otros separadores también cuentan (#7587): si no, el robot ve un
    # solo gerente y emite con él, en vez de dejar en revisión a quien tiene dos
    clave = _clave_persona(elegida.persona)
    return list(dict.fromkeys(m.gerente for m in autorizadores_db if _clave_persona(m.persona) == clave))


def elegir_gerente(gerentes, texto, departamentos=()):
    """(gerente, dudoso) para una OC cuando quien la hizo tiene varios gerentes en el panel:
      1. el gerente cuyo nombre aparece en la OC ("AUTORIZA: JOSE LUIS NUÑEZ" en los comentarios);
      2. el gerente cuya unidad aparece en la OC ("Departamento: DIST. CANON");
      3. el que la tabla Departamento → Gerente (``departamentos``) da al «Departamento:» de la OC
         ("TIENDAS HOME OFFICE" → VENTAS RETAIL), aunque tenga alguna letra distinta;
      4. si no se puede decidir, el primero del panel y dudoso=True (la contraseña queda en REVISAR)."""
    if len(gerentes) <= 1:
        return (gerentes[0] if gerentes else None), False
    texto_n = _normal_nombre(texto)
    por_nombre = [g for g in gerentes if _normal_nombre(g.split(" - ", 1)[0]).strip()
                  and _normal_nombre(g.split(" - ", 1)[0]) in texto_n]
    if len(por_nombre) == 1:
        return por_nombre[0], False
    por_unidad = [g for g in gerentes if " - " in g and _normal_nombre(g.split(" - ", 1)[1]).strip()
                  and _normal_nombre(g.split(" - ", 1)[1]) in texto_n]
    if len(por_unidad) == 1:
        return por_unidad[0], False
    por_departamento = reglas.gerente_por_departamento(reglas.departamento_de_oc(texto), departamentos, gerentes)
    if por_departamento:
        return por_departamento, False
    return gerentes[0], True


def gerente_de_persona(texto, nombre_oc, autorizadores_db):
    """Gerente autorizador de quien realizó la OC (el que corresponde a esta OC si tiene varios), o None."""
    return elegir_gerente(gerentes_de_persona(texto, nombre_oc, autorizadores_db), texto)[0]


# NIT que nunca son del proveedor: Canella (encabezado de la OC y receptor de la factura) y otros fijos
NITS_EXCLUIDOS = ('325619', '60010207', '98978802')


def _es_nit_excluido(nit: str) -> bool:
    """True si el NIT es uno de NITS_EXCLUIDOS, aunque esté recortado ('32561') o el OCR haya cambiado
    un dígito ('32581-9' en lugar de '32561-9')."""
    digitos = re.sub(r'[^0-9K]', '', nit.upper())
    # Certificadores FEL (p. ej. SAT 16693949 en "Datos del certificador"): solo si coincide exacto
    if digitos in _NITS_NO_EMISOR:
        return True
    for excluido in NITS_EXCLUIDOS:
        if len(digitos) >= 4 and excluido.startswith(digitos):
            return True
        if len(digitos) == len(excluido) and sum(a != b for a, b in zip(digitos, excluido)) <= 1:
            return True
    return False


# Entre "NIT" y el número: en OCs escaneadas el OCR lee los dos puntos como ";" o "," ("NIT; 8332890-4")
_SEPARADOR_NIT = r'[\s:;,.-]*'


def _nit_proveedor_de_oc(texto_oc: str) -> str | None:
    """NIT del proveedor en la OC de Canella. Está en el bloque "Código de Proveedor ... NIT"; el del
    encabezado es el de Canella. Primero se busca en ese bloque y después cualquier "NIT" que no sea de Canella.
    En OCs escaneadas el OCR puede leer el guion del dígito verificador como espacio ("NIT: 949026 4"), y en las
    digitales puede quedar un espacio antes del guion ("NIT: 11009303 -8", #7201)."""
    nits = (re.findall(r'C[oó]digo de Proveedor.{0,160}?NIT' + _SEPARADOR_NIT + r'([0-9]{4,12}(?:\s?-\s?|\s)?[0-9Kk])(?![0-9])',
                       texto_oc, re.IGNORECASE)
            + re.findall(r'NIT' + _SEPARADOR_NIT + r'([0-9]{4,12}(?:\s?-\s?)?[0-9Kk])', texto_oc, re.IGNORECASE))
    for nit in nits:
        nit_limpio = nit.upper().replace(' ', '')
        if not _es_nit_excluido(nit_limpio):
            return nit_limpio
    return None


# Factura que emitió la misma Canella (la venta de un vehículo a su cliente): un distribuidor la adjunta como respaldo
# de la comisión que cobra (Lanforita, #7824, 17/12/2026), pero no es una factura por pagar. Trae a Canella como
# emisora y, además, el número de transacción de la venta o un cliente que no es Canella; en las facturas de
# proveedores Canella es la compradora y nunca trae las dos cosas (revisión de 1,019 facturas aceptadas y 393 hojas
# escaneadas). Tolera lo que el OCR cambia en las escaneadas («Canela SA Nil: 32561-0», «Transacoon 2950601»).
_CANELLA_EMISORA = re.compile(r'CANEL+A\s*,?\s*S\.?\s*A\.?\s*-?\s*N[I1L][T1L]\.?\s*[:;.]?\s*3256[0-9]', re.IGNORECASE)
_TRANSACCION_DE_VENTA = re.compile(r'TRANSA[A-Z]{0,6}\s*[:;]?\s*[0-9]{7}(?![0-9])', re.IGNORECASE)
_CLIENTE_QUE_NO_ES_CANELLA = re.compile(r'NOMBRE CLIENTE\s*:\s*(?!CANELLA)[A-ZÁÉÍÓÚÑ]', re.IGNORECASE)


def _es_factura_de_canella(texto: str) -> bool:
    return bool(_CANELLA_EMISORA.search(texto)
                and (_TRANSACCION_DE_VENTA.search(texto) or _CLIENTE_QUE_NO_ES_CANELLA.search(texto)))


# Boleta Declaraguate de la SAT (SAT-2311 IVA de traspaso, SAT-8028 / SAT-8611 privativos): el gestor de traspasos y
# placas (Erna Alejandra González Rodas, #7896, rechazada N.º 54 del 18/12) cobra con una sola OC sus honorarios, que
# factura, y los impuestos que pagó por Canella, que solo tienen su boleta. Tesorería graba la factura por el total de
# la OC (factura + boletas) y SAP la registra igual. Cada hoja trae la boleta dos veces (original y la parte que
# corta el banco), así que se cuenta una vez por su número de formulario.
_BOLETA_DECLARAGUATE = re.compile(r'BOLETA\s*DECLARA\s*GUATE', re.IGNORECASE)


def _boleta_declaraguate(texto: str) -> dict | None:
    """``{"numero", "monto", "codigo", "concepto"}`` de una boleta Declaraguate (monto None si no se lee), o None si
    la hoja no es una boleta."""
    if not _BOLETA_DECLARAGUATE.search(texto or ''):
        return None
    numero = re.search(r'N[uú]mero\s*:[.\s]*([0-9][0-9 ]{6,24}[0-9])', texto, re.IGNORECASE)
    monto = re.search(r'Monto\s+a\s+pagar\s*Q\.?\s*([0-9]{1,3}(?:,[0-9]{3})*\.[0-9]{2})(?![0-9])', texto, re.IGNORECASE)
    codigo = re.search(r'C[oó]digo\s*:[.\s]*(SAT-[0-9]{3,5})', texto, re.IGNORECASE)
    concepto = re.search(r'Nombre\s*:[.\s]*([^\n]*?)\s*$', texto, re.IGNORECASE | re.MULTILINE)
    return {"numero": re.sub(r'\D', '', numero.group(1)) if numero else None,
            "monto": float(monto.group(1).replace(',', '')) if monto else None,
            "codigo": codigo.group(1).upper() if codigo else None,
            "concepto": concepto.group(1).strip() if concepto else None}


def _classify_page(text: str) -> str:
    """
    Clasifica una página de PDF como 'OC', 'FAC', 'RESPALDO' (factura emitida por Canella), 'BOLETA' (boleta
    Declaraguate de la SAT) o 'UNKNOWN'.
    """
    limpio = " ".join(text.split())

    # La OC de Canella copia a veces en Comentarios la serie y el número de DTE de su factura (#7024): con su
    # encabezado propio ("Orden de compra número" y "OC realizada por") es OC aunque nombre la factura
    if re.search(RE_ETIQUETA_OC, limpio, re.IGNORECASE) and re.search(r'OC realizada p', limpio, re.IGNORECASE):
        return 'OC'

    if _es_factura_de_canella(limpio):
        return 'RESPALDO'

    if _BOLETA_DECLARAGUATE.search(limpio):
        return 'BOLETA'

    # Priodidad 1: Factura (puede contener la palabra OC referenciada, pero sigue siendo factura)
    if re.search(r'N[uú]mero de Autorizaci[oó]n|N[uú]mero Autorizacion|DOCUMENTO TR.?BUTARIO|Factura No\.|FACTURA\s+ELECTR[OÓ]NICA|FACTURA\s+CA.?BIARIA|Serie.*N[uú]mero', limpio, re.IGNORECASE):
        return 'FAC'
        
    # Prioridad 2: Orden de Compra de Canella. Se exige el encabezado propio de la OC
    # ("Orden de compra número", "ORDEN DE COMPRA 12345678" u "OC realizada por"), para no
    # confundirla con documentos del proveedor que solo mencionan "Orden de Compra: NO"
    # (ej. la hoja "PEDIDO" que algunos proveedores adjuntan junto a la factura).
    if re.search(RE_ETIQUETA_OC + r'|ORDEN DE COMPRA[\s:#]*[0-9]{6}|OC realizada p', limpio, re.IGNORECASE):
        return 'OC'
        
    return 'UNKNOWN'

def vincular_por_monto(facturas, totales, al_mover=None) -> list:
    """Planes C y D: unen por monto las facturas a sus OC. Devuelve ``[(factura, oc_anterior, oc_nueva)]``.

    Se usa al leer los documentos y otra vez cuando SAP corrige el total de una OC: si el OCR leyó mal ese total
    (#7732: 6.41 por 6,418.92), la factura de esa OC no tenía con qué unirse y quedaba en otra OC del correo,
    que salía con sobremonto mientras la suya salía sin factura."""
    movidas = []

    def _monto(texto):
        try:
            return float(str(texto).replace(',', ''))
        except ValueError:
            return 0.0

    def _mover(fac, destino):
        movidas.append((fac, fac["orden_compra"], destino))
        fac["orden_compra"] = destino
        fac["vinculo"] = "monto"
        if al_mover:
            al_mover(fac, destino)

    # PLAN C: una factura que no dice su OC (ni la trae en su mismo PDF) va a la OC de su mismo total, prefiriendo
    # la que no tiene factura. Ej.: la factura viene en un PDF aparte y la OC en otro PDF sin factura.
    for fac in list(facturas):
        if not (fac.get("vinculo") in ("global", "monto") or fac["orden_compra"] not in totales):
            continue
        monto_fac = _monto(fac["total"])
        ocs_con_factura = {f["orden_compra"] for f in facturas if f is not fac}
        candidatas = [oc for oc, tot in totales.items() if abs(tot - monto_fac) <= 0.05]
        sin_factura = [oc for oc in candidatas if oc not in ocs_con_factura]
        elegida = sin_factura[0] if len(sin_factura) == 1 else (candidatas[0] if len(candidatas) == 1 else None)
        if elegida and elegida != fac["orden_compra"]:
            log.info(f"  🔗 Plan C: Factura {fac['referencia']} (Q{fac['total']}) vinculada a OC {elegida} por coincidencia de monto")
            _mover(fac, elegida)

    # PLAN D: si una OC queda EXCEDIDA y una de sus facturas coincide exacto con el total de otra OC sin factura, la
    # factura pasa a esa OC (siempre que la primera deje de estar excedida). Cubre facturas en las que el proveedor
    # escribió la OC equivocada; queda una nota para que se revise en el panel.
    for oc in list(totales):
        total_oc = totales[oc]
        facs_oc = sorted((f for f in facturas if f["orden_compra"] == oc), key=lambda f: -_monto(f["total"]))
        suma_oc = sum(_monto(f["total"]) for f in facs_oc)
        for fac in facs_oc:
            if suma_oc - total_oc <= 0.05:
                break
            monto_fac = _monto(fac["total"])
            ocs_con_factura = {f["orden_compra"] for f in facturas}
            libres = [o for o, t in totales.items() if o not in ocs_con_factura and abs(t - monto_fac) <= 0.05]
            if len(libres) == 1 and (suma_oc - monto_fac) - total_oc <= 0.05:
                destino = libres[0]
                log.warning(f"  🔗 Plan D: la factura {fac['referencia']} indica OC {oc}, pero su monto Q{fac['total']} "
                            f"coincide exacto con la OC {destino} (sin factura). Se asigna a la OC {destino}.")
                fac["nota"] = f"La factura {fac['referencia']} indica la OC {oc}; se asignó a esta OC porque su monto coincide exacto."
                _mover(fac, destino)
                suma_oc -= monto_fac

    # PLAN E: si aún queda una OC excedida, las facturas que no nombran su OC se reparten en grupos. Cubre la OC de
    # varias líneas con una factura por línea, en la que ninguna factura iguala sola el total (Lanforita, #7829). Solo
    # si con el reparto TODAS las OC del correo cuadran exacto y no hay otro reparto posible: no se adivina.
    sueltas = [f for f in facturas if f.get("vinculo") in ("global", "monto") or f["orden_compra"] not in totales]
    excedida = any(sum(_monto(f["total"]) for f in facturas if f["orden_compra"] == oc) - (tot or 0) > 0.05
                   for oc, tot in totales.items())
    if sueltas and excedida and all(totales.values()) and all(
            _monto(f["total"]) > 0 and str(f.get("referencia") or "") not in ("", "Desconocida") for f in sueltas):
        faltante = {oc: round((tot - sum(_monto(f["total"]) for f in facturas
                                         if f["orden_compra"] == oc and not any(f is s for s in sueltas))) * 100)
                    for oc, tot in totales.items()}
        reparto = _reparto_exacto_unico([round(_monto(f["total"]) * 100) for f in sueltas], faltante)
        if reparto:
            for fac, destino in zip(sueltas, reparto):
                if destino != fac["orden_compra"]:
                    log.info(f"  🔗 Plan E: Factura {fac['referencia']} (Q{fac['total']}) vinculada a OC {destino}: "
                             "es el único reparto en que todas las OC del correo cuadran exacto")
                    _mover(fac, destino)
    return movidas


def _reparto_exacto_unico(montos, faltantes, limite_pasos=200_000):
    """OC de cada monto (en centavos) si hay un solo reparto que deja cada faltante en cero (±5 centavos); None si no
    hay, si hay más de uno o si buscarlo toma demasiado (muchas facturas): en la duda, no se adivina."""
    ocs = list(faltantes)
    resto = [faltantes[oc] for oc in ocs]
    if any(r < -5 for r in resto) or abs(sum(montos) - sum(resto)) > 5 * len(ocs):
        return None
    orden = sorted(range(len(montos)), key=lambda i: -montos[i])
    asignacion, hallados, pasos = [None] * len(montos), [], 0

    def buscar(k):
        nonlocal pasos
        pasos += 1
        if len(hallados) > 1 or pasos > limite_pasos:
            return
        if k == len(orden):
            if all(abs(r) <= 5 for r in resto):
                hallados.append([ocs[j] for j in asignacion])
            return
        i = orden[k]
        for j in range(len(ocs)):
            if montos[i] <= resto[j] + 5:
                resto[j] -= montos[i]
                asignacion[i] = j
                buscar(k + 1)
                resto[j] += montos[i]

    buscar(0)
    return hallados[0] if len(hallados) == 1 and pasos <= limite_pasos else None


def _hay_reparto_exacto(montos, faltantes, limite_pasos=200_000) -> bool:
    """True si los montos (en centavos) se pueden repartir entre los faltantes dejándolos todos en cero (±5 centavos).
    A diferencia de _reparto_exacto_unico no exige un solo reparto: boletas del mismo monto se intercambian sin
    cambiar lo que suma cada OC, que es lo único que se graba."""
    resto = sorted(faltantes, reverse=True)
    orden, pasos = sorted(montos, reverse=True), 0

    def buscar(k):
        nonlocal pasos
        pasos += 1
        if pasos > limite_pasos:
            return False
        if k == len(orden):
            return all(abs(r) <= 5 for r in resto)
        probados = set()
        for j, r in enumerate(resto):
            if r in probados or orden[k] > r + 5:
                continue
            probados.add(r)
            resto[j] -= orden[k]
            if buscar(k + 1):
                return True
            resto[j] += orden[k]
        return False
    return buscar(0)


def _sumar_boletas(facturas, totales, boletas) -> list:
    """Suma las boletas Declaraguate del correo a la factura de cada OC a la que le faltan, como lo graba Tesorería
    (una línea por OC: la factura por el total de la OC). Solo si cada OC incompleta tiene una sola factura, ninguna
    está excedida, todas las boletas tienen monto legible y con ellas TODAS las OC cuadran exacto; si no, no se toca
    nada y el trámite sigue como antes. Devuelve ``[(factura, monto de boletas sumado)]``."""
    unicas = list({b["numero"] or id(b): b for b in boletas}.values())
    if not unicas:
        return []
    if any(b["monto"] is None for b in unicas):
        log.warning("  Boletas Declaraguate: alguna no tiene monto legible; no se suman.")
        return []

    def monto(f):
        try:
            return float(str(f["total"]).replace(',', ''))
        except ValueError:
            return 0.0
    faltan = {}
    for oc, total in totales.items():
        if not total:
            continue
        propias = [f for f in facturas if f["orden_compra"] == oc]
        falta = round(float(total) - sum(monto(f) for f in propias), 2)
        if falta < -0.05:
            return []
        if falta > 0.05:
            if len(propias) != 1:
                return []
            faltan[oc] = (propias[0], falta)
    suma = round(sum(b["monto"] for b in unicas), 2)
    if not faltan or abs(suma - sum(f for _, f in faltan.values())) > 0.05 or not _hay_reparto_exacto(
            [round(b["monto"] * 100) for b in unicas], [round(f * 100) for _, f in faltan.values()]):
        log.info(f"  Boletas Declaraguate por Q{suma:,.2f}: no completan las OC; no se suman.")
        return []
    sumadas = []
    for oc, (fac, falta) in faltan.items():
        fac["total_factura"] = fac["total"]
        fac["boletas_monto"] = falta
        fac["boletas"] = [dict(b) for b in unicas] if len(faltan) == 1 else []
        fac["total"] = f"{monto(fac) + falta:,.2f}"
        log.info(f"  Factura {fac['referencia']}: se suman Q{falta:,.2f} de boletas Declaraguate (OC {oc} queda en "
                 f"Q{fac['total']})")
        sumadas.append((fac, falta))
    return sumadas


def extract_metadata_from_documents(pdf_paths: list, recibido=None) -> dict:
    """
    Recibe una lista de rutas de PDFs adjuntos de un correo.
    Soporta 3 escenarios:
      1. PDF combinado: Una OC y una Factura en el mismo PDF (páginas distintas).
      2. PDFs separados: Un PDF de OC + uno o más PDFs de Facturas.
      3. Múltiples PDFs combinados: Cada PDF tiene la misma OC + una Factura diferente.

    La clasificación se realiza a nivel de PÁGINA, no de archivo,
    para poder manejar correctamente todos los escenarios anteriores.
    ``recibido`` (date): día en que llegó el correo en Guatemala; ninguna fecha de emisión puede ser posterior.
    """
    metadata = {
        "Empresa": "EMPRESA_DESCONOCIDA",
        "NIT": "NIT_DESCONOCIDO",
        "Autorizador": "AUTORIZADOR_DESCONOCIDO",
        "OrdenCompra": "OC_DESCONOCIDA",
        "CodigoProveedor": "CODIGO_DESCONOCIDO",
        "FacturaReferencia": "FACTURA_DESCONOCIDA",
        "FacturaTotal": "TOTAL_DESCONOCIDO",
        "OCTotal": None,          # Total a pagar según la Orden de Compra (máximo encontrado)
        "OCTotales": {},          # Total por cada OC del trámite: {numero_oc: total}
    }

    # =========================================================================
    # Paso 1: Extraer texto POR PÁGINA de cada PDF y clasificar cada página.
    # =========================================================================
    oc_pages = []        # Textos de páginas clasificadas como OC
    fac_pages = []       # Textos de páginas clasificadas como Factura
    file_mapping = {}    # {path: "OC_TYPE" | "FAC_TYPE" | "COMBINED"}
    textos_por_pdf = {}  # {path: texto_completo} para renombrar archivos
    todas_las_paginas = []  # Páginas de TODOS los PDFs (fallback si ninguna se clasificó como Factura)
    # Registro de CADA página con su origen, para saber a qué OC pertenece y poder separar
    # los PDFs por OC: {"pdf", "idx", "tipo": OC|FAC|UNK, "texto", "oc", "ref"}
    paginas = []
    oc_candidatos = {}   # {oc: [total_leido, subtotal+iva]} cuando no coinciden (ver 3c)
    facturas_sin_numero = []  # "archivo.pdf (página N)": factura FEL cuyo número no se pudo leer con seguridad
    oc_entries = []      # Entradas de `paginas` usadas como texto de OC (OC + continuaciones)
    fac_entries = []     # Entradas de `paginas` clasificadas como Factura
    paginas_ilegibles = []  # "archivo.pdf (página N)" de las páginas escaneadas que no se pudieron leer

    for pdf_path in pdf_paths:
        log.info(f"Aplicando OCR por páginas a: {os.path.basename(pdf_path)}")
        ilegibles_pdf = []
        pages = _extract_pages_from_pdf(pdf_path, ilegibles_pdf)
        todas_las_paginas.extend(pages)
        texto_completo_pdf = " \n ".join(pages)
        textos_por_pdf[pdf_path] = texto_completo_pdf

        tiene_oc = False
        tiene_fac = False
        tipo_anterior = None

        for idx, page_text in enumerate(pages):
            tipo = _classify_page(page_text)
            # Solo cuenta como ilegible si además no se reconoció como OC ni como factura
            if idx in ilegibles_pdf and tipo == 'UNKNOWN':
                paginas_ilegibles.append(f"{os.path.basename(pdf_path)} (página {idx + 1})")
            # La factura de Canella se guarda y se imprime como cualquier anexo del trámite
            entry = {"pdf": pdf_path, "idx": idx, "tipo": tipo if tipo in ('OC', 'FAC') else 'UNK',
                     "texto": page_text, "oc": None, "ref": None, "respaldo": tipo in ('RESPALDO', 'BOLETA')}
            paginas.append(entry)
            if tipo == 'BOLETA':
                entry["boleta"] = _boleta_declaraguate(page_text)
                tipo_anterior = 'BOLETA'
                b = entry["boleta"]
                log.info(f"  Página clasificada como BOLETA DECLARAGUATE ({b['codigo'] or 'sin código'}, "
                         f"{'Q' + format(b['monto'], ',.2f') if b['monto'] is not None else 'monto no legible'})")
            elif tipo == 'RESPALDO':
                tipo_anterior = 'RESPALDO'
                log.info("  Página clasificada como FACTURA EMITIDA POR CANELLA (respaldo del proveedor: no se cobra)")
            elif tipo == 'OC':
                oc_pages.append(page_text)
                oc_entries.append(entry)
                tiene_oc = True
                tipo_anterior = 'OC'
                log.info(f"  Página clasificada como OC")
            elif tipo == 'FAC':
                fac_pages.append(page_text)
                fac_entries.append(entry)
                tiene_fac = True
                tipo_anterior = 'FAC'
                log.info(f"  Página clasificada como FACTURA")
            else:
                # Una página desconocida tras una OC suele ser su continuación (ej. la hoja con
                # el TOTAL), así que se suma al texto de la OC. Tras una factura NO se usa para
                # buscar facturas: suele ser un anexo del proveedor (pedido, términos) y podría
                # registrarse como una factura falsa.
                if tipo_anterior == 'OC':
                    oc_pages.append(page_text)
                    oc_entries.append(entry)
                log.info(f"  Página clasificada como DESCONOCIDA (sigue a {tipo_anterior})")

        if tiene_oc and tiene_fac:
            file_mapping[pdf_path] = "COMBINED"
        elif tiene_oc:
            file_mapping[pdf_path] = "OC_TYPE"
        elif tiene_fac:
            file_mapping[pdf_path] = "FAC_TYPE"
        else:
            file_mapping[pdf_path] = "UNKNOWN"

    # Construir textos consolidados para búsquedas
    texto_oc = " ".join(oc_pages)
    texto_total_limpio = texto_oc + " " + " ".join(fac_pages)

    log.info(f"Resumen: OC páginas={len(oc_pages)}, FAC páginas={len(fac_pages)}")
    log.info(f"=== TEXTO OCR EXTRAÍDO (primeros 1000 chars) ===\n{texto_total_limpio[:1000]}\n=================================================")
    
    # -----------------------------------------------------
    # LÓGICA DE EXTRACCIÓN MEDIANTE REGEX
    # -----------------------------------------------------
    
    # 1. NIT del Proveedor — buscar PRIMERO en la OC (campo "NIT del Proveedor")
    #    La OC de Canella trae el NIT del proveedor de forma confiable.
    nit_encontrado = False
    if texto_oc:
        nit_oc = _nit_proveedor_de_oc(texto_oc)
        if nit_oc:
            metadata["NIT"] = nit_oc
            nit_encontrado = True
            log.info(f"NIT extraído desde OC: {nit_oc}")

    # Si no se encontró en la OC, buscar en todos los documentos como fallback
    if not nit_encontrado:
        todos_los_nits = re.findall(r'NIT' + _SEPARADOR_NIT + r'([0-9]{4,12}(?:\s?-\s?)?[0-9Kk])', texto_total_limpio,
                                    re.IGNORECASE)
        for nit in todos_los_nits:
            nit_limpio = nit.upper().replace(' ', '')
            if not _es_nit_excluido(nit_limpio):
                metadata["NIT"] = nit_limpio
                break

    # 2. Código de Proveedor (Ej: P005843)
    match_codigo = re.search(r'C[oó]digo de Proveedor[\s:]*([A-Z0-9]+)', texto_total_limpio, re.IGNORECASE)
    if match_codigo:
        metadata["CodigoProveedor"] = match_codigo.group(1).upper()
            
    # 3. Orden de Compra (Ej: 44021194)
    # Regla: Las OC de Canella siempre tienen 8 dígitos exactos.
    oc_leida = numero_oc(texto_total_limpio)
    if oc_leida:
        metadata["OrdenCompra"] = oc_leida

    # 3b. Total de la Orden de Compra — extraído SOLO del texto de las páginas OC.
    # LÓGICA DE LOTE: Si vienen varias OCs (ej: 41 OCs en un PDF), sumamos el TOTAL
    # de CADA UNA para obtener el gran total del lote. Así cuadra perfectamente
    # contra la suma de todas las facturas del lote.
    if oc_pages:
        max_oc_global = 0.0
        for oc_page_text in oc_pages:
            for line in oc_page_text.split('\n'):
                if re.search(r'(?<!SUB-)(?<!SUB)(?<!SUB )\bTOTAL(?:ES)?\b', line, re.IGNORECASE):
                    montos = re.findall(r'(?<![0-9.,])([0-9]{1,3}(?:,[0-9]{3})*\.[0-9]{2})\b', line)
                    for m in montos:
                        val = float(m.replace(',', ''))
                        if val > max_oc_global:
                            max_oc_global = val

        if max_oc_global > 0:
            metadata["OCTotal"] = max_oc_global
            log.info(f"Total máximo encontrado en OC(s): Q {max_oc_global:,.2f}")

        # 3c. Total POR CADA Orden de Compra: {numero_oc: total}.
        # Un correo puede traer varias OCs distintas (ej. 41 parejas Factura+OC en un PDF);
        # cada factura debe conciliarse contra el total de SU OC, no contra un total único.
        # - Si la misma OC viene repetida (una copia por PDF) se toma una sola vez (máximo).
        # - Una página OC sin número legible (OCR) se asocia a la OC anterior DEL MISMO PDF;
        #   si es la primera, a la siguiente OC del mismo PDF; y si el PDF no trae ninguna, a la global.
        oc_global = metadata["OrdenCompra"] if metadata["OrdenCompra"] != "OC_DESCONOCIDA" else None
        for e in oc_entries:
            e["oc_propia"] = numero_oc(e["texto"])
        for pdf_path in pdf_paths:
            del_pdf = [e for e in oc_entries if e["pdf"] == pdf_path]
            anterior = None
            for i, e in enumerate(del_pdf):
                if e["oc_propia"]:
                    anterior = e["oc_propia"]
                siguiente = next((x["oc_propia"] for x in del_pdf[i:] if x["oc_propia"]), None)
                e["oc"] = e["oc_propia"] or anterior or siguiente or oc_global

        oc_totales = {}
        oc_estructurados = {}   # {oc: (total_etiquetado, subtotal+iva)} leídos del pie de la OC
        for e in oc_entries:
            if not e["oc"]:
                continue
            etiquetado, calculado = _total_estructurado(e["texto"])
            if etiquetado or calculado:
                oc_estructurados[e["oc"]] = (etiquetado, calculado)
            max_pagina = 0.0
            if re.search(r'(?<!SUB-)(?<!SUB)(?<!SUB )\bTOTAL(?:ES)?\b', e["texto"], re.IGNORECASE):
                for m in re.findall(r'(?<![0-9.,])([0-9]{1,3}(?:,[0-9]{3})*\.[0-9]{2})\b', e["texto"]):
                    max_pagina = max(max_pagina, float(m.replace(',', '')))
            if max_pagina > 0:
                oc_totales[e["oc"]] = max(oc_totales.get(e["oc"], 0.0), max_pagina)

        # El pie "Sub Total ... IVA ... TOTAL GTQ ..." manda sobre el máximo de la página, que
        # falla si el OCR lee el total con coma ("799,83") y termina tomando el subtotal.
        # Si TOTAL y Subtotal+IVA no coinciden (un número mal leído) se guardan ambos como
        # candidatos y luego gana el que cuadre con las facturas.
        for oc, (etiquetado, calculado) in oc_estructurados.items():
            if etiquetado and calculado and abs(etiquetado - calculado) > 0.01:
                oc_totales[oc] = etiquetado
                oc_candidatos[oc] = [etiquetado, calculado]
                log.warning(f"OC {oc}: TOTAL leído {etiquetado:,.2f} no coincide con Subtotal+IVA {calculado:,.2f}; se decidirá contra las facturas.")
            else:
                oc_totales[oc] = etiquetado or calculado
        metadata["OCTotales"] = oc_totales
        # OCs adjuntas con número pero sin total legible (p. ej. montos pegados "2,073.2119,350.00"):
        # su total se completa con el de SAP (email_service._completar_con_sap)
        metadata["OCsSinTotal"] = sorted({e["oc"] for e in oc_entries if e["oc"] and e["oc"] not in oc_totales})
        if len(oc_totales) > 1:
            log.info(f"Se detectaron {len(oc_totales)} OCs distintas en el trámite: {oc_totales}")
        
    # 4. Empresa — carpeta de destino
    # Usamos un mapa estricto de normalización. Si detectamos la palabra clave en la OC,
    # forzamos el nombre OFICIAL de la carpeta. Así evitamos duplicados o variantes.
    MAPA_EMPRESAS = [
        ("CANELLA SOCIEDAD ANONIMA", ["canella"]),
        ("VESA",                     ["vesa"]),
        ("MAQUIPOS",                 ["maquipos"]),
        ("MAUTO",                    ["mauto"]),
        ("MISTER CREDIT",            ["mister credit", "mr credit", "mr. credit"]),
        # Unidades de negocio específicas:
        ("COMERCIAL U",              ["comercial u"]),
        ("DISTRIBUIDORA LA CANELA",  ["distribuidora la canela"])
    ]
    
    empresa_detectada = None
    texto_busqueda = (texto_oc if texto_oc else texto_total_limpio).lower()
    
    for nombre_oficial, palabras_clave in MAPA_EMPRESAS:
        if any(palabra in texto_busqueda for palabra in palabras_clave):
            empresa_detectada = nombre_oficial
            break
            
    if empresa_detectada:
        metadata["Empresa"] = empresa_detectada
        log.info(f"Empresa normalizada extraída de la OC: {empresa_detectada}")
    else:
        # Fallback extremo por si llega una empresa nueva no registrada
        match_empresa = re.search(r'Nombre[\s:]*([A-Za-z0-9\s.,&]+?)\s*(?:Nit|Direccion|Direcci[oó]n|Direcci\u00f3n)', texto_oc if texto_oc else texto_total_limpio, re.IGNORECASE)
        if match_empresa:
            metadata["Empresa"] = match_empresa.group(1).strip().replace('/', '_')
            log.info(f"Empresa desconocida extraída por regex: {metadata['Empresa']}")

    # 5. Autorizador (Búsqueda inteligente directamente desde la BD)
    # En lugar de depender de una expresión regular frágil, buscamos si el nombre
    # del empleado (que ya está registrado en la UI) existe en el PDF.
    autorizadores_db = Autorizador.query.all()
    departamentos_db = DepartamentoGerente.query.all()

    def realizada_por(texto):
        """Nombre que sigue a "OC realizada por:". Se corta donde empieza el correo, el NIT u
        otro campo, para no capturar la página completa cuando el texto escaneado no trae el
        guion antes del correo."""
        match_aut = re.search(r'OC realizada p\w*\s*[:;]?\s*(.{3,120})', texto, re.IGNORECASE)
        if match_aut:
            nombre = re.split(r'\s+-\s+\S*@|\S+@|\bNIT\b|\bPBX\b|Autorizador|\bFecha\b|\bHora\b|[O0]rde[nr]\s?[a-z]{2}\s?c', match_aut.group(1), maxsplit=1, flags=re.IGNORECASE)[0]
            nombre = nombre.strip(' -:;.').replace('/', '_')[:60].strip()
            if len(nombre) >= 3:
                return nombre
        return None

    # OC cuyo realizador tiene varios gerentes y la OC no dice cuál: la contraseña queda en REVISAR
    gerentes_posibles = metadata.setdefault("GerentesPosiblesPorOC", {})

    def buscar_autorizador(texto, oc=None):
        nombre_oc = realizada_por(texto)
        gerentes = gerentes_de_persona(texto, nombre_oc, autorizadores_db)
        gerente, dudoso = elegir_gerente(gerentes, texto, departamentos_db)
        if dudoso and oc:
            gerentes_posibles[oc] = gerentes
        # Fallback: el nombre de "OC realizada por:" (si no está en la BD)
        return gerente or nombre_oc

    autorizador_final = buscar_autorizador(texto_total_limpio)
    if autorizador_final:
        metadata["Autorizador"] = autorizador_final

    # Autorizador de CADA OC (cada OC genera su propio registro), leído del texto de su propia OC
    textos_por_oc = {}
    for e in oc_entries:
        if e.get("oc"):
            textos_por_oc[e["oc"]] = textos_por_oc.get(e["oc"], "") + " " + e["texto"]
    metadata["AutorizadorPorOC"] = {oc: (buscar_autorizador(t, oc) or metadata["Autorizador"]) for oc, t in textos_por_oc.items()}
    # Quién realizó cada OC ("OC realizada por:"). Las OCs de una misma persona en un mismo
    # correo forman UNA sola contraseña (un solo registro).
    metadata["RealizadoPorOC"] = {oc: realizada_por(t) for oc, t in textos_por_oc.items()}
    # «Departamento:» de cada OC: al aceptar se aprende su gerente si quien la hizo tiene varios (validacion.py)
    metadata["DepartamentoPorOC"] = {oc: d for oc, d in ((oc, reglas.departamento_de_oc(t)) for oc, t in textos_por_oc.items()) if d}
    # OCs que nombran a otra empresa del grupo (Mauto): su contraseña no se genera (email_service)
    metadata["OtraEmpresaPorOC"] = {oc: frase for oc, frase in ((oc, mencion_otra_empresa(t)) for oc, t in textos_por_oc.items()) if frase}
    # Áreas con gestión propia según lo impreso en la OC; solo se usa si la OC no está en SAP (email_service)
    metadata["GestionPropiaTextoPorOC"] = {oc: a for oc, a in ((oc, area_gestion_propia_en_texto(t)) for oc, t in textos_por_oc.items()) if a}

    # 6. Referencias y Totales de Facturas — soporta MÚLTIPLES facturas
    #    Itera cada PÁGINA de Factura individualmente.
    referencias_encontradas = []
    totales_encontrados = []
    facturas_individuales = []


    # --- FASE 2: Carga de Reglas desde Base de Datos ---
    nit_para_bd = metadata.get("NIT", "DEFAULT")
    import json

    prov_config = db.session.get(ReglaProveedor, nit_para_bd)
    if not prov_config:
        log.info(f"No hay reglas para NIT {nit_para_bd}. Usando DEFAULT.")
        prov_config = db.session.get(ReglaProveedor, 'DEFAULT')
        
    if prov_config and prov_config.reglas_json:
        reglas_json = json.loads(prov_config.reglas_json)
        log.info(f"Reglas JSON cargadas para: {prov_config.nombre_proveedor}")
    else:
        log.error("Fallback de emergencia: No se encontro ni la regla DEFAULT.")
        reglas_json = {
            'factura_regex': [r'(?<!\w)N[A-Za-z/\\]{0,6}(?:M)?ERO(?:[\s]*(?:DE\s+DTE))?[\s:]*([0-9]{5,20})'],
            'total_regex': r'(?<!SUB-)(?<!SUB)(?<!SUB )\bTOTAL(?:ES)?\b',
            'total_valor_regex': r'(?<![0-9.,])([0-9]{1,3}(?:,[0-9]{3})*\.[0-9]{2})\b'
        }
    # ----------------------------------------------------

    entradas_a_buscar = fac_entries if fac_entries else [e for e in paginas if e["tipo"] != 'OC' and not e["respaldo"]]

    # OCs adjuntas en cada PDF, para emparejar facturas que no mencionan su OC
    ocs_por_pdf = {}
    for e in oc_entries:
        if e.get("oc") and e["oc"] not in ocs_por_pdf.setdefault(e["pdf"], []):
            ocs_por_pdf[e["pdf"]].append(e["oc"])
    # Hojas de OC (con su número) y los PDF que son parejas OC + factura: varias OC y una factura por cada OC
    oc_de_hoja = {(e["pdf"], e["idx"]): e["oc"] for e in oc_entries if e.get("oc")}
    hojas_de_oc = {(e["pdf"], e["idx"]) for e in paginas if e["tipo"] == 'OC'}
    pdfs_en_parejas = {pdf for pdf, ocs in ocs_por_pdf.items()
                       if len(ocs) > 1 and len(ocs) == sum(1 for e in entradas_a_buscar if e["pdf"] == pdf)}
    # Texto de cada OC, para las OC que nombran su factura en los comentarios ("Comentarios:4EDC85AC-3110159251")
    texto_por_oc = {}
    for e in oc_entries:
        if e.get("oc"):
            texto_por_oc[e["oc"]] = texto_por_oc.get(e["oc"], "") + " " + e["texto"]
    # Un chasís que está en dos OC no dice de cuál es la factura: solo cuentan los de una sola OC
    chasis_por_oc = {oc: _chasis_de_oc(texto) for oc, texto in texto_por_oc.items()}
    repetidos = {v for oc, vins in chasis_por_oc.items() for v in vins
                 if sum(v in otros for otros in chasis_por_oc.values()) > 1}
    chasis_por_oc = {oc: vins - repetidos for oc, vins in chasis_por_oc.items() if vins - repetidos}

    for entrada in entradas_a_buscar:
        texto_fac = entrada["texto"]
        # Evaluamos dinámicamente las reglas cargadas de la BD y, al final, reglas para facturas
        # escaneadas donde el OCR lee "NÚMERO" como "INUMERO" o "|NUMERO", o "No.:" como "No.=" / "No.;".
        # Se toma la primera coincidencia con un número de DTE válido (8+ dígitos); si
        # ninguna lo tiene, se conserva la primera para que FIX 1 la descarte y lo registre.
        reglas_factura = list(reglas_json.get('factura_regex', [])) + [r'(?:\b|[I|l])N[UÚ]MERO\s*[:.]?\s*([0-9]{8,20})',
                                                                       RE_FACTURA_NO_OCR, RE_FACTURA_NO_DTE]
        ref = None
        for regex_factura in reglas_factura:
            m_fac = re.search(regex_factura, texto_fac, re.IGNORECASE)
            if not m_fac:
                continue
            if _es_numero_de_nit(texto_fac, m_fac.group(1)):
                # Globustek #5343: "NIT: 77454820SERIE" es el NIT del certificador, no el número de la factura
                log.info(f"  {m_fac.group(1)} es un NIT, no el número de la factura: se ignora")
                continue
            if ref is None:
                ref = m_fac.group(1)
            if len(re.sub(r'\D', '', m_fac.group(1))) >= 8:
                ref = m_fac.group(1)
                break
        # Algunos certificadores (ej. INFILE) generan PDFs cuyo texto sale desordenado y el
        # número de la factura queda pegado al NIT del emisor: "NIT: 727340191080248756Serie:"
        # (NIT 7273401-9 + No. 1080248756), con la etiqueta "No.:" vacía. Se separa quitando
        # el NIT del proveedor.
        nit_digitos = re.sub(r'\D', '', metadata.get("NIT", "")) if metadata.get("NIT") != "NIT_DESCONOCIDO" else ""
        if nit_digitos and (ref is None or len(re.sub(r'\D', '', ref)) < 8):
            m_pegado = re.search(r'NIT\s*[:.]?\s*' + nit_digitos + r'([0-9]{8,20})\s*Serie', texto_fac, re.IGNORECASE)
            if m_pegado:
                ref = m_pegado.group(1)
        # Último recurso (estándar FEL de la SAT): el número de la factura son los bloques 2 y 3 del
        # Número de Autorización leídos en hexadecimal. Ej. E1E694B4-4063-49B4-... -> 0x406349B4 = 1080248756.
        # Sirve para cualquier emisor, así una factura de OTRO proveedor no se descarta en silencio
        # y la validación de NIT puede rechazarla.
        numero_fel = _numero_de_autorizacion(texto_fac)
        if (ref is None or len(re.sub(r'\D', '', ref)) < 8) and numero_fel:
            ref = numero_fel
            log.info(f"  Número de factura {ref} obtenido del Número de Autorización (FEL)")
        elif numero_fel and ref != numero_fel and _escrito_en(texto_fac, numero_fel):
            # El número FEL aparece escrito en la factura ("Número de DTE: 180242607"): ese es el número y no
            # otro que una regla tomó antes (Polaris: "Número de referencia 32610151003" pegado a "Número")
            log.info(f"  Número de factura {numero_fel} (Número de Autorización FEL, escrito en la factura) en lugar de {ref}")
            ref = numero_fel
        elif numero_fel and _pegado_a_su_serie(texto_fac, ref, numero_fel):
            log.info(f"  Número de factura {numero_fel} en lugar de {ref}: se había tomado el inicio de su serie")
            ref = numero_fel
        # Sin número válido, el escrito con un dígito mal leído no descarta la factura: se usa el de la autorización
        # y la propuesta lo dice para que se compare con el documento
        numero_mal_escrito = None
        if ref is None or len(re.sub(r'\D', '', ref)) < 8:
            casi = _numero_fel_con_un_digito_mal_leido(texto_fac)
            if casi:
                ref, numero_mal_escrito = casi
                log.info(f"  Número de factura {ref} (Número de Autorización FEL): el escrito se leyó {numero_mal_escrito}")
        # Hoja con varias facturas FEL (#7201: el PDF de CUIDARE trae en su texto otra factura de 2021): si la OC
        # adjunta nombra solo a una de ellas ("FAC. 2615232144" en Comentarios), esa es la factura del trámite
        fel_de_la_hoja = _numeros_de_autorizacion(texto_fac)
        # Las otras facturas FEL de la hoja que se descartan con una razón clara: la propuesta solo informa
        fel_descartadas = []
        if len(fel_de_la_hoja) > 1:
            nombradas = [n for n in fel_de_la_hoja if _ocs_que_nombran_factura(texto_por_oc, n, None)]
            elegida, razon = None, None
            if len(nombradas) == 1:
                elegida, razon = nombradas[0], "la OC nombra otra factura"
            elif not nombradas:
                # Ninguna la nombra la OC: se descarta la factura certificada mucho antes que la otra
                elegida, razon = _fel_vigente_por_fecha(texto_fac, fel_de_la_hoja), "certificada mucho antes"
            if elegida:
                if elegida != ref:
                    log.info(f"  Número de factura {elegida} en lugar de {ref} ({razon}): la hoja trae "
                             f"{len(fel_de_la_hoja)} facturas FEL")
                    ref = elegida
                fechas = _fechas_de_autorizaciones(texto_fac)
                fel_descartadas = [{"numero": n, "fecha": str(fechas[n]) if n in fechas else None, "razon": razon}
                                   for n in fel_de_la_hoja if n != elegida]
        # NOTA: referencias_encontradas se actualiza DESPUÉS del Fix 1 (más abajo)
        
        # Extracción de Total Dinámica
        max_monto_encontrado = 0.0
        total_regex = reglas_json.get('total_regex', r'(?<!SUB-)(?<!SUB)(?<!SUB )\bTOTAL(?:ES)?\b')
        valor_regex = reglas_json.get('total_valor_regex', r'(?<![0-9.,])([0-9]{1,3}(?:,[0-9]{3})*\.[0-9]{2})\b')
        
        for line in texto_fac.split('\n'):
            if re.search(total_regex, line, re.IGNORECASE):
                # Además de la regla de la BD, se aceptan montos pegados a texto ("Q 1,175.00ESCANEA"),
                # comunes en PDFs de algunos certificadores donde el texto sale sin espacios.
                montos = set(re.findall(valor_regex, line)) | set(re.findall(r'(?<![0-9.,])([0-9]{1,3}(?:,[0-9]{3})*\.[0-9]{2})(?![0-9])', line))
                for m in montos:
                    val = float(m.replace(',', ''))
                    if val > max_monto_encontrado:
                        max_monto_encontrado = val

        # La fila resumen FEL "TOTALES:" manda sobre el mayor monto de la página: si la descripción
        # termina en número, el texto del PDF lo pega al precio ("ZONA 9" + "2,000.00" -> "92,000.00").
        total_fila = _total_fila_totales(texto_fac)
        if total_fila and abs(total_fila - max_monto_encontrado) >= 0.005:
            log.warning(f"  Total de factura: se usa {total_fila:,.2f} de la fila TOTALES en lugar de {max_monto_encontrado:,.2f}")
            max_monto_encontrado = total_fila
        con_descuento = _total_con_descuento(texto_fac)
        if con_descuento and abs(con_descuento - max_monto_encontrado) >= 0.005:
            log.warning(f"  Total de factura: se usa {con_descuento:,.2f} (después del descuento) en lugar de "
                        f"{max_monto_encontrado:,.2f}")
            max_monto_encontrado = con_descuento
        con_cuenta_ajena = _total_con_cuenta_ajena(texto_fac)
        if con_cuenta_ajena and abs(con_cuenta_ajena - max_monto_encontrado) >= 0.005:
            log.warning(f"  Total de factura: se usa {con_cuenta_ajena:,.2f} (factura más cuenta ajena) en lugar de "
                        f"{max_monto_encontrado:,.2f}")
            max_monto_encontrado = con_cuenta_ajena

        total_fac = f"{max_monto_encontrado:,.2f}" if max_monto_encontrado > 0 else None

        # -------------------------------------------------------------------
        # PLAN A: Buscar dentro del texto de la factura el campo "SEGUN OC:"
        # Dual Investments (y algunos proveedores) incluyen el número de la
        # Orden de Compra dentro de la descripción de la factura. Si lo
        # encontramos, vinculamos esta factura a esa OC específica.
        # Si no lo encontramos, usamos la OC global detectada en los documentos.
        # -------------------------------------------------------------------
        oc_de_esta_factura = None
        # Plan A0: buscar en la factura alguno de los números de OC que vinieron adjuntos
        # (el más cercano al inicio). Cubre "SEGUN OC: X", "OC:X", "Orden de compra X", etc.
        posiciones_oc = [(texto_fac.find(num), num) for num in metadata.get("OCTotales", {}) if num in texto_fac]
        match_segun_oc = re.search(
            r'(?:S[EÉ]G[UÚ]N\s+(?:OC|ORDEN)|\bOC\b)[:\s#.]*([0-9]{6,12})',
            texto_fac, re.IGNORECASE
        )
        ocs_mismo_pdf = ocs_por_pdf.get(entrada["pdf"], [])
        ocs_que_la_nombran = _ocs_que_nombran_factura(texto_por_oc, ref, _serie_dte(texto_fac))
        ocs_de_su_chasis = _ocs_con_chasis_de_factura(chasis_por_oc, texto_fac) if chasis_por_oc else []
        if posiciones_oc:
            oc_de_esta_factura = min(posiciones_oc)[1]
            log.info(f"  🔗 Plan A: Factura vinculada a OC {oc_de_esta_factura} (número de OC adjunta encontrado en la factura)")
        elif len(ocs_que_la_nombran) == 1:
            # Plan A1: la OC nombra la factura (su serie o su número), p. ej. en los comentarios de la OC.
            # Sirve cuando varias OC tienen el mismo total y la factura no indica su OC.
            oc_de_esta_factura = ocs_que_la_nombran[0]
            log.info(f"  🔗 Plan A1: Factura vinculada a OC {oc_de_esta_factura} (la OC menciona la factura)")
        elif len(ocs_de_su_chasis) == 1:
            oc_de_esta_factura = ocs_de_su_chasis[0]
            log.info(f"  🔗 Plan A2: Factura vinculada a OC {oc_de_esta_factura} (el chasís de la OC está en la factura)")
        elif len(ocs_mismo_pdf) == 1:
            # Plan B: el PDF trae una sola OC -> la factura es de esa OC (pareja Factura+OC en el mismo PDF)
            oc_de_esta_factura = ocs_mismo_pdf[0]
            log.info(f"  🔗 Plan B: Factura vinculada a OC {oc_de_esta_factura} (única OC de su mismo PDF)")
        elif match_segun_oc:
            oc_de_esta_factura = match_segun_oc.group(1)
            log.info(f"  🔗 Plan A: Factura vinculada a OC {oc_de_esta_factura} por campo 'SEGUN OC'")
        elif entrada["pdf"] in pdfs_en_parejas and (de_su_pareja := _oc_de_su_pareja(
                entrada, oc_de_hoja, paginas, total_fac, metadata.get("OCTotales", {}))):
            # Plan B2: PDF de parejas intercaladas OC y factura (Accesorios Ilimitados, Claro). Solo si el PDF trae
            # tantas facturas como OC; si no, el orden no prueba nada
            oc_de_esta_factura = de_su_pareja
            log.info(f"  🔗 Plan B2: Factura vinculada a OC {oc_de_esta_factura} (la OC de su pareja en el PDF)")
        else:
            # Fallback: usar la OC global encontrada en los documentos OC
            # (después se intenta corregir por monto, ver Plan C)
            oc_de_esta_factura = metadata.get("OrdenCompra", "")
            entrada["vinculo_debil"] = True
            if oc_de_esta_factura:
                log.info(f"  📎 Usando OC global como fallback: {oc_de_esta_factura}")
        entrada["oc"] = oc_de_esta_factura

        # -------------------------------------------------------------------
        # FIX 1: Filtrar números de factura truncados por el OCR.
        # Se aplica ANTES de actualizar referencias_encontradas para evitar
        # que refs cortas/truncadas entren como "Desconocida".
        # - < 8 dígitos → truncado, salvo que sea el número del Número de Autorización FEL
        #   (0x007D49D1 = 8210897: el DTE puede tener menos de 8 dígitos)
        # - Prefijo exacto de uno ya registrado → lectura duplicada truncada
        # -------------------------------------------------------------------
        if ref:
            num_ref = re.sub(r'\D', '', ref)  # Solo dígitos
            ref_es_prefijo = any(
                re.sub(r'\D', '', f["referencia"]).startswith(num_ref)
                for f in facturas_individuales
                if f["referencia"] not in ("Desconocida", "")
            )
            if ref_es_prefijo or (len(num_ref) < 8 and num_ref != numero_fel):
                if any(re.sub(r'\D', '', f["referencia"]) == num_ref for f in facturas_individuales):
                    log.info(f"  Página adicional de la factura {ref} (no se cuenta dos veces).")
                else:
                    log.warning(f"  ⚠️ FIX1: Ref truncada descartada: '{ref}' ({len(num_ref)} dígitos). Página ignorada.")
                ref = None

        # Registrar referencia válida (DESPUÉS del Fix 1)
        if ref and ref not in referencias_encontradas:
            referencias_encontradas.append(ref)

        # -------------------------------------------------------------------
        # FIX 2: Descartar páginas sin referencia válida.
        # Si ref es None (por Fix 1 o por falta de OCR), la página se omite
        # completamente — nunca entra al backlog (ni como "Desconocida").
        # Esto elimina el SOBREMONTO falso por páginas de relleno/scan.
        # -------------------------------------------------------------------
        entrada["ref"] = ref
        continuada = _factura_que_continua(texto_fac, entrada, entradas_a_buscar) if ref is None else None
        if continuada:
            # Última hoja de una factura de muchas líneas (Disatel, rechazada N.º 126 del 22/12/2026): no trae el
            # número escrito pero sí la autorización de la factura de la hoja anterior, y en ella están el valor en
            # letras, el total y el sello de certificación. Se suma a esa factura en lugar de marcarse ilegible
            log.info(f"  Página {entrada['idx'] + 1}: continuación de la factura {continuada['referencia']} "
                     f"(misma autorización FEL)")
            continuada["texto_continuacion"] = f"{continuada.get('texto_continuacion', '')} {texto_fac}".strip()
            if not continuada.get("total_letras"):
                continuada["total_letras"] = _total_en_letras(texto_fac)
            if not continuada.get("fecha_emision"):
                fecha = fecha_emision_factura(texto_fac, recibido)
                continuada["fecha_emision"] = fecha.isoformat() if fecha else None
            continue
        sigue_a = (_factura_a_la_que_sigue(texto_fac, entrada, entradas_a_buscar, hojas_de_oc)
                   if ref is None and entrada["tipo"] == 'FAC' else None)
        if sigue_a:
            log.info(f"  Página {entrada['idx'] + 1}: sin número ni autorización, sigue a la factura "
                     f"{sigue_a['referencia']} (su texto solo sirve para confirmar el monto de SAP)")
            sigue_a["texto_hoja_siguiente"] = f"{sigue_a.get('texto_hoja_siguiente', '')} {texto_fac}".strip()
            continue
        if ref is None:
            if total_fac:
                log.warning(f"  ⚠️ FIX2: Página sin ref válida (total Q{total_fac}). Descartada completamente.")
            if entrada["tipo"] != 'OC' and _tiene_autorizacion_fel(texto_fac):
                # Factura FEL cuyo número no está escrito de forma legible y el del Número de Autorización no
                # se pudo confirmar: no se inventa, se marca para que una persona la revise
                facturas_sin_numero.append(f"{os.path.basename(entrada['pdf'])} (página {entrada['idx'] + 1})")
            continue  # Saltar esta página por completo

        # --- A partir de aquí ref es válida (≥8 dígitos, no truncada) ---
        ref_ya_registrada = any(
            f["referencia"] == ref for f in facturas_individuales
        )

        if ref_ya_registrada:
            log.warning(f"  ⚠️ FIX2: Ref '{ref}' ya registrada, duplicado ignorado.")
            # La misma factura en otra hoja (p. ej. el PDF digital además del escaneo): si allí la serie se lee
            # de forma confiable y la primera no, se usa la de esta hoja
            serie, confiable = _leer_serie_dte(texto_fac, ref)
            previa = next(f for f in facturas_individuales if f["referencia"] == ref)
            if confiable and serie and previa.get("serie_dudosa"):
                log.info(f"  Serie de la factura {ref}: {previa.get('serie')} -> {serie} (leída en otra hoja)")
                previa["serie"], previa["serie_dudosa"] = serie, False
            # Si en esta hoja el Número de Autorización sí confirma el número, se quita la diferencia
            if previa.get("numero_autorizacion") and _numero_segun_autorizacion(texto_fac, ref) is None \
                    and _tiene_autorizacion_fel(texto_fac):
                previa["numero_autorizacion"] = None
            if _numero_verificado_fel(texto_fac, ref):
                previa["numero_verificado"] = True
            if not previa.get("fecha_emision"):
                fecha = fecha_emision_factura(texto_fac, recibido)
                previa["fecha_emision"] = fecha.isoformat() if fecha else None
            continue

        # Registrar factura válida
        if total_fac:
            totales_encontrados.append(total_fac)
        entrada["factura"] = {
            "referencia": ref,
            "total": total_fac or "0.00",
            "orden_compra": oc_de_esta_factura,
            "total_letras": _total_en_letras(texto_fac),
            "moneda": _moneda_factura(texto_fac),
            # Solo en memoria: con él se busca el nombre del proveedor de STOD si el NIT del emisor no se leyó
            "texto": texto_fac
        }
        # Solo se tramitan facturas del mes en que llega el correo (Tesorería, 21/12/2026): ver _conciliar_por_oc
        if numero_mal_escrito:
            entrada["factura"]["nota"] = (f"El número de la factura {ref} se leyó {numero_mal_escrito} en el documento; "
                                          "se usó el de su Número de Autorización.")
        fecha = fecha_emision_factura(texto_fac, recibido)
        entrada["factura"]["fecha_emision"] = fecha.isoformat() if fecha else None
        entrada["factura"]["serie"], confiable = _leer_serie_dte(texto_fac, ref)
        # Serie con formato inválido o que no coincide con el Número de Autorización: la validación la alerta
        entrada["factura"]["serie_dudosa"] = not confiable
        # Número de factura que da el Número de Autorización FEL cuando no coincide con el leído: la validación lo alerta
        entrada["factura"]["numero_autorizacion"] = _numero_segun_autorizacion(texto_fac, ref)
        # Número comprobado por su Número de Autorización FEL (dos lecturas que coinciden), documentos FEL distintos
        # de la hoja (dos: trae otra factura) y si se leyó alguna autorización (sin ella no se pudo comprobar)
        entrada["factura"]["numero_verificado"] = _numero_verificado_fel(texto_fac, ref)
        entrada["factura"]["documentos_fel"] = max(1, len(_documentos_fel(texto_fac)) - len(fel_descartadas))
        entrada["factura"]["fel_descartadas"] = fel_descartadas
        entrada["factura"]["autorizacion_legible"] = _tiene_autorizacion_fel(texto_fac) or bool(
            _RE_SERIE_AUTORIZACION.search(texto_fac))
        # Cómo se emparejó con su OC: "monto" o "global" son vínculos débiles (la factura no nombra su OC)
        entrada["factura"]["vinculo"] = "global" if entrada.get("vinculo_debil") else "documento"
        entrada["factura"]["nit_emisor"], entrada["factura"]["nit_emisor_leido"] = _nit_emisor_de_la_hoja(
            texto_fac, metadata.get("NIT"), entrada.get("pdf"), entrada.get("idx"))
        leido = entrada["factura"]["nit_emisor_leido"]
        if leido and ref and entrada["factura"]["nit_emisor"] == "NO_COINCIDE":
            # NIT pegado al inicio del número de factura ("727340191080" = NIT 72734019 + "1080..."):
            # se quita la parte que coincide con el número para mostrar el NIT real (7273401-9)
            for n in range(min(len(leido), len(ref)), 2, -1):
                if leido.endswith(ref[:n]) and len(leido) - n >= 5:
                    leido = leido[:-n]
                    break
            entrada["factura"]["nit_emisor_leido"] = f"{leido[:-1]}-{leido[-1]}" if len(leido) >= 6 else leido
        if entrada["factura"]["nit_emisor"] == "NO_COINCIDE":
            log.warning(f"  ⛔ La factura {ref} es del NIT {entrada['factura']['nit_emisor_leido']}, "
                        f"pero el proveedor de la OC es NIT {metadata.get('NIT')}")
        facturas_individuales.append(entrada["factura"])

    oc_totales_finales = metadata.get("OCTotales", {})

    def _monto_fac(f):
        try:
            return float(str(f["total"]).replace(',', ''))
        except ValueError:
            return 0.0

    # Total ilegible en números: el OCR suele destrozar los números grandes de facturas
    # escaneadas (ej. "Q154,080.00" leído como "Qlu,olo.oo") y entonces se toma una línea de la
    # factura como si fuera el total. Se usa el "TOTAL EN LETRAS" cuando:
    #  a) hace cuadrar la OC y el total en números no, o
    #  b) es MAYOR que el total en números (el total nunca es menor que una de sus líneas) y no
    #     excede el total de la OC, o
    #  c) es MAYOR que el total en números (o no se leyó ninguno) y la factura escribe ese mismo monto en números. No
    #     depende de la OC, cuyo total escaneado puede estar mal leído (#7883, TBWA: etiquetas arriba y montos aparte,
    #     «Q.4,471.88»; la OC se leyó 4,452.00 y se rechazó una factura que la cubría exacta), ni de cómo quedaron
    #     agrupadas las facturas (#8010, Universal de Motos: se tomó una línea de Q760 por total, «Q 2009.98»).
    for fac in facturas_individuales:
        letras = fac.get("total_letras")
        numero = _monto_fac(fac)
        if not letras or abs(letras - numero) <= 0.05:
            continue
        total_oc = oc_totales_finales.get(fac["orden_compra"])
        otros = sum(_monto_fac(f) for f in facturas_individuales if f is not fac and f["orden_compra"] == fac["orden_compra"])
        cuadra_oc = bool(total_oc) and abs(otros + letras - total_oc) <= 0.05 and abs(otros + numero - total_oc) > 0.05
        mayor_valido = letras > numero and (not total_oc or otros + letras <= total_oc + 0.05)
        escrito_en_numeros = letras > numero and bool(re.search(
            r'(?<![0-9,])(?:' + re.escape(f"{letras:,.2f}") + '|' + re.escape(f"{letras:.2f}") + r')(?![0-9])',
            texto_completo(fac)))
        if cuadra_oc or mayor_valido or escrito_en_numeros:
            log.info(f"  Factura {fac['referencia']}: se usa el TOTAL EN LETRAS Q{letras:,.2f} (en números se leyó Q{fac['total']})")
            fac["total"] = f"{letras:,.2f}"

    def _monto(texto):
        try:
            return float(str(texto).replace(',', ''))
        except ValueError:
            return 0.0

    def _hoja_a_su_oc(fac, destino):
        entrada = next((e for e in entradas_a_buscar if e.get("factura") is fac), None)
        if entrada:
            entrada["oc"] = destino
    vincular_por_monto(facturas_individuales, oc_totales_finales, _hoja_a_su_oc)
    for _, monto in _sumar_boletas(facturas_individuales, oc_totales_finales,
                                   [e["boleta"] for e in paginas if e.get("boleta")]):
        totales_encontrados.append(f"{monto:,.2f}")

    # TOTAL de OC dudoso (TOTAL leído ≠ Subtotal+IVA): gana el candidato que cuadra con sus facturas
    for oc, candidatos in oc_candidatos.items():
        suma_oc = sum(_monto(f["total"]) for f in facturas_individuales if f["orden_compra"] == oc)
        for candidato in candidatos:
            if abs(candidato - suma_oc) <= 0.05:
                if candidato != oc_totales_finales.get(oc):
                    log.info(f"OC {oc}: se usa {candidato:,.2f} como TOTAL (cuadra con sus facturas)")
                oc_totales_finales[oc] = candidato
                break

    # Consolidar referencias y sumar totales
    if referencias_encontradas:
        metadata["FacturaReferencia"] = " / ".join(referencias_encontradas)
    
    if totales_encontrados:
        try:
            suma_total = sum(float(t.replace(',', '')) for t in totales_encontrados)
            # Formatear con comas de miles
            metadata["FacturaTotal"] = f"{suma_total:,.2f}"
            log.info(f"Totales individuales: {totales_encontrados} → Suma: {metadata['FacturaTotal']}")
        except Exception as e:
            log.warning(f"No se pudo sumar totales: {e}")
            metadata["FacturaTotal"] = totales_encontrados[0]
    
    # Con el texto completo de cada factura (sus hojas de continuación ya unidas). Solo en las OC de Canella: las de
    # VESA o Maquipos van a nombre de su empresa
    if metadata.get("Empresa") in ("CANELLA SOCIEDAD ANONIMA", "EMPRESA_DESCONOCIDA"):
        for f in facturas_individuales:
            otro = receptor_de_otro(texto_completo(f))
            if otro:
                f["receptor_otro"] = otro
                log.warning(f"  ⚠️ La factura {f.get('referencia')} no está a nombre de Canella: {otro}")

    # Exportar la lista individual para que el PDF la renderice fila por fila
    metadata["FacturasIndividuales"] = facturas_individuales

    # Asignar cada página a una OC para poder separar los documentos por OC.
    # Las páginas sin OC propia (anexos, continuaciones) toman la OC de la página anterior
    # del mismo PDF, o la de la siguiente si son las primeras.
    oc_global_final = metadata["OrdenCompra"] if metadata["OrdenCompra"] != "OC_DESCONOCIDA" else None
    for pdf_path in pdf_paths:
        del_pdf = [p for p in paginas if p["pdf"] == pdf_path]
        anterior = None
        for i, p in enumerate(del_pdf):
            if p["oc"]:
                anterior = p["oc"]
            else:
                siguiente = next((x["oc"] for x in del_pdf[i:] if x["oc"]), None)
                p["oc"] = anterior or siguiente or oc_global_final
    paginas_por_oc = {}
    for p in paginas:
        paginas_por_oc.setdefault(p["oc"], []).append(
            {"pdf": p["pdf"], "idx": p["idx"], "tipo": p["tipo"], "ref": p["ref"]})
    metadata["PaginasPorOC"] = paginas_por_oc

    # Las condiciones de pago (fecha de cheque) NO se leen con OCR: salen de la OC en SAP (datos_ocs_sap)

    log.info("Metadata extraída: %s", dict(metadata, FacturasIndividuales=[
        {k: v for k, v in f.items() if k not in ("texto", "texto_continuacion", "texto_hoja_siguiente")}
        for f in metadata.get("FacturasIndividuales", [])]))
    
    # =========================================================================
    # Paso final: Renombrar los archivos originales según su contenido.
    # Un PDF "COMBINED" se renombra como la OC (es el documento fuente principal).
    # =========================================================================
    final_mapping = {}
    fac_counter = 1
    for path, doc_type in file_mapping.items():
        if doc_type in ("OC_TYPE", "COMBINED"):
            if metadata.get("OrdenCompra") != "OC_DESCONOCIDA":
                final_mapping[path] = f"OC-{metadata['OrdenCompra']}.pdf"
            else:
                final_mapping[path] = os.path.basename(path)
        elif doc_type == "FAC_TYPE":
            texto_este_pdf = textos_por_pdf.get(path, "")
            match_ref_local = re.search(
                r'(?:No\.|Factura Electr.?nica|Factura\s+No\.?|N[uú]mero\s+de\s+Factura|Factura\s*#|N[oº]\.?|N[uú]mero:?)[\s:]*([0-9]{5,20})',
                texto_este_pdf, re.IGNORECASE
            )
            if not match_ref_local:
                match_ref_local = re.search(r'\b([0-9]{10})\b', texto_este_pdf)

            if match_ref_local:
                final_mapping[path] = f"FAC-{match_ref_local.group(1)}.pdf"
            else:
                final_mapping[path] = f"FAC-Desconocida_{fac_counter}.pdf"
                fac_counter += 1
        else:
            final_mapping[path] = os.path.basename(path)

    metadata["file_mapping"] = final_mapping
    metadata["PaginasIlegibles"] = paginas_ilegibles
    metadata["FacturasSinNumero"] = facturas_sin_numero
    return metadata
