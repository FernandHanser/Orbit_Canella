"""Reglas puras del paquete: nombres de archivo, selección de páginas, plantilla y correo.

Formato real de Caja (correos de ejemplo en contexto/): asunto
``<ASEGURADORA>//Serie: <serie> Número: <número>//CANELLA`` y cuerpo "Adjunto documentos y factura
Serie: … Número: …". Los adjuntos se nombraban ``DOC <llamada>.pdf`` y ``FAC <llamada>-<aseguradora>.pdf``;
ahora el paquete se llama ``<llamada>_<aseguradora>_<AAAA-MM-DD>.pdf`` (decisión del 28/09/2026).
"""
from __future__ import annotations

import html
import json
import re
from dataclasses import dataclass
from datetime import date
from email.message import EmailMessage
from email.utils import formatdate, getaddresses, make_msgid, parseaddr
from typing import Mapping, Sequence

VARIABLES = ("aseguradora", "serie", "numero", "reclamo", "poliza", "llamada", "orden")
_VARIABLE = re.compile(r"\{(" + "|".join(VARIABLES) + r")\}")
_INVALIDOS_ARCHIVO = re.compile(r'[\\/:*?"<>|\x00-\x1f]')


@dataclass(frozen=True)
class Adjunto:
    nombre: str
    contenido: bytes


def _limpio(texto: str) -> str:
    return " ".join(_INVALIDOS_ARCHIVO.sub("", texto).split()).strip(" .")


def nombre_paquete(call_id: int, aseguradora: str, fecha: date) -> str:
    """``51595_ASEGURADORA LA CEIBA, S. A._2026-09-28.pdf`` (sin caracteres inválidos en Windows)."""
    return f"{call_id}_{_limpio(aseguradora) or 'SIN ASEGURADORA'}_{fecha.isoformat()}.pdf"


def nombre_factura(call_id: int, aseguradora: str) -> str:
    """La factura que Caja sube aparte (no viene de páginas de SAP): ``FAC 51595-ASEGURADORA LA
    CEIBA, S. A.pdf``. Distinto de ``nombre_documento_separado`` para no confundir el archivo que
    subió Caja con uno armado de páginas del expediente."""
    return f"FAC {call_id}-{_limpio(aseguradora) or 'SIN ASEGURADORA'}.pdf"


def nombre_documento_separado(call_id: int, aseguradora: str, documento: str) -> str:
    """Un documento del checklist marcado «archivo aparte», armado con sus páginas del expediente:
    ``Detalle de reparación 51595-ASEGURADORA LA CEIBA, S. A.pdf``. El nombre del documento va
    primero para que se identifique de un vistazo entre varios adjuntos."""
    return f"{_limpio(documento) or 'Documento'} {call_id}-{_limpio(aseguradora) or 'SIN ASEGURADORA'}.pdf"


def ruta_accesible(ruta: str, servidor: str) -> str:
    r"""Cambia el servidor de una ruta UNC: ``\\Srv-sapcanella\x\a.pdf`` → ``\\10.0.0.5\x\a.pdf``.
    Sin ``servidor``, o si la ruta no es UNC, la deja igual."""
    if not servidor or not ruta.startswith("\\\\"):
        return ruta
    resto = ruta[2:].split("\\", 1)
    return "\\\\" + servidor + ("\\" + resto[1] if len(resto) > 1 else "")


def es_factura(nombre: str) -> bool:
    """El documento «Factura original» del checklist lo cumple la factura que sube Caja."""
    return "factura original" in " ".join((nombre or "").lower().split())


def es_dpi(nombre: str) -> bool:
    """El DPI a color de la llamada: un segundo anexo en SAP (``ATC1``, misma carpeta), siempre PDF
    y con el nombre empezando en «DPI» (confirmado en ``ATC1`` real: no reemplaza el expediente,
    es un documento aparte que se combina con él, ver ``mapa_paginas``)."""
    return (nombre or "").strip().upper().startswith("DPI")


def mapa_paginas(bloques: Sequence[tuple[int, int]]) -> dict[int, tuple[int, int]]:
    """Expediente combinado de la llamada: numera en un solo consecutivo las páginas de varios
    anexos (``bloques``: línea de SAP → cantidad de páginas, en el orden en que se combinan — el
    expediente antes que el DPI). Resultado: {página combinada: (línea, página dentro de ese
    anexo)}; con esto el cajero elige páginas de todos los anexos como si fueran un solo documento,
    y al armar el paquete cada página se copia de su archivo de origen."""
    mapa: dict[int, tuple[int, int]] = {}
    n = 0
    for linea, cantidad in bloques:
        for local in range(1, cantidad + 1):
            n += 1
            mapa[n] = (linea, local)
    return mapa


def paginas_por_linea(paginas: Sequence[int], mapa: Mapping[int, tuple[int, int]]) -> dict[int, list[int]]:
    """De las páginas combinadas elegidas, cuáles le tocan a cada línea de anexo (su página dentro
    de ese anexo, en el mismo orden): para armar el PDF final tomando cada hoja de su archivo de
    origen (expediente, DPI...)."""
    resultado: dict[int, list[int]] = {}
    for pagina in paginas:
        linea, local = mapa[pagina]
        resultado.setdefault(linea, []).append(local)
    return resultado


def evaluar_checklist(documentos: Sequence[Mapping], asignaciones: Mapping[int, int], paginas: Sequence[int],
                      con_factura: bool) -> list[dict]:
    """Estado de cada documento con las páginas marcadas que lo contienen.

    ``documentos``: ``{"id", "nombre", "obligatorio"}``; ``asignaciones``: página → ids de documento
    (una página puede contener varios; también se acepta un solo id). Solo cuentan las páginas que
    van en el paquete."""
    elegidas = set(paginas)
    resultado = []
    for doc in documentos:
        suyas = sorted(p for p, d in asignaciones.items()
                       if p in elegidas and doc["id"] in (d if isinstance(d, (list, tuple, set)) else (d,)))
        factura = es_factura(doc["nombre"]) and con_factura
        resultado.append({
            "documento": doc["nombre"], "obligatorio": bool(doc["obligatorio"]),
            "paginas": rangos(suyas), "factura": factura, "presente": bool(suyas) or factura,
        })
    return resultado


def separar_por_documento(
    paginas: Sequence[int], asignaciones: Mapping[int, int], aparte: Mapping[int, str],
) -> tuple[list[int], dict[int, list[int]]]:
    """De las páginas elegidas, cuáles van al PDF principal y cuáles al archivo propio de cada
    documento marcado «aparte» (``aparte``: id de documento → su nombre, solo los que sí van
    aparte). Una página sin documento asignado, o con alguno que **no** va aparte, entra también
    al principal: una página puede repetirse en más de un archivo (son copias de sus páginas, no
    un recorte exclusivo; así una hoja con DPI y tarjeta puede ir completa en ambos documentos)."""
    principal: list[int] = []
    por_documento: dict[int, list[int]] = {}
    for pagina in paginas:
        ids = asignaciones.get(pagina, ())
        ids = ids if isinstance(ids, (list, tuple, set)) else (ids,)
        propios_aparte = [i for i in ids if i in aparte]
        if not ids or len(propios_aparte) < len(ids):
            principal.append(pagina)
        for doc_id in propios_aparte:
            por_documento.setdefault(doc_id, []).append(pagina)
    return principal, por_documento


LARGO_VALOR_SELLO = 60
# Más de 12 renglones ya no caben legibles en la zona de Descripción de la factura.
MAXIMO_CAMPOS_SELLO = 12
LARGO_CAMPO_SELLO = 40


def definicion_sello_valida(texto: str) -> tuple[tuple[str, ...], int] | None:
    """``(campos, columnas)`` del sello que el visor tenía al abrirse, o ``None``. Llega del
    navegador: se revisa con los mismos límites que la configuración."""
    try:
        dato = json.loads(texto or "")
    except ValueError:
        return None
    if not isinstance(dato, dict) or dato.get("columnas") not in (1, 2):
        return None
    campos = dato.get("campos")
    if not isinstance(campos, list) or not 1 <= len(campos) <= MAXIMO_CAMPOS_SELLO:
        return None
    if not all(isinstance(c, str) and c.strip() and len(c) <= LARGO_CAMPO_SELLO for c in campos):
        return None
    return tuple(" ".join(c.split()) for c in campos), dato["columnas"]


def sello_valido(texto: str, campos: int) -> tuple[float, float, list[str]] | None:
    """``(x, y, valores)`` de un sello que llega del formulario, o ``None`` si no se puede usar.
    Viene del navegador: se revisa todo, como cualquier otro campo."""
    try:
        dato = json.loads(texto or "")
    except ValueError:
        return None
    if not isinstance(dato, dict):
        return None
    x, y, valores = dato.get("x"), dato.get("y"), dato.get("valores")
    if not all(isinstance(v, (int, float)) and not isinstance(v, bool) and 0 <= v <= 1 for v in (x, y)):
        return None
    if not isinstance(valores, list) or len(valores) != campos or not all(isinstance(v, str) for v in valores):
        return None
    valores = [" ".join(v.split()) for v in valores]
    if any(len(v) > LARGO_VALOR_SELLO for v in valores):
        return None
    return float(x), float(y), valores


def _ids(asignacion) -> tuple:
    return tuple(asignacion) if isinstance(asignacion, (list, tuple, set)) else (asignacion,)


def sellos_por_pagina(pedidos: Mapping[int, object], asignaciones: Mapping[int, object], paginas: Sequence[int],
                      con_sello: set[int]) -> tuple[dict[int, object], list[int]]:
    """De los sellos pedidos (página → sello), los que se pueden poner: la página va en el paquete
    y tiene algún documento que lleva sello. Una página con dos de esos documentos lleva un solo
    sello, porque es una sola hoja. Devuelve también las páginas cuyo sello se ignoró."""
    elegidas = set(paginas)
    validos, ignorados = {}, []
    for pagina, sello in sorted(pedidos.items()):
        if pagina in elegidas and con_sello.intersection(_ids(asignaciones.get(pagina, ()))):
            validos[pagina] = sello
        else:
            ignorados.append(pagina)
    return validos, ignorados


def documentos_sin_sello(documentos: Sequence[Mapping], asignaciones: Mapping[int, object], paginas: Sequence[int],
                         selladas: set[int], factura_sellada: bool = False) -> list[str]:
    """Documentos que llevan sello, tienen páginas en el paquete y ninguna sellada (RF-12: se
    advierte, no se impide)."""
    elegidas = set(paginas)
    resultado = []
    for doc in documentos:
        if not doc.get("lleva_sello"):
            continue
        suyas = {p for p, a in asignaciones.items() if p in elegidas and doc["id"] in _ids(a)}
        if suyas and not suyas & selladas and not (factura_sellada and es_factura(doc["nombre"])):
            resultado.append(doc["nombre"])
    return resultado


def faltantes(checklist: Sequence[Mapping]) -> list[str]:
    return [d["documento"] for d in checklist if d["obligatorio"] and not d["presente"]]


def rangos(paginas: Sequence[int]) -> str:
    """``[1, 2, 3, 7, 9, 10]`` → ``"1-3, 7, 9-10"`` (para el registro y la pantalla)."""
    partes, ordenadas = [], sorted(set(paginas))
    i = 0
    while i < len(ordenadas):
        j = i
        while j + 1 < len(ordenadas) and ordenadas[j + 1] == ordenadas[j] + 1:
            j += 1
        partes.append(str(ordenadas[i]) if i == j else f"{ordenadas[i]}-{ordenadas[j]}")
        i = j + 1
    return ", ".join(partes)


def paginas_elegidas(valores: Sequence[str], total: int) -> list[int]:
    """Páginas marcadas en el formulario, sin repetir, dentro de 1..total y en orden."""
    elegidas = set()
    for valor in valores:
        if str(valor).isdigit() and 1 <= int(valor) <= total:
            elegidas.add(int(valor))
    return sorted(elegidas)


def aplicar_plantilla(plantilla: str, datos: Mapping[str, str]) -> str:
    """Reemplaza solo ``{aseguradora}``, ``{serie}``… (sin ``str.format``: nada de atributos)."""
    return _VARIABLE.sub(lambda m: str(datos.get(m.group(1), "")), plantilla or "")


def direcciones(texto: str) -> list[str]:
    """Correos de una lista separada por ``;`` o ``,`` (acepta ``Nombre <correo>``)."""
    return [correo.strip() for _, correo in getaddresses([(texto or "").replace(";", ",")]) if "@" in correo]


def correo_invalido(texto: str) -> str | None:
    """La primera dirección mal escrita de la lista, o ``None`` si todas son válidas.

    Se revisa cada elemento: ``getaddresses`` descarta en silencio lo que no entiende."""
    for elemento in re.split(r"[;,]", texto or ""):
        elemento = elemento.strip()
        if not elemento:
            continue
        _, correo = parseaddr(elemento)
        if not re.fullmatch(r"[^@\s<>]+@[^@\s<>]+\.[^@\s<>]+", correo or ""):
            return elemento
    return None


# --------------------------------------------------------------------------- firma

@dataclass(frozen=True)
class DatosFirma:
    nombre: str
    puesto: str
    movil: str
    pbx: str
    extension: str
    correo: str
    direccion: str


@dataclass(frozen=True)
class FirmaCorreo:
    """Firma lista para el correo; ``logo`` vacío = solo texto."""
    datos: DatosFirma
    logo: bytes | None
    tipo_logo: str | None


def _telefono(pbx: str, extension: str) -> str:
    texto = f"PBX: {pbx}"
    return f"{texto} ext. {extension}" if extension else texto


def firma_texto(firma: DatosFirma) -> str:
    """Para los programas que no muestran HTML. Un dato vacío no deja su rótulo suelto."""
    lineas = [firma.nombre, firma.puesto]
    if firma.movil:
        lineas.append(f"Móvil: {firma.movil}")
    if firma.pbx:
        lineas.append(_telefono(firma.pbx, firma.extension))
    lineas += [firma.correo, firma.direccion]
    return "\n".join(linea for linea in lineas if linea)


def _enlace_telefono(numero: str, extension: str = "") -> str:
    # Guatemala por defecto: el número local no trae código de país. La coma es la pausa de marcado
    # que los teléfonos usan para la extensión.
    digitos = re.sub(r"\D", "", numero)
    if digitos and not numero.strip().startswith("+") and len(digitos) == 8:
        digitos = "502" + digitos
    destino = f"+{digitos}" if digitos else ""
    return f"tel:{destino},{extension}" if extension and destino else f"tel:{destino}"


_FUENTE = "font-family:'Segoe UI',Arial,sans-serif;color:#333333;"


def firma_html(firma: DatosFirma, logo_src: str | None, editable: bool = False) -> str:
    """Tabla con estilos en línea: Outlook y Gmail ignoran las hojas de estilo del correo. El texto
    va escapado: lo escribe cada persona y no debe poder inyectar HTML en el correo.

    ``editable`` marca cada dato con ``data-firma`` y deja las filas opcionales ocultas en vez de
    omitirlas: la vista previa de «Mi firma» las actualiza al escribir sin repetir este diseño."""
    e = html.escape

    def marca(campo: str) -> str:
        return f' data-firma="{campo}"' if editable else ""

    def fila(campo: str, contenido: str, visible: bool) -> str:
        if not visible and not editable:
            return ""
        oculto = "" if visible else " hidden"
        return f'<div{marca("fila-" + campo)}{oculto}>{contenido}</div>'

    enlace = "color:#333333;text-decoration:none;"
    filas = [
        f'<div{marca("nombre")} style="font-size:15px;font-weight:bold;color:#1d1d1b;">{e(firma.nombre)}</div>',
        f'<div{marca("puesto")} style="font-size:12px;font-weight:bold;text-transform:uppercase;letter-spacing:.5px;'
        f'margin-bottom:6px;">{e(firma.puesto)}</div>',
        fila("movil", f'Móvil: <a{marca("movil")} href="{e(_enlace_telefono(firma.movil))}" style="{enlace}">'
                      f'{e(firma.movil)}</a>', bool(firma.movil)),
        fila("telefono", f'<a{marca("telefono")} href="{e(_enlace_telefono(firma.pbx, firma.extension))}" '
                         f'style="{enlace}">{e(_telefono(firma.pbx, firma.extension))}</a>', bool(firma.pbx)),
        f'<div><a{marca("correo")} href="mailto:{e(firma.correo)}" style="color:#0b5cad;">{e(firma.correo)}</a></div>',
        f'<div{marca("direccion")}>{e(firma.direccion)}</div>',
    ]
    texto = "".join(filas)
    celda_logo = (f'<td style="padding-left:16px;vertical-align:middle;">'
                  f'<img src="{e(logo_src)}" width="260" alt="Canella" style="display:block;border:0;"></td>'
                  if logo_src else "")
    borde = "border-right:2px solid #1d1d1b;" if logo_src else ""
    return (f'<table cellpadding="0" cellspacing="0" border="0" style="{_FUENTE}font-size:13px;'
            f'line-height:1.45;margin-top:16px;"><tr>'
            f'<td style="padding-right:16px;vertical-align:middle;{borde}">{texto}</td>{celda_logo}</tr></table>')


def cuerpo_html(cuerpo: str) -> str:
    """El cuerpo que escribe Caja es texto: se escapa y se conservan saltos y sangría."""
    lineas = []
    for linea in cuerpo.split("\n"):
        sangria = len(linea) - len(linea.lstrip(" "))
        lineas.append("&nbsp;" * sangria + html.escape(linea.lstrip(" ")))
    return "<br>\n".join(lineas)


def _mensaje(para: str, cc: str, asunto: str, cuerpo: str, adjuntos: Sequence[Adjunto],
             firma: FirmaCorreo | None = None) -> EmailMessage:
    mensaje = EmailMessage()
    mensaje["To"] = ", ".join(direcciones(para))
    if direcciones(cc):
        mensaje["Cc"] = ", ".join(direcciones(cc))
    mensaje["Subject"] = asunto
    if firma is None:
        mensaje.set_content(cuerpo)
    else:
        mensaje.set_content(f"{cuerpo}\n\n--\n{firma_texto(firma.datos)}")
        cid = make_msgid(domain="orbit.canella") if firma.logo else None
        mensaje.add_alternative(
            f'<html><body style="{_FUENTE}font-size:14px;">{cuerpo_html(cuerpo)}'
            f'{firma_html(firma.datos, f"cid:{cid[1:-1]}" if cid else None)}</body></html>', subtype="html")
        if firma.logo:
            maintype, _, subtype = (firma.tipo_logo or "image/png").partition("/")
            mensaje.get_payload()[1].add_related(firma.logo, maintype=maintype, subtype=subtype, cid=cid,
                                                 disposition="inline", filename=f"logo.{subtype}")
    for adjunto in adjuntos:
        mensaje.add_attachment(adjunto.contenido, maintype="application", subtype="pdf", filename=adjunto.nombre)
    return mensaje


def correo_eml(para: str, cc: str, asunto: str, cuerpo: str, adjuntos: Sequence[Adjunto],
               firma: FirmaCorreo | None = None) -> bytes:
    """Borrador ``.eml``: Outlook lo abre como correo nuevo (``X-Unsent: 1``) desde la cuenta de
    quien lo abre, para revisarlo y enviarlo desde ahí (alternativa al envío desde el hub)."""
    mensaje = _mensaje(para, cc, asunto, cuerpo, adjuntos, firma)
    mensaje["X-Unsent"] = "1"
    return bytes(mensaje)


def correo_saliente(remitente: str, para: str, cc: str, asunto: str, cuerpo: str,
                    adjuntos: Sequence[Adjunto], responder_a: str | None = None,
                    firma: FirmaCorreo | None = None) -> EmailMessage:
    """El mismo correo, listo para enviarlo desde el buzón del hub. Las respuestas van a quien
    lo envió (``Reply-To``), no al buzón del robot."""
    mensaje = _mensaje(para, cc, asunto, cuerpo, adjuntos, firma)
    mensaje["From"] = remitente
    if responder_a:
        mensaje["Reply-To"] = responder_a
    mensaje["Date"] = formatdate(localtime=True)
    mensaje["Message-ID"] = make_msgid(domain=remitente.rpartition("@")[2].strip("> ") or None)
    return mensaje
