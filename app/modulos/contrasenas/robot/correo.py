"""Proceso de cada correo del buzón de Tesorería: adjuntos, OCR, datos de SAP y STOD, conciliación por OC,
carpetas de los trámites, solicitudes y su contraseña propuesta.

Copia de ``email_service.py`` del prototipo. Diferencias, por las reglas de las tareas del hub:

* corre como la tarea ``revisar_buzon`` (Programador de tareas) y no confirma nada a mitad: cada correo va en su
  propio punto de guardado y todo se confirma al terminar la corrida;
* cada correo se reserva en ``CONTRASENAS_CORREOS_PROCESADOS`` antes de procesarlo, así no lo toman dos robots;
  también los que no traen PDF (el prototipo los recordaba en memoria, y aquí cada corrida es un proceso nuevo);
* cada corrida procesa hasta ``lote`` trámites para que la transacción sea corta (los correos sin PDF solo se anotan);
* la revisión de la forma de pago es su propia tarea (``revisar_forma_pago``).
"""
import base64
import hashlib
import json
import os
import re
import shutil
import tempfile
from datetime import datetime, timedelta, timezone

from sqlalchemy import or_
from sqlalchemy.exc import IntegrityError

from app.core.logs import get_logger
from app.extensions import db

from .. import reglas
from ..configuracion import ConfiguracionAvisos, ConfiguracionRobot
from ..documentos import ubicar_carpeta
from ..models import Autorizador, CorreoProcesado, FacturaAcumulada, PersonaExcluida, ProveedorTercero, Solicitud
from .ocr import extract_metadata_from_documents

log = get_logger("contrasenas")

# Extensiones de adjuntos que aceptamos para procesamiento. Las imágenes (firmas, logos del
# correo) nunca se procesan, ni se guardan en las carpetas, ni se muestran en el panel.
EXTENSIONES_VALIDAS = {'.pdf', '.xml'}
# En la carpeta de cada contraseña: OC y tipo de cada hoja, para compaginar al imprimir
ARCHIVO_HOJAS_OC = '_paginas_oc.json'
EXTENSIONES_IMAGEN = {'.jpg', '.jpeg', '.png', '.gif', '.bmp', '.tif', '.tiff', '.webp', '.heic', '.svg'}

# Configuración de la corrida en curso: la fija la tarea con ``configurar``
_config = ConfiguracionRobot(carpeta="")
_avisos = ConfiguracionAvisos()


def configurar(config: ConfiguracionRobot, avisos: ConfiguracionAvisos) -> None:
    global _config, _avisos
    _config, _avisos = config, avisos


def _ahora_utc() -> datetime:
    return datetime.now(timezone.utc).replace(tzinfo=None)


def _ahora_local() -> datetime:
    return reglas.a_hora_local(_ahora_utc())


def es_imagen(nombre):
    return os.path.splitext(str(nombre or ''))[1].lower() in EXTENSIONES_IMAGEN


def _marcar_leido(buzon, msg_id: str) -> bool:
    """Marca el correo como leído, solo si CORREO_MARCAR_LEIDOS está activo (por defecto no se marca)."""
    if not _config.marcar_leidos:
        return False
    return buzon.marcar_leido(msg_id)

_aviso_sin_carpeta = False


def mover_correos_generados(buzon):
    """Mueve a la carpeta de contraseñas generadas los correos cuya contraseña ya se generó en STOD.
    Un correo con varias OC (varios registros) se mueve cuando ninguno de sus registros sigue en trámite."""
    global _aviso_sin_carpeta
    pendientes = Solicitud.query.filter(Solicitud.estado_contrasena == "GENERADA", Solicitud.correo_movido.is_(None)).all()
    correos = {r.msg_id.split("#")[0] for r in pendientes}
    movidos = 0
    if not correos:
        return movidos
    destino = buzon.carpeta(_config.carpeta_generados)
    if not destino:
        if not _aviso_sin_carpeta:
            log.warning(f"⚠️ No existe la carpeta '{_config.carpeta_generados}' en el buzón: créela en Outlook "
                        "(junto a la Bandeja de entrada o dentro de ella) para que se muevan los correos generados.")
            _aviso_sin_carpeta = True
        return movidos
    for correo_id in correos:
        registros = Solicitud.query.filter(or_(Solicitud.msg_id == correo_id,
                                               Solicitud.msg_id.startswith(correo_id + "#", autoescape=True))).all()
        if any(r.estado_contrasena in reglas.ESTADOS_EN_TRAMITE for r in registros):
            continue   # otra contraseña del mismo correo todavía no se termina
        try:
            movido = buzon.mover(correo_id, destino)
        except Exception as e:
            log.error(f"❌ No se pudo mover el correo '{registros[0].asunto}': {e}")
            continue
        # Si ya no está (alguien lo movió o borró) no se vuelve a intentar
        marca = ("Movido " if movido else "No encontrado ") + _ahora_local().strftime("%Y-%m-%d %H:%M")
        for reg in registros:
            reg.correo_movido = marca
        db.session.flush()
        if movido:
            movidos += 1
            log.info(f"📁 Correo '{registros[0].asunto}' movido a '{_config.carpeta_generados}'.")
    return movidos


_MESES = ("Enero", "Febrero", "Marzo", "Abril", "Mayo", "Junio", "Julio", "Agosto", "Septiembre", "Octubre",
          "Noviembre", "Diciembre")


def _fecha_recibido(msg) -> datetime:
    try:
        return datetime.fromisoformat(msg.get("receivedDateTime")[:19])
    except Exception:
        return _ahora_utc()

def _ya_procesado(msg) -> bool:
    """True si el robot ya leyó este correo antes (por su ID en el buzón o por su Message-ID, que no cambia
    aunque el correo se mueva de carpeta)."""
    condiciones = [CorreoProcesado.msg_id == msg["id"]]
    if msg.get("internetMessageId"):
        condiciones.append(CorreoProcesado.internet_message_id == msg["internetMessageId"])
    return CorreoProcesado.query.filter(or_(*condiciones)).first() is not None


def _reservar(msg) -> bool:
    """Anota el correo en CONTRASENAS_CORREOS_PROCESADOS antes de procesarlo. ``msg_id`` es único: si otro robot ya
    lo anotó (o lo está procesando), la inserción falla y el correo se omite. Si el proceso del correo falla, su
    punto de guardado deshace la reserva y se vuelve a intentar en la siguiente corrida."""
    try:
        with db.session.begin_nested():
            db.session.add(CorreoProcesado(
                msg_id=msg["id"], internet_message_id=msg.get("internetMessageId"),
                remitente=msg.get("from", {}).get("emailAddress", {}).get("address"),
                asunto=(msg.get("subject") or "")[:255], fecha_recibido=_fecha_recibido(msg),
                fecha_procesado=_ahora_local()))
            db.session.flush()
        return True
    except IntegrityError:
        return False


def _tamano_aceptable(adjunto) -> bool:
    """El PDF de una factura electrónica puede pesar menos de 10 KB (Restaurantes y Servicios, 7.6 KB, 23/12/2026):
    a un PDF solo se le pide que no esté vacío; uno que no sea OC ni factura ya se descarta por su contenido."""
    extension, tamano = os.path.splitext(adjunto.get("name", ""))[1].lower(), adjunto.get("size", 0)
    if extension == ".pdf":
        return tamano > 0
    return extension in EXTENSIONES_VALIDAS and tamano > 10000


def _ignorar_sin_pdf(msg_id, subject):
    """Un correo sin ningún PDF no es un trámite de contraseña: no se registra ni se rechaza (queda reservado para
    no volver a descargar sus adjuntos)."""
    log.info(f"📧 Ignorado: '{subject}' (no trae ningún PDF)")


_PIDE_CONTRASENA = re.compile(r"contrase|tr[aá]mite", re.IGNORECASE)
# Temas del buzón que traen una OC pero no son un trámite de contraseña (revisión de 30 días del buzón, 15/12/2026)
_OTRO_TEMA = re.compile(r"anticipo|cheque|transferencia|transf\.|comisi[oó]n|vi[aá]tico|dieta|reembolso|reintegro|"
                        r"devoluci[oó]n|dep[oó]sito|planilla|liquidaci[oó]n|fondo fijo|caja chica|estado de cuenta|"
                        r"renuncia|c[oó]digo (de )?proveedor|(creaci[oó]n|registro|alta|apertura) de(l)? proveedor",
                        re.IGNORECASE)
_MENCIONA_OC = re.compile(r"\boc(?=\b|\d)|\bpo\s*#?\s*\d|[oó]rden(es)? de compra", re.IGNORECASE)
# Asunto que pone el escáner de Contabilidad: OC y facturas en papel, a veces con una de las dos que el OCR no reconoce
_ESCANEO = re.compile(r"^\s*((re|rv|fw|fwd):\s*)*attached image", re.IGNORECASE)
_ANTICIPO = re.compile(r"anticipo", re.IGNORECASE)


def _es_anticipo_interno(remitente, asunto) -> bool:
    """Anticipo que manda alguien de Canella: trae OC y factura, pero se paga sin contraseña (Tesorería registra el
    anticipo en SAP). Tesorería, 21/12/2026: lgutierrez@ mandó un escaneo de anticipos y salieron 5 rechazadas
    (N.º 113 a 117). No se ignora por remitente porque también manda trámites normales; un proveedor que menciona un
    anticipo sí se procesa."""
    dominio = (remitente or "").rsplit("@", 1)[-1] if "@" in (remitente or "") else ""
    interno = _avisos.dominio_interno
    es_interno = bool(interno) and (dominio == interno or dominio.endswith("." + interno))
    return es_interno and bool(_ANTICIPO.search(asunto or ""))


def _es_de_otro_tramite(metadata, asunto) -> bool:
    """El buzón de Tesorería recibe también avisos de facturas electrónicas, cobros de servicios, anticipos, cheques,
    transferencias, viáticos, altas de proveedores y estados de cuenta. Un correo así no es un trámite de contraseña:
    no se rechaza, no va al panel y no se avisa a nadie (Tesorería, 13 y 15/12/2026).

    Es un trámite si trae OC y factura. Si le falta una de las dos, solo cuenta como trámite si el asunto pide una
    contraseña (para avisarle a quien la mandó qué faltó), si es un escaneo interno («Attached Image»: en noviembre
    hubo contraseñas de Maquipos cuya OC el OCR no reconoció) o si trae la OC y el asunto no es de otro tema. Una
    factura sin OC solo cuenta si el asunto nombra la OC («OC», «PO» u «orden de compra»); si no, es un aviso de
    factura electrónica o un cobro de servicio, que el robot no puede convertir en contraseña."""
    paginas = [p for ps in (metadata.get("PaginasPorOC") or {}).values() for p in ps]
    tiene_oc = (any(p.get("tipo") == "OC" for p in paginas)
                or metadata.get("OrdenCompra") not in (None, "", "OC_DESCONOCIDA"))
    tiene_factura = (any(p.get("tipo") == "FAC" for p in paginas) or bool(metadata.get("FacturasSinNumero"))
                     or metadata.get("FacturaReferencia") not in (None, "", "FACTURA_DESCONOCIDA"))
    asunto = asunto or ""
    if tiene_oc and tiene_factura or _PIDE_CONTRASENA.search(asunto):
        return False
    if (tiene_oc or tiene_factura) and _ESCANEO.search(asunto):
        return False
    if _OTRO_TEMA.search(asunto):
        return True
    if tiene_oc:
        return False
    return not (tiene_factura and _MENCIONA_OC.search(asunto))

def _conciliar_una_oc(metadata, oc, facturas, total_oc, nombre_proveedor, simbolo, simular):
    """Concilia las facturas de UNA OC contra su total (ConciliadorLogico)."""
    from decimal import Decimal
    from .conciliador import ConciliadorLogico, DatosFacturaExtraidos
    datos = []
    for fac in facturas:
        try:
            monto_f = Decimal(str(fac.get("total", "0")).replace(",", ""))
        except Exception:
            monto_f = Decimal('0.0')
        datos.append(DatosFacturaExtraidos(
            nit_proveedor=metadata.get("NIT", "DEFAULT"),
            numero_factura=fac.get("referencia", ""),
            monto_total=monto_f,
            nombre_proveedor=nombre_proveedor,
            orden_compra=oc,
            autorizador=metadata.get("Autorizador", "Desconocido"),
            empresa_destino=metadata.get("Empresa", "Desconocido")
        ))
    return ConciliadorLogico.procesar_lote_facturas(
        datos_facturas=datos,
        monto_esperado_oc=Decimal(str(total_oc)),
        orden_compra_global=oc,
        simbolo_moneda=simbolo,
        simular=simular,
        acumulado_externo=(metadata.get("EnStodPorOC") or {}).get(oc, Decimal('0.00'))
    )


def _en_stod_por_oc(metadata, facturas_individuales, stod_db):
    """{oc: monto} de las facturas de cada OC que ya están en contraseñas vigentes de STOD del mismo proveedor y que
    el robot no registró (hechas a mano en Tesorería, p. ej. antes del pase). Sin ellas una entrega parcial salía
    «faltan …» por lo ya tramitado (Cofiño #7860, rechazada N.º 34 del 17/12). No cuenta las facturas de este correo
    (las vigila _ocs_con_contrasena) ni las que el robot ya registró. Solo SELECT; si STOD no responde, {}."""
    from decimal import Decimal
    ocs = [str(oc) for oc in (metadata.get("OCTotales") or {})]
    if not ocs:
        return {}
    try:
        filas = stod_db.contrasenas_de_ocs(ocs)
    except Exception as e:
        log.warning(f"No se pudieron consultar en STOD las contraseñas de las OC: {e}")
        return {}

    def solo_nit(nit):
        return re.sub(r"[^0-9K]", "", str(nit or "").upper())

    def misma(ref_stod, refs):
        return any(ref_stod == r or ref_stod.endswith("-" + r) for r in refs if r)
    del_correo = {str(f.get("referencia") or "").strip() for f in facturas_individuales}
    montos = {}
    for fila in filas:
        oc, ref = str(fila.get("OrdenCompra") or "").strip(), str(fila.get("Referencia") or "").strip()
        if oc not in ocs or solo_nit(fila.get("Proveedor")) != solo_nit(metadata.get("NIT")) or misma(ref, del_correo):
            continue
        registradas = {f.numero_factura for f in FacturaAcumulada.query.filter_by(orden_compra=oc).all()}
        if misma(ref, registradas):
            continue
        montos[oc] = montos.get(oc, Decimal('0.00')) + Decimal(str(fila.get("Total") or 0))
    if montos:
        log.info(f"  Ya en contraseñas de STOD (no registradas por el robot): "
                 f"{ {oc: f'{m:,.2f}' for oc, m in montos.items()} }")
    return montos


def _facturas_fuera_de_mes(facturas, fecha_correo):
    """Facturas emitidas antes del mes del correo (`fecha_correo`: 'aaaa-mm-dd', día de llegada en Guatemala)."""
    if not fecha_correo:
        return []
    mes = str(fecha_correo)[:7]
    return [f for f in facturas if f.get("fecha_emision") and str(f["fecha_emision"])[:7] < mes]


def _dia_mes_anio(fecha_iso):
    return "/".join(reversed(str(fecha_iso)[:10].split("-")))


def _nombre_del_mes(fecha_iso):
    return f"{_MESES[int(str(fecha_iso)[5:7]) - 1].lower()} de {str(fecha_iso)[:4]}"


def _conciliar_por_oc(metadata, facturas_individuales, nombre_proveedor, simbolo, simular=False):
    """
    Agrupa las facturas por su Orden de Compra y concilia cada grupo contra el total de SU OC.
    Devuelve {oc: {"facturas": [...], "total": total_oc, "resultado": ResultadoConciliacion}}.

    La OC de cada factura la decide ocr_service (número de OC en la factura, única OC de su
    mismo PDF, monto o campo "SEGUN OC"); si esa OC no viene adjunta se usa la OC global.
      SIN_TOTAL_OC -> la factura apunta a una OC sin total legible / no adjunta
      SIN_FACTURA  -> la OC vino adjunta pero no se identificó ninguna factura suya
      COMPLETO_ACEPTADO / PENDIENTE_COMPLEMENTO / SOBREMONTO / DUPLICADO -> ConciliadorLogico
    Con simular=True no registra nada (solo evalúa).
    """
    from decimal import Decimal
    from .conciliador import ResultadoConciliacion

    oc_totales = dict(metadata.get("OCTotales") or {})
    oc_global = metadata.get("OrdenCompra", "OC_DESCONOCIDA")
    if not oc_totales and metadata.get("OCTotal"):
        oc_totales = {oc_global: metadata["OCTotal"]}

    def oc_de(fac):
        oc = fac.get("orden_compra")
        if oc in oc_totales:
            return oc
        if oc_global in oc_totales:
            return oc_global
        if len(oc_totales) == 1:
            return next(iter(oc_totales))
        return oc or oc_global

    grupos = {}
    for fac in facturas_individuales:
        oc = oc_de(fac)
        grupos.setdefault(oc, []).append(dict(fac, orden_compra=oc))

    # Proveedores que están en la lista de "facturas de terceros" del panel (solo cambia el texto de la alerta)
    nit_oc = re.sub(r'[^0-9K]', '', str(metadata.get("NIT", "")).upper())
    en_lista_terceros = any(re.sub(r'[^0-9K]', '', p.nit.upper()) == nit_oc for p in ProveedorTercero.query.all())

    # OC con total 0 (según SAP o impreso en la OC): no se puede pagar, el grupo se rechaza como OC_EN_CERO
    en_cero = dict(metadata.get("OCsEnCero") or {})
    for oc, total in oc_totales.items():
        if oc not in en_cero and total is not None and _monto_cero(total):
            en_cero[oc] = {"abierta": None, "posibles": []}

    from .ocr import mencion_otra_empresa
    otra_empresa = metadata.get("OtraEmpresaPorOC") or {}
    gestion = metadata.get("GestionPropiaPorOC")
    if gestion is None:
        # SAP no respondió: se usa lo impreso en la OC
        gestion = {oc: {"area": a, "completa": True, "detalle": "según lo impreso en la OC"}
                   for oc, a in (metadata.get("GestionPropiaTextoPorOC") or {}).items()}

    def resultado_gestion_propia(oc):
        g = gestion[oc]
        return ResultadoConciliacion(
            "GESTION_PROPIA", Decimal('0'), Decimal('0'),
            f"La OC {oc} es de {g['area']}, que gestiona sus propias contraseñas.",
            detalle_interno=f"GESTIÓN PROPIA ({g['area']}): no la hace Tesorería; no se genera la contraseña "
                            f"ni se avisa al proveedor ({g['detalle']}).")

    # Gerente que no está en la cartera de Tesorería (panel de Autorizadores): ver _marcar_fuera_de_cartera
    fuera_cartera = metadata.get("FueraDeCarteraPorOC") or {}

    def resultado_fuera_de_cartera(oc):
        f = fuera_cartera[oc]
        return ResultadoConciliacion(
            "FUERA_DE_CARTERA", Decimal('0'), Decimal('0'),
            f"La OC {oc} es del gerente {f['gerente']}, que no está en la cartera de Tesorería.",
            detalle_interno=f"FUERA DE CARTERA: {f['gerente']} no está en Autorizadores; no se genera la contraseña "
                            f"ni se avisa al proveedor ({f['detalle']}).")

    cuenta_no_admitida = metadata.get("CuentaNoAdmitidaPorOC") or {}

    def resultado_cuenta_no_admitida(oc):
        cuentas = reglas.describir_cuentas(cuenta_no_admitida[oc])
        return ResultadoConciliacion(
            "CUENTA_NO_ADMITIDA", Decimal('0'), Decimal('0'),
            f"La OC {oc} tiene una cuenta contable {cuentas}, que Tesorería no tramita.",
            detalle_interno=f"CUENTA CONTABLE NO ADMITIDA ({cuentas}): Tesorería solo tramita cuentas que empiezan con "
                            "1, 2, 5 y 6; no se genera la contraseña ni se avisa al proveedor.")

    salida = {}
    for oc, facturas in grupos.items():
        # OC de un área que gestiona sus propias contraseñas: se rechaza sin aviso al proveedor
        if oc in gestion and gestion[oc]["completa"]:
            log.info(f"  OC {oc}: GESTION_PROPIA ({gestion[oc]['area']})")
            salida[oc] = {"facturas": facturas, "total": oc_totales.get(oc), "resultado": resultado_gestion_propia(oc)}
            continue
        if oc in fuera_cartera:
            log.info(f"  OC {oc}: FUERA_DE_CARTERA ({fuera_cartera[oc]['gerente']})")
            salida[oc] = {"facturas": facturas, "total": oc_totales.get(oc), "resultado": resultado_fuera_de_cartera(oc)}
            continue
        if oc in cuenta_no_admitida:
            log.info(f"  OC {oc}: CUENTA_NO_ADMITIDA ({cuenta_no_admitida[oc]})")
            salida[oc] = {"facturas": facturas, "total": oc_totales.get(oc), "resultado": resultado_cuenta_no_admitida(oc)}
            continue
        # La OC o una de sus facturas nombra a otra empresa del grupo (Mauto): no se genera la contraseña
        frase = otra_empresa.get(oc) or next((mencion_otra_empresa(f.get("texto")) for f in facturas
                                             if mencion_otra_empresa(f.get("texto"))), None)
        if frase:
            log.info(f"  OC {oc}: OTRA_EMPRESA_GRUPO ({frase})")
            salida[oc] = {"facturas": facturas, "total": oc_totales.get(oc), "resultado": ResultadoConciliacion(
                "OTRA_EMPRESA_GRUPO", Decimal('0'), Decimal('0'),
                f"La OC {oc} o su factura menciona a otra empresa del grupo (Mauto / Mantenimiento Automotriz).",
                detalle_interno=f"OTRA EMPRESA DEL GRUPO (Mauto): no se genera la contraseña. \"…{frase}…\"")}
            continue
        if oc in en_cero:
            resultado = _resultado_oc_en_cero(oc, en_cero[oc], simbolo)
            log.info(f"  OC {oc}: OC_EN_CERO")
            salida[oc] = {"facturas": facturas, "total": 0.0, "resultado": resultado}
            continue
        # Factura emitida por otro NIT: se rechaza y se avisa al proveedor (Tesorería, 21/12/2026; N.º 52 del 18/12:
        # OC de Josué Oropin con factura de KRAS, S.A.). Solo los proveedores de la lista «Facturas de terceros» la
        # pueden presentar: entra como aceptada y quien valida confirma que corresponde a la OC
        ajenas = [f for f in facturas if f.get("nit_emisor") == "NO_COINCIDE"]
        if ajenas and not en_lista_terceros:
            detalle = ", ".join(f"{f.get('referencia')} (NIT {f.get('nit_emisor_leido') or 'no leído'})" for f in ajenas)
            resultado = ResultadoConciliacion(
                "NIT_NO_COINCIDE", Decimal('0'), Decimal('0'),
                f"La(s) factura(s) {detalle} no fueron emitidas por el proveedor de la Orden de Compra {oc} "
                f"(NIT {metadata.get('NIT')}). Por favor envíe la factura emitida por el proveedor de la OC.")
            log.info(f"  OC {oc}: NIT_NO_COINCIDE ({detalle})")
            salida[oc] = {"facturas": facturas, "total": oc_totales.get(oc), "resultado": resultado}
            continue
        for f in ajenas:
            f["nit_emisor"] = "TERCERO"
            f["tercero_autorizado"] = True
        if ajenas:
            log.info(f"  OC {oc}: {len(ajenas)} factura(s) de terceros para el proveedor NIT {metadata.get('NIT')} (a validar)")
        # Solo se tramitan facturas emitidas en el mes en que llegó el correo, sea cual sea la cuenta contable de la OC
        # (Tesorería, 21/12/2026): la de un mes anterior se rechaza y se avisa al proveedor. Sin fecha legible no se
        # rechaza; la propuesta pide revisarla
        fuera_de_mes = _facturas_fuera_de_mes(facturas, metadata.get("FechaCorreo"))
        if fuera_de_mes:
            detalle = ", ".join(f"{f.get('referencia')} (emitida el {_dia_mes_anio(f['fecha_emision'])})"
                                for f in fuera_de_mes)
            mes = _nombre_del_mes(metadata["FechaCorreo"])
            resultado = ResultadoConciliacion(
                "FACTURA_FUERA_DE_MES", Decimal('0'), Decimal('0'),
                f"La(s) factura(s) {detalle} no son del mes vigente. Solo se gestiona la contraseña de pago de facturas "
                f"emitidas en el mes en curso ({mes}).",
                detalle_interno=f"FACTURA FUERA DE MES: {detalle}; el correo llegó en {mes}. No se genera la "
                                "contraseña y se avisa al proveedor.")
            log.info(f"  OC {oc}: FACTURA_FUERA_DE_MES ({detalle})")
            salida[oc] = {"facturas": facturas, "total": oc_totales.get(oc), "resultado": resultado}
            continue
        if oc not in oc_totales:
            resultado = ResultadoConciliacion(
                "SIN_TOTAL_OC", Decimal('0'), Decimal('0'),
                f"No se encontró el TOTAL de la OC {oc} (no adjunta o ilegible)."
            )
        else:
            resultado = _conciliar_una_oc(metadata, oc, facturas, oc_totales[oc], nombre_proveedor, simbolo, simular)
        log.info(f"  OC {oc}: {resultado.estado} | Acumulado {resultado.monto_acumulado} | Pendiente {resultado.monto_pendiente}")
        salida[oc] = {"facturas": facturas, "total": oc_totales.get(oc), "resultado": resultado}

    # OCs adjuntas a las que no se les encontró ninguna factura
    for oc in oc_totales:
        if oc not in salida and oc in gestion and gestion[oc]["completa"]:
            salida[oc] = {"facturas": [], "total": oc_totales[oc], "resultado": resultado_gestion_propia(oc)}
        elif oc not in salida and oc in fuera_cartera:
            salida[oc] = {"facturas": [], "total": oc_totales[oc], "resultado": resultado_fuera_de_cartera(oc)}
        elif oc not in salida and oc in otra_empresa:
            salida[oc] = {"facturas": [], "total": oc_totales[oc], "resultado": ResultadoConciliacion(
                "OTRA_EMPRESA_GRUPO", Decimal('0'), Decimal('0'),
                f"La OC {oc} menciona a otra empresa del grupo (Mauto / Mantenimiento Automotriz).",
                detalle_interno=f"OTRA EMPRESA DEL GRUPO (Mauto): no se genera la contraseña. \"…{otra_empresa[oc]}…\"")}
        elif oc not in salida and oc in en_cero:
            salida[oc] = {"facturas": [], "total": 0.0, "resultado": _resultado_oc_en_cero(oc, en_cero[oc], simbolo)}
        elif oc not in salida:
            log.info(f"  OC {oc}: SIN_FACTURA (no se identificó su factura)")
            salida[oc] = {"facturas": [], "total": oc_totales[oc], "resultado": ResultadoConciliacion(
                "SIN_FACTURA", Decimal('0'), Decimal(str(oc_totales[oc])),
                f"No se identificó la factura de la OC {oc}.")}
    return salida

def _monto_cero(valor):
    try:
        return abs(float(str(valor).replace(",", ""))) < 0.005
    except ValueError:
        return False


def _resultado_oc_en_cero(oc, info, simbolo):
    """Rechazo de una OC con total 0. El mensaje al proveedor le pide la OC correcta; la posible OC correcta
    (misma fecha, proveedor y comentario en SAP) va solo en detalle_interno, para quien valida en el panel."""
    from decimal import Decimal
    from .conciliador import ResultadoConciliacion
    cerrada = " (cerrada)" if info.get("abierta") is False else ""
    posibles = info.get("posibles") or []
    pista = ""
    if posibles:
        pista = " Posible OC correcta: " + ", ".join(
            f"{p['oc']} ({'Q' if p.get('moneda', '').upper() in ('GTQ', 'QTZ', 'Q', '') else '$'}{p['total']:,.2f}, abierta)"
            for p in posibles) + "."
    return ResultadoConciliacion(
        "OC_EN_CERO", Decimal('0'), Decimal('0'),
        f"La Orden de Compra {oc} tiene total {simbolo}0.00, por lo que no se puede generar la contraseña con ella. "
        f"Por favor reenvíe el correo con la Orden de Compra correcta de su factura.",
        detalle_interno=f"OC EN CERO: la OC {oc} tiene total {simbolo}0.00 en SAP{cerrada}.{pista}")


def _rechazar_si_ya_pagada(registro, por_oc, metadata, stod_db, simbolo):
    """Si TODAS las OC de la contraseña ya están pagadas en SAP (pagos/anticipos no cancelados que cubren su
    total, como valida STOD con CPRO_FacturaContrasenaDetalle_vali), no hay contraseña que generar: el registro
    entra como Rechazada (OC_PAGADA). Un anticipo parcial no cambia nada: queda la alerta de bloqueo de la
    propuesta para que Contabilidad decida. Solo lectura en SAP; si no responde, no se cambia el registro."""
    try:
        empresa = stod_db.empresa_stod(metadata.get("Empresa"))
        anticipos = stod_db.anticipos_de_ocs(registro["ocs"], empresa["Id_Empresa"] if empresa else 1)
    except Exception as e:
        log.warning(f"No se pudieron consultar los anticipos en SAP: {e}")
        return registro
    pagadas = {}
    for oc in registro["ocs"]:
        pagos = anticipos.get(str(oc)) or []
        total_oc = float(por_oc[oc]["total"] or 0)
        if pagos and total_oc and sum(float(p["DocTotal"]) for p in pagos) >= total_oc - 0.01:
            pagadas[oc] = pagos
    if len(pagadas) < len(registro["ocs"]):
        return registro
    detalle = ", ".join(f"OC {oc} (DocNum {', '.join(str(p['DocNum']) for p in pagos)})" for oc, pagos in pagadas.items())
    log.info(f"  OC ya pagada(s) en SAP: {detalle}")
    pagos_oc = [[oc, " / ".join(f["referencia"] for f in por_oc[oc]["facturas"] if f.get("referencia")) or "—",
                 f"{simbolo}{float(p['DocTotal']):,.2f}", p["DocDate"].strftime("%d/%m/%Y") if p.get("DocDate") else "—"]
                for oc, pagos in pagadas.items() for p in pagos]
    return dict(registro, estado="Rechazada", estado_final="OC_PAGADA", tipo_notificacion=None, mensaje_notificacion=None,
                missing_str=f"OC PAGADA: {detalle} ya pagada(s) en SAP; no requiere contraseña."[:255], pagos_oc=pagos_oc)


def _ocs_con_contrasena(por_oc, metadata, stod_db, llegada=None):
    """OC del correo que ya tienen contraseña: ({oc: motivo}, {oc: contraseñas}, {oc}). Todas sus facturas ya las
    registró el robot (DUPLICADO en el backlog) o ya están en una contraseña vigente de STOD del mismo proveedor (p. ej.
    hecha a mano en Tesorería). El segundo diccionario son las de STOD cuyas contraseñas se crearon todas después de
    ``llegada`` (hora UTC del correo): Tesorería las hizo con este mismo correo mientras esperaba al robot. El conjunto
    son las OC cuyas facturas entraron con esa misma OC: un reenvío de lo ya procesado. Solo SELECT en STOD; si no
    responde, solo cuenta el backlog."""
    ya = {oc: f"{', '.join(d['resultado'].facturas_duplicadas)} ya ingresada(s) previamente"
          for oc, d in por_oc.items() if d["resultado"].estado == "DUPLICADO"}
    misma_oc = {oc for oc in ya
                if all(FacturaAcumulada.query.filter_by(numero_factura=f, orden_compra=oc).first()
                       for f in por_oc[oc]["resultado"].facturas_duplicadas)}
    refs = {f["referencia"] for oc, d in por_oc.items() if oc not in ya for f in d["facturas"] if f.get("referencia")}
    if not refs:
        return ya, {}, misma_oc
    try:
        filas = stod_db.contrasenas_de_facturas(sorted(refs))
    except Exception as e:
        log.warning(f"No se pudieron consultar en STOD las contraseñas de las facturas: {e}")
        return ya, {}, misma_oc

    def solo_nit(nit):
        return re.sub(r"[^0-9K]", "", str(nit or "").upper())
    # STOD guarda la fecha en hora de Guatemala
    llegada_local = llegada - timedelta(hours=6) if llegada else None
    en_stod = {}   # {referencia: "SERIE-NUMERO"} de las contraseñas vigentes del mismo proveedor
    ocs_en_stod = {}   # {referencia: OC con que se grabó en esas contraseñas}
    antes = set()  # referencias con alguna contraseña de antes de que llegara el correo (o sin fecha)
    for fila in filas:
        if solo_nit(fila.get("Proveedor")) != solo_nit(metadata.get("NIT")):
            continue
        ref_stod = str(fila["Referencia"]).strip()
        for ref in refs:
            if ref_stod == ref or ref_stod.endswith("-" + ref):
                en_stod[ref] = f"{fila['Serie']}-{fila['Numero']}" if fila.get("Serie") else f"ID {fila['Contrasena']}"
                ocs_en_stod.setdefault(ref, set()).add(str(fila.get("OrdenCompra") or "").strip())
                if not (llegada_local and fila.get("Fecha") and fila["Fecha"] >= llegada_local):
                    antes.add(ref)
    creadas_despues = {}
    for oc, d in por_oc.items():
        propias = [f["referencia"] for f in d["facturas"] if f.get("referencia")]
        if oc not in ya and propias and all(r in en_stod for r in propias):
            contrasenas = sorted({en_stod[r] for r in propias})
            ya[oc] = f"{', '.join(propias)} ya en la contraseña {', '.join(contrasenas)} de STOD"
            if not any(r in antes for r in propias):
                creadas_despues[oc] = contrasenas
            if all(str(oc) in ocs_en_stod[r] for r in propias):
                misma_oc.add(oc)
    if ya:
        log.info(f"  OC que ya tienen contraseña: {ya}")
    return ya, creadas_despues, misma_oc


# Rechazos por lo que se leyó o por los montos: si la OC ya tiene contraseña por su total, esa es la causa real
_RECHAZOS_DE_LECTURA_O_MONTO = ("SOBREMONTO", "DOCUMENTO_ILEGIBLE", "FALTAN_DOCUMENTOS", "SIN_FACTURA",
                                "PENDIENTE_COMPLEMENTO", "SIN_TOTAL_OC", "NIT_NO_COINCIDE", "FACTURA_FUERA_DE_MES")


def _ocs_cubiertas_en_stod(ocs, metadata, stod_db):
    """{oc: (contraseñas, facturas)} de las OC cuyas contraseñas vigentes de STOD, del mismo proveedor, ya suman su
    total: ninguna factura nueva cabe en ellas. Sirve cuando el número de factura no se leyó (escaneo interno de New
    Holland, rechazadas N.º 97 a 100 del 21/12/2026). Solo SELECT; si STOD no responde, {}."""
    totales = {}
    for oc in ocs:
        sap = (metadata.get("DatosSAP") or {}).get(oc) or {}
        total = sap.get("total") or (metadata.get("OCTotales") or {}).get(oc)
        try:
            total = float(str(total).replace(",", ""))
        except (TypeError, ValueError):
            continue
        if total > 0:
            totales[str(oc)] = total
    if not totales:
        return {}
    try:
        filas = stod_db.contrasenas_de_ocs(list(totales))
    except Exception as e:
        log.warning(f"No se pudieron consultar en STOD las contraseñas de las OC: {e}")
        return {}

    def solo_nit(nit):
        return re.sub(r"[^0-9K]", "", str(nit or "").upper())
    sumas, contrasenas, facturas = {}, {}, {}
    for fila in filas:
        oc = str(fila.get("OrdenCompra") or "").strip()
        if oc not in totales or solo_nit(fila.get("Proveedor")) != solo_nit(metadata.get("NIT")):
            continue
        sumas[oc] = sumas.get(oc, 0.0) + float(fila.get("Total") or 0)
        contrasenas.setdefault(oc, set()).add(f"{fila['Serie']}-{fila['Numero']}" if fila.get("Serie")
                                              else f"ID {fila.get('Contrasena')}")
        facturas.setdefault(oc, set()).add(str(fila.get("Referencia") or "").strip())
    return {oc: (sorted(contrasenas[oc]), facturas[oc]) for oc, suma in sumas.items() if suma >= totales[oc] - 0.05}


def _sin_facturas_nuevas(r, en_stod):
    """Ninguna factura leída del registro falta en las contraseñas de STOD de sus OC (``en_stod``: sus referencias,
    también como «SERIE-NÚMERO»): el correo no trae nada nuevo. Una factura nueva en una OC ya cubierta puede ser un
    cobro doble."""
    return all(any(x == f["referencia"] or x.endswith("-" + f["referencia"]) for x in en_stod)
               for f in r.get("facturas") or [] if f.get("referencia"))


def _duplicado_si_oc_ya_cubierta(registros, metadata, stod_db):
    """Un registro rechazado por lectura o montos cuyas OC ya tienen contraseña por su total es un reenvío: queda
    como DUPLICADO con esas contraseñas. Sin aviso al proveedor: no se sabe qué factura repitió y el de «sobremonto»
    o «ilegible» sería falso."""
    candidatos = [r for r in registros if r.get("estado") == "Rechazada"
                  and r.get("estado_final") in _RECHAZOS_DE_LECTURA_O_MONTO
                  and r.get("ocs") and "OC_DESCONOCIDA" not in r["ocs"]]
    if not candidatos:
        return registros
    cubiertas = _ocs_cubiertas_en_stod(sorted({oc for r in candidatos for oc in r["ocs"]}), metadata, stod_db)
    salida = []
    for r in registros:
        if r in candidatos and all(oc in cubiertas for oc in r["ocs"]):
            contrasenas = sorted({c for oc in r["ocs"] for c in cubiertas[oc][0]})
            log.info(f"  OC {', '.join(r['ocs'])} ya con contraseña por su total: {contrasenas} (era {r['estado_final']})")
            reenvio = _sin_facturas_nuevas(r, {x for oc in r["ocs"] for x in cubiertas[oc][1]})
            r = dict(r, estado_final="DUPLICADO", tipo_notificacion=None, mensaje_notificacion=None, duplicadas=[],
                     faltantes=[], ilegibles=[], oc_cubierta_en_stod=contrasenas, reenvio=reenvio,
                     missing_str=(f"DUPLICADO: la OC {', '.join(r['ocs'])} ya tiene contraseña por su total "
                                  f"({', '.join(contrasenas)}); antes: {r.get('missing_str') or r['estado_final']}")[:255])
        salida.append(r)
    return salida


def _ocs_con_numero_de_otro_proveedor(por_oc, metadata, stod_db, omitir=()):
    """OC con alguna factura cuyo número ya está en una contraseña de STOD de otro proveedor y por otro monto:
    ``{oc: [(referencia, referencia para STOD, contraseña que la tiene)]}``. La pantalla de STOD no deja grabar un
    número que ya esté en cualquier contraseña (CPRO_ConsultaPor_Factura no mira el proveedor), y Tesorería lo
    resuelve con una contraseña aparte y un dígito al final del número (#7422: la 2977579024 de Dual chocaba con la
    de INVEROC en A-58522 y se grabó como 29775790241 en A-96496). En las empresas que graban SERIE-NÚMERO la serie
    ya distingue el número. Solo SELECT en STOD; si no responde, no se separa nada."""
    refs = {f["referencia"] for oc, d in por_oc.items() if oc not in omitir for f in d["facturas"] if f.get("referencia")}
    if not refs:
        return {}
    try:
        empresa = stod_db.empresa_stod(metadata.get("Empresa"))
        if empresa and stod_db.formato_referencia_empresa(empresa["Id_Empresa"]) == "SERIE-NUMERO":
            return {}
        filas = stod_db.contrasenas_de_facturas(sorted(refs))
        ajenas = {}   # {referencia: fila de STOD de otro proveedor con el mismo número}
        for fila in filas:
            ref = str(fila["Referencia"]).strip()
            if ref in refs and reglas.nit_limpio(fila.get("Proveedor")) != reglas.nit_limpio(metadata.get("NIT")):
                ajenas.setdefault(ref, fila)
        if not ajenas:
            return {}
        candidatos = {ref: [f"{ref}{n}" for n in range(1, 10)] for ref in ajenas}
        ocupados = {str(f["Referencia"]).strip()
                    for f in stod_db.contrasenas_de_facturas(sorted(c for cs in candidatos.values() for c in cs))}
    except Exception as e:
        log.warning(f"No se pudo revisar en STOD si los números de factura ya los usa otro proveedor: {e}")
        return {}
    repetidas = {}
    for oc, d in por_oc.items():
        if oc in omitir:
            continue
        for f in d["facturas"]:
            fila = ajenas.get(f.get("referencia"))
            if not fila or not reglas.es_otra_factura(fila, f):
                continue
            libre = next((c for c in candidatos[f["referencia"]] if c not in ocupados), None)
            if libre:
                contrasena = f"{fila['Serie']}-{fila['Numero']}" if fila.get("Serie") else f"ID {fila['Contrasena']}"
                repetidas.setdefault(oc, []).append((f["referencia"], libre, contrasena))
    if repetidas:
        log.info(f"  Facturas con un número que ya usa otro proveedor en STOD: {repetidas}")
    return repetidas


def _marcar_numero_de_otro_proveedor(por_oc, repetidas):
    """Deja en cada factura repetida el número con que se graba en STOD y la contraseña con la que chocó."""
    for oc, lista in repetidas.items():
        cambio = {ref: (stod, contrasena) for ref, stod, contrasena in lista}
        for f in por_oc[oc]["facturas"]:
            if f.get("referencia") in cambio:
                f["referencia_stod"], f["repetida_en"] = cambio[f["referencia"]]


def _no_la_tramita_tesoreria(r):
    """Rechazado solo por reglas de lo que Tesorería no tramita, en TODAS sus OC: no se muestra en el panel. Si alguna
    OC tiene otro problema (sobremonto, ilegible…) el rechazo sí se muestra."""
    por_oc = r.get("por_oc") or {}
    return (r.get("estado") == "Rechazada" and bool(r.get("ocs"))
            and all(oc in por_oc and por_oc[oc]["resultado"].estado in reglas.RECHAZOS_FUERA_DE_TESORERIA
                    for oc in r["ocs"]))


def _es_reenvio(r):
    """Rechazado solo porque todo lo que trae ya tiene contraseña con esa misma OC: no se muestra en el panel. Si
    alguna factura entró con otra OC, o el correo trae una factura nueva para una OC ya cubierta, puede ser un cobro
    doble y el rechazo sí se muestra."""
    return r.get("estado") == "Rechazada" and r.get("estado_final") == "DUPLICADO" and bool(r.get("reenvio"))


def _creada_mientras_esperaba(registro, contrasenas):
    """Todas las OC del registro tienen ya una contraseña que Tesorería creó a mano en STOD después de que llegó el
    correo: no es un duplicado ni un rechazo, es este mismo trámite hecho a mano mientras el robot estaba detenido
    (rechazadas N.º 76 a 81 y 85 del 18/12/2026). Queda como «Creada en STOD», que no se ve en el panel, sin aviso al
    proveedor ni otra contraseña."""
    return dict(registro, estado="Aceptada", estado_final=reglas.CREADA_EN_STOD, tipo_notificacion=None,
                mensaje_notificacion=None, duplicadas=[], creada_en_stod=contrasenas,
                missing_str=(f"CREADA EN STOD: la contraseña {', '.join(contrasenas)} se creó a mano en STOD después de "
                             "que llegó el correo; no se genera otra.")[:255])


def _anotar_ya_con_contrasena(registro, omitidas, ya_con_contrasena, por_oc, misma_oc=()):
    """Anota en el registro las OC que se dejaron fuera por tener ya contraseña. Si eran todas sus OC,
    no hay contraseña que generar: Rechazada (DUPLICADO), y es un reenvío si todas estaban en ``misma_oc``."""
    detalle = "; ".join(f"OC {oc}: {ya_con_contrasena[oc]}" for oc in omitidas)
    if omitidas == registro["ocs"]:
        return dict(registro, estado="Rechazada", estado_final="DUPLICADO", tipo_notificacion="DUPLICADO",
                    reenvio=all(oc in misma_oc for oc in omitidas),
                    missing_str=f"DUPLICADO: {detalle}."[:255],
                    mensaje_notificacion=(f"Alerta de Duplicado: las facturas de la(s) Orden(es) de Compra "
                                          f"{', '.join(omitidas)} ya tienen contraseña. Se omite el procesamiento."),
                    duplicadas=[{"factura": f["referencia"], "oc": oc}
                                for oc in omitidas for f in por_oc[oc]["facturas"] if f.get("referencia")])
    nota = f"Se omitieron por tener ya contraseña: {detalle}"
    return dict(registro, ocs_omitidas=omitidas,
                missing_str=" | ".join(x for x in (nota, registro.get("missing_str")) if x)[:255])


def _avisos_del_registro(r, por_oc, metadata):
    """Avisos al proveedor que corresponden a un registro rechazado: [(tipo, filas)]. Solo los motivos que el
    proveedor puede corregir; las fallas del robot (p. ej. un escaneo interno que mezcla proveedores) no avisan."""
    if r.get("estado") != "Rechazada":
        return []
    if r.get("estado_final") == "OC_PAGADA":
        return [("oc_pagada", r["pagos_oc"])]
    if r.get("oc_cubierta_en_stod"):
        return []
    avisos = []
    if r.get("duplicadas"):
        # Si todo el correo es un reenvío de trámites aceptados, se le confirma al proveedor en lugar de rechazarlo
        recibidas = _llegada_de_tramites_aceptados(r["duplicadas"]) if r.get("estado_final") == "DUPLICADO" else None
        if recibidas:
            avisos.append(("ya_recibidos", [dict(d, recibida=recibidas[str(d["factura"]).strip()])
                                            for d in r["duplicadas"]]))
        else:
            avisos.append(("duplicados", r["duplicadas"]))
    if r.get("faltantes") and metadata.get("ImagenesAdjuntas"):
        avisos.append(("documentos_en_imagen", [[nombre] for nombre in metadata["ImagenesAdjuntas"]]))
    elif r.get("faltantes"):
        avisos.append(("documentos_incompletos", r["faltantes"]))
    if r.get("estado_final") == "DOCUMENTO_ILEGIBLE":
        avisos.append(("ilegible", [[d] for d in r.get("ilegibles") or []]))
    if not por_oc:
        return avisos

    def solo_nit(nit):
        return re.sub(r"[^0-9K]", "", str(nit or "").upper())
    nit_correo = solo_nit(metadata.get("NIT"))
    proveedores = metadata.get("ProveedorPorOC") or {}
    ajenas = [oc for oc in r["ocs"] if oc in proveedores and nit_correo and solo_nit(proveedores[oc]["nit"]) != nit_correo]
    # OC de otro proveedor: solo si las demás OC del correo sí son del remitente (si todas son "ajenas", el NIT
    # leído del correo es el que está mal y no se avisa)
    if ajenas and len(ajenas) < len(r["ocs"]):
        avisos.append(("oc_otro_proveedor", [[oc, proveedores[oc]["nombre"], proveedores[oc]["nit"]] for oc in ajenas]))
    filas = {"monto": [], "facturas_repetidas": [], "documentos_pendientes": [], "nit": [], "falta_factura": [],
             "oc_en_cero": [], "factura_fuera_de_mes": []}
    for oc in r["ocs"]:
        datos = por_oc.get(oc)
        if not datos or oc in ajenas:
            continue
        estado = datos["resultado"].estado
        total_oc = float(datos["total"] or 0)
        if estado in ("SOBREMONTO", "PENDIENTE_COMPLEMENTO"):
            facturado = sum(float(str(f.get("total") or 0).replace(",", "")) for f in datos["facturas"])
            repetidas = _facturas_por_el_total(datos["facturas"], total_oc) if estado == "SOBREMONTO" else []
            if repetidas:
                filas["facturas_repetidas"].append([oc, f"{total_oc:,.2f}", ", ".join(repetidas)])
            elif estado == "SOBREMONTO":
                filas["monto"].append([oc, f"{total_oc:,.2f}", f"{facturado:,.2f}", f"{facturado - total_oc:+,.2f}"])
            else:
                # Factura menor que la OC (caso 10): no es un error del proveedor, faltan documentos
                filas["documentos_pendientes"].append([oc, f"{total_oc:,.2f}", f"{facturado:,.2f}",
                                                       f"{total_oc - facturado:,.2f}"])
        elif estado == "NIT_NO_COINCIDE":
            nit_oc = (proveedores.get(oc) or {}).get("nit") or metadata.get("NIT")
            filas["nit"] += [[f["referencia"], f.get("nit_emisor_leido") or "—", oc, nit_oc]
                             for f in datos["facturas"] if f.get("nit_emisor") == "NO_COINCIDE"]
        elif estado == "FACTURA_FUERA_DE_MES":
            filas["factura_fuera_de_mes"] += [[f["referencia"], _dia_mes_anio(f["fecha_emision"]), oc]
                                              for f in _facturas_fuera_de_mes(datos["facturas"], metadata.get("FechaCorreo"))]
        elif estado == "SIN_FACTURA":
            filas["falta_factura"].append([oc, f"{total_oc:,.2f}"])
        elif estado == "OC_EN_CERO":
            filas["oc_en_cero"].append([oc, ", ".join(f["referencia"] for f in datos["facturas"]) or "—"])
    avisos += [(tipo, f) for tipo, f in filas.items() if f]
    return avisos


def _envia_correos():
    """True si el robot puede enviar algún aviso: el modo no es 'log' (interruptor general) y hay algún aviso activo."""
    return _avisos.modo != "log" and bool(_avisos.avisos_proveedor)


# Asuntos de respuestas automáticas y rebotes ("Respuesta automática: ...", "Undeliverable: ...")
RE_ASUNTO_AUTOMATICO = re.compile(
    r"^\s*(respuesta autom[aá]tica|automatic reply|auto(matic)?[- ]?reply|auto:|out of (the )?office|"
    r"fuera de (la )?oficina|undeliverable|no se puede entregar|no entregado|entrega retrasada|"
    r"delivery (status|failure|has failed)|mail delivery|returned mail)", re.I)


def _motivo_por_direccion(direccion):
    """Motivo para no responder a una dirección, o None si es un proveedor que puede recibir respuesta."""
    direccion = (direccion or "").strip().lower()
    if "@" not in direccion:
        return "no es una dirección válida"
    local, dominio = direccion.rsplit("@", 1)
    interno = _avisos.dominio_interno
    if dominio == interno or dominio.endswith("." + interno):
        return "es personal de Canella"
    if re.search(r"no-?reply|do-?not-?reply|mailer-daemon|postmaster|bounce", local):
        return "es una dirección que no recibe respuestas"
    # Dirección reescrita por un reenvío automático ("dcarrillo=ccg.gt@camaradecomercio.com.gt", "SRS0=...")
    if "=" in local or local.startswith(("srs0", "srs1", "prvs")):
        return "es una dirección reescrita por un reenvío automático"
    return None


def _motivo_para_no_responder(remitente, asunto, msg_id, buzon):
    """Motivo para no enviar ninguna respuesta a este correo, o None. Evita ciclos de correos: no se responde
    a direcciones internas o automáticas, a respuestas automáticas/rebotes, ni más de AVISOS_MAX_POR_DIA
    veces al mismo remitente en 24 horas."""
    motivo = _motivo_por_direccion(remitente)
    if motivo:
        return motivo
    if RE_ASUNTO_AUTOMATICO.search(asunto or ""):
        return "es una respuesta automática o un rebote (asunto)"
    try:
        if buzon.es_automatico(msg_id):
            return "es una respuesta automática (encabezados del correo)"
    except Exception as e:
        # Si no se puede confirmar, no se responde
        return f"no se pudieron revisar los encabezados del correo ({e})"
    desde = _ahora_local() - timedelta(hours=24)
    enviados = Solicitud.query.filter(Solicitud.remitente == remitente, Solicitud.creado_en >= desde,
                                      Solicitud.notificacion.like("%Enviada%")).count()
    if enviados >= _avisos.avisos_max_por_dia:
        return f"ya recibió {enviados} avisos en las últimas 24 horas (tope AVISOS_MAX_POR_DIA)"
    return None


_AVISOS_POR_FACTURA = ("duplicados", "ya_recibidos")


def _facturas_ya_avisadas(destinatario):
    """Facturas de las que ya se avisó a este remitente que estaban repetidas ("Aviso duplicados: Enviada [F1, F2]"
    o "Aviso ya_recibidos: Enviada [F1]")."""
    avisadas = set()
    for (notificacion,) in Solicitud.query.with_entities(Solicitud.notificacion).filter(
            Solicitud.remitente == destinatario,
            db.or_(*(Solicitud.notificacion.like(f"Aviso {tipo}: Enviada [%") for tipo in _AVISOS_POR_FACTURA))):
        avisadas.update(f.strip() for f in notificacion.split("[", 1)[1].rstrip("]").split(","))
    return avisadas


def _llegada_de_tramites_aceptados(duplicadas):
    """Llegada (hora de Guatemala) del primer trámite aceptado que trae cada factura repetida: {factura: "dd/mm/aaaa
    hh:mm"}. None si alguna no está en un trámite aceptado."""
    llegadas = {}
    for d in duplicadas:
        factura = str(d["factura"]).strip()
        candidatas = (Solicitud.query.filter(Solicitud.estado == "Aceptada", Solicitud.facturas.like(f"%{factura}%"))
                      .order_by(Solicitud.recibido, Solicitud.id))
        previa = next((s for s in candidatas if factura in re.split(r"\s*[/,;]\s*", s.facturas or "")), None)
        if previa is None:
            return None
        llegadas[factura] = (previa.recibido - timedelta(hours=6)).strftime("%d/%m/%Y %H:%M")
    return llegadas


def _copiar_aviso(buzon, para, aviso) -> None:
    """Copia del aviso en la carpeta de rechazos del buzón de Tesorería: por SMTP no queda en ningún buzón. Un fallo
    no afecta el aviso, que ya salió."""
    nombre = _config.carpeta_rechazos
    if buzon is None or not nombre:
        return
    try:
        carpeta = buzon.carpeta(nombre)
        if carpeta is None:
            log.warning(f"⚠️ El aviso a {para} salió, pero no existe la carpeta '{nombre}' en el buzón para su copia: "
                        "créela en Outlook (junto a la Bandeja de entrada o dentro de ella).")
            return
        with open(aviso["logo"], "rb") as f:
            logo = f.read()
        buzon.guardar_copia(carpeta, aviso["asunto"], aviso["html"], para, _avisos.remitente,
                            [("logo.png", logo, "logo_canella")])
        log.info(f"📁 Copia del aviso a {para} guardada en '{nombre}'.")
    except Exception as e:
        log.error(f"❌ El aviso a {para} salió, pero no se pudo guardar su copia en '{nombre}': {e}")


def _avisar_proveedor(email_log, destinatario, tipo, filas, asunto, fecha_correo, stod_db=None, buzon=None):
    """Envía al proveedor el aviso `tipo` de un correo rechazado. Solo si `tipo` está en AVISOS_PROVEEDOR
    (vacío por defecto: hoy ninguno se envía) y NOTIFICACIONES_MODO no es 'log'; nunca a direcciones noreply
    (facturadores electrónicos) ni al personal de Canella (CORREO_DOMINIO_INTERNO). Un fallo no afecta el trámite."""
    from . import avisos
    # El caso 13 reemplaza al aviso de duplicados cuando el trámite ya fue aceptado: se enciende con el mismo
    if (tipo if tipo != "ya_recibidos" else "duplicados") not in _avisos.avisos_proveedor:
        log.info(f"🔕 Aviso '{tipo}' a {destinatario} desactivado (AVISOS_PROVEEDOR): {filas}")
        return
    if _avisos.modo == "log":
        log.info(f"🔕 Aviso '{tipo}' a {destinatario} no enviado (NOTIFICACIONES_MODO=log): {filas}")
        return
    if _avisos.modo == "prueba" and "@" not in (_avisos.correo_prueba or ""):
        log.warning(f"🔕 Aviso '{tipo}' no enviado: NOTIFICACIONES_MODO=prueba pero falta NOTIFICACIONES_CORREO_PRUEBA")
        return
    motivo = _motivo_por_direccion(destinatario)
    if motivo:
        log.info(f"🔕 Aviso '{tipo}' omitido: {destinatario} {motivo}")
        return
    if tipo in _AVISOS_POR_FACTURA:
        # Un solo aviso por factura a cada proveedor: si reenvía el mismo correo no se le vuelve a avisar
        avisadas = _facturas_ya_avisadas(destinatario)
        filas = [d for d in filas if str(d["factura"]) not in avisadas]
        if not filas:
            log.info(f"🔕 Aviso '{tipo}' omitido: ya se avisó a {destinatario} de esas facturas")
            return
    try:
        # fecha_correo viene en UTC; Guatemala es UTC-6 todo el año
        fecha = (fecha_correo - timedelta(hours=6)).strftime("%d/%m/%Y %H:%M")
        if tipo in _AVISOS_POR_FACTURA:
            # Contraseña de STOD de cada factura repetida, si ya tiene (solo lectura)
            en_stod = {}
            if stod_db:
                en_stod = {str(x["Referencia"]).strip(): f"{str(x['Serie']).strip()}-{x['Numero']}"
                           for x in stod_db.contrasenas_de_facturas([d["factura"] for d in filas])}
            con_contrasena = [dict(d, contrasena=en_stod.get(str(d["factura"]))) for d in filas]
            armar = avisos.aviso_duplicados if tipo == "duplicados" else avisos.aviso_ya_recibidos
            aviso = armar(asunto, fecha, con_contrasena)
        elif tipo == "documentos_incompletos":
            aviso = avisos.aviso_documentos_incompletos(asunto, fecha, filas)
        else:
            aviso = avisos.aviso_proveedor(tipo, asunto, fecha, filas)
        if _avisos.modo == "prueba":
            destinatario = _avisos.correo_prueba
        resultado = avisos.enviar_aviso(destinatario, aviso, _avisos)
        # Por OWA el aviso ya queda en Elementos enviados; en modo prueba no fue al proveedor
        if resultado == "Enviada" and _avisos.modo == "produccion" and _avisos.envio_medio != "owa":
            _copiar_aviso(buzon, destinatario, aviso)
        # Las facturas avisadas quedan anotadas: con ellas se evita repetir el aviso (_facturas_ya_avisadas)
        facturas = f" [{', '.join(str(d['factura']) for d in filas)}]" if tipo in _AVISOS_POR_FACTURA else ""
        email_log.notificacion = f"Aviso {tipo}: {resultado}{facturas}"[:255]
    except Exception as e:
        log.error(f"❌ No se pudo enviar el aviso '{tipo}': {e}")


def revisar_forma_de_pago_pendiente(stod, emitir=None):
    """Solicitudes pendientes bloqueadas porque el proveedor no tenía forma de pago en SAP: se vuelve a consultar
    (CPRO_ObtenerDiasPagoCode). Si Cuentas por pagar ya la registró, se pone en la propuesta, se quita el bloqueo y,
    con ``emitir``, se crea la contraseña si califica. Devuelve los ids de las que quedaron con forma de pago."""
    from .propuesta import _estado
    listos = []
    for r in Solicitud.query.filter(Solicitud.estado == 'Aceptada', Solicitud.estado_contrasena == 'PENDIENTE', or_(
            Solicitud.propuesta.like('%"forma_pago": null%'),
            Solicitud.propuesta.like('%"forma_pago": ""%'))).all():
        p = json.loads(r.propuesta)
        e = p.get("encabezado") or {}
        if str(e.get("forma_pago") or "").strip():
            continue
        if not e.get("codigo_proveedor"):
            continue
        res = stod.obtener_condiciones_por_codigo(e["codigo_proveedor"], r.empresa or e.get("empresa"))
        forma = str(res.get("forma_pago") or "").strip() if res.get("exito") else ""
        if not forma:
            continue
        e["forma_pago"] = forma
        p["alertas"] = [a for a in p["alertas"] if a.get("tipo") != "forma_pago"]
        p["estado"] = _estado(p["alertas"])
        r.propuesta = json.dumps(p, ensure_ascii=False, default=str)
        db.session.flush()
        listos.append(r.id)
        log.info(f"💳 Registro #{r.id}: SAP ya tiene la forma de pago del proveedor ({forma}); se quitó el bloqueo")
        if emitir:
            log.info(f"⚙️ Emisión automática de #{r.id}: {emitir(r)}")
    return listos


def _es_la_factura(referencia_stod, referencia) -> bool:
    """STOD guarda la factura con su número o como «SERIE-NÚMERO»."""
    texto = str(referencia_stod or "").strip()
    return texto == referencia or texto.endswith("-" + referencia)


def revisar_contrasenas_creadas_en_stod(stod) -> list[int]:
    """Solicitudes aceptadas que esperaban (sin forma de pago, por validar...) y cuyas facturas ya están todas en
    contraseñas vigentes de STOD del mismo proveedor, creadas después de que llegó el correo: alguien la hizo a mano
    en STOD (aceptada N.º 84 del 18/12/2026, A-96770). Se marcan para que dejen de verse en el panel; las que ya
    estaban en STOD al llegar no, porque esas son un reenvío que Tesorería debe ver. Solo consulta STOD. Devuelve
    los ids marcados (sin commit)."""
    pendientes = []
    for s in Solicitud.query.filter(Solicitud.estado == "Aceptada", Solicitud.estado_contrasena == "PENDIENTE").all():
        p = reglas.json_cargar(s.propuesta) or {}
        refs = {str(l.get("referencia") or "").strip() for l in p.get("lineas") or []} - {""}
        if refs and s.recibido:
            pendientes.append((s, p, refs))
    if not pendientes:
        return []
    filas = stod.contrasenas_de_facturas(sorted(set().union(*(refs for _, _, refs in pendientes))))
    marcadas = []
    for s, p, refs in pendientes:
        nit = reglas.nit_limpio((p.get("encabezado") or {}).get("proveedor_nit") or s.nit)
        llegada_local = s.recibido - timedelta(hours=6)
        suyas = [f for f in filas if nit and reglas.nit_limpio(f.get("Proveedor")) == nit
                 and f.get("Fecha") and f["Fecha"] >= llegada_local]
        de_sus_facturas = [f for f in suyas if any(_es_la_factura(f.get("Referencia"), r) for r in refs)]
        if not all(any(_es_la_factura(f.get("Referencia"), r) for f in de_sus_facturas) for r in refs):
            continue
        contrasenas = sorted({f"{f.get('Serie')}-{f.get('Numero')}" for f in de_sus_facturas})
        validacion = reglas.json_cargar(s.validacion) or {}
        validacion["creada_en_stod"] = {"contrasenas": contrasenas, "detectada": _ahora_utc().isoformat()}
        s.validacion = json.dumps(validacion, ensure_ascii=False, default=str)
        s.estado_contrasena = reglas.CREADA_EN_STOD
        marcadas.append(s.id)
        log.info(f"🗂️ Registro #{s.id}: sus facturas ya están en la contraseña {', '.join(contrasenas)} creada en STOD; "
                 "deja de mostrarse en el panel")
    if marcadas:
        db.session.flush()
    return marcadas


def revisar_buzon(buzon, stod, emitir=None, lote: int = 1) -> dict:
    """Revisa los correos recientes de la bandeja (leídos o no) y procesa hasta ``lote`` trámites nuevos (los correos
    sin PDF o de otros trámites no cuentan: solo se anotan); lo ya reservado se omite. ``CONTRASENAS_CORREO_DESDE`` (hora de Guatemala) evita leer lo que llegó antes de usar este
    buzón. Cada correo va en su propio punto de guardado: si falla, se deshace solo ese y se reintenta después.
    Devuelve el conteo de la corrida."""
    conteo = {"revisados": 0, "procesados": 0, "ignorados": 0, "con_error": 0, "movidos": 0}
    log.info(f"Revisando el buzón {buzon.buzon} (OWA)...")
    desde = _ahora_utc() - timedelta(days=_config.dias_revision)
    if _config.desde:
        desde = max(desde, datetime.fromisoformat(_config.desde) + timedelta(hours=6))
    mensajes_recientes = buzon.mensajes_desde(desde)

    # Correos con contraseña ya generada -> carpeta de generados
    if _config.mover_generados:
        try:
            with db.session.begin_nested():
                conteo["movidos"] = mover_correos_generados(buzon)
        except Exception as e:
            log.error(f"❌ Error moviendo correos de contraseñas generadas: {e}")

    for msg in mensajes_recientes:
        if conteo["procesados"] >= lote:
            break
        if _ya_procesado(msg) or Solicitud.query.filter(or_(
                Solicitud.msg_id == msg["id"], Solicitud.msg_id.startswith(msg["id"] + "#", autoescape=True))).first():
            _marcar_leido(buzon, msg["id"])
            continue
        conteo["revisados"] += 1
        try:
            with db.session.begin_nested():
                if not _reservar(msg):
                    continue
                conteo["procesados" if _procesar_un_correo(msg, buzon, stod, emitir) else "ignorados"] += 1
        except Exception as e:
            conteo["con_error"] += 1
            msg_id = msg.get("id", "desconocido")
            subject = msg.get("subject") or "(Sin asunto)"
            log.error(f"❌ Error procesando correo '{subject}' (id: {msg_id[-20:]}): {e}", exc_info=True)
    return conteo


def _procesar_un_correo(msg, buzon, stod, emitir=None) -> bool:
    """Procesa un correo ya reservado. Devuelve False si no es un trámite (no trae PDF, o sus PDF no tienen OC ni
    factura)."""

    msg_id = msg["id"]
    subject = msg.get("subject") or "(Sin asunto)"   # OWA da None si el correo no trae asunto
    remitente = (msg.get("from", {}).get("emailAddress", {}).get("address") or "").strip().lower()
    if remitente and remitente in _config.remitentes_otro_tramite:
        log.info(f"📧 Ignorado: '{subject}' (lo manda {remitente}, remitente de otro trámite)")
        return False
    if _es_anticipo_interno(remitente, subject):
        log.info(f"📧 Ignorado: '{subject}' (anticipo que manda {remitente}, de Canella)")
        return False
    if not msg.get("hasAttachments"):
        _ignorar_sin_pdf(msg_id, subject)
        return False
        
    # Descargar adjuntos
    adjuntos = buzon.adjuntos(msg_id)
    
    archivos_validos = [a for a in adjuntos if a.get("@odata.type") == "#microsoft.graph.fileAttachment"
                        and not a.get("isInline") and not str(a.get("contentType", "")).lower().startswith("image/")
                        and _tamano_aceptable(a)]
    ignoradas = [a.get("name") for a in adjuntos if es_imagen(a.get("name")) or str(a.get("contentType", "")).lower().startswith("image/")]
    if ignoradas:
        log.info(f"Imágenes del correo ignoradas (no se guardan): {', '.join(map(str, ignoradas))}")

    if not any(os.path.splitext(a.get("name", ""))[1].lower() == '.pdf' for a in archivos_validos):
        _ignorar_sin_pdf(msg_id, subject)
        return False

    log.info(f"📧 Procesando correo: '{subject}'")
        
    # 1. Guardar en carpeta temporal LOCAL
    short_id = hashlib.md5(msg_id.encode()).hexdigest()
    temp_dir = os.path.join(tempfile.gettempdir(), 'orbit_contrasenas_correo', short_id)
    os.makedirs(temp_dir, exist_ok=True)
    
    rutas_pdfs = []
    for att in archivos_validos:
        file_path = os.path.join(temp_dir, att["name"])
        content = base64.b64decode(att["contentBytes"])
        with open(file_path, "wb") as f:
            f.write(content)
        rutas_pdfs.append(file_path)
    
    log.info(f"Se descargaron {len(rutas_pdfs)} adjuntos al directorio temporal.")
    
    # 2. Extraer datos con OCR (con el día de llegada en Guatemala: ninguna factura se emite después)
    metadata = extract_metadata_from_documents(rutas_pdfs, reglas.dia_de_llegada(_fecha_recibido(msg)))
    # Imágenes adjuntas como archivo (no las pegadas en el cuerpo, que son logos y firmas): si falta la OC o la
    # factura, suele ser ella y se le pide al proveedor en PDF
    metadata["ImagenesAdjuntas"] = [a.get("name") for a in adjuntos if not a.get("isInline") and (
        es_imagen(a.get("name")) or str(a.get("contentType", "")).lower().startswith("image/"))]
    if _es_de_otro_tramite(metadata, subject):
        log.info(f"📧 Ignorado: '{subject}' (sus PDF no traen ninguna OC ni factura: es de otro trámite)")
        shutil.rmtree(temp_dir, ignore_errors=True)
        return False

    # 2.5 Consultar datos reales de STOD (SQL Server) usando el NIT
    stod_db = stod
    _completar_con_sap(metadata, stod_db)
    # --- FACTURAS INDIVIDUALES: extraemos referencia y total de cada PDF de factura ---
    facturas_individuales = metadata.get("FacturasIndividuales", [])
    # Fallback: si no hay lista individual, creamos una sola entrada con lo concatenado
    if not facturas_individuales:
        facturas_individuales = [{
            "referencia": metadata.get("FacturaReferencia", ""),
            "total": metadata.get("FacturaTotal", ""),
            "orden_compra": metadata.get("OrdenCompra", "")
        }]
    try:
        fecha_correo = datetime.fromisoformat(msg.get("receivedDateTime")[:19])
    except Exception:
        fecha_correo = _ahora_utc()

    # Un correo con OC de varios proveedores (p. ej. un escaneo interno "Attached Image") se separa en una
    # parte por proveedor según SAP; cada parte se evalúa como un correo propio, con su NIT.
    partes = _separar_por_proveedor(metadata, facturas_individuales) or [(metadata, facturas_individuales)]
    registros = []
    for meta, facturas in partes:
        registros += _evaluar_registros(meta, facturas, stod_db, fecha_correo)

    for r in registros:
        log.info(f"== RESULTADO contraseña {r['ocs'][0]} ({len(r['ocs'])} OC): {r['estado_final']} | Carpeta: {r['estado']} ==")

    # Carpeta del día en que llegó el correo en Guatemala (UTC-6): la fecha de Graph/OWA viene en UTC y un
    # correo recibido después de las 6 p. m. quedaba en la carpeta del día siguiente
    fecha_correo = _fecha_recibido(msg)
    fecha_local = fecha_correo - timedelta(hours=6)
    # Año \ mes \ día ("2026\11-Noviembre\05"): el número del mes adelante para que Windows las ordene por fecha
    carpeta_mes = f"{fecha_local.month:02d}-{_MESES[fecha_local.month - 1]}"
    carpeta_dia = f"{fecha_local.day:02d}"
    for r in registros:
        estado_folder = r["estado"] + "s"
        r["autorizador"] = (metadata.get("AutorizadorPorOC") or {}).get(r["ocs"][0], metadata["Autorizador"])
        r["etiqueta"] = f"OC-{r['ocs'][0]}" if len(r["ocs"]) == 1 else f"OC-{r['ocs'][0]} y {len(r['ocs']) - 1} más"
        if r["ocs"][0] in (None, "", "OC_DESCONOCIDA"):
            # Sin OC: una carpeta por correo (por la hora de recibido). Con un nombre fijo, los rechazos del
            # mismo NIT y día compartían carpeta y cada registro mostraba los documentos de los demás.
            r["etiqueta"] = f"SIN-OC {fecha_local:%H-%M-%S}"
        r["ruta"] = os.path.join(
            _config.carpeta,
            estado_folder,
            _segmento_carpeta(metadata["Empresa"]),
            str(fecha_local.year),
            carpeta_mes,
            carpeta_dia,
            _segmento_carpeta(f"NIT-{r['metadata']['NIT']}"),
            _segmento_carpeta(r["autorizador"]),
            _segmento_carpeta(r["etiqueta"])
        )
        os.makedirs(r["ruta"], exist_ok=True)
    _repartir_documentos(metadata, registros, rutas_pdfs)

    # 5. El Comprobante_STOD_*.pdf ya no se genera (desactivado 2026-10-29): la contraseña oficial
    #    es el PDF de STOD que se genera al grabarla
    for r in registros:
        log.info(f"✅ {r['etiqueta']}: documentos en {r['ruta']} | Estado: {r['estado']}")

    # 5b. Contraseña propuesta (Fase 1): lo que se grabaría en STOD, validado con consultas
    #     de solo lectura. No graba nada en STOD; un fallo aquí no detiene el trámite.
    #     Las facturas que no cubren la OC se rechazan: la OC debe llegar con todas sus facturas.
    from .propuesta import armar_contrasena_propuesta
    for r in registros:
        try:
            r["propuesta"] = armar_contrasena_propuesta(r, r["metadata"], r["datos_comprobante"], stod_db)
            if r["propuesta"]:
                log.info(f"🧾 Contraseña propuesta {r['etiqueta']}: {r['propuesta']['estado']} "
                         f"({len(r['propuesta']['alertas'])} alerta(s))")
        except Exception as e:
            r["propuesta"] = None
            log.error(f"No se pudo armar la contraseña propuesta de {r['etiqueta']}: {e}")
        r["estado_contrasena"] = (reglas.CREADA_EN_STOD if r.get("creada_en_stod") else
                                  reglas.NO_LA_TRAMITA_TESORERIA if _no_la_tramita_tesoreria(r) else
                                  reglas.REENVIO_YA_PROCESADO if _es_reenvio(r) else
                                  "PENDIENTE" if r["estado"] == "Aceptada" and r["propuesta"] else None)

    # --- Solicitudes (una por contraseña), después de mover los documentos. Se confirman junto con las facturas
    # registradas por el conciliador al terminar la corrida.
    # Con varias contraseñas, cada registro usa "<id del correo>#OC-<primera OC>" (msg_id es único).
    sender_email = msg.get("from", {}).get("emailAddress", {}).get("address", "Desconocido")
    for r in registros:
        refs = [f.get("referencia") for f in r["facturas"] if f.get("referencia")]
        ocs_validas = [oc for oc in r["ocs"] if oc and oc != "OC_DESCONOCIDA"]
        r["log"] = Solicitud(
            msg_id=msg_id if len(registros) == 1 else f"{msg_id}#OC-{r['ocs'][0]}",
            remitente=sender_email,
            asunto=subject,
            recibido=fecha_correo,
            estado=r["estado"],
            motivo=r["missing_str"],
            empresa=metadata.get("Empresa"),
            nit=r["metadata"].get("NIT"),
            ordenes_compra=" / ".join(ocs_validas) if ocs_validas else None,
            facturas=" / ".join(refs) if refs else None,
            carpeta=r["ruta"],
            propuesta=json.dumps(r["propuesta"], ensure_ascii=False, default=str) if r.get("propuesta") else None,
            estado_contrasena=r.get("estado_contrasena"),
            validacion=json.dumps({"creada_en_stod": {"contrasenas": r["creada_en_stod"],
                                                      "detectada": _ahora_utc().isoformat()}})
            if r.get("creada_en_stod") else None,
            creado_en=_ahora_local(),
        )
        db.session.add(r["log"])
    db.session.flush()
    _rechazar_excluidas([r["log"] for r in registros])

    # Emisión automática: solo las solicitudes que se acaban de crear
    if emitir:
        for r in registros:
            if r["log"].estado_contrasena == "PENDIENTE":
                resultado = emitir(r["log"])
                log.info(f"⚙️ Emisión automática de {r.get('etiqueta') or r['log'].id}: {resultado}")

    # 6. Marcar como leído en el servidor para no volver a procesarlo
    if _marcar_leido(buzon, msg_id):
        log.info("✅ Correo marcado como LEÍDO en el buzón para no procesarlo de nuevo.")

    # 7. Avisar al proveedor de lo rechazado (al final del correo, después de registrarlo).
    #    Un fallo aquí no afecta el trámite; solo queda registrado en la notificación de la solicitud.
    #    Antes se revisa que el remitente pueda recibir respuesta, para no entrar en un ciclo de correos.
    #    (Las aceptadas no llevan aviso: el proveedor recibe su contraseña cuando se genera en STOD.)
    motivo = _motivo_para_no_responder(sender_email, subject, msg_id, buzon) if _envia_correos() else None
    if motivo:
        log.info(f"🔕 No se responde a {sender_email}: {motivo}")
    for r in ([] if motivo else registros):
        for tipo, filas in _avisos_del_registro(r, r["por_oc"], r["metadata"]):
            _avisar_proveedor(r["log"], sender_email, tipo, filas, subject, fecha_correo, stod_db, buzon=buzon)

    # Limpiar temporal local
    try:
        shutil.rmtree(temp_dir)
    except OSError:
        pass
    return True


def _rechazar_excluidas(solicitudes) -> list[int]:
    """Las solicitudes nuevas de quien está en Excluidos (no es de Tesorería) quedan rechazadas y sus facturas
    liberadas, igual que con el botón «Rechazar: no es de Tesorería». El proveedor no recibe aviso: el registro
    sigue «Aceptada» para el aviso, que solo sale de los rechazos que el proveedor puede corregir."""
    pendientes = [s for s in solicitudes if s.estado_contrasena == "PENDIENTE"]
    excluidas = [p.persona for p in PersonaExcluida.query.all()] if pendientes else []
    if not excluidas:
        return []
    mapeo, rechazadas = Autorizador.query.all(), []
    for s in pendientes:
        persona = reglas.persona_excluida(s.propuesta, mapeo, excluidas)
        if not persona:
            continue
        refs = [l.get("referencia") for l in (reglas.json_cargar(s.propuesta) or {}).get("lineas", []) if l.get("referencia")]
        if refs:
            FacturaAcumulada.query.filter(FacturaAcumulada.nit_proveedor == s.nit,
                                          FacturaAcumulada.numero_factura.in_(refs)).delete(synchronize_session=False)
        s.estado, s.estado_contrasena = "Rechazada", "RECHAZADA"
        s.motivo = f"No es de Tesorería: {persona} está en Excluidos (Autorizadores)."[:255]
        rechazadas.append(s.id)
        log.info(f"🚫 #{s.id} rechazada: {persona} está en Excluidos (no es de Tesorería).")
    return rechazadas


def _separar_por_proveedor(metadata, facturas):
    """Si las OC del correo son de varios proveedores según SAP, separa el correo en una parte por proveedor:
    [(metadata, facturas)], cada una con su NIT, sus OC y sus facturas (cada factura va con su OC; una factura
    cuya OC no vino adjunta va con el proveedor que la emitió). El emisor de cada factura se vuelve a comprobar
    contra el NIT de su propio proveedor. Devuelve None si el correo es de un solo proveedor o le falta la OC
    o la factura (se procesa entero, como siempre)."""
    from .ocr import _verificar_nit_emisor
    if metadata.get("OrdenCompra") == "OC_DESCONOCIDA" or metadata.get("FacturaReferencia") == "FACTURA_DESCONOCIDA":
        return None
    totales = metadata.get("OCTotales") or {}
    proveedores = metadata.get("ProveedorPorOC") or {}

    def digitos(n):
        return re.sub(r'[^0-9K]', '', str(n or '').upper())
    # Una OC que no está en SAP queda con el NIT leído en el correo
    nit_de = {oc: (proveedores.get(oc) or {}).get("nit") or metadata.get("NIT") for oc in totales}
    if len({digitos(n) for n in nit_de.values() if digitos(n)}) < 2:
        return None

    grupos = {}   # {dígitos del NIT: {"nit", "ocs", "facturas"}}
    for oc, nit in nit_de.items():
        grupos.setdefault(digitos(nit), {"nit": nit, "ocs": [], "facturas": []})["ocs"].append(oc)
    for f in facturas:
        clave = digitos(nit_de.get(f.get("orden_compra")))
        emisor = [k for k, g in grupos.items() if f.get("texto") and _verificar_nit_emisor(f["texto"], g["nit"])[0] == "COINCIDE"]
        if len(emisor) == 1 and emisor[0] != clave:
            # La factura es de otro proveedor del correo (el OCR la emparejó con una OC ajena, p. ej. por monto):
            # va con su emisor, a la única OC de ese proveedor en el correo o a la de su mismo total si hay una sola
            mismo_total = grupos[emisor[0]]["ocs"] if len(grupos[emisor[0]]["ocs"]) == 1 else [
                oc for oc in grupos[emisor[0]]["ocs"]
                if abs(float(totales[oc] or 0) - float(str(f.get("total") or 0).replace(",", ""))) < 0.01]
            f = dict(f, orden_compra=mismo_total[0] if len(mismo_total) == 1 else None)
            clave = emisor[0]
        elif clave not in grupos:
            # Su OC no vino adjunta: va con el proveedor que la emitió
            clave = emisor[0] if len(emisor) == 1 else digitos(nit_de.get(metadata.get("OrdenCompra"))) or next(iter(grupos))
        grupos[clave]["facturas"].append(f)

    partes = []
    for g in grupos.values():
        facs = [dict(f) for f in g["facturas"]]
        for f in facs:
            if f.get("texto"):
                f["nit_emisor"], f["nit_emisor_leido"] = _verificar_nit_emisor(f["texto"], g["nit"])
        refs = [f["referencia"] for f in facs if f.get("referencia")]
        sub = dict(metadata, NIT=g["nit"], OrdenCompra=g["ocs"][0], OCTotal=totales[g["ocs"][0]],
                   OCTotales={oc: totales[oc] for oc in g["ocs"]},
                   DatosSAP={oc: d for oc, d in (metadata.get("DatosSAP") or {}).items() if oc in g["ocs"]},
                   FacturasIndividuales=facs,
                   FacturaReferencia=" / ".join(refs) if refs else "FACTURA_DESCONOCIDA")
        _ajustar_con_sap(sub, sub["DatosSAP"])
        partes.append((sub, facs))
    log.info("🔀 Correo con OC de varios proveedores, separado en " + ", ".join(
        f"NIT {g['nit']} ({len(g['ocs'])} OC, {len(g['facturas'])} factura(s))" for g in grupos.values()))
    return partes


def _evaluar_registros(metadata, facturas_individuales, stod_db, fecha_correo):
    """Evalúa las OC y facturas de un proveedor (todo el correo, o una parte si mezcla proveedores) y devuelve
    sus registros (uno por contraseña); cada uno guarda su metadata, datos_comprobante y por_oc."""
    # El proveedor de la OC en SAP corrige un NIT mal leído por el OCR (si las facturas lo confirman)
    nota_proveedor = _proveedor_segun_sap(metadata, facturas_individuales)

    datos_comprobante = {
        "nit": metadata.get("NIT", ""),
        "autorizador": metadata.get("Autorizador", ""),
        "factura_referencia": metadata.get("FacturaReferencia", ""),  # Para BD (unido)
        "factura_total": metadata.get("FacturaTotal", ""),             # Total suma para BD
        "orden_compra": metadata.get("OrdenCompra", ""),
        "facturas": facturas_individuales,  # Lista detallada para el PDF
        "nota_proveedor": nota_proveedor
    }
    _datos_del_proveedor(metadata, datos_comprobante, stod_db, fecha_correo)
    # Día de llegada en Guatemala (UTC-6): contra su mes se mide la fecha de emisión de cada factura
    metadata["FechaCorreo"] = (fecha_correo - timedelta(hours=6)).date().isoformat()

    # --- EVALUAR ESTADO CON MÁQUINA DE ESTADOS (FASE 4) ---
    # Cada OC se concilia contra SU propio total, pero las OCs que realizó una misma persona
    # ("OC realizada por:") dentro de un correo forman UNA sola contraseña: un solo registro
    # (carpeta, documentos, comprobante y estado en el panel) con todas sus facturas.
    missing = []
    if metadata.get("OrdenCompra") == "OC_DESCONOCIDA":
        missing.append("Orden de Compra")
    if metadata.get("FacturaReferencia") == "FACTURA_DESCONOCIDA":
        missing.append("Factura")

    # El conciliador SOLO se ejecuta si el trámite trae OC, Factura y el total de la OC.
    # Si no, las facturas quedarían registradas en el backlog bajo una OC inválida y
    # al reenviar el trámite completo se verían como duplicadas.
    simbolo = "$" if datos_comprobante.get("moneda") == "Dolares" else "Q"
    registros = []
    por_oc = {}
    if missing:
        # Si falta algo y hay páginas escaneadas que no se pudieron leer, el problema es la calidad del escaneo
        estado_faltante = "DOCUMENTO_ILEGIBLE" if metadata.get("PaginasIlegibles") else "FALTAN_DOCUMENTOS"
        if estado_faltante == "DOCUMENTO_ILEGIBLE":
            missing = metadata["PaginasIlegibles"]
        registros.append(dict(_armar_registro(metadata["OrdenCompra"], estado_faltante, None, facturas_individuales, missing, simbolo),
                              ocs=[metadata["OrdenCompra"]]))
    elif not metadata.get("OCTotales") and not metadata.get("OCTotal"):
        registros.append(dict(_armar_registro(metadata["OrdenCompra"], "SIN_TOTAL_OC", None, facturas_individuales, [], simbolo),
                              ocs=[metadata["OrdenCompra"]]))
    else:
        nombre_proveedor = datos_comprobante.get("nombre", "Desconocido")
        facturas_individuales, apartadas = _apartar_facturas_sin_su_oc(metadata, facturas_individuales)
        metadata["EnStodPorOC"] = _en_stod_por_oc(metadata, facturas_individuales, stod_db)
        # 1. Evaluar cada OC SIN grabar nada, para decidir el estado de cada contraseña completa
        por_oc =_conciliar_por_oc(metadata, facturas_individuales, nombre_proveedor, simbolo, simular=True)
        ya_con_contrasena, creadas_despues, misma_oc = _ocs_con_contrasena(por_oc, metadata, stod_db, fecha_correo)
        repetidas = _ocs_con_numero_de_otro_proveedor(por_oc, metadata, stod_db, omitir=ya_con_contrasena)
        _marcar_numero_de_otro_proveedor(por_oc, repetidas)
        grupos = []
        for ocs in _agrupar_por_realizador(metadata, list(por_oc)):
            aparte = [oc for oc in ocs if oc in repetidas]
            # Una OC que Tesorería no tramita (gestión propia, fuera de cartera…) no es parte de la contraseña: va
            # aparte y no rechaza las demás de la misma persona (rechazada N.º 168 del 28/12/2026: una OC del Taller
            # zona 13 rechazó otras siete de la gestora que cuadraban)
            fuera = [oc for oc in ocs if oc not in repetidas
                     and por_oc[oc]["resultado"].estado in reglas.RECHAZOS_FUERA_DE_TESORERIA]
            grupos += [g for g in ([oc for oc in ocs if oc not in repetidas and oc not in fuera], fuera, aparte) if g]
        for ocs in grupos:
            # Las OC que ya tienen contraseña (del robot o hecha a mano en STOD) se dejan fuera y la contraseña
            # se arma con las nuevas; si todas la tienen, el registro se rechaza como DUPLICADO
            omitidas = [oc for oc in ocs if oc in ya_con_contrasena]
            if omitidas and len(omitidas) < len(ocs):
                ocs = [oc for oc in ocs if oc not in omitidas]
            registro = _armar_registro_grupo(ocs, por_oc, simbolo)
            if omitidas == ocs and all(oc in creadas_despues for oc in ocs):
                registro = _creada_mientras_esperaba(registro, sorted({c for oc in ocs for c in creadas_despues[oc]}))
                registros.append(registro)
                continue
            if omitidas:
                registro = _anotar_ya_con_contrasena(registro, omitidas, ya_con_contrasena, por_oc, misma_oc)
            if registro["estado"] != "Rechazada":
                registro = _rechazar_si_ya_pagada(registro, por_oc, metadata, stod_db, simbolo)
            # 2. Solo una contraseña aceptada registra sus facturas en el backlog
            #    (flush; se confirma con las solicitudes). Si cualquier OC de la contraseña
            #    tiene un problema, se rechaza entera y no se registra ninguna de sus facturas.
            if registro["estado"] != "Rechazada":
                for oc in ocs:
                    _conciliar_una_oc(metadata, oc, por_oc[oc]["facturas"], por_oc[oc]["total"],
                                      nombre_proveedor, simbolo, simular=False)
            registros.append(registro)
        if apartadas:
            registros.append(dict(_armar_registro("OC_DESCONOCIDA", "FACTURA_SIN_OC", None, apartadas, [], simbolo),
                                  ocs=["OC_DESCONOCIDA"]))

    # Facturas cuyo número no se pudo leer con seguridad: no se usan, y el registro lo dice para que se revise
    # Cada hoja va solo en la contraseña de su OC (#5734: la hoja de la OC 29001140 salía también en la 32001982);
    # si no se sabe de qué OC es, va en todas
    sin_numero = metadata.get("FacturasSinNumero") or []
    oc_de_hoja = {(os.path.basename(p["pdf"]), p["idx"] + 1): oc
                  for oc, paginas in (metadata.get("PaginasPorOC") or {}).items() for p in paginas}

    def oc_de(entrada):
        m = re.match(r"(.+) \(página (\d+)\)$", entrada)
        return oc_de_hoja.get((m.group(1), int(m.group(2)))) if m else None
    todas_ocs = {oc for r in registros for oc in r.get("ocs") or []}
    for r in registros:
        mias = [s for s in sin_numero if oc_de(s) in (r.get("ocs") or []) or oc_de(s) not in todas_ocs]
        if mias:
            nota = f"REVISAR: no se pudo leer con seguridad el número de factura en {', '.join(mias)}"
            r["missing_str"] = " | ".join(x for x in (nota, r.get("missing_str")) if x)[:255]
    registros = _duplicado_si_oc_ya_cubierta(registros, metadata, stod_db)
    for r in registros:
        r.update(metadata=metadata, datos_comprobante=datos_comprobante, por_oc=por_oc)
    return registros


def _repartir_documentos(metadata, registros, rutas_pdfs):
    """Mueve los PDF del correo a la carpeta de cada contraseña (r["ruta"]) y guarda la OC y tipo de cada hoja."""
    # 4. Repartir los documentos en la carpeta de cada contraseña.
    # Un PDF cuyas páginas son todas de una misma contraseña se mueve completo; un PDF que
    # mezcla OCs de contraseñas distintas se separa en un PDF por contraseña.
    # Las hojas de una OC omitida por tener ya contraseña quedan con el registro donde se anotó
    registro_de_oc = {oc: i for i, r in enumerate(registros) for oc in r.get("ocs_omitidas", []) + r["ocs"]}
    paginas_por_pdf = {}
    for oc, paginas in (metadata.get("PaginasPorOC") or {}).items():
        for p in paginas:
            i = registro_de_oc.get(oc, 0)
            paginas_por_pdf.setdefault(p["pdf"], {}).setdefault(i, []).append(dict(p, oc=oc))

    def nombre_para(r, paginas, pdf_path):
        ocs_paginas = {p["oc"] for p in paginas}
        if len(ocs_paginas) <= 1:
            return _nombre_documento(next(iter(ocs_paginas), r["ocs"][0]), paginas, pdf_path)
        return f"{_segmento_carpeta(r['etiqueta'])}.pdf"

    # OC y tipo de cada hoja de cada archivo final, por contraseña: para compaginar al imprimir
    # (cada factura junto a su OC) sin volver a pasar el OCR. {i_registro: {archivo: [{oc, tipo}]}}
    hojas_por_registro = {}

    def hojas_de(paginas):
        return [{"oc": p["oc"], "tipo": p["tipo"]} for p in sorted(paginas, key=lambda p: p["idx"])]

    for pdf_path in rutas_pdfs:
        grupos = paginas_por_pdf.get(pdf_path, {})
        if len(grupos) <= 1:
            i = next(iter(grupos), 0)
            r = registros[i]
            final = _mover_a_carpeta(pdf_path, r["ruta"], nombre_para(r, grupos.get(i, []), pdf_path))
            if grupos:
                hojas_por_registro.setdefault(i, {})[final] = hojas_de(grupos[i])
        else:
            for i, paginas in grupos.items():
                r = registros[i]
                nombre = nombre_para(r, paginas, pdf_path)
                parte = os.path.join(os.path.dirname(pdf_path), f"parte_{i}_{nombre}")
                _extraer_paginas(pdf_path, [p["idx"] for p in paginas], parte)
                final = _mover_a_carpeta(parte, r["ruta"], nombre)
                hojas_por_registro.setdefault(i, {})[final] = hojas_de(paginas)
            log.info(f"✂️ {os.path.basename(pdf_path)} separado en {len(grupos)} documentos (uno por contraseña).")
    for i, hojas in hojas_por_registro.items():
        _guardar_hojas_oc(registros[i]["ruta"], hojas)


def _normalizar_nombre(nombre):
    """'REPUESTOS - Nincy Ortiz' -> 'repuestos nincy ortiz' (sin acentos ni signos), para comparar."""
    import unicodedata
    texto = unicodedata.normalize("NFKD", str(nombre or "")).encode("ascii", "ignore").decode()
    return re.sub(r"\s+", " ", re.sub(r"[^a-z0-9]+", " ", texto.lower())).strip()


def _un_digito_distinto(a, b) -> bool:
    return len(a) == len(b) and sum(x != y for x, y in zip(a, b)) == 1


def _corregir_ocs_con_sap(metadata, no_existen, stod_db, id_empresa) -> dict:
    """OC correcta de cada número que no existe en SAP: ``{correcta: leída}``. Una OC escaneada puede traer la capa de
    texto del escáner con un dígito mal (#7435: 26414154 por 26014154) y el OCR también se equivoca. Solo se corrige
    si en SAP hay exactamente una OC abierta del mismo proveedor (NIT), con el mismo total y un solo dígito distinto;
    si no, la OC queda bloqueada para que se revise contra el documento."""
    nit = metadata.get("NIT")
    if not no_existen or not nit or nit == "NIT_DESCONOCIDO":
        return {}
    abiertas = stod_db.ocs_abiertas_de_proveedor_sap(nit, id_empresa)
    totales = metadata.get("OCTotales") or {}
    leidas = {str(oc) for oc in totales} | {str(metadata.get("OrdenCompra"))}
    corregidas = {}
    for oc in no_existen:
        total = totales.get(oc) or sum(_monto_factura(f.get("total")) for f in metadata.get("FacturasIndividuales") or []
                                       if str(f.get("orden_compra")) == oc)
        if not total:
            continue
        candidatas = [a["oc"] for a in abiertas if _un_digito_distinto(oc, a["oc"]) and abs(a["total"] - float(total)) <= 0.01
                      and a["oc"] not in leidas and a["oc"] not in corregidas]
        if len(candidatas) == 1:
            corregidas[candidatas[0]] = oc
        else:
            log.info(f"OC {oc} no existe en SAP y no se pudo corregir: {len(candidatas)} OC abiertas del proveedor "
                     "con el mismo total y un dígito distinto")
    return corregidas


def _monto_factura(valor) -> float:
    try:
        return float(str(valor or 0).replace(",", ""))
    except ValueError:
        return 0.0


def _renombrar_oc(metadata, leida, correcta):
    """Cambia el número de una OC en todo lo leído del correo (totales, quién la hizo, páginas, facturas...)."""
    for clave, valor in list(metadata.items()):
        if clave == "OrdenCompra" and str(valor) == leida:
            metadata[clave] = correcta
        elif isinstance(valor, dict) and leida in valor:
            items = [(correcta if k == leida else k, v) for k, v in valor.items()]
            valor.clear()
            valor.update(items)
        elif isinstance(valor, list):
            for i, x in enumerate(valor):
                if x == leida:
                    valor[i] = correcta
                elif isinstance(x, dict) and str(x.get("orden_compra")) == leida:
                    x["orden_compra"] = correcta


def _vincular_con_totales_de_sap(metadata):
    """Con los totales de SAP se vuelven a unir por monto las facturas a sus OC (planes C y D del OCR), y sus hojas
    pasan a esa OC para que el PDF vaya a la carpeta de su contraseña y al imprimir quede junto a su OC."""
    from .ocr import vincular_por_monto
    for fac, anterior, nueva in vincular_por_monto(metadata.get("FacturasIndividuales") or [], metadata["OCTotales"]):
        log.info(f"Factura {fac['referencia']}: pasa de la OC {anterior} a la {nueva} con el total de SAP")
        _mover_hojas_de_factura(metadata.get("PaginasPorOC") or {}, fac["referencia"], anterior, nueva)


def _confirmar_totales_con_letras(metadata, datos) -> list:
    """Factura escaneada cuyo total en números no se pudo leer: si su total en letras, aun con palabras destrozadas,
    da exactamente lo que le falta a su OC según SAP, se usa ese monto; también si su fila de totales lo trae con el
    punto decimal leído como espacio (ocr.total_sin_punto_confirma). Solo se confirma el monto de SAP, nunca se
    deduce: al leer los documentos el total de la OC escaneada también puede estar mal (Globustek, rechazada N.º 71
    del 18/12/2026: «SEISC/E/VIOS» y la OC leída Q3.65; se tomó una línea de Q2,761.00 por total y se rechazó la OC
    de Q3,651.00 por faltante). También si trae escritos ese monto y su IVA (ocr.total_con_iva_confirma), en su texto o
    en la hoja sin número que la sigue en su PDF. Devuelve las referencias corregidas."""
    from .ocr import texto_completo, total_con_iva_confirma, total_en_letras_confirma, total_sin_punto_confirma
    facturas = metadata.get("FacturasIndividuales") or []
    confirmadas = []
    for oc, d in datos.items():
        total_sap = float(d.get("total") or 0)
        de_la_oc = [f for f in facturas if str(f.get("orden_compra")) == str(oc)]
        if total_sap <= 0 or abs(sum(_monto_factura(f.get("total")) for f in de_la_oc) - total_sap) <= 0.05:
            continue
        for fac in de_la_oc:
            falta = round(total_sap - sum(_monto_factura(f.get("total")) for f in de_la_oc if f is not fac), 2)
            if falta <= 0 or abs(falta - _monto_factura(fac.get("total"))) <= 0.05:
                continue
            texto = f"{texto_completo(fac)} {fac.get('texto_hoja_siguiente') or ''}"
            como = ("su total en letras" if total_en_letras_confirma(texto, falta) else
                    "su fila de totales sin el punto decimal" if total_sin_punto_confirma(texto, falta) else
                    "su total y su IVA escritos" if total_con_iva_confirma(texto, falta) else None)
            if como:
                log.info(f"Factura {fac.get('referencia')}: total Q{falta:,.2f}, confirmado por {como} y el "
                         f"de la OC {oc} en SAP (en números se leyó Q{fac.get('total')})")
                fac["total"] = f"{falta:,.2f}"
                confirmadas.append(fac.get("referencia"))
                break
    return confirmadas


def _sumar_gastos_de_liquidacion(metadata, datos) -> list:
    """Liquidación de la gestora de placas: la OC trae sus honorarios, que factura («Factura presentada por gestora en
    su Liquidación»), y los gastos que pagó por Canella sin factura propia, el impuesto de circulación (cobros por
    cuenta ajena) y otros gastos no deducibles. Tesorería graba la factura por el total de la OC (70 de las 74
    contraseñas de gestoras de 2026) y SAP la registra igual; el robot la rechazaba por faltante (N.º 86 y 88 a 92 del
    18/12/2026). Con las líneas de la OC en SAP, a la única factura de la OC que da exacto lo facturable (total menos
    esos gastos) se le suman los gastos. Una factura que no nombra su OC pasa antes a la OC cuyo facturable iguala
    (N.º 86: tres OC y sus tres facturas cayeron en la primera); si varias OC tienen ese facturable, a la que tiene su
    hoja pegada a la factura en el PDF (rechazada N.º 168 del 28/12/2026: cuatro OC de honorarios de Q448, cada una
    escaneada junto a su factura). Devuelve ``[(factura, gastos sumados)]``."""
    facturas = metadata.get("FacturasIndividuales") or []
    totales = metadata.get("OCTotales") or {}
    gastos = {oc: round(float(d.get("gastos_sin_factura") or 0), 2) for oc, d in datos.items()
              if oc in totales and float(d.get("gastos_sin_factura") or 0) > 0}
    facturable = {oc: round(float(totales[oc] or 0) - g, 2) for oc, g in gastos.items()}
    facturable = {oc: v for oc, v in facturable.items() if v > 0}
    if not facturable:
        return []

    def suma(oc):
        return round(sum(_monto_factura(f.get("total")) for f in facturas if str(f.get("orden_compra")) == oc), 2)
    for fac in facturas:
        if fac.get("vinculo") not in ("global", "monto"):
            continue
        actual = str(fac.get("orden_compra"))
        if abs(suma(actual) - float(totales.get(actual) or 0)) <= 0.05 or (
                actual in facturable and abs(suma(actual) - facturable[actual]) <= 0.05):
            continue
        destino = [oc for oc, v in facturable.items() if abs(v - _monto_factura(fac.get("total"))) <= 0.05]
        if len(destino) > 1:
            junto = _ocs_junto_a_la_factura(metadata.get("PaginasPorOC") or {}, fac.get("referencia"))
            destino = [oc for oc in destino if oc in junto]
        if len(destino) == 1 and destino[0] != actual:
            log.info(f"Factura {fac.get('referencia')}: pasa de la OC {actual} a la {destino[0]}, cuyos honorarios "
                     f"facturables según SAP dan su monto")
            fac["orden_compra"], fac["vinculo"] = destino[0], "monto"
            _mover_hojas_de_factura(metadata.get("PaginasPorOC") or {}, fac.get("referencia"), actual, destino[0])
    sumadas = []
    for oc, v in facturable.items():
        propias = [f for f in facturas if str(f.get("orden_compra")) == oc]
        if len(propias) != 1 or abs(_monto_factura(propias[0].get("total")) - v) > 0.05:
            continue
        fac = propias[0]
        fac["total_factura"], fac["gastos_liquidacion"] = fac.get("total"), gastos[oc]
        fac["total"] = f"{float(totales[oc]):,.2f}"
        log.info(f"Factura {fac.get('referencia')}: se suman Q{gastos[oc]:,.2f} de gastos de la liquidación sin factura "
                 f"(OC {oc} queda en Q{fac['total']})")
        sumadas.append((fac, gastos[oc]))
    return sumadas


def _ocs_junto_a_la_factura(paginas_por_oc, referencia) -> set:
    """OC cuya hoja está justo antes o justo después de la factura en su PDF (después de la factura y de las hojas sin
    número que la siguen)."""
    hojas = {(h["pdf"], h["idx"]): (oc, h) for oc, lista in paginas_por_oc.items() for h in lista}
    junto = set()
    for (pdf, idx), (_, hoja) in hojas.items():
        if hoja.get("tipo") == "OC" or str(hoja.get("ref") or "") != str(referencia):
            continue
        fin = idx + 1
        while (sigue := hojas.get((pdf, fin))) and not sigue[1].get("ref") and sigue[1].get("tipo") != "OC":
            fin += 1
        junto |= {str(hojas[p][0]) for p in ((pdf, idx - 1), (pdf, fin)) if p in hojas and hojas[p][1].get("tipo") == "OC"}
    return junto


def _apartar_facturas_sin_su_oc(metadata, facturas):
    """Una factura que no nombra su OC (vínculo «global»: a falta de otra se le puso la OC del correo) y que deja esa
    OC con sobremonto se aparta para revisión si, sin ella, la OC cuadra exacto: no debe tumbar las demás OC.
    #7723 (Compro): la OC de la factura venía de cabeza y no se leyó; la factura cayó en otra OC del correo y se
    rechazaron las 8 OC, que cuadraban. Si dos facturas podrían sobrar, no se adivina, salvo que las facturas de su
    propio documento cubran la OC exacto: entonces se apartan todas las que no la nombran (#8010, Universal de Motos:
    tres facturas de OC viejas, cada una con su contraseña anterior, cayeron en la OC 26012552). Devuelve
    (facturas para conciliar, facturas apartadas); las hojas apartadas pasan a OC_DESCONOCIDA y
    metadata["FacturasApartadasPorOC"] guarda de qué OC salió cada una, para que esa contraseña no se cree sola."""
    apartadas = []
    for oc, total in (metadata.get("OCTotales") or {}).items():
        if total is None:
            continue
        de_la_oc = [f for f in facturas if f.get("orden_compra") == oc]
        suma = sum(_monto_factura(f.get("total")) for f in de_la_oc)
        if suma - float(total) <= 0.05:
            continue
        propias = [f for f in de_la_oc if f.get("vinculo") == "documento"]
        sin_su_oc = [f for f in de_la_oc if f.get("vinculo") == "global"]
        if propias and sin_su_oc and abs(sum(_monto_factura(f.get("total")) for f in propias) - float(total)) <= 0.05:
            sobran = sin_su_oc
        else:
            sobran = [f for f in sin_su_oc if abs(suma - _monto_factura(f.get("total")) - float(total)) <= 0.05]
            if len(sobran) != 1:
                continue
        for fac in sobran:
            apartadas.append(fac)
            metadata.setdefault("FacturasApartadasPorOC", {}).setdefault(oc, []).append(fac.get("referencia"))
            _mover_hojas_de_factura(metadata.get("PaginasPorOC") or {}, fac.get("referencia"), oc, "OC_DESCONOCIDA")
            log.warning(f"⚠️ Factura {fac.get('referencia')} ({fac.get('total')}): no se encontró su OC en el correo y "
                        f"dejaba la OC {oc} con sobremonto; se aparta para revisión y la OC {oc} se evalúa sin ella")
    return [f for f in facturas if not any(f is a for a in apartadas)], apartadas


def _mover_hojas_de_factura(paginas_por_oc, referencia, anterior, nueva):
    """Las hojas de la factura, con las hojas sin número que la siguen en su mismo PDF (su continuación)."""
    hojas = paginas_por_oc.get(anterior) or []
    mover = []
    for hoja in [h for h in hojas if str(h.get("ref") or "") == str(referencia)]:
        mover.append(hoja)
        idx = hoja["idx"] + 1
        while (sigue := next((h for h in hojas if h["pdf"] == hoja["pdf"] and h["idx"] == idx), None)) \
                and not sigue.get("ref") and sigue.get("tipo") != "OC":
            mover.append(sigue)
            idx += 1
    if not mover:
        return
    paginas_por_oc[anterior] = [h for h in hojas if not any(h is m for m in mover)]
    if not paginas_por_oc[anterior]:
        del paginas_por_oc[anterior]
    paginas_por_oc.setdefault(nueva, []).extend(mover)


def _ajustar_con_sap(metadata, datos, total_corregido=False):
    """Totales de factura confirmados con el de SAP, vínculo por monto y gastos de liquidación. En un correo de varios
    proveedores se repite en cada parte (_separar_por_proveedor): con las facturas de los demás proveedores mezcladas
    en sus OC, una OC no cuadra ni tiene una sola factura."""
    confirmadas = _confirmar_totales_con_letras(metadata, datos)
    if total_corregido or confirmadas:
        _vincular_con_totales_de_sap(metadata)
    _sumar_gastos_de_liquidacion(metadata, datos)


def _completar_con_sap(metadata, stod_db):
    """Con el número de cada OC, toma de SAP quién la realizó y su total (solo lectura). El OCR de una OC
    escaneada puede mezclar en "OC realizada por" las anotaciones a mano de la hoja (y separar en varias
    contraseñas lo que es de una sola persona) o leer mal el total. Si SAP no responde, se queda lo del OCR.
    A una OC adjunta cuyo total no se pudo leer (OCsSinTotal) se le pone el total de SAP; a una OC que solo
    se menciona en la factura, no (debe venir adjunta)."""
    sin_total = set(metadata.get("OCsSinTotal") or [])
    ocs = {oc for oc in list(metadata.get("OCTotales") or {}) + list(metadata.get("RealizadoPorOC") or {})
           + list(sin_total) + [metadata.get("OrdenCompra")] if oc and oc != "OC_DESCONOCIDA"}
    if not ocs:
        return
    try:
        empresa = stod_db.empresa_stod(metadata.get("Empresa"))
        datos = stod_db.datos_ocs_sap(ocs, empresa["Id_Empresa"] if empresa else 1)
    except Exception as e:
        log.warning(f"No se pudieron consultar las OC en SAP; se usa lo leído por OCR: {e}")
        return
    id_empresa = empresa["Id_Empresa"] if empresa else 1
    faltantes, estado = ocs - set(datos), {}
    if faltantes:
        try:
            estado = stod_db.estado_ocs_sap(faltantes, id_empresa)
            corregidas = _corregir_ocs_con_sap(metadata, sorted(faltantes - set(estado)), stod_db, id_empresa)
            datos.update(stod_db.datos_ocs_sap(set(corregidas), id_empresa) if corregidas else {})
        except Exception as e:
            log.warning(f"No se pudo buscar en SAP la OC correcta de {', '.join(sorted(faltantes))}: {e}")
            corregidas = {}
        for corregida, leida in corregidas.items():
            if corregida in datos:
                _renombrar_oc(metadata, leida, corregida)
                metadata.setdefault("OCsCorregidasSAP", {})[corregida] = leida
                ocs = (ocs - {leida}) | {corregida}
                log.info(f"OC {leida} no existe en SAP: se usa la {corregida} (única OC abierta del proveedor con el "
                         "mismo total y un dígito distinto)")
        sin_total = set(metadata.get("OCsSinTotal") or [])
    from .ocr import gerentes_de_persona
    mapeo = Autorizador.query.all()
    realizados = metadata.setdefault("RealizadoPorOC", {})
    autorizadores = metadata.setdefault("AutorizadorPorOC", {})
    posibles = metadata.setdefault("GerentesPosiblesPorOC", {})
    totales = metadata.setdefault("OCTotales", {})
    proveedores = metadata.setdefault("ProveedorPorOC", {})
    total_corregido = False
    for oc, d in datos.items():
        proveedores[oc] = {"nit": d.get("nit_proveedor"), "nombre": d.get("proveedor")}
        if d["realizada_por"] and d["realizada_por"] != realizados.get(oc):
            log.info(f"OC {oc}: realizada por '{d['realizada_por']}' según SAP (OCR: '{realizados.get(oc)}')")
            realizados[oc] = d["realizada_por"]
        # Gerente de quien hizo la OC según el nombre exacto de SAP (si está registrado en el panel)
        gerentes = gerentes_de_persona(d["realizada_por"], d["realizada_por"], mapeo) if d["realizada_por"] else []
        if len(gerentes) == 1:
            autorizadores[oc] = gerentes[0]
            posibles.pop(oc, None)
        elif gerentes:
            # Varios gerentes: se respeta el que el OCR eligió por el texto de la OC ("AUTORIZA: ...", el
            # departamento); si no pudo decidir (o eligió el de otra persona) queda en REVISAR
            if autorizadores.get(oc) not in gerentes or oc in posibles:
                autorizadores[oc] = autorizadores.get(oc) if autorizadores.get(oc) in gerentes else gerentes[0]
                posibles[oc] = gerentes
        if d["total"] > 0 and oc in totales and abs(float(totales[oc] or 0) - d["total"]) > 0.01:
            log.info(f"OC {oc}: total {d['total']:,.2f} según SAP (OCR: {totales[oc]})")
            totales[oc] = d["total"]
            total_corregido = True
        elif d["total"] > 0 and oc not in totales and oc in sin_total:
            log.info(f"OC {oc}: total {d['total']:,.2f} según SAP (no se pudo leer en la OC)")
            totales[oc] = d["total"]
            total_corregido = True
    _ajustar_con_sap(metadata, datos, total_corregido)
    faltantes = ocs - set(datos)
    if faltantes:
        log.info(f"OC no encontradas en SAP (se usa el OCR): {', '.join(sorted(faltantes))}")
    # Con estas no se puede crear la contraseña (bloqueo en la propuesta y otra vez justo antes de grabar)
    metadata["OCsNoEnSAP"] = {oc: "anulada" if (estado.get(oc) or {}).get("anulada") else "no existe"
                              for oc in sorted(faltantes)}
    metadata["DatosSAP"] = datos
    # Cuentas que Tesorería no tramita (no empiezan con 1, 2, 5 ni 6, o la línea no tiene cuenta): se rechaza sin aviso
    metadata["CuentaNoAdmitidaPorOC"] = {oc: reglas.cuentas_no_admitidas(d["cuentas"]) for oc, d in datos.items()
                                         if reglas.cuentas_no_admitidas(d.get("cuentas"))}
    _marcar_fuera_de_cartera(metadata, datos, mapeo, stod_db, empresa["Id_Empresa"] if empresa else 1)
    # Áreas con gestión propia (Grafipronto, Taller zona 13, Taller Isuzu Periférico): por los centros de beneficio
    # de SAP; si la OC no está en SAP, por lo impreso en la OC
    from .ocr import area_gestion_propia
    gestion = {}
    for oc, d in datos.items():
        encontrada = area_gestion_propia(d.get("centros"))
        # Solo es del área si toda la OC es suya. Una OC mixta es una compra de otra área que reparte el gasto
        # (#32002031: Informática compró 4 impresoras, 2 cargadas al 1603) y la tramita Tesorería sin alerta
        if encontrada and encontrada[1] >= 1.0:
            gestion[oc] = {"area": encontrada[0], "completa": True, "detalle": "centro de beneficio en SAP"}
    for oc, area in (metadata.get("GestionPropiaTextoPorOC") or {}).items():
        if oc not in datos:
            gestion[oc] = {"area": area, "completa": True, "detalle": "según lo impreso en la OC (no se encontró en SAP)"}
    metadata["GestionPropiaPorOC"] = gestion
    # OC en cero (consignación o una OC "gemela" que se dejó en cero): nunca lleva contraseña. Como pista para
    # quien valida se buscan OC abiertas del mismo proveedor, día y comentario; el robot NO las usa por su cuenta.
    en_cero = metadata.setdefault("OCsEnCero", {})
    for oc, d in datos.items():
        if d["total"] > 0:
            continue
        posibles = []
        try:
            posibles = stod_db.ocs_parecidas_sap(oc, d.get("codigo_proveedor"), d.get("fecha"), d.get("comentario"),
                                                 empresa["Id_Empresa"] if empresa else 1)
        except Exception as e:
            log.warning(f"No se pudieron buscar en SAP OC parecidas a la {oc}: {e}")
        en_cero[oc] = {"abierta": d.get("abierta"), "posibles": posibles}
        log.info(f"OC {oc}: total 0 en SAP" + (f" (posible OC correcta: {', '.join(p['oc'] for p in posibles)})" if posibles else ""))


def _marcar_fuera_de_cartera(metadata, datos, mapeo, stod_db, id_empresa):
    """La cartera de Tesorería son los gerentes del panel de Autorizadores (Excel de Tesorería). Si quien hizo
    la OC no está en el panel y el historial de STOD (o su unidad) dice con claridad que su gerente es otro, la OC
    no es de Tesorería: queda en metadata["FueraDeCarteraPorOC"] y se rechaza sin aviso al proveedor. Si no se sabe
    de quién es, NO se rechaza: espera en "Empleados nuevos por asignar". Solo SELECT."""
    from .ocr import gerentes_de_persona
    from .propuesta import _normal
    cartera = {_normal(m.gerente) for m in mapeo}
    fuera = metadata.setdefault("FueraDeCarteraPorOC", {})
    if not cartera:
        return   # panel vacío: no hay cartera contra qué comparar
    por_ocr = metadata.get("AutorizadorPorOC") or {}
    for oc, d in datos.items():
        quien = d.get("realizada_por")
        if not quien or _normal(por_ocr.get(oc)) in cartera or gerentes_de_persona(quien, quien, mapeo):
            continue   # su gerente está en el panel (por SAP o por lo leído en la OC)
        try:
            sugerido = stod_db.autorizador_sugerido([oc], id_empresa)
        except Exception as e:
            log.warning(f"OC {oc}: no se pudo buscar el gerente en STOD/SAP: {e}")
            continue
        if not sugerido or _normal(sugerido["nombre"]) in cartera:
            continue
        if sugerido["fuente"] == "historial":
            if sugerido["veces"] < 0.8 * sugerido["total"]:
                continue   # ha usado varios gerentes: lo decide quien valida
            detalle = (f"{sugerido['veces']} de las {sugerido['total']} contraseñas anteriores de {quien} "
                       f"fueron de ese gerente en STOD")
        else:
            detalle = f"la unidad '{sugerido['unidad']}' de STOD, departamento SAP '{sugerido['departamento']}'"
        fuera[oc] = {"gerente": sugerido["nombre"], "realizador": quien, "detalle": detalle}
        log.info(f"OC {oc}: de {quien}, gerente {sugerido['nombre']} (fuera de la cartera de Tesorería)")


def _datos_del_proveedor(metadata, datos_comprobante, stod_db, fecha_correo):
    """Valida en STOD al proveedor del NIT de metadata y completa datos_comprobante con su nombre, código,
    condiciones y forma de pago, fecha de cheque (desde fecha_correo) y moneda. Solo lectura en STOD.
    Se usa al procesar un correo y al recalcular un registro desde el panel."""
    if metadata.get("NIT") and metadata.get("NIT") != "NIT_DESCONOCIDO":
        res_prov = stod_db.validar_proveedor_por_nit(metadata["NIT"], metadata.get("Empresa"))
        if res_prov.get("exito"):
            datos_comprobante["nombre"] = res_prov["nombre_proveedor"]
            datos_comprobante["codigo_proveedor"] = res_prov["codigo_proveedor"]
            
            res_cond = stod_db.obtener_condiciones_por_codigo(res_prov["codigo_proveedor"], metadata.get("Empresa"))
            if res_cond.get("exito"):
                from .propuesta import dias_de_condicion, viernes_de_pago
                # La fecha del correo viene en UTC (Graph): un correo de la noche ya es "mañana" en UTC.
                # Los días de crédito cuentan desde la fecha de recepción en Guatemala (UTC-6).
                recibido = (fecha_correo - timedelta(hours=6)).date()
                datos_comprobante["fecha_recibido"] = recibido.isoformat()
                # Días de crédito provisionales: los del proveedor en STOD. Al armar la propuesta se reemplazan
                # por la condición de pago de la OC en SAP (consulta, nunca el OCR); si la OC no está en SAP,
                # se queda esta fecha con una alerta para que Tesorería la confirme.
                cond_pago = res_cond["dias_credito"]
                datos_comprobante["origen_condiciones"] = "stod"

                datos_comprobante["condiciones_pago"] = cond_pago
                datos_comprobante["forma_pago"] = res_cond["forma_pago"]

                dias_credito = cond_pago if isinstance(cond_pago, int) else (dias_de_condicion(cond_pago) or 0)
                datos_comprobante["fecha_cheque"] = viernes_de_pago(recibido, dias_credito).strftime('%Y-%m-%d')
                
                moneda_db = str(res_cond.get("moneda", "")).upper()
                if "USD" in moneda_db or "DOLAR" in moneda_db:
                    datos_comprobante["moneda"] = "Dolares"
                elif moneda_db:
                    datos_comprobante["moneda"] = "Quetzales"
                else:
                    datos_comprobante["moneda"] = ""


def _proveedor_segun_sap(metadata, facturas):
    """Compara el NIT leído en la OC con el proveedor que tiene la OC en SAP. El OCR de una OC escaneada
    puede leer mal el NIT ("949026 4", un 8 por un 3); el número de OC casi siempre se lee bien.
    Si SAP da otro NIT y las facturas (FEL, casi siempre digitales) son de ese NIT, se usa el de SAP:
    cambia metadata["NIT"] y vuelve a comprobar el emisor de cada factura. Si las facturas no lo
    confirman, se deja lo leído. Devuelve la alerta para el detalle {"nivel", "mensaje"} o None."""
    from .ocr import _verificar_nit_emisor
    proveedores = {(d["codigo_proveedor"], d["proveedor"], d.get("nit_proveedor"))
                   for d in (metadata.get("DatosSAP") or {}).values() if d.get("codigo_proveedor")}
    if len(proveedores) != 1:   # OCs no encontradas en SAP o de proveedores distintos
        return None
    codigo, nombre, nit_sap = proveedores.pop()
    def digitos(n):
        return re.sub(r'[^0-9K]', '', str(n or '').upper())
    if not digitos(nit_sap) or digitos(nit_sap) == digitos(metadata.get("NIT")):
        return None
    leido = metadata.get("NIT")
    leido_txt = f"'{leido}'" if leido and leido != "NIT_DESCONOCIDO" else "(no se pudo leer)"
    confirman = [f for f in facturas if f.get("texto") and _verificar_nit_emisor(f["texto"], nit_sap)[0] == "COINCIDE"]
    if not confirman:
        log.warning(f"NIT leído {leido_txt} distinto al de SAP ({nit_sap}, {codigo}); las facturas no lo confirman, se deja lo leído")
        return {"nivel": "revisar",
                "mensaje": f"El NIT leído en la OC {leido_txt} no coincide con SAP: la OC es del proveedor {codigo} "
                           f"{nombre} (NIT {nit_sap}), pero las facturas no lo confirman. Verifique el proveedor."}
    log.info(f"NIT {leido_txt} corregido con SAP: {nit_sap} ({codigo} {nombre}), confirmado por {len(confirman)} factura(s)")
    metadata["NIT"] = nit_sap
    for f in facturas:
        if f.get("texto"):
            f["nit_emisor"], f["nit_emisor_leido"] = _verificar_nit_emisor(f["texto"], nit_sap)
    return {"nivel": "info",
            "mensaje": f"El NIT leído en la OC {leido_txt} no coincidía; se usó el proveedor de la OC en SAP: {codigo} "
                       f"{nombre} (NIT {nit_sap}), confirmado con el NIT emisor de la factura."}


def recalcular_propuesta(log_entry, stod):
    """Vuelve a leer los PDF guardados (OC-* y FAC-*) de un registro aceptado y arma de nuevo su contraseña
    propuesta con las reglas actuales del robot (OCR, SAP y STOD, solo lectura). No toca el buzón ni el backlog:
    las facturas leídas deben ser las mismas del registro y con los mismos montos; si cambian, la conciliación
    ya hecha no vale y el correo se debe reprocesar. Devuelve (propuesta, nit); RuntimeError si no se puede."""
    from .propuesta import _monto, armar_contrasena_propuesta
    anterior = json.loads(log_entry.propuesta or 'null') or {}
    propias = [l for l in anterior.get('lineas') or [] if not l.get('de_entrega_previa')]
    previas = [l for l in anterior.get('lineas') or [] if l.get('de_entrega_previa')]
    if not propias:
        raise RuntimeError("El registro no tiene facturas en su propuesta.")
    carpeta = ubicar_carpeta(log_entry.carpeta)
    if carpeta is None:
        raise RuntimeError("No se encontró la carpeta con los documentos del registro.")
    pdfs = sorted(os.path.join(carpeta, f) for f in os.listdir(carpeta)
                  if f.lower().endswith('.pdf') and f.upper().startswith(('OC-', 'FAC-')))
    if not pdfs:
        raise RuntimeError("La carpeta del registro no tiene los PDF de la OC y las facturas.")

    metadata = extract_metadata_from_documents(
        pdfs, reglas.dia_de_llegada(log_entry.recibido) if log_entry.recibido else None)
    stod_db = stod
    _completar_con_sap(metadata, stod_db)
    esperadas = {str(l['referencia']): l for l in propias}
    facturas = [f for f in metadata.get("FacturasIndividuales") or [] if str(f.get("referencia")) in esperadas]
    leidas = {str(f['referencia']): round(_monto(f.get('total')), 2) for f in facturas}
    distintas = [r for r, l in esperadas.items() if r not in leidas or abs(leidas[r] - float(l['total'] or 0)) > 0.01]
    if distintas:
        detalle = ", ".join(f"{r} (antes {float(esperadas[r]['total'] or 0):,.2f}, ahora "
                            f"{'no se leyó' if r not in leidas else format(leidas[r], ',.2f')})" for r in distintas)
        raise RuntimeError(f"Al leer de nuevo los documentos cambian las facturas: {detalle}. "
                           "Este registro se debe reprocesar desde el correo.")
    # Cada factura conserva la OC con la que se concilió, salvo que SAP haya corregido ese número
    corregida = {leida: correcta for correcta, leida in (metadata.get("OCsCorregidasSAP") or {}).items()}
    for f in facturas:
        oc = str(esperadas[str(f["referencia"])].get("orden_compra") or f.get("orden_compra") or "")
        f["orden_compra"] = corregida.get(oc, oc) or None
        antes = esperadas[str(f["referencia"])]
        stod_antes = str(antes.get("referencia_stod") or "")
        if stod_antes != str(f["referencia"]) and re.fullmatch(re.escape(str(f["referencia"])) + r"[1-9]", stod_antes):
            f["referencia_stod"], f["repetida_en"] = stod_antes, antes.get("repetida_en") or "de STOD"
    ocs = list(dict.fromkeys(corregida.get(str(l['orden_compra']), str(l['orden_compra']))
                             for l in propias if l.get('orden_compra')))

    nota_proveedor = _proveedor_segun_sap(metadata, facturas)
    datos_comprobante = {"nit": metadata.get("NIT", ""), "autorizador": metadata.get("Autorizador", ""),
                         "orden_compra": ocs[0] if ocs else "", "facturas": facturas, "nota_proveedor": nota_proveedor}
    _datos_del_proveedor(metadata, datos_comprobante, stod_db, log_entry.recibido or _ahora_utc())
    registro = {"estado": "Aceptada", "ocs": ocs, "facturas": facturas,
                "autorizador": (metadata.get("AutorizadorPorOC") or {}).get(ocs[0] if ocs else None, metadata.get("Autorizador"))}
    # armar_contrasena_propuesta inserta cada línea previa al inicio: se pasan al revés para conservar su orden
    propuesta = armar_contrasena_propuesta(registro, metadata, datos_comprobante, stod_db, lineas_previas=previas[::-1])
    if not propuesta:
        raise RuntimeError("No se pudo armar la contraseña propuesta.")
    return propuesta, metadata.get("NIT")


def _agrupar_por_realizador(metadata, ocs):
    """Agrupa las OCs del correo por su gerente autorizador: las OCs de personas distintas con el mismo
    gerente van en una sola contraseña. El gerente sale de quien realizó la OC ("OC realizada por:",
    tomado de SAP) y del mapeo del panel; si la persona no tiene gerente registrado se agrupa por la
    persona. Tolera pequeñas diferencias del OCR.
    Una contraseña de STOD lleva una sola moneda: las OC en quetzales y en dólares (moneda de la OC en SAP)
    van en contraseñas distintas aunque tengan el mismo gerente."""
    from difflib import SequenceMatcher
    realizados = metadata.get("RealizadoPorOC") or {}
    autorizadores = metadata.get("AutorizadorPorOC") or {}
    sap = metadata.get("DatosSAP") or {}

    def moneda(oc):
        cur = str((sap.get(oc) or {}).get("moneda") or "").strip().upper()
        return ("$" if cur in ("USD", "US$", "$") else "Q") if cur else None

    grupos = []  # [[clave, moneda, [ocs]]]
    for oc in ocs:
        clave = _normalizar_nombre(autorizadores.get(oc) or realizados.get(oc) or metadata.get("Autorizador"))
        for grupo in grupos:
            mismo_gerente = grupo[0] == clave or (clave and grupo[0] and SequenceMatcher(None, grupo[0], clave).ratio() >= 0.9)
            if mismo_gerente and (grupo[1] == moneda(oc) or None in (grupo[1], moneda(oc))):
                grupo[2].append(oc)
                grupo[1] = grupo[1] or moneda(oc)
                break
        else:
            grupos.append([clave, moneda(oc), [oc]])
    if len(grupos) < len(ocs):
        log.info(f"OCs agrupadas por gerente autorizador y moneda: {[(g[0], g[1], len(g[2])) for g in grupos]}")
    return [g[2] for g in grupos]


def _armar_registro_grupo(ocs, por_oc, simbolo):
    """Arma el registro de una contraseña que agrupa una o varias OCs de la misma persona.
    Estado: Rechazada si cualquier OC tiene un problema o no cuadra con sus facturas; Aceptada si todas cuadran."""
    sub = {oc: _armar_registro(oc, por_oc[oc]["resultado"].estado, por_oc[oc]["resultado"], por_oc[oc]["facturas"], [], simbolo)
           for oc in ocs}
    facturas = [f for oc in ocs for f in por_oc[oc]["facturas"]]
    if len(ocs) == 1:
        return dict(sub[ocs[0]], ocs=ocs, facturas=facturas)

    estados = {oc: por_oc[oc]["resultado"].estado for oc in ocs}
    for estado_final in ("GESTION_PROPIA", "FUERA_DE_CARTERA", "CUENTA_NO_ADMITIDA", "OTRA_EMPRESA_GRUPO", "OC_EN_CERO", "NIT_NO_COINCIDE", "FACTURA_FUERA_DE_MES", "SIN_TOTAL_OC", "SIN_FACTURA", "SOBREMONTO", "DUPLICADO", "PENDIENTE_COMPLEMENTO"):
        afectadas = [oc for oc in ocs if estados[oc] == estado_final]
        if afectadas:
            break
    else:
        estado_final, afectadas = "COMPLETO_ACEPTADO", []
    notas = [f["nota"] for f in facturas if f.get("nota")]

    if estado_final == "COMPLETO_ACEPTADO":
        total = sum(por_oc[oc]["resultado"].monto_acumulado for oc in ocs)
        registro = {"estado": "Aceptada", "missing_str": " | ".join(notas)[:255] or None,
                    "tipo_notificacion": "COMPLETO_ACEPTADO",
                    "mensaje_notificacion": (f"Confirmación de Recepción Completa: Se recibieron {len(facturas)} facturas de "
                                             f"{len(ocs)} Órdenes de Compra por un total de {simbolo}{total:,.2f}. Todas quedaron "
                                             f"cubiertas al 100% y su contraseña pasó a la cola de autorización de pago.")}
    else:
        # Problemas de cualquier tipo (no solo los de mayor prioridad) para que el detalle sea completo
        problemas = [oc for oc in ocs if estados[oc] != "COMPLETO_ACEPTADO"]
        detalle = " | ".join(f"OC {oc}: {sub[oc]['missing_str']}" for oc in problemas if sub[oc]["missing_str"])
        mensaje = " ".join(sub[oc]["mensaje_notificacion"] for oc in problemas if sub[oc]["mensaje_notificacion"])
        tipo = None if estado_final in ("SIN_TOTAL_OC", "OTRA_EMPRESA_GRUPO", "GESTION_PROPIA", "FUERA_DE_CARTERA",
                                       "CUENTA_NO_ADMITIDA") else (
            "RECHAZADA" if estado_final in ("SIN_FACTURA", "NIT_NO_COINCIDE", "FACTURA_FUERA_DE_MES",
                                            "PENDIENTE_COMPLEMENTO", "OC_EN_CERO")
            else estado_final)
        registro = {"estado": "Rechazada",
                    "missing_str": f"Contraseña de {len(ocs)} OCs rechazada. {detalle}"[:255],
                    "tipo_notificacion": tipo, "mensaje_notificacion": mensaje}
    duplicadas = [d for oc in ocs for d in sub[oc]["duplicadas"]]
    return dict(registro, oc=ocs[0], ocs=ocs, estado_final=estado_final, facturas=facturas, duplicadas=duplicadas)


def _facturas_por_el_total(facturas, total_oc):
    """Números de las facturas que, cada una sola, son por el total de la OC, si son dos o más
    (refacturación o doble cobro, caso 12). Lista vacía en cualquier otro caso."""
    if not total_oc or total_oc <= 0:
        return []
    iguales = [f.get("referencia") for f in facturas
               if abs(float(str(f.get("total") or 0).replace(",", "")) - total_oc) <= 0.05]
    return iguales if len(iguales) >= 2 else []


def _armar_registro(oc, estado_final, resultado, facturas, missing, simbolo):
    """Traduce el resultado de una OC al estado del panel, la carpeta y la notificación al proveedor.
    (tipo_notificacion = None -> no se notifica; ej. cuando el OCR no pudo leer el total,
    que es un problema interno y no del proveedor)"""
    tipo_notificacion = estado_final
    mensaje_notificacion = resultado.mensaje_alerta if resultado else None
    if estado_final == "FALTAN_DOCUMENTOS":
        estado = "Rechazada"
        missing_str = f"Faltan documentos base: {', '.join(missing)}"
        tipo_notificacion = "RECHAZADA"
        mensaje_notificacion = (f"Su trámite de contraseña no pudo ser procesado porque no se identificó: "
                                f"{', '.join(missing)}. Por favor reenvíe el correo adjuntando la Orden de Compra "
                                f"y la(s) Factura(s) en formato PDF.")
    elif estado_final == "DOCUMENTO_ILEGIBLE":
        estado = "Rechazada"
        missing_str = f"DOCUMENTO ILEGIBLE: no se pudo leer {', '.join(missing)}"[:255]
        tipo_notificacion = "RECHAZADA"
        mensaje_notificacion = (f"Su trámite de contraseña no pudo ser procesado porque el documento escaneado no se "
                                f"puede leer ({', '.join(missing)}). Por favor reenvíe la Orden de Compra y la(s) "
                                f"Factura(s) en PDF original o escaneadas con mejor resolución.")
    elif estado_final == "NIT_NO_COINCIDE":
        estado = "Rechazada"
        ajenas = [f"{f['referencia']} (NIT {f.get('nit_emisor_leido')})" for f in facturas if f.get("nit_emisor") == "NO_COINCIDE"]
        missing_str = f"NIT NO COINCIDE: factura(s) {', '.join(ajenas)} no son del proveedor de la OC {oc}."[:255]
        tipo_notificacion = "RECHAZADA"
        mensaje_notificacion = resultado.mensaje_alerta if resultado else missing_str
    elif estado_final in ("OTRA_EMPRESA_GRUPO", "GESTION_PROPIA", "FUERA_DE_CARTERA", "CUENTA_NO_ADMITIDA"):
        # Decisión de Tesorería: no se genera ni se avisa al proveedor (Mauto: la gestiona Tesorería; Grafipronto y
        # los talleres de zona 13 e Isuzu Periférico: cada área hace sus propias contraseñas; gerentes que no están
        # en Autorizadores: no son de la cartera de Tesorería; cuentas contables que no son 1, 2, 5 ni 6)
        estado = "Rechazada"
        missing_str = resultado.detalle_interno[:255]
        tipo_notificacion = None
    elif estado_final in ("OC_EN_CERO", "FACTURA_FUERA_DE_MES"):
        estado = "Rechazada"
        missing_str = resultado.detalle_interno[:255]
        tipo_notificacion = "RECHAZADA"
        mensaje_notificacion = resultado.mensaje_alerta
    elif estado_final == "SIN_FACTURA":
        estado = "Rechazada"
        missing_str = f"No se identificó la factura de la OC {oc}."
        tipo_notificacion = "RECHAZADA"
        mensaje_notificacion = (f"En su trámite de contraseña no se identificó la factura correspondiente a la "
                                f"Orden de Compra {oc}. Por favor reenvíela junto con su factura en formato PDF.")
    elif estado_final == "FACTURA_SIN_OC":
        # Ver _apartar_facturas_sin_su_oc: lo revisa Tesorería (la OC pudo venir de cabeza o ser de otro trámite)
        estado = "Rechazada"
        apartadas = ", ".join(f"{f.get('referencia')} ({simbolo}{f.get('total')})" for f in facturas)
        missing_str = (f"FACTURA SIN SU OC: no se encontró en el correo una OC legible para la factura {apartadas}; "
                       "se dejó aparte y las demás OC del correo se evaluaron sin ella.")[:255]
        tipo_notificacion = None
    elif estado_final == "SIN_TOTAL_OC":
        estado = "Rechazada"
        missing_str = (resultado.mensaje_alerta if resultado else "No se pudo leer el TOTAL de la Orden de Compra.")[:255]
        tipo_notificacion = None
    elif estado_final == "COMPLETO_ACEPTADO":
        estado = "Aceptada"
        missing_str = None
    elif estado_final == "PENDIENTE_COMPLEMENTO":
        # Las facturas no cubren el total de la OC: ya no se esperan entregas parciales, se rechaza
        estado = "Rechazada"
        missing_str = f"NO CUADRA: las facturas no cubren la OC {oc}, faltan {simbolo}{resultado.monto_pendiente:,.2f}"
        tipo_notificacion = "RECHAZADA"
        # Liquidaciones con gastos sin factura, OC de varios meses (caso 10): no se reclama un error
        mensaje_notificacion = (f"Los documentos recibidos no cubren el total de la Orden de Compra {oc} (pendiente "
                                f"{simbolo}{resultado.monto_pendiente:,.2f}). La contraseña de pago se generará cuando tengamos "
                                f"todos los documentos: por favor envíe la Orden de Compra junto con todas sus facturas y "
                                f"comprobantes en un solo correo.")
    elif estado_final == "SOBREMONTO":
        estado = "Rechazada"
        total_oc = float(resultado.monto_acumulado + resultado.monto_pendiente)
        repetidas = _facturas_por_el_total(facturas, total_oc)
        if repetidas:
            # Caso 12 (ASEMED #115/#116): factura vieja anulada con nota de crédito + factura nueva, enviadas juntas
            missing_str = (f"FACTURAS REPETIDAS: {', '.join(repetidas)} son cada una por el total de la OC {oc} "
                           f"({simbolo}{total_oc:,.2f}). Posible refacturación (una anulada con nota de crédito) "
                           f"o doble cobro: verificar.")[:255]
            mensaje_notificacion = (f"Recibimos {len(repetidas)} facturas, cada una por el total de la Orden de Compra {oc}. "
                                    f"Si alguna fue anulada, por favor envíe solo la factura vigente junto con la Orden "
                                    f"de Compra, en un solo correo.")
        else:
            missing_str = f"SOBREMONTO: Excede en {simbolo}{abs(resultado.monto_pendiente):,.2f} (facturas no registradas)"
    elif estado_final == "DUPLICADO":
        estado = "Rechazada"
        missing_str = f"DUPLICADO: {', '.join(resultado.facturas_duplicadas)} ya ingresada(s) previamente."[:255]
    else:
        estado = "Rechazada"
        missing_str = "Error de estado"
        tipo_notificacion = None
    # Notas de revisión del OCR (ej. factura que indicaba otra OC y se asignó por monto)
    notas = [f["nota"] for f in facturas if f.get("nota")]
    if notas:
        missing_str = " | ".join(([missing_str] if missing_str else []) + notas)[:255]
    duplicadas = [{"factura": d, "oc": oc} for d in (resultado.facturas_duplicadas if resultado else [])]
    return {"oc": oc, "estado_final": estado_final, "estado": estado, "missing_str": missing_str,
            "tipo_notificacion": tipo_notificacion, "mensaje_notificacion": mensaje_notificacion,
            "facturas": facturas, "duplicadas": duplicadas,
            "faltantes": list(missing) if estado_final == "FALTAN_DOCUMENTOS" else [],
            "ilegibles": list(missing) if estado_final == "DOCUMENTO_ILEGIBLE" else []}


def _segmento_carpeta(texto, maximo=80):
    """Convierte un texto leído del PDF en un nombre de carpeta válido en Windows:
    quita caracteres prohibidos, espacios repetidos y puntos finales, y limita el largo."""
    limpio = re.sub(r'[\\/:*?"<>|\r\n\t]', ' ', str(texto or ''))
    limpio = re.sub(r'\s+', ' ', limpio).strip(' .')[:maximo].strip(' .')
    return limpio or "DESCONOCIDO"


def _nombre_documento(oc, paginas, pdf_path):
    """Nombre del archivo final: OC-<número>.pdf si incluye la OC, FAC-<número>.pdf si solo trae
    facturas, o el nombre original (adjuntos que no se pudieron leer)."""
    if any(p["tipo"] == "OC" for p in paginas) and oc and oc != "OC_DESCONOCIDA":
        return f"OC-{oc}.pdf"
    ref = next((p["ref"] for p in paginas if p["tipo"] == "FAC" and p.get("ref")), None)
    if ref:
        return f"FAC-{ref}.pdf"
    return os.path.basename(pdf_path)


def _guardar_hojas_oc(carpeta, hojas):
    """Agrega a <carpeta>/_paginas_oc.json la OC y el tipo de cada hoja de los archivos de la contraseña."""
    ruta = os.path.join(carpeta, ARCHIVO_HOJAS_OC)
    try:
        previas = json.load(open(ruta, encoding="utf-8")) if os.path.exists(ruta) else {}
    except (OSError, ValueError):
        previas = {}
    previas.update(hojas)
    try:
        with open(ruta, "w", encoding="utf-8") as f:
            json.dump(previas, f, ensure_ascii=False, indent=1)
    except OSError as e:
        log.warning(f"No se pudo guardar {ARCHIVO_HOJAS_OC} en {carpeta}: {e}")


def _extraer_paginas(pdf_origen, indices, pdf_destino):
    """Escribe en pdf_destino solo las páginas indicadas (en su orden original)."""
    from PyPDF2 import PdfReader, PdfWriter
    lector = PdfReader(pdf_origen)
    escritor = PdfWriter()
    for i in sorted(indices):
        escritor.add_page(lector.pages[i])
    with open(pdf_destino, "wb") as f:
        escritor.write(f)


def _hash_archivo(filepath):
    hasher = hashlib.md5()
    try:
        with open(filepath, 'rb') as f:
            for buf in iter(lambda: f.read(65536), b''):
                hasher.update(buf)
        return hasher.hexdigest()
    except Exception:
        return None


# Windows no abre una ruta de 260 caracteres o más si el equipo no tiene activadas las rutas largas: el informe de TEZO
# (OC 37001423, 29/12/2026) quedaba en 261, el correo fallaba y se reintentaba cada minuto sin registrarse
_RUTA_MAXIMA = 259


def _nombre_que_cabe(carpeta, nombre_base, extension, sufijo=""):
    """El nombre con su sufijo y extensión, acortado por el final si la ruta pasaría de _RUTA_MAXIMA."""
    # Windows cuenta en UTF-16: un emoji del nombre ocupa dos
    sobra = len(os.path.join(carpeta, nombre_base + sufijo + extension).encode("utf-16-le")) // 2 - _RUTA_MAXIMA
    if sobra > 0:
        nombre_base = nombre_base[:max(1, len(nombre_base) - sobra)].rstrip()
    return nombre_base + sufijo + extension


def _mover_a_carpeta(origen, carpeta, nombre):
    """Mueve el archivo a la carpeta con el nombre indicado. Si ya existe un archivo idéntico
    (mismo contenido) lo omite; si existe otro con el mismo nombre agrega ' (1)', ' (2)', ...
    Si la ruta no cabe en Windows, acorta el nombre y conserva la extensión.
    Devuelve el nombre con que quedó el archivo en la carpeta."""
    nuevo_hash = _hash_archivo(origen)
    for existente in os.listdir(carpeta):
        ruta_existente = os.path.join(carpeta, existente)
        if os.path.isfile(ruta_existente) and _hash_archivo(ruta_existente) == nuevo_hash:
            log.info(f"Omitiendo adjunto duplicado (ya existe en carpeta): {nombre}")
            return existente
    nombre_base, extension = os.path.splitext(nombre)
    cabe = _nombre_que_cabe(carpeta, nombre_base, extension)
    if cabe != nombre:
        log.info(f"Nombre acortado para que la ruta quepa en Windows: {nombre} -> {cabe}")
    destino = os.path.join(carpeta, cabe)
    contador = 1
    while os.path.exists(destino):
        destino = os.path.join(carpeta, _nombre_que_cabe(carpeta, nombre_base, extension, f" ({contador})"))
        contador += 1
    shutil.move(origen, destino)
    return os.path.basename(destino)
