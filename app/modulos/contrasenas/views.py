"""Pantallas del módulo Contraseñas de pago (solo lectura).

El núcleo verifica sesión y permiso del módulo antes de cualquier ruta de este Blueprint.
"""
from flask import Blueprint, render_template, request

from app.core.logs import get_logger

from . import configuracion, consulta, reglas
from .stod import StodPruebas

bp = Blueprint("contrasenas", __name__, template_folder="templates")
log = get_logger("contrasenas")


def fuente_stod() -> StodPruebas:
    return StodPruebas(configuracion.leer())


@bp.route("/")
def inicio():
    p = consulta.pantalla(request.args, hoy=reglas.hoy_guatemala(), obtener_stod=fuente_stod)
    # Registro de quién consulta qué (spec 001, RF-18): con los valores que de verdad se aplicaron.
    log.info("Lista de solicitudes consultada", extra={"evento": "contrasenas.lista.consultada", "datos": {
        "desde": p.desde.isoformat(), "hasta": p.hasta.isoformat(), "estado": p.estado,
        "gerente": p.gerente["codigo"] if p.gerente else None, "pagina": p.pagina.page}})
    filas = [{
        "s": s,
        "hora": reglas.a_hora_local(s.recibido),
        "insignia": reglas.insignia_contrasena(s.estado_contrasena, s.propuesta, s.validacion),
        "numero": reglas.numero_contrasena(s.validacion),
    } for s in p.pagina.items]
    return render_template("contrasenas/inicio.html", p=p, filas=filas)
