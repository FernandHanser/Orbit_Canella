"""Correos que el robot envía hacia afuera, por el SMTP interno (srv-ex2010), como STOD:

* avisos al proveedor cuando su correo se rechaza (plantillas ``contrasenas/correo_aviso_*.html``);
* la contraseña de pago al proveedor, con el mismo remitente, asunto, texto, adjuntos y copias que STOD.

Copia de ``notificacion_service.py`` del prototipo. Interruptor general ``CONTRASENAS_NOTIFICACIONES_MODO``
(``ConfiguracionAvisos.modo``): ``log`` (por defecto, no sale nada), ``prueba`` (todo a la dirección de prueba) o
``produccion``. Un fallo al enviar nunca detiene el trámite: solo se registra el resultado.
"""
import os
import re
import smtplib
from datetime import date, timedelta
from email.message import EmailMessage
from email.utils import formataddr

from app.core.logs import get_logger

from ..configuracion import ConfiguracionAvisos

log = get_logger("contrasenas")


def _plantilla(nombre: str, **contexto) -> str:
    """HTML de una plantilla de correo. Sin ``render_template``: el robot corre sin petición web y los procesadores de
    contexto del hub piden la sesión del usuario."""
    from flask import current_app

    from ..configuracion import leer_avisos
    config = leer_avisos()
    contacto = {"nombre": config.contacto_nombre, "telefonos": config.contacto_telefonos, "correo": config.contacto_correo}
    return current_app.jinja_env.get_template(nombre).render(contacto=contacto, **contexto)
_MODULO = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))


ASUNTO_DOCUMENTOS_INCOMPLETOS = "Canella, S.A. - Faltan documentos: su contraseña de pago no puede generarse"
LOGO_CORREO = os.path.join(_MODULO, "static", "logo_correo.png")


def aviso_documentos_incompletos(asunto_original: str = "", fecha_recibido: str = "", faltantes=None) -> dict:
    """Arma el aviso para correos sin factura u orden de compra (o que no son trámites de contraseña).
    Devuelve {'asunto', 'html', 'logo'}: el HTML usa el logo como imagen en línea (cid:logo_canella).
    Solo arma el contenido (requiere app context); el robot lo envía con NOTIFICAR_DOCUMENTOS_INCOMPLETOS=true."""
    asunto = ASUNTO_DOCUMENTOS_INCOMPLETOS + (f" (Ref: {asunto_original})" if asunto_original else "")
    cuerpo = _plantilla("contrasenas/correo_aviso_documentos_incompletos.html", asunto_original=asunto_original,
                             fecha_recibido=fecha_recibido, faltantes=faltantes or [])
    return {"asunto": asunto, "html": cuerpo, "logo": LOGO_CORREO}


ASUNTO_DUPLICADOS = "Canella, S.A. - Correo no aceptado: órdenes de compra o facturas repetidas"


def aviso_duplicados(asunto_original: str = "", fecha_recibido: str = "", duplicados=None) -> dict:
    """Arma el aviso para correos que traen OC o facturas ya recibidas (DUPLICADO).
    `duplicados`: [{'factura', 'oc', 'contrasena'}] (contrasena = "A-87799" si ya tiene, o None).
    Devuelve {'asunto', 'html', 'logo'} como aviso_documentos_incompletos (requiere app context)."""
    asunto = ASUNTO_DUPLICADOS + (f" (Ref: {asunto_original})" if asunto_original else "")
    cuerpo = _plantilla("contrasenas/correo_aviso_duplicados.html", asunto_original=asunto_original,
                             fecha_recibido=fecha_recibido, duplicados=duplicados or [])
    return {"asunto": asunto, "html": cuerpo, "logo": LOGO_CORREO}


ASUNTO_YA_RECIBIDOS = "Canella, S.A. - Documentos ya recibidos: su contraseña de pago está en trámite"
ASUNTO_YA_RECIBIDOS_GENERADA = "Canella, S.A. - Documentos ya recibidos: su contraseña de pago ya fue generada"


def aviso_ya_recibidos(asunto_original: str = "", fecha_recibido: str = "", recibidos=None) -> dict:
    """Aviso para quien reenvía documentos de un trámite que ya fue aceptado (caso 13, #7799/#7800): el rechazo por
    duplicado le hacía creer que su trámite no pasó. `recibidos`: [{'factura', 'oc', 'recibida', 'contrasena'}]."""
    recibidos = recibidos or []
    generada = bool(recibidos) and all(d.get("contrasena") for d in recibidos)
    asunto = ((ASUNTO_YA_RECIBIDOS_GENERADA if generada else ASUNTO_YA_RECIBIDOS)
              + (f" (Ref: {asunto_original})" if asunto_original else ""))
    cuerpo = _plantilla("contrasenas/correo_aviso_ya_recibidos.html", asunto_original=asunto_original,
                        fecha_recibido=fecha_recibido, recibidos=recibidos, generada=generada)
    return {"asunto": asunto, "html": cuerpo, "logo": LOGO_CORREO}


# Avisos por motivo de rechazo (plantilla común correos/aviso_proveedor.html). Las filas las arma el robot.
AVISOS = {
    "monto": {
        "titulo": "El monto de la factura no coincide con la orden de compra",
        "motivo": "El monto de la(s) factura(s) no coincide con el total de la orden de compra.",
        "titulo_detalle": "Diferencias encontradas:",
        "columnas": ["Orden de compra", "Total de la OC", "Total facturado", "Diferencia"],
        "pasos": ["Revise que el monto de la factura sea igual al total de la orden de compra.",
                  "Si la factura es mayor, solicite al comprador de Canella una orden de compra que cubra el monto total.",
                  "Envíe nuevamente la orden de compra y la factura correcta en un solo correo."],
    },
    # Dos o más facturas, cada una por el total de la OC: refacturación (una anulada con nota de crédito) o doble cobro
    "facturas_repetidas": {
        "titulo": "Recibimos más de una factura por la misma orden de compra",
        "motivo": "Recibimos varias facturas, cada una por el total de la orden de compra, por lo que no podemos "
                  "generar la contraseña de pago.",
        "titulo_detalle": "Órdenes de compra con más de una factura:",
        "columnas": ["Orden de compra", "Total de la OC", "Facturas recibidas"],
        "pasos": ["Si alguna de las facturas fue anulada (por ejemplo, con una nota de crédito), no la incluya.",
                  "Envíe solo la factura vigente junto con la orden de compra, en un solo correo."],
    },
    # Facturas que cubren solo una parte de la OC (liquidaciones con gastos sin factura, OC de varios meses):
    # no se reclama un error, se pide enviar todo junto (caso 10)
    "documentos_pendientes": {
        "titulo": "Su contraseña se generará cuando recibamos todos los documentos",
        "motivo": "Los documentos recibidos no cubren el total de la orden de compra. La contraseña de pago se "
                  "generará cuando tengamos todos los documentos que respaldan el total de la orden de compra.",
        "titulo_detalle": "Órdenes de compra pendientes de completar:",
        "columnas": ["Orden de compra", "Total de la OC", "Total recibido", "Pendiente"],
        "pasos": ["Reúna todas las facturas y comprobantes que respaldan el total de la orden de compra.",
                  "Envíe la orden de compra junto con todos sus documentos en un solo correo."],
    },
    "nit": {
        "titulo": "La factura no corresponde al proveedor de la orden de compra",
        "motivo": "La(s) factura(s) fueron emitidas por un NIT distinto al del proveedor de la orden de compra.",
        "titulo_detalle": "Facturas con un NIT distinto:",
        "columnas": ["Factura", "NIT de la factura", "Orden de compra", "NIT de la OC"],
        "pasos": ["Verifique que la factura esté emitida por la misma empresa (NIT) a la que se hizo la orden de compra.",
                  "Si la factura la emitió otra empresa de su grupo, solicite al comprador que la orden de compra se emita a nombre de esa empresa.",
                  "Envíe la orden de compra y la factura correctas en un solo correo."],
    },
    "factura_fuera_de_mes": {
        "titulo": "La factura no es del mes vigente",
        "motivo": "Solo gestionamos la contraseña de pago de facturas emitidas en el mes en curso, y la(s) factura(s) "
                  "que envió son de un mes anterior.",
        # No hay nada que corregir en la factura: el texto común («hasta que se corrija») no aplica
        "cierre": "No procede la gestión de su contraseña de pago.",
        "titulo_detalle": "Facturas de un mes anterior:",
        "columnas": ["Factura", "Fecha de emisión", "Orden de compra"],
        "pasos": ["Comuníquese con el comprador de Canella que le hizo la orden de compra para saber cómo proceder.",
                  "No envíe de nuevo esta factura por este medio: no se le generará contraseña de pago."],
    },
    "ilegible": {
        "titulo": "No pudimos leer sus documentos",
        "motivo": "Uno o más documentos escaneados no se pueden leer (imagen borrosa, inclinada o de baja resolución).",
        "titulo_detalle": "Documentos que no se pudieron leer:",
        "columnas": ["Documento"],
        "pasos": ["Envíe de preferencia el PDF original de la factura electrónica (FEL), no una foto ni un escaneo.",
                  "Si debe escanear, hágalo a 200 ppp o más, con la hoja derecha y completa.",
                  "Envíe todos los documentos nuevamente en un solo correo."],
    },
    # Falta la OC o la factura y el correo trae una imagen adjunta (#7735, Galma: la OC venía en PNG): el robot solo lee
    # PDF, así que en lugar de «falta la orden de compra» se le dice que la envíe en PDF
    "documentos_en_imagen": {
        "titulo": "Los documentos deben enviarse en PDF",
        "motivo": "Recibimos documentos como imagen (foto o captura de pantalla). La orden de compra y la factura "
                  "deben enviarse en PDF.",
        "titulo_detalle": "Archivos recibidos como imagen:",
        "columnas": ["Archivo"],
        "pasos": ["Envíe la orden de compra de Canella en PDF, no como foto ni captura de pantalla.",
                  "Envíe la factura electrónica (FEL) en PDF, a nombre de Canella, S.A. (NIT 32561-9).",
                  "Envíe todos los documentos nuevamente en un solo correo."],
    },
    "falta_factura": {
        "titulo": "Falta la factura de una orden de compra",
        "motivo": "Su correo incluye órdenes de compra a las que no les encontramos su factura.",
        "titulo_detalle": "Órdenes de compra sin factura:",
        "columnas": ["Orden de compra", "Total de la OC"],
        "pasos": ["Adjunte la factura electrónica (PDF) de cada orden de compra.",
                  "Si la factura aún no está lista, envíe esa orden de compra en otro correo cuando la tenga.",
                  "Envíe todo nuevamente en un solo correo."],
    },
    "oc_en_cero": {
        "titulo": "La orden de compra enviada tiene total cero",
        "motivo": "La orden de compra que adjuntó tiene total Q0.00, por lo que no se puede generar la contraseña de pago con ella.",
        "titulo_detalle": "Órdenes de compra en cero:",
        "columnas": ["Orden de compra", "Factura(s)"],
        "pasos": ["Verifique con el comprador de Canella cuál es la orden de compra correcta de su factura.",
                  "Envíe nuevamente la factura junto con esa orden de compra, en un solo correo."],
    },
    "oc_pagada": {
        "titulo": "Su orden de compra ya fue pagada",
        "motivo": "La orden de compra de su factura ya fue pagada (pago de contado o anticipo), por lo que no requiere contraseña de pago.",
        "cierre": "No es necesario realizar ninguna otra gestión.",
        "titulo_detalle": "Pagos registrados:",
        "columnas": ["Orden de compra", "Factura", "Monto pagado", "Fecha de pago"],
        "pasos": [],
    },
    "oc_otro_proveedor": {
        "titulo": "Su correo incluye una orden de compra de otro proveedor",
        "motivo": "Entre sus documentos viene una orden de compra que pertenece a otro proveedor.",
        "titulo_detalle": "Órdenes de compra que no son de su empresa:",
        "columnas": ["Orden de compra", "Proveedor de la OC", "NIT"],
        "pasos": ["Retire de su envío las órdenes de compra que no son de su empresa.",
                  "Envíe solo sus órdenes de compra y sus facturas, en un solo correo."],
    },
}


def aviso_proveedor(tipo: str, asunto_original: str = "", fecha_recibido: str = "", filas=None) -> dict:
    """Arma el aviso `tipo` (clave de AVISOS) con las filas del detalle. Devuelve {'asunto', 'html', 'logo'}
    como aviso_duplicados (requiere app context)."""
    datos = AVISOS[tipo]
    asunto = f"Canella, S.A. - {datos['titulo']}" + (f" (Ref: {asunto_original})" if asunto_original else "")
    cuerpo = _plantilla("contrasenas/correo_aviso_proveedor.html", asunto_original=asunto_original,
                             fecha_recibido=fecha_recibido, filas=filas or [], **datos)
    return {"asunto": asunto, "html": cuerpo, "logo": LOGO_CORREO}


def enviar_aviso(para: str, aviso: dict, config: ConfiguracionAvisos) -> str:
    """Envía un aviso HTML (de aviso_duplicados / aviso_documentos_incompletos) con el logo en línea.
    Medio según CORREO_ENVIO_MEDIO: 'smtp' (relay interno, como STOD, desde CORREO_REMITENTE) u 'owa'
    (cuenta del buzón OWA). Devuelve el texto para EmailLog.notificacion; nunca lanza excepción."""
    if not para or "@" not in para:
        return "Error: destinatario inválido"
    medio = config.envio_medio
    try:
        with open(aviso["logo"], "rb") as f:
            logo = f.read()
        if medio == "owa":
            from exchangelib import FileAttachment, HTMLBody, Mailbox, Message
            from ..buzon import BuzonOwa
            from ..configuracion import leer_robot
            cuenta = BuzonOwa(leer_robot()).account
            mensaje = Message(account=cuenta, subject=aviso["asunto"], body=HTMLBody(aviso["html"]),
                              to_recipients=[Mailbox(email_address=para)])
            mensaje.attach(FileAttachment(name="logo.png", content=logo, is_inline=True, content_id="logo_canella"))
            mensaje.send_and_save()
        else:
            mensaje = EmailMessage()
            mensaje["Subject"], mensaje["From"], mensaje["To"] = aviso["asunto"], config.remitente, para
            # Marca de correo automático (RFC 3834): los contestadores automáticos del proveedor no le responden
            mensaje["Auto-Submitted"], mensaje["X-Auto-Response-Suppress"] = "auto-replied", "All"
            mensaje.set_content("Este mensaje requiere un lector de correo con HTML.")
            mensaje.add_alternative(aviso["html"], subtype="html")
            mensaje.get_payload()[1].add_related(logo, "image", "png", cid="<logo_canella>")
            with smtplib.SMTP(config.smtp_servidor, 25, timeout=30) as smtp:
                smtp.send_message(mensaje)
        log.info(f"📨 Aviso '{aviso['asunto']}' enviado a {para} ({medio})")
        return "Enviada"
    except Exception as e:
        log.error(f"❌ No se pudo enviar el aviso a {para}: {e}")
        return f"Error: {str(e)[:200]}"


# ---------------------------------------------------------------- correo de la contraseña al proveedor (Fase 3)
# Réplica de STOD: CPRO_Contrasenas.aspx.cs (SendEmailContrasenaProveedor) y el SP CPRO_ObtenerCorreoProveedor. El
# texto lo da UTILS.dbo.usp_GetEmailBody('ContrasenaProveedor') en cada envío; la plantilla de ORBIT es su copia
# (versión del 25/11/2026) y solo se usa si STOD no responde.

ASUNTO_CONTRASENA = "Contraseña de pago"   # el mismo de STOD: las reglas de Outlook de Tesorería lo usan
# Copia de Documentos\proveedores_canella.pdf de STOD; se adjunta como "Resolución.pdf" (STOD la adjunta si existe)
RESOLUCION_PDF = os.path.join(_MODULO, "static", "Resolucion.pdf")
_aviso_resolucion = []   # el aviso de que falta se escribe una sola vez
_MESES = ("enero", "febrero", "marzo", "abril", "mayo", "junio", "julio", "agosto", "septiembre", "octubre",
          "noviembre", "diciembre")


def _limite_del_mes(anio, mes):
    # Diciembre de 2026 es una excepción fija del SP
    base = date(2026, 12, 18) if (anio, mes) == (2026, 12) else date(anio, mes, 23)
    return base - timedelta(days={5: 1, 6: 2}.get(base.weekday(), 0))


def fecha_limite_recepcion(hoy):
    """Último día de recepción de documentos que anuncia el correo, como usp_GetEmailBody (versión del 25/11/2026):
    el 23 del mes (en diciembre de 2026, el 18); sábado o domingo pasan al viernes; si ya pasó, el del mes siguiente."""
    limite = _limite_del_mes(hoy.year, hoy.month)
    if hoy > limite:
        limite = _limite_del_mes(hoy.year + (hoy.month == 12), hoy.month % 12 + 1)
    return limite


def cuerpo_contrasena_proveedor(hoy=None):
    """HTML del correo de la contraseña (requiere app context). Fecha en español como FORMAT(..., 'es-ES')."""
    fecha = fecha_limite_recepcion(hoy or date.today())
    return _plantilla("contrasenas/correo_contrasena_proveedor.html",
                           fecha_limite=f"{fecha.day:02d} de {_MESES[fecha.month - 1]} de {fecha.year}")


def limpiar_correos(correos):
    """Como ValidarCorreo de STOD: sin espacios, con '@' y sin repetir (respeta el orden)."""
    salida = []
    for c in correos or []:
        c = str(c or "").replace(" ", "").strip()
        if c and "@" in c and c.lower() not in {s.lower() for s in salida}:
            salida.append(c)
    return salida


def destinatarios_contrasena(correos_proveedor, id_empresa, config: ConfiguracionAvisos, correo_usuario=None):
    """(para, cc) del correo de la contraseña, iguales a los de STOD:
    Para = correos del proveedor + copias fijas de Canella (CPRO_ObtenerCorreoProveedor las agrega a la lista);
    CC   = stod@ y el correo del usuario de STOD que generó la contraseña.
    Si el proveedor no tiene correo no se envía nada (STOD tampoco): devuelve ([], [])."""
    proveedor = limpiar_correos(correos_proveedor)
    if not proveedor:
        return [], []
    copias = config.copias_canella if int(id_empresa or 1) == 1 else config.copias_otras_empresas
    return (limpiar_correos(proveedor + list(copias)),
            limpiar_correos([config.contrasena_remitente] + ([correo_usuario] if correo_usuario else [])))


def _nombre_archivo(nombre):
    """Nombre del adjunto de la contraseña (STOD usa "{NombreProveedor}.pdf"), sin caracteres no válidos."""
    limpio = re.sub(r"\s+", " ", re.sub(r'[\\/:*?"<>|\r\n\t]+', " ", str(nombre or ""))).strip(" .")
    return (limpio or "Contraseña")[:120] + ".pdf"


def mensaje_contrasena(para, cc, ruta_pdf, nombre_proveedor, config: ConfiguracionAvisos, hoy=None, cuerpo_html=None):
    """EmailMessage del correo de la contraseña, igual al de STOD (requiere app context). ``cuerpo_html`` es el texto
    que dio STOD; sin él se usa la copia de ORBIT."""
    mensaje = EmailMessage()
    mensaje["Subject"] = ASUNTO_CONTRASENA
    mensaje["From"] = formataddr((config.contrasena_remitente_nombre, config.contrasena_remitente))
    mensaje["To"] = ", ".join(para)
    if cc:
        mensaje["Cc"] = ", ".join(cc)
    # Correo generado automáticamente (RFC 3834): los contestadores automáticos no le responden
    mensaje["Auto-Submitted"], mensaje["X-Auto-Response-Suppress"] = "auto-generated", "All"
    mensaje.set_content("Este mensaje requiere un lector de correo con HTML.")
    mensaje.add_alternative(cuerpo_html or cuerpo_contrasena_proveedor(hoy), subtype="html")
    if os.path.isfile(RESOLUCION_PDF):
        with open(RESOLUCION_PDF, "rb") as f:
            mensaje.add_attachment(f.read(), maintype="application", subtype="pdf", filename="Resolución.pdf")
    elif not _aviso_resolucion:
        # Igual que STOD hoy: en su servidor no existe Documentos\proveedores_canella.pdf (confirmado el 24/11/2026)
        log.info("Sin %s: el correo de la contraseña sale sin Resolución.pdf, igual que en STOD", RESOLUCION_PDF)
        _aviso_resolucion.append(True)
    with open(ruta_pdf, "rb") as f:
        mensaje.add_attachment(f.read(), maintype="application", subtype="pdf", filename=_nombre_archivo(nombre_proveedor))
    return mensaje


def enviar_smtp(mensaje, para, config: ConfiguracionAvisos, cc=()):
    """Envía `mensaje` por el SMTP interno a `para` + `cc` (sobre de SMTP). Devuelve 'Enviada' o 'Error: ...'."""
    try:
        with smtplib.SMTP(config.smtp_servidor, 25, timeout=60) as smtp:
            smtp.send_message(mensaje, to_addrs=list(para) + list(cc))
        return "Enviada"
    except Exception as e:
        log.error(f"❌ No se pudo enviar '{mensaje['Subject']}' a {list(para) + list(cc)}: {e}")
        return f"Error: {str(e)[:200]}"
