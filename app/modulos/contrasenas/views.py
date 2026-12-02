"""Pantallas del módulo Contraseñas de pago (solo lectura).

El núcleo verifica sesión y permiso del módulo antes de cualquier ruta de este Blueprint.
"""
from flask import Blueprint, abort, render_template, request, url_for

from app.core.logs import get_logger
from app.extensions import db

from . import configuracion, consulta, reglas
from .models import Solicitud
from .stod import StodPruebas

bp = Blueprint("contrasenas", __name__, template_folder="templates",
               static_folder="static", static_url_path="/static")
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
    return render_template("contrasenas/inicio.html", p=p, filas=filas, volver=request.full_path, pestana="solicitudes")


@bp.route("/solicitudes/<int:solicitud_id>")
def detalle(solicitud_id: int):
    s = db.session.get(Solicitud, solicitud_id) or abort(404)
    # Registro de quién abre cada solicitud: el detalle trae montos, facturas y proveedor (spec 001, RF-17).
    log.info("Solicitud consultada", extra={"evento": "contrasenas.solicitud.consultada",
                                            "datos": {"solicitud_id": s.id}})
    inicio_modulo = url_for("contrasenas.inicio")
    propuesta, validacion = reglas.json_cargar(s.propuesta), reglas.json_cargar(s.validacion)
    return render_template(
        "contrasenas/detalle.html", s=s, hora=reglas.a_hora_local(s.recibido),
        propuesta=propuesta, propuesta_ilegible=bool(s.propuesta) and propuesta is None,
        validacion=validacion, validacion_ilegible=bool(s.validacion) and validacion is None,
        insignia=reglas.insignia_contrasena(s.estado_contrasena, s.propuesta, s.validacion),
        numero=reglas.numero_contrasena(s.validacion), nivel_alerta=reglas.nivel_alerta,
        gerente=consulta.gerente_del_detalle(s, fuente_stod),
        fecha=reglas.fecha_legible,
        volver=reglas.volver_seguro(request.args.get("volver"), inicio_modulo, inicio_modulo))

@bp.route("/control-correos")
def control_correos():
    c = consulta.control(request.args, hoy=reglas.hoy_guatemala())
    log.info("Control de correos consultado", extra={"evento": "contrasenas.control.consultado",
                                                     "datos": {"mes": c["mes_valor"], "dia": c["dia"], "estado": c["estado"]}})
    return render_template("contrasenas/control.html", c=c, pestana="control")


@bp.route("/reporte-gerentes")
def reporte_gerentes():
    r = consulta.reporte(request.args, hoy=reglas.hoy_guatemala(), obtener_stod=fuente_stod)
    log.info("Reporte por gerente consultado", extra={"evento": "contrasenas.reporte.consultado", "datos": {
        "empresa": r["id_empresa"], "desde": r["desde"].isoformat(), "hasta": r["hasta"].isoformat(), "moneda": r["moneda"]}})
    return render_template("contrasenas/reporte.html", r=r, pestana="reporte",
                           r_usuario_robot=_usuario_robot())


def _usuario_robot() -> str:
    try:
        return configuracion.leer().usuario_robot.upper()
    except configuracion.ConfiguracionIncompleta:
        return "ROBOT_STOD"


def fuente_stod_o_nada():
    """STOD de pruebas, o ``None`` si falta su configuración (las pantallas siguen funcionando sin él)."""
    try:
        return fuente_stod()
    except configuracion.ConfiguracionIncompleta:
        return None


def fuente_grabador():
    """Escritura en STOD de pruebas (cambiar autorizador y anular). Lanza ConfiguracionIncompleta si falta."""
    from .stod_escritura import GrabadorStodPruebas
    return GrabadorStodPruebas(configuracion.leer())
