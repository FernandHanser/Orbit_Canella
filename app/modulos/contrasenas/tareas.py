"""Tareas del robot de contraseñas (spec 005), para el Programador de tareas:

* ``revisar_buzon``: procesa los correos nuevos del buzón de Tesorería (``flask tareas ejecutar contrasenas
  revisar_buzon``, cada minuto). Parámetro opcional ``lote`` (correos por corrida).
* ``revisar_forma_pago``: vuelve a consultar en SAP la forma de pago de las solicitudes que la esperaban (cada 30
  minutos, como el prototipo).

Con la emisión automática encendida, las dos crean en STOD de pruebas las contraseñas que califican.
"""
from __future__ import annotations

from . import configuracion, views
from .robot import correo, emision


def fuente_buzon(config):
    from .buzon import BuzonOwa
    return BuzonOwa(config)


def _emitir(stod, config):
    if not config.emision_automatica:
        return None
    return lambda s: emision.emitir_si_corresponde(s, stod, config)


def revisar_buzon(ctx) -> dict:
    config = configuracion.leer_robot()
    config.exigir_buzon()
    stod = views.fuente_stod()
    correo.configurar(config, configuracion.leer_avisos())
    lote = int(ctx.parametros.get("lote") or config.lote)
    conteo = correo.revisar_buzon(fuente_buzon(config), stod, _emitir(stod, config), lote)
    # Quien ya tiene gerente en Autorizadores: sus pendientes se rearman y, si califican, se emiten solas
    conteo["rearmadas"] = correo.revisar_gerente_asignado(stod, _emitir(stod, config))
    if not (conteo["procesados"] or conteo["ignorados"] or conteo["con_error"] or conteo["movidos"]
            or conteo["rearmadas"]):
        ctx.estado = "sin_cambios"
    elif conteo["con_error"]:
        ctx.estado = "advertencia"
    return conteo


def revisar_forma_pago(ctx) -> dict:
    config = configuracion.leer_robot()
    stod = views.fuente_stod()
    listos = correo.revisar_forma_de_pago_pendiente(stod, _emitir(stod, config))
    if not listos:
        ctx.estado = "sin_cambios"
    return {"con_forma_de_pago": listos}
