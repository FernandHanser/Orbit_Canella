"""Emisión automática de contraseñas (minuta con Tesorería del 27/11/2026).

Copia de ``emision_automatica_service.py`` del prototipo. Cuando el robot termina de armar la propuesta de un correo
nuevo, la graba en STOD de pruebas sin esperar el botón Aceptar solo si todo esto se cumple:

* ``CONTRASENAS_EMISION_AUTOMATICA`` y ``CONTRASENAS_STOD_GRABAR`` encendidas;
* la propuesta es de emisión AUTOMÁTICA (``reglas.tipo_emision``): sin ninguna alerta pendiente y con condición de
  pago de SAP distinta de CONTADO y 8 días;
* al volver a consultar STOD justo antes de grabar sigue sin alertas (facturas con contraseña, anticipos), lo que
  también evita grabarla dos veces si una corrida se cortó después de grabar;
* no se pasó el tope diario ``CONTRASENAS_EMISION_MAX_POR_DIA``, si se puso uno (vacío o 0: sin límite).

Graba por el mismo camino que Aceptar (``grabar_contrasena`` de STOD de pruebas) y genera el PDF oficial. Lo que no
cumple queda PENDIENTE para Aceptar a mano. Solo se aplica a las solicitudes que el robot acaba de crear, a las
que recuperan la forma de pago y a las que esperaban gerente y lo recibieron desde Autorizadores (en ese caso el
gerente es la única corrección que se admite); nunca recorre las demás por su cuenta.
"""
from __future__ import annotations

import json

from sqlalchemy import update

from app.core.logs import get_logger
from app.extensions import db

from .. import configuracion, consulta, reglas, views
from ..models import Solicitud

log = get_logger("contrasenas")


def _hoy() -> str:
    return reglas.hoy_guatemala().isoformat()


def emitidas_hoy() -> int:
    """Contraseñas emitidas automáticamente hoy (para el tope diario)."""
    total = 0
    for s in Solicitud.query.filter(Solicitud.estado_contrasena == "GENERADA",
                                    Solicitud.validacion.like('%"emision": "AUTOMATICA"%')).all():
        if str((reglas.json_cargar(s.validacion) or {}).get("fecha") or "").startswith(_hoy()):
            total += 1
    return total


def emitir_si_corresponde(s: Solicitud, stod, config_robot) -> str:
    """Graba en STOD la contraseña de ``s`` si es de emisión automática. Nunca lanza excepción. Devuelve qué pasó
    (para el log): 'apagada', 'manual: <motivo>', 'tope diario', 'generada A-...' o 'error: ...'."""
    try:
        config_stod = configuracion.leer()
    except configuracion.ConfiguracionIncompleta:
        return "apagada"
    if not (config_robot.emision_automatica and config_stod.grabar):
        return "apagada"
    if s.estado != "Aceptada" or s.estado_contrasena != "PENDIENTE" or not s.propuesta:
        return "manual: el registro no está pendiente"
    anterior = reglas.motivo_anterior_al_pase(s.recibido, config_stod.es_pruebas, config_stod.grabar_desde)
    if anterior:
        return f"manual: {anterior}"
    # Se graba la propuesta tal como la armó el robot: si quien valida corrigió algo, la contraseña se crea con Aceptar.
    # La excepción es el gerente que puso la pestaña Autorizadores (y que nadie cambió después).
    correcciones = (reglas.json_cargar(s.validacion) or {}).get("correcciones") or {}
    gerente_asignado = bool(correcciones.get("autorizador_codigo")) and \
        str(correcciones["autorizador_codigo"]) == str(correcciones.get("autorizador_de_autorizadores") or "")
    if correcciones.get("lineas_quitadas") or correcciones.get("lineas_editadas") or correcciones.get("fecha_cheque") \
            or (correcciones.get("autorizador_codigo") and not gerente_asignado):
        return "manual: tiene correcciones de quien valida (se crea con Aceptar)"
    try:
        propuesta = reglas.exigir_forma_de_pago(json.loads(s.propuesta))
        if gerente_asignado:
            propuesta, errores = consulta.aplicar_correcciones(
                propuesta, {"autorizador_codigo": correcciones["autorizador_codigo"]}, stod)
            if errores:
                return f"manual: {errores[0]}"
            # El gerente ya sale del panel de Autorizadores, no del historial de STOD
            propuesta["encabezado"].pop("realizado_por", None)
        for a in propuesta.get("alertas") or []:
            a["nivel"] = reglas.nivel(a)
        propuesta["estado"] = reglas.estado(propuesta.get("alertas") or [])
        tipo, motivo = reglas.tipo_emision(propuesta, propuesta["estado"])
        if tipo != "AUTOMATICA":
            return f"manual: {motivo or 'propuesta sin datos de emisión'}"
        vigente = consulta.revalidar_en_stod(propuesta, stod)
        tipo, motivo = reglas.tipo_emision(vigente, vigente["estado"])
        if tipo != "AUTOMATICA":
            return f"manual: {motivo}"
        e = vigente.get("encabezado") or {}
        faltan = [c for c in ("id_empresa", "autorizador_codigo", "codigo_proveedor", "fecha_cheque", "moneda") if not e.get(c)]
        if faltan or not vigente.get("lineas"):
            return f"manual: faltan datos ({', '.join(faltan) or 'facturas'})"
        if gerente_asignado:
            motivo = f"{motivo}; gerente asignado en Autorizadores"
        if config_robot.emision_max_por_dia > 0 and emitidas_hoy() >= config_robot.emision_max_por_dia:
            log.warning(f"Emisión automática: se llegó al tope de {config_robot.emision_max_por_dia} contraseñas hoy; "
                        f"la solicitud #{s.id} queda para Aceptar a mano.")
            return "tope diario"
    except Exception as exc:
        log.error(f"Emisión automática de la solicitud #{s.id}: no se pudo validar: {exc}")
        return f"error: {exc}"

    validacion = reglas.json_cargar(s.validacion) or {}
    validacion.update({
        "modo": "GRABACION", "emision": "AUTOMATICA", "motivo_emision": motivo,
        "fecha": reglas.a_hora_local(_utc()).isoformat(timespec="seconds"), "equipo": "robot", "usuario": None,
        "propuesta_validada": vigente, "parametros": reglas.parametros_stod(vigente, config_stod.usuario_robot),
    })
    # GRABANDO antes de escribir, y solo si sigue PENDIENTE en la base: si alguien pulsó Aceptar después de que el
    # robot la leyó, la graba esa persona y el robot no
    tomada = db.session.execute(
        update(Solicitud).where(Solicitud.id == s.id, Solicitud.estado_contrasena == "PENDIENTE")
        .values(estado_contrasena="GRABANDO"), execution_options={"synchronize_session": False}).rowcount == 1
    if not tomada:
        db.session.refresh(s)
        return "manual: el registro ya no está pendiente"
    s.estado_contrasena = "GRABANDO"
    db.session.flush()
    try:
        generada = views.fuente_grabador().grabar_contrasena(validacion["parametros"])
    except Exception as exc:
        validacion["error_grabacion"] = str(exc)[:500]
        s.estado_contrasena = "ERROR"
        s.validacion = json.dumps(validacion, ensure_ascii=False, default=str)
        db.session.flush()
        log.error(f"Emisión automática de la solicitud #{s.id}: no se grabó en STOD (nada a medias): {exc}")
        return f"error: {exc}"
    validacion["stod"] = generada
    s.estado_contrasena = "GENERADA"
    s.validacion = json.dumps(validacion, ensure_ascii=False, default=str)
    db.session.flush()
    numero = f"{generada['serie']}-{generada['numero']}"
    log.info(f"Contraseña {numero} emitida automáticamente (solicitud #{s.id}, {generada['facturas']} factura(s), {motivo})",
             extra={"evento": "contrasenas.solicitud.emitida", "datos": {"solicitud_id": s.id, **generada}})

    # El PDF no afecta la grabación: si falla, se genera después desde el detalle
    falla = views.generar_pdf_oficial(s, reutilizar=False)
    if falla:
        log.error(f"La contraseña {numero} quedó grabada, pero no se pudo generar su PDF: {falla}")
        return f"generada {numero} (sin PDF)"
    from .envio import enviar_si_corresponde
    enviar_si_corresponde(s, stod, "automatico")
    return f"generada {numero}"


def revisar_gerentes_asignados(emitir) -> list[int]:
    """Solicitudes que recibieron su gerente desde Autorizadores (``consulta.gerente_a_pendientes``): se intenta crear
    cada una una sola vez, con ``emitir`` (las mismas reglas que un correo nuevo). Lo que no califica queda para
    Aceptar y no se vuelve a intentar. Devuelve los ids revisados."""
    revisadas = []
    for s in Solicitud.query.filter(Solicitud.estado == "Aceptada", Solicitud.estado_contrasena == "PENDIENTE",
                                    Solicitud.validacion.like('%"emision_tras_gerente": "por_revisar"%')).all():
        resultado = emitir(s)
        validacion = reglas.json_cargar(s.validacion) or {}
        validacion["emision_tras_gerente"] = str(resultado)[:300]
        s.validacion = json.dumps(validacion, ensure_ascii=False, default=str)
        db.session.flush()
        log.info(f"⚙️ Emisión automática de #{s.id} (gerente asignado en Autorizadores): {resultado}")
        revisadas.append(s.id)
    return revisadas


def _utc():
    from datetime import datetime, timezone
    return datetime.now(timezone.utc).replace(tzinfo=None)
