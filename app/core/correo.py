"""Contrato de envío de correo del hub.

El núcleo solo conoce este contrato; la implementación (SMTP contra el Exchange de Canella, en
``app/integraciones/smtp.py``) se registra al crear la aplicación, igual que la identidad. En las
pruebas se registra un enviador simulado que guarda los mensajes en memoria.
"""
from __future__ import annotations

from email.message import EmailMessage
from typing import Protocol

from flask import Flask, current_app

CLAVE_EXTENSION = "automate_enviador"


class CorreoNoEnviado(RuntimeError):
    """El servidor no aceptó el correo. El mensaje está en español y se puede mostrar."""


class Enviador(Protocol):
    def enviar(self, mensaje: EmailMessage) -> None:
        """Envía el mensaje o lanza ``CorreoNoEnviado``."""


def registrar_enviador(app: Flask, enviador: Enviador) -> None:
    app.extensions[CLAVE_EXTENSION] = enviador


def enviador() -> Enviador:
    return current_app.extensions[CLAVE_EXTENSION]
