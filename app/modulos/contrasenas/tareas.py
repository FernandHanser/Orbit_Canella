"""Tareas del robot de contraseñas (spec 005), para el Programador de tareas:

* ``revisar_buzon``: procesa los correos nuevos del buzón de Tesorería (``flask tareas ejecutar contrasenas
  revisar_buzon``, cada minuto). Parámetro opcional ``lote`` (correos por corrida). Al terminar pasa al día de hoy,
  en la lista, las solicitudes que siguen en trámite.
* ``revisar_forma_pago``: vuelve a consultar en SAP la forma de pago de las solicitudes que la esperaban (cada
  minuto, 30 segundos después de ``revisar_buzon``: el módulo corre una tarea a la vez y así no se cruzan). En la
  misma vuelta intenta crear las que recibieron su gerente desde Autorizadores: así no hace falta otra tarea
  programada en el servidor.

Con la emisión automática encendida, las dos crean en STOD de pruebas las contraseñas que califican.
"""
from __future__ import annotations

from app.extensions import db

from . import configuracion, reglas, views
from .models import Solicitud
from .robot import correo, emision


def fuente_buzon(config):
    from .buzon import BuzonOwa
    return BuzonOwa(config)


def _emitir(stod, config):
    if not config.emision_automatica:
        return None
    return lambda s: emision.emitir_si_corresponde(s, stod, config)


def _numerar(ctx) -> None:
    """Numera las solicitudes nuevas al final de la corrida, justo antes de que se confirme: el candado de la
    numeración dura un instante y un correo que falló no gasta número. Si no se puede, la corrida no falla, porque lo
    procesado ya pudo avisar al proveedor o grabar en STOD: se numeran en la siguiente."""
    try:
        with db.session.begin_nested():
            Solicitud.numerar_pendientes()
    except Exception as e:
        ctx.log.warning(f"No se pudieron numerar las solicitudes nuevas; se intenta en la siguiente corrida: {e}")


def _pasar_pendientes_a_hoy(ctx) -> int:
    """Lo que sigue en trámite pasa al día de hoy en la lista (Tesorería, 17/12/2026). Si no se puede, la corrida no
    falla: la lista ya las muestra hoy y se pasan en la siguiente."""
    try:
        with db.session.begin_nested():
            pasadas = Solicitud.pasar_pendientes_a(reglas.hoy_guatemala())
    except Exception as e:
        ctx.log.warning(f"No se pasaron al día de hoy las solicitudes pendientes; se intenta en la siguiente corrida: {e}")
        return 0
    if pasadas:
        ctx.log.info(f"{pasadas} solicitud(es) pendiente(s) pasaron al día de hoy en la lista.")
    return pasadas


def revisar_buzon(ctx) -> dict:
    config = configuracion.leer_robot()
    config.exigir_buzon()
    stod = views.fuente_stod()
    correo.configurar(config, configuracion.leer_avisos())
    lote = int(ctx.parametros.get("lote") or config.lote)
    conteo = correo.revisar_buzon(fuente_buzon(config), stod, _emitir(stod, config), lote)
    _numerar(ctx)
    conteo["pasadas_a_hoy"] = _pasar_pendientes_a_hoy(ctx)
    if not (conteo["procesados"] or conteo["ignorados"] or conteo["con_error"] or conteo["movidos"]
            or conteo["pasadas_a_hoy"]):
        ctx.estado = "sin_cambios"
    elif conteo["con_error"]:
        ctx.estado = "advertencia"
    return conteo


def revisar_forma_pago(ctx) -> dict:
    config = configuracion.leer_robot()
    stod = views.fuente_stod()
    emitir = _emitir(stod, config)
    creadas = correo.revisar_contrasenas_creadas_en_stod(stod)
    listos = correo.revisar_forma_de_pago_pendiente(stod, emitir)
    con_gerente = emision.revisar_gerentes_asignados(emitir) if emitir else []
    if not (creadas or listos or con_gerente):
        ctx.estado = "sin_cambios"
    return {"creadas_en_stod": creadas, "con_forma_de_pago": listos, "con_gerente_asignado": con_gerente}
