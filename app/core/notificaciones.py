"""Avisos por correo de usuarios y permisos (docs/NOTIFICACIONES.md).

Dos pasos, por la regla de atomicidad (ARQUITECTURA.md):

1. ``preparar`` arma el correo y lo agrega a la bandeja (``HUB_NOTIFICACIONES``) en la **misma
   transacción** que el cambio que avisa. No confirma nada: lo hace quien hizo el cambio.
2. ``enviar`` lo manda **después** de confirmar. Si el correo falla, el cambio ya quedó guardado y
   el aviso queda pendiente para ``flask notificaciones reintentar``.

Para: la persona afectada (su correo de STOD). Copia: todos los administradores y
superadministradores del hub con correo.
"""
from __future__ import annotations

import threading
from dataclasses import dataclass
from email.message import EmailMessage
from email.utils import make_msgid
from pathlib import Path

from flask import current_app

from app.core.correo import CorreoNoEnviado, enviador
from app.core.logs import get_logger
from app.core.models import Modulo, Notificacion, Usuario, ahora_utc
from app.core.roles import NIVELES_POR_CLAVE
from app.extensions import db

log = get_logger("core")

ASUNTOS = {
    "registrado": "Ya tienes acceso a ORBIT Canella",
    "primer_ingreso": "Bienvenido a ORBIT Canella",
    "accesos": "Cambiaron tus accesos en ORBIT Canella",
    "deshabilitado": "Se deshabilitó tu acceso a ORBIT Canella",
}
LOGO = Path(__file__).resolve().parent.parent / "static" / "img" / "logo_canella_blanco.png"


@dataclass(frozen=True)
class Cambio:
    """Una línea de «qué cambió»: ``tipo`` decide el ícono y el color en la plantilla."""

    tipo: str      # agregado | quitado | nivel | rol | estado
    texto: str


def _render(plantilla: str, contexto: dict) -> str:
    """Un correo no es una página: sin los procesadores de contexto de las vistas (sesión, menú),
    que fallan en la consola o en segundo plano, donde no hay petición web."""
    return current_app.jinja_env.get_template(plantilla).render(**contexto)


def _nombres_modulos() -> dict[str, str]:
    return {m.id: m.nombre for m in Modulo.query.all()}


def describir(cambios_permisos: list[dict], cambios_usuario: dict) -> list[Cambio]:
    """Traduce los cambios de la pantalla de usuarios a frases para la persona."""
    nombres = _nombres_modulos()

    def nivel(clave: str) -> str:
        return NIVELES_POR_CLAVE[clave].nombre

    lineas = []
    if cambios_usuario.get("activo") is True:
        lineas.append(Cambio("estado", "Se habilitó de nuevo tu acceso."))
    if "rol" in cambios_usuario:
        lineas.append(Cambio("rol", f"Tu rol ahora es {Usuario.NOMBRES_ROL.get(cambios_usuario['rol'], cambios_usuario['rol'])}."))
    for c in cambios_permisos:
        modulo = nombres.get(c["modulo"], c["modulo"])
        if c["antes"] is None:
            lineas.append(Cambio("agregado", f"{modulo}: ahora tienes acceso ({nivel(c['despues'])})."))
        elif c["despues"] is None:
            lineas.append(Cambio("quitado", f"{modulo}: ya no tienes acceso."))
        else:
            lineas.append(Cambio("nivel", f"{modulo}: tu nivel pasó de {nivel(c['antes'])} a {nivel(c['despues'])}."))
    return lineas


def _admins_con_correo() -> list[str]:
    filas = Usuario.query.filter(
        Usuario.rol.in_([Usuario.ROL_ADMIN, Usuario.ROL_SUPERADMIN]),
        Usuario.activo == True,  # noqa: E712  (SQL Server no admite «IS 1»)
        Usuario.email.isnot(None),
    ).all()
    return sorted({u.email for u in filas if u.email})


def _modulos_de(usuario: Usuario) -> list[dict]:
    nombres = _nombres_modulos()
    return sorted(
        ({"nombre": nombres.get(p.modulo_id, p.modulo_id), "nivel": NIVELES_POR_CLAVE[usuario.nivel_en(p.modulo_id) or p.nivel]}
         for p in usuario.permisos),
        key=lambda m: m["nombre"].lower(),
    )


def preparar(evento: str, usuario: Usuario, cambios: list[Cambio] | None = None, autor: Usuario | None = None) -> Notificacion | None:
    """Agrega el aviso a la sesión (sin confirmar). None si no hay a quién enviarlo."""
    cambios = cambios or []
    if evento == "accesos" and not cambios:
        return None
    para = [usuario.email] if usuario.email else []
    cc = [c for c in _admins_con_correo() if c not in para]
    if not para and not cc:
        return None
    asunto = ASUNTOS[evento]
    contexto = dict(
        evento=evento, asunto=asunto, persona=usuario, cambios=cambios, modulos=_modulos_de(usuario),
        autor=autor, sin_correo=not usuario.email, url=current_app.config["HUB_URL_PUBLICA"],
    )
    fila = Notificacion(
        evento=evento, usuario_id=usuario.id, autor_id=autor.id if autor else None,
        para=", ".join(para or cc), cc=", ".join(cc if para else []), asunto=asunto,
        html=_render("correo/aviso.html", contexto), texto=_render("correo/aviso.txt", contexto),
    )
    db.session.add(fila)
    return fila


def ejemplo(evento: str = "accesos") -> dict:
    """Contexto de muestra para la vista previa y ``flask notificaciones probar``: no toca la base."""
    persona = Usuario(usuario_stod="ana.lopez", nombre="ANA LOPEZ", nombres="Ana María", apellidos="López Pérez",
                      email="ana.lopez@canella.com.gt", rol=Usuario.ROL_USUARIO, activo=True)
    cambios = [Cambio("agregado", "Corte de caja diario: ahora tienes acceso (Opera)."),
               Cambio("nivel", "Expedientes de Seguros (Taller): tu nivel pasó de Opera a Administra."),
               Cambio("quitado", "Módulo de ejemplo: ya no tienes acceso.")]
    modulos = [{"nombre": "Corte de caja diario", "nivel": NIVELES_POR_CLAVE["opera"]},
               {"nombre": "Expedientes de Seguros (Taller)", "nivel": NIVELES_POR_CLAVE["administra"]}]
    if evento == "primer_ingreso":
        cambios, modulos = [], []
    elif evento in ("registrado", "deshabilitado"):
        cambios = []
    return dict(evento=evento, asunto=ASUNTOS[evento], persona=persona, cambios=cambios, modulos=modulos,
                autor=None, sin_correo=False, url=current_app.config["HUB_URL_PUBLICA"])


def mensaje_de_prueba(destino: str) -> EmailMessage:
    contexto = ejemplo()
    fila = Notificacion(evento="prueba", para=destino, cc="", asunto=f"[Prueba] {contexto['asunto']}",
                        html=_render("correo/aviso.html", contexto), texto=_render("correo/aviso.txt", contexto))
    return _mensaje(fila, modo="real")


def _mensaje(fila: Notificacion, modo: str | None = None) -> EmailMessage:
    cfg = current_app.config
    m = EmailMessage()
    m["From"] = cfg["CORREO_REMITENTE"]
    asunto, para, cc = fila.asunto, fila.para, fila.cc
    if (modo or cfg["NOTIFICACIONES_MODO"]) == "redirigir":
        asunto, para, cc = f"[Para: {fila.para}{' · CC: ' + fila.cc if fila.cc else ''}] {fila.asunto}", cfg["NOTIFICACIONES_REDIRIGIR_A"], ""
    m["To"] = para
    if cc:
        m["Cc"] = cc
    m["Subject"] = asunto
    m.set_content(fila.texto)
    # El logo va dentro del correo (cid): Outlook bloquea las imágenes externas.
    cid = make_msgid(domain="orbit.canella")
    m.add_alternative(fila.html.replace("cid:logo-orbit", f"cid:{cid[1:-1]}"), subtype="html")
    if LOGO.exists():
        m.get_payload()[1].add_related(LOGO.read_bytes(), "image", "png", cid=cid)
    return m


def enviar(fila: Notificacion | None) -> bool:
    """Envía un aviso ya confirmado en la base y guarda el resultado. True si salió (o no debía salir)."""
    if fila is None:
        return True
    modo = current_app.config["NOTIFICACIONES_MODO"]
    if modo == "apagado" or (modo == "redirigir" and not current_app.config["NOTIFICACIONES_REDIRIGIR_A"]):
        fila.estado, fila.error = "omitida", f"Envío apagado (NOTIFICACIONES_MODO={modo})."
        db.session.commit()
        return True
    fila.intentos += 1
    try:
        enviador().enviar(_mensaje(fila))
    except (CorreoNoEnviado, ValueError) as exc:
        # ValueError: una dirección de STOD que no es válida en un encabezado (p. ej. con saltos de
        # línea). Queda registrado en el aviso como cualquier otra falla, en vez de romper el envío.
        fila.error = str(exc)[:500] if isinstance(exc, CorreoNoEnviado) else f"Dirección de correo no válida: {exc}"[:500]
        fila.estado = "fallida" if fila.intentos >= Notificacion.MAX_INTENTOS else "pendiente"
        db.session.commit()
        log.warning("Aviso por correo no enviado", extra={"evento": "notificacion.fallida",
                                                           "datos": {"id": fila.id, "aviso": fila.evento, "error": fila.error}})
        return False
    fila.estado, fila.error, fila.enviado_en = "enviada", None, ahora_utc()
    db.session.commit()
    log.info("Aviso por correo enviado", extra={"evento": "notificacion.enviada",
                                                 "datos": {"id": fila.id, "aviso": fila.evento, "para": fila.para}})
    return True


def despachar(*filas: Notificacion | None) -> None:
    """Envía los avisos ya confirmados sin hacer esperar a quien guardó.

    Con el servidor de correo caído, los reintentos pueden tardar más de un minuto: en segundo
    plano, «Guardar» y el inicio de sesión no se congelan. Lo que no salga queda pendiente en la
    bandeja para ``flask notificaciones reintentar``. En pruebas va en línea (resultado inmediato).
    """
    ids = [f.id for f in filas if f is not None]
    if not ids:
        return
    app = current_app._get_current_object()
    if not app.config.get("NOTIFICACIONES_EN_SEGUNDO_PLANO", True):
        _enviar_ids(ids)
        return

    def tarea() -> None:
        with app.app_context():
            try:
                _enviar_ids(ids)
            except Exception:
                # En un hilo nadie ve la excepción: sin este registro, un aviso se perdería en silencio.
                log.exception("Falla inesperada al enviar avisos", extra={"evento": "notificacion.error", "datos": {"ids": ids}})
            finally:
                db.session.remove()

    threading.Thread(target=tarea, name="avisos-correo", daemon=True).start()


def _enviar_ids(ids: list[int]) -> None:
    for id_ in ids:
        fila = db.session.get(Notificacion, id_)
        if fila is not None and fila.estado == "pendiente":
            enviar(fila)


def reintentar() -> tuple[int, int]:
    """Reintenta los avisos pendientes. Devuelve (enviados, siguen pendientes o fallidos)."""
    enviados = fallidos = 0
    for fila in Notificacion.query.filter_by(estado="pendiente").order_by(Notificacion.id).all():
        if enviar(fila):
            enviados += 1
        else:
            fallidos += 1
    return enviados, fallidos
