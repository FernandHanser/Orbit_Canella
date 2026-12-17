"""Buzón de Tesorería por OWA (Exchange Web Services del servidor de correo de Canella), con exchangelib.

Copia de ``owa_service.py`` del prototipo: entrega los correos y sus adjuntos con la misma forma de diccionario
(``id``, ``internetMessageId``, ``subject``, ``receivedDateTime``, ``hasAttachments``, ``from``), para que el
proceso del robot no cambie. Lee; mover a una carpeta y marcar como leído solo se usan si se encienden. Nunca envía
correos: solo guarda la copia de los avisos de rechazo que ya salieron por SMTP.
"""
from __future__ import annotations

import base64
import os
from typing import Protocol

from app.core.logs import get_logger

from .configuracion import ConfiguracionRobot

log = get_logger("contrasenas")

# Campos que se piden al listar la bandeja
CAMPOS_LISTADO = ("id", "changekey", "message_id", "subject", "datetime_received", "has_attachments", "sender", "is_read")
# Solo se descarga el contenido de los adjuntos que el robot procesa
EXTENSIONES_CON_CONTENIDO = (".pdf", ".xml")


class Buzon(Protocol):
    buzon: str

    def mensajes_desde(self, desde_utc) -> list[dict]: ...

    def es_automatico(self, msg_id: str) -> bool: ...

    def adjuntos(self, msg_id: str) -> list[dict]: ...

    def marcar_leido(self, msg_id: str) -> bool: ...

    def carpeta(self, nombre: str): ...

    def mover(self, msg_id: str, destino) -> bool: ...

    def guardar_copia(self, carpeta, asunto: str, html: str, para: str, remitente: str, imagenes) -> None: ...


def _registrar_banderas_mapi() -> None:
    # Exchange guarda como borrador lo que se crea sin enviarlo. PR_MESSAGE_FLAGS = 1 (leído, sin la marca de «no
    # enviado») lo deja como un correo enviado; solo se puede fijar al crearlo.
    from exchangelib import ExtendedProperty, Message

    class BanderasMapi(ExtendedProperty):
        property_tag = 0x0E07
        property_type = "Integer"

    if "banderas_mapi" not in {f.name for f in Message.FIELDS}:
        Message.register("banderas_mapi", BanderasMapi)


def mensaje_de_copia(account, carpeta, asunto, html, para, remitente, imagenes):
    """Copia de un correo ya enviado por SMTP, para guardarla en ``carpeta`` como enviada y leída. ``imagenes``:
    (nombre, contenido, content_id) de las que van en línea en el HTML."""
    from exchangelib import FileAttachment, HTMLBody, Mailbox, Message
    _registrar_banderas_mapi()
    mensaje = Message(account=account, folder=carpeta, subject=asunto, body=HTMLBody(html),
                      to_recipients=[Mailbox(email_address=para)], author=Mailbox(email_address=remitente),
                      is_read=True, banderas_mapi=1)
    for nombre, contenido, cid in imagenes:
        mensaje.attach(FileAttachment(name=nombre, content=contenido, is_inline=True, content_id=cid))
    return mensaje


class BuzonOwa:
    def __init__(self, config: ConfiguracionRobot):
        from exchangelib import DELEGATE, Account, Configuration, Credentials
        config.exigir_buzon()
        configuracion = Configuration(server=config.owa_servidor,
                                      credentials=Credentials(config.owa_usuario, config.owa_contrasena))
        self.account = Account(primary_smtp_address=config.owa_correo, config=configuracion,
                               autodiscover=False, access_type=DELEGATE)
        self.buzon = config.owa_correo
        self._carpetas: dict = {}

    def mensajes_desde(self, desde_utc) -> list[dict]:
        """Correos de la Bandeja de entrada recibidos desde ``desde_utc`` (UTC), leídos o no, los más antiguos
        primero."""
        from exchangelib import UTC, EWSDateTime
        desde = EWSDateTime.from_datetime(desde_utc.replace(tzinfo=UTC))
        consulta = (self.account.inbox.filter(datetime_received__gte=desde)
                    .order_by("datetime_received").only(*CAMPOS_LISTADO))
        return [self._como_dict(m) for m in consulta]

    @staticmethod
    def _como_dict(m) -> dict:
        from exchangelib import UTC
        remitente = getattr(m.sender, "email_address", None) if m.sender else None
        return {
            "id": m.id,
            "internetMessageId": m.message_id,
            "subject": m.subject,
            "receivedDateTime": m.datetime_received.astimezone(UTC).strftime("%Y-%m-%dT%H:%M:%SZ"),
            "hasAttachments": bool(m.has_attachments),
            "isRead": m.is_read,
            "from": {"emailAddress": {"address": remitente}},
        }

    def _item(self, msg_id):
        """El correo por su id, o None si ya no existe (se movió o se borró)."""
        from exchangelib.properties import ItemId
        item = list(self.account.fetch(ids=[ItemId(id=msg_id)]))[0]
        return None if isinstance(item, Exception) else item

    def es_automatico(self, msg_id) -> bool:
        """True si el correo es una respuesta automática, un rebote o un envío masivo (no se le responde): tipo de
        elemento de Exchange y encabezados estándar (RFC 3834)."""
        item = self._item(msg_id)
        if item is None:
            return False
        if str(getattr(item, "item_class", "") or "").upper().startswith(("IPM.NOTE.RULES.OOFTEMPLATE", "REPORT.")):
            return True
        encabezados = {str(h.name).lower(): str(h.value or "").strip().lower() for h in (getattr(item, "headers", None) or [])}
        return (encabezados.get("auto-submitted", "no") != "no"
                or encabezados.get("precedence") in ("bulk", "junk", "list", "auto_reply")
                or any(h in encabezados for h in ("x-autoreply", "x-autorespond"))
                # El remitente pidió no recibir respuestas automáticas (el aviso del robot lo es)
                or any(v in encabezados.get("x-auto-response-suppress", "") for v in ("all", "autoreply")))

    def adjuntos(self, msg_id) -> list[dict]:
        """Adjuntos del correo; solo los PDF y XML traen ``contentBytes``."""
        from exchangelib.attachments import FileAttachment
        item = self._item(msg_id)
        resultado = []
        for att in (item.attachments if item else []):
            es_archivo = isinstance(att, FileAttachment)
            datos = {
                "@odata.type": "#microsoft.graph.fileAttachment" if es_archivo else "#microsoft.graph.itemAttachment",
                "name": att.name or "",
                "contentType": att.content_type or "",
                "isInline": bool(att.is_inline),
                "size": att.size or 0,
            }
            if es_archivo and os.path.splitext(datos["name"])[1].lower() in EXTENSIONES_CON_CONTENIDO:
                contenido = att.content or b""
                datos["size"] = datos["size"] or len(contenido)
                datos["contentBytes"] = base64.b64encode(contenido).decode()
            resultado.append(datos)
        return resultado

    def marcar_leido(self, msg_id) -> bool:
        try:
            item = self._item(msg_id)
            if not item:
                return False
            item.is_read = True
            item.save(update_fields=["is_read"])
            return True
        except Exception as e:
            log.error(f"No se pudo marcar el correo como leído: {e}")
            return False

    def carpeta(self, nombre):
        """Carpeta creada a mano en Outlook, al nivel de la Bandeja de entrada o dentro de ella. No se crea: si no
        existe devuelve None."""
        from exchangelib.errors import ErrorFolderNotFound
        if nombre not in self._carpetas:
            for padre in (self.account.msg_folder_root, self.account.inbox):
                try:
                    self._carpetas[nombre] = padre / nombre
                    break
                except ErrorFolderNotFound:
                    continue
            else:
                return None
        return self._carpetas[nombre]

    def mover(self, msg_id, destino) -> bool:
        """Mueve el correo a ``destino``. False si ya no está en el buzón."""
        item = self._item(msg_id)
        if not item:
            return False
        item.move(destino)
        return True

    def guardar_copia(self, carpeta, asunto, html, para, remitente, imagenes) -> None:
        mensaje_de_copia(self.account, carpeta, asunto, html, para, remitente, imagenes).save()
