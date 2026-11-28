"""Envío de correo por SMTP desde el buzón de automatizaciones (Exchange de Canella).

Mismo mecanismo que CODA Reports y que Expedientes de Seguros: STARTTLS, autenticación con la
cuenta del buzón y reintentos ante fallas temporales (421 o tiempo agotado). Implementa el
contrato ``app.core.correo.Enviador``.
"""
from __future__ import annotations

import smtplib
import socket
import time
from email.message import EmailMessage

from flask import Flask

from app.core.correo import CorreoNoEnviado, registrar_enviador

TIEMPO_ESPERA_S = 30
PAUSA_REINTENTO_S = 5


def _explicar(exc: Exception) -> str:
    if isinstance(exc, smtplib.SMTPAuthenticationError):
        return "el servidor de correo rechazó el usuario o la contraseña del buzón"
    if isinstance(exc, smtplib.SMTPRecipientsRefused):
        return f"el servidor rechazó los destinatarios: {', '.join(exc.recipients)}"
    if isinstance(exc, smtplib.SMTPSenderRefused):
        return f"el servidor no permite enviar como {exc.sender} con esa cuenta"
    if isinstance(exc, (TimeoutError, socket.timeout)):
        return "tiempo de espera agotado con el servidor de correo"
    if isinstance(exc, socket.gaierror):
        return "no se pudo resolver el nombre del servidor de correo"
    if isinstance(exc, (ConnectionError, smtplib.SMTPConnectError, smtplib.SMTPServerDisconnected)):
        return "no se pudo conectar con el servidor de correo"
    return str(exc) or "error desconocido del servidor de correo"


def _temporal(exc: Exception) -> bool:
    return isinstance(exc, (TimeoutError, socket.timeout, smtplib.SMTPServerDisconnected)) or getattr(exc, "smtp_code", None) == 421


class EnviadorSmtp:
    def __init__(self, servidor: str, puerto: int, usuario: str, contrasena: str, tls: bool, intentos: int) -> None:
        self._servidor, self._puerto, self._tls = servidor, puerto, tls
        self._usuario, self._contrasena, self._intentos = usuario, contrasena, max(intentos, 1)

    def enviar(self, mensaje: EmailMessage) -> None:
        if not self._servidor:
            raise CorreoNoEnviado("No se envió el correo: falta CORREO_SMTP_SERVIDOR en .env.")
        for intento in range(1, self._intentos + 1):
            try:
                with smtplib.SMTP(self._servidor, self._puerto, timeout=TIEMPO_ESPERA_S) as smtp:
                    smtp.ehlo()
                    if self._tls:
                        smtp.starttls()
                        smtp.ehlo()
                    if self._usuario:
                        smtp.login(self._usuario, self._contrasena)
                    smtp.send_message(mensaje)
                return
            except Exception as exc:
                if _temporal(exc) and intento < self._intentos:
                    time.sleep(PAUSA_REINTENTO_S)
                    continue
                raise CorreoNoEnviado(f"No se envió el correo: {_explicar(exc)}.") from exc


class EnviadorSimulado:
    """Para pruebas: guarda los mensajes en ``enviados``; con ``fallar`` simula un servidor caído."""

    def __init__(self) -> None:
        self.enviados: list[EmailMessage] = []
        self.fallar = False

    def enviar(self, mensaje: EmailMessage) -> None:
        if self.fallar:
            raise CorreoNoEnviado("No se envió el correo: no se pudo conectar con el servidor de correo.")
        self.enviados.append(mensaje)


def instalar(app: Flask) -> None:
    c = app.config
    tipo = c.get("CORREO_PROVEEDOR", "smtp")
    if tipo == "simulado":
        if not c.get("TESTING"):
            raise RuntimeError("CORREO_PROVEEDOR=simulado solo se permite en el ambiente de pruebas.")
        registrar_enviador(app, EnviadorSimulado())
    elif tipo == "smtp":
        registrar_enviador(app, EnviadorSmtp(c.get("CORREO_SMTP_SERVIDOR") or "", int(c.get("CORREO_SMTP_PUERTO") or 587),
                                             c.get("CORREO_SMTP_USUARIO") or "", c.get("CORREO_SMTP_CONTRASENA") or "",
                                             bool(c.get("CORREO_SMTP_TLS", True)), int(c.get("CORREO_INTENTOS") or 3)))
    else:
        raise RuntimeError(f"CORREO_PROVEEDOR desconocido: {tipo!r}")
