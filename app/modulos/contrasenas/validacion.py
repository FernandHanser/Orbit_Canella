"""Validación de una solicitud por Tesorería: corregir, aceptar, rechazar y reabrir (spec 004, punto 1 del traslado).

Traslado de las acciones de ``contrasena_propuesta`` de ``panel_views.py`` del prototipo, con ``_recordar_autorizador``,
``_rechazar_registro``, ``registrar_tercero`` y la vista previa. Piden el nivel *Opera*: es el trabajo diario de quien
valida. Cada acción guarda el usuario de ORBIT (el prototipo solo tenía el equipo) y queda en el log.

Aceptar con ``CONTRASENAS_STOD_GRABAR`` apagado (lo normal por ahora) deja la solicitud VALIDADA con los parámetros
exactos de P1/P2, sin tocar STOD. Encendido, graba en STOD de pruebas (``stod_escritura.grabar_contrasena``).

«Recalcular» vuelve a leer los documentos con el robot (spec 005) y, con la emisión automática encendida, crea la
contraseña si ahora califica. Diferencias con el prototipo: Recalcular no aplica a la vez lo que está en el formulario
(se pulsa «Aplicar cambios» aparte), y el correo de la contraseña al proveedor sale solo si se enciende (``robot/envio.py``). El
paso a GRABANDO, VALIDADA o RECHAZADA es atómico: si dos personas aceptan a la vez, solo una lo hace.
"""
from __future__ import annotations

import json
from datetime import datetime, timezone

from flask import Response, abort, flash, redirect, request, url_for
from flask_login import current_user
from sqlalchemy import update

from app.core.logs import get_logger
from app.core.permisos import puede_operar, solo_quien_administra
from app.extensions import db

from . import configuracion, consulta, documentos, reglas, views
from .models import (Autorizador, DepartamentoGerente, FacturaAcumulada, PersonaExcluida, ProveedorTercero,
                     Solicitud)
from .configuracion import ConfiguracionIncompleta
from .stod import StodNoDisponible
from .stod_escritura import EscrituraBloqueada
from .views import bp

log = get_logger("contrasenas")

EDITABLES = ("PENDIENTE", "ERROR")
# Errores con un texto que se puede mostrar; cualquier otro puede traer detalles de la conexión.
_MOSTRABLES = (EscrituraBloqueada, StodNoDisponible, ConfiguracionIncompleta)


def _ahora() -> str:
    return reglas.a_hora_local(datetime.now(timezone.utc).replace(tzinfo=None)).isoformat(timespec="seconds")


def _guardar(s: Solicitud, validacion: dict) -> None:
    s.validacion = json.dumps(validacion, ensure_ascii=False, default=str)


def _pasar(s: Solicitud, nuevo: str, desde=EDITABLES) -> bool:
    """Cambia el estado solo si sigue en uno de ``desde`` (dos clics o dos personas a la vez: lo hace una sola)."""
    hecho = db.session.execute(update(Solicitud).where(Solicitud.id == s.id, Solicitud.estado_contrasena.in_(desde))
                               .values(estado_contrasena=nuevo)).rowcount == 1
    if hecho:
        s.estado_contrasena = nuevo
    return hecho


def _lineas_editadas(s: Solicitud) -> dict:
    """Facturas con número, OC o monto distinto de lo que leyó el robot, por su número original. Se guarda lo escrito
    tal cual: ``consulta.aplicar_correcciones`` lo valida y lo comprueba en STOD y SAP."""
    leidas = {l["referencia"]: l for l in (reglas.json_cargar(s.propuesta) or {}).get("lineas") or []
              if not l.get("de_entrega_previa")}
    editadas = {}
    for original, ref, oc, monto in zip(request.form.getlist("linea_original"), request.form.getlist("linea_referencia"),
                                        request.form.getlist("linea_oc"), request.form.getlist("linea_monto")):
        leida = leidas.get(original)
        if not leida:
            continue
        ref, oc, monto = ref.strip(), oc.strip(), monto.strip()
        try:
            mismo_monto = round(float(monto.replace(",", "")), 2) == round(reglas.monto(leida.get("total")), 2)
        except ValueError:
            mismo_monto = False
        if (ref, oc) != (str(leida["referencia"]), str(leida.get("orden_compra") or "")) or not mismo_monto:
            editadas[original] = {"referencia": ref, "orden_compra": oc, "total": monto}
    return editadas


def _correcciones_del_formulario(revisado, s: Solicitud) -> dict:
    return {"autorizador_codigo": request.form.get("autorizador_codigo") or None,
            "fecha_cheque": request.form.get("fecha_cheque") or None,
            "lineas_quitadas": request.form.getlist("quitar"),
            "lineas_editadas": _lineas_editadas(s),
            "revisado": revisado}


def _registro(s: Solicitud, motivo: str | None = None) -> dict:
    return {"fecha": _ahora(), "equipo": request.remote_addr, "usuario": current_user.usuario_stod,
            **({"motivo_rechazo": motivo} if motivo else {})}


def _evento(texto: str, evento: str, s: Solicitud, **datos) -> None:
    log.info(texto, extra={"evento": f"contrasenas.solicitud.{evento}", "datos": {"solicitud_id": s.id, **datos}})


def rechazar_solicitud(s: Solicitud, motivo: str | None, stod) -> bool:
    """Rechaza una solicitud pendiente (sin commit) y libera sus facturas para que el proveedor pueda reenviarlas.
    No toca STOD ni avisa al proveedor. Devuelve False si ya no estaba pendiente."""
    if not _pasar(s, "RECHAZADA"):
        return False
    vigente, validacion, _ = consulta.propuesta_vigente(s, stod)
    # También el número que leyó el robot, si quien valida lo corrigió: así el proveedor puede reenviar la factura
    refs = [r for l in (vigente or {}).get("lineas", []) for r in (l["referencia"], (l.get("leido") or {}).get("referencia")) if r]
    if refs:
        FacturaAcumulada.query.filter(FacturaAcumulada.nit_proveedor == s.nit,
                                      FacturaAcumulada.numero_factura.in_(refs)).delete(synchronize_session=False)
    validacion.update(_registro(s, motivo))
    _guardar(s, validacion)
    s.estado = "Rechazada"
    s.motivo = (f"Rechazada al validar: {motivo}" if motivo else "Rechazada al validar.")[:255]
    s.numerar()
    return True


def _recordar_gerente(s: Solicitud, stod) -> None:
    """Si quien valida marcó «Recordar», el gerente elegido queda en Autorizadores para quien hizo la OC: sus
    próximas OC ya no llegan sin gerente. No toca STOD."""
    encabezado = (reglas.json_cargar(s.propuesta) or {}).get("encabezado") or {}
    persona = (request.form.get("persona_autorizador") or "").strip()
    codigo = request.form.get("autorizador_codigo") or encabezado.get("autorizador_codigo")
    if not request.form.get("recordar_autorizador") or not persona or not codigo:
        return
    try:
        gerente = next((a["Nombre"].strip() for a in stod.autorizadores(encabezado["id_empresa"])
                        if str(a["Autorizador"]) == str(codigo)), None) if encabezado.get("id_empresa") else None
    except StodNoDisponible:
        gerente = None
    if not gerente:
        flash("No se pudo recordar el gerente: no se encontró el autorizador en STOD.", "danger")
        return
    filas = [m for m in Autorizador.query.all() if m.persona.strip().lower() == persona.lower()]
    if any(m.gerente == gerente for m in filas):
        return
    if len(filas) == 1:
        filas[0].gerente = gerente
    else:   # sin gerente, o con varios: se agrega este sin quitar los otros
        db.session.add(Autorizador(persona=persona, gerente=gerente))
    otros = [i for i in consulta.gerente_a_pendientes(stod, Autorizador.query.all()) if i != s.id]
    db.session.commit()
    log.info("Gerente recordado desde una solicitud", extra={"evento": "contrasenas.autorizador.recordado",
                                                              "datos": {"solicitud_id": s.id, "persona": persona,
                                                                        "gerente": gerente, "otras": otros}})
    flash(f"«{persona}» quedó asignado a {gerente} en Autorizadores: sus próximas OC usarán ese gerente.", "success")
    if otros:
        flash("También se asignó a sus otras solicitudes pendientes: " + ", ".join(f"#{i}" for i in otros) + ".", "success")


def _corregir(s: Solicitud, stod) -> None:
    _recordar_gerente(s, stod)
    validacion = reglas.json_cargar(s.validacion) or {}
    # Al aplicar los cambios, quien valida da por revisadas las alertas «revisar»
    validacion["correcciones"] = _correcciones_del_formulario(_ahora(), s)
    _guardar(s, validacion)
    db.session.commit()
    _, _, errores = consulta.propuesta_vigente(s, stod)
    _evento("Correcciones aplicadas", "corregida", s, correcciones=validacion["correcciones"], errores=errores)
    for e in errores:
        flash(e, "danger")
    if not errores:
        flash("Cambios aplicados. Revise la vista previa antes de aceptar.", "success")


def _aprender_departamento(s: Solicitud, vigente: dict) -> None:
    """Quien hizo la OC tiene varios gerentes y la OC no decía cuál: el gerente con que se acepta queda para el
    departamento de esa OC (Departamento → Gerente), así la próxima vez el robot lo elige solo. No cambia lo que
    ya estaba registrado. Sin commit: va con la aceptación."""
    aprender = ((reglas.json_cargar(s.propuesta) or {}).get("encabezado") or {}).get("aprender_departamento") or {}
    elegido = reglas.normal(((vigente or {}).get("encabezado") or {}).get("autorizador_nombre"))
    gerente = next((g for g in aprender.get("gerentes") or [] if reglas.normal(g) == elegido), None)
    if not gerente:
        return
    registrados = {reglas.normal(d.departamento) for d in DepartamentoGerente.query.all()}
    nuevos = [d for d in aprender.get("departamentos") or [] if reglas.normal(d) not in registrados]
    for departamento in nuevos:
        db.session.add(DepartamentoGerente(departamento=departamento[:150], gerente=gerente, origen="aprendido",
                                           usuario=current_user.usuario_stod))
    if nuevos:
        _evento("Gerente aprendido por departamento", "departamento_aprendido", s, gerente=gerente, departamentos=nuevos)


def _aceptar(s: Solicitud, stod) -> None:
    _recordar_gerente(s, stod)
    validacion = reglas.json_cargar(s.validacion) or {}
    if "fecha_cheque" in request.form:   # Aceptar aplica primero lo que está en el formulario
        validacion["correcciones"] = _correcciones_del_formulario((validacion.get("correcciones") or {}).get("revisado"), s)
        _guardar(s, validacion)
        db.session.commit()
    vigente, validacion, errores = consulta.propuesta_vigente(s, stod)
    vigente = consulta.revalidar_en_stod(vigente, stod)   # STOD pudo cambiar desde que se armó la propuesta
    if errores:
        for e in errores:
            flash(e, "danger")
        return
    if vigente["estado"] == "BLOQUEADA":
        flash("No se puede aceptar: hay alertas que bloquean la contraseña. Corríjalas primero.", "danger")
        return
    if vigente["estado"] == "ASIGNAR_GERENTE":
        flash("Elija el gerente autorizador en la lista antes de aceptar.", "danger")
        return
    config = configuracion.leer()
    anterior = reglas.motivo_anterior_al_pase(s.recibido, config.es_pruebas, config.grabar_desde) if config.grabar else None
    if anterior:
        flash(f"No se puede aceptar: {anterior}", "danger")
        return
    validacion.update(_registro(s), modo="GRABACION" if config.grabar else "SIMULACION", propuesta_validada=vigente,
                      parametros=reglas.parametros_stod(vigente, config.usuario_robot))
    if not _pasar(s, "GRABANDO" if config.grabar else "VALIDADA"):
        db.session.rollback()
        flash("Esta solicitud ya la estaba validando otra persona.", "danger")
        return
    _aprender_departamento(s, vigente)
    if not config.grabar:
        _guardar(s, validacion)
        db.session.commit()
        _evento("Solicitud validada (simulación)", "validada", s, modo="SIMULACION", total=vigente.get("total"))
        flash("Contraseña VALIDADA (simulación): no se grabó en STOD. Quedaron guardados los datos exactos que se "
              "grabarán cuando se encienda la grabación.", "success")
        return
    db.session.commit()   # GRABANDO antes de escribir: un segundo clic ya no la encuentra pendiente
    try:
        generada = views.fuente_grabador().grabar_contrasena(validacion["parametros"])
    except Exception as exc:
        log.exception("No se grabó la contraseña en STOD", extra={"evento": "contrasenas.solicitud.error_grabacion",
                                                                  "datos": {"solicitud_id": s.id}})
        mensaje = str(exc) if isinstance(exc, _MOSTRABLES) else "STOD no respondió."
        validacion["error_grabacion"] = mensaje[:500]
        s.estado_contrasena = "ERROR"
        _guardar(s, validacion)
        db.session.commit()
        flash(f"No se grabó en STOD (no quedó nada a medias): {mensaje}", "danger")
        return
    validacion.pop("error_grabacion", None)
    validacion["stod"] = generada
    s.estado_contrasena = "GENERADA"
    _guardar(s, validacion)
    db.session.commit()
    _evento(f"Contraseña grabada en {configuracion.nombre_stod()}", "generada", s, **generada)
    flash(f"Contraseña {generada['serie']}-{generada['numero']} generada en {configuracion.nombre_stod()} "
          f"(ID {generada['contrasena']}, {generada['facturas']} factura(s)).", "success")
    falla = views.generar_pdf_oficial(s, reutilizar=False)   # el PDF no afecta la grabación: se puede generar después
    if falla:
        flash(f"La contraseña quedó grabada, pero no se pudo generar su PDF: {falla}", "warning")
    else:
        from .robot.envio import enviar_si_corresponde
        enviar_si_corresponde(s, stod, "aceptar")
        db.session.commit()


def _recalcular(s: Solicitud, stod) -> None:
    """Vuelve a leer los PDF de la carpeta (OC-* y FAC-*) y arma de nuevo la propuesta con las reglas actuales del
    robot, como ``recalcular`` del prototipo. Las facturas deben ser las mismas y con los mismos montos."""
    from .robot import correo, emision
    if s.estado != "Aceptada":
        flash("Solo se recalcula una solicitud aceptada.", "danger")
        return
    anterior = reglas.json_cargar(s.propuesta) or {}
    try:
        propuesta, nit = correo.recalcular_propuesta(s, stod)
    except (RuntimeError, StodNoDisponible) as exc:
        flash(f"No se pudo recalcular: {exc}", "danger")
        return
    except Exception:
        log.exception("No se pudo recalcular", extra={"evento": "contrasenas.solicitud.error_recalculo",
                                                       "datos": {"solicitud_id": s.id}})
        flash("No se pudo recalcular: falló la lectura de los documentos.", "danger")
        return
    nit_anterior = s.nit
    if nit and nit != nit_anterior:
        # Las facturas registradas con el NIT mal leído pasan al NIT correcto (la clave es NIT_factura)
        for linea in propuesta["lineas"]:
            if linea.get("de_entrega_previa"):
                continue
            viejo = db.session.get(FacturaAcumulada, f"{nit_anterior}_{linea['referencia']}")
            if viejo and not db.session.get(FacturaAcumulada, f"{nit}_{linea['referencia']}"):
                db.session.add(FacturaAcumulada(
                    id_transaccion=f"{nit}_{linea['referencia']}", nit_proveedor=nit,
                    numero_factura=viejo.numero_factura, orden_compra=viejo.orden_compra,
                    monto_esperado=viejo.monto_esperado, monto_recibido_acumulado=viejo.monto_recibido_acumulado,
                    monto_pendiente=viejo.monto_pendiente, estado=viejo.estado, fecha_ultimo_ingreso=viejo.fecha_ultimo_ingreso))
                db.session.delete(viejo)
        s.nit = nit
    validacion = reglas.json_cargar(s.validacion) or {}
    validacion.setdefault("correcciones", {})["revisado"] = _ahora()
    validacion.setdefault("recalculos", []).append({
        **_registro(s), "nit_anterior": nit_anterior, "estado_anterior": anterior.get("estado"),
        "alertas_anteriores": [a.get("mensaje") for a in anterior.get("alertas") or []]})
    s.propuesta = json.dumps(propuesta, ensure_ascii=False, default=str)
    _guardar(s, validacion)
    db.session.commit()
    vigente, _, errores = consulta.propuesta_vigente(s, stod)
    _evento("Propuesta recalculada", "recalculada", s, nit_anterior=nit_anterior, nit=nit, estado=vigente["estado"])
    for e in errores:
        flash(e, "danger")
    flash(f"Propuesta recalculada: {vigente['estado'].replace('_', ' ').lower()}"
          + (f" (NIT {nit_anterior} → {nit})." if nit and nit != nit_anterior else "."), "success")
    try:
        config_robot = configuracion.leer_robot()
    except ConfiguracionIncompleta:
        return
    if config_robot.emision_automatica:
        # La que ahora califica se crea en este momento, igual que si hubiera llegado el correo
        resultado = emision.emitir_si_corresponde(s, stod, config_robot)
        db.session.commit()
        if resultado.startswith("generada"):
            flash(f"Contraseña {resultado.split(' ', 1)[1]} creada automáticamente: califica para emisión automática "
                  "(sin alertas, condición de pago y números de factura comprobados).", "success")
        elif resultado.startswith("error"):
            flash(f"La contraseña califica para emisión automática, pero no se pudo grabar en STOD: {resultado[7:]}",
                  "danger")


def _rechazar(s: Solicitud, stod) -> None:
    """Basta el botón (con su confirmación): Tesorería pidió no escribir motivo; quién y cuándo quedan registrados."""
    if not rechazar_solicitud(s, None, stod):
        flash("Esta contraseña ya no se puede modificar.", "danger")
        return
    db.session.commit()
    _evento("Solicitud rechazada", "rechazada", s)
    flash("Contraseña rechazada. Sus facturas quedaron liberadas para un nuevo envío.", "success")


@bp.route("/solicitudes/<int:solicitud_id>/validar", methods=["POST"])
def validar(solicitud_id: int):
    if not puede_operar():
        abort(403)
    s = db.session.get(Solicitud, solicitud_id) or abort(404)
    accion = request.form.get("accion")
    destino = redirect(url_for("contrasenas.detalle", solicitud_id=s.id, volver=request.form.get("volver") or None))
    if accion == "reabrir":
        # La contraseña anulada sigue en su historial; la solicitud vuelve a revisión con sus correcciones
        if _pasar(s, "PENDIENTE", desde=("ANULADA",)):
            db.session.commit()
            _evento("Solicitud reabierta", "reabierta", s)
            flash("La solicitud volvió a revisión: corrija lo necesario y pulse Aceptar para generar una contraseña nueva.",
                  "success")
        else:
            flash("Solo se puede volver a generar una contraseña anulada.", "danger")
        return destino
    if accion not in ("corregir", "aceptar", "rechazar", "recalcular"):
        abort(400)
    if not s.propuesta or s.estado_contrasena not in EDITABLES:
        flash("Esta contraseña ya no se puede modificar.", "danger")
        return destino
    stod = views.fuente_stod_o_nada()
    if accion == "rechazar":
        _rechazar(s, stod)
        return destino
    if stod is None:
        flash("STOD no está configurado: no se puede validar.", "danger")
        return destino
    try:
        {"corregir": _corregir, "aceptar": _aceptar, "recalcular": _recalcular}[accion](s, stod)
    except StodNoDisponible as exc:
        db.session.rollback()
        flash(f"{exc} No se guardó nada: intente de nuevo.", "danger")
    return destino


@bp.route("/solicitudes/<int:solicitud_id>/tercero", methods=["POST"])
def registrar_tercero(solicitud_id: int):
    """Botón junto a la alerta «Factura de tercero»: agrega al proveedor a Facturas de terceros sin escribir el NIT.
    Sus facturas de terceros siguen entrando con la alerta, para que quien valida las confirme."""
    if not puede_operar():
        abort(403)
    s = db.session.get(Solicitud, solicitud_id) or abort(404)
    encabezado = (reglas.json_cargar(s.propuesta) or {}).get("encabezado") or {}
    nit = (encabezado.get("proveedor_nit") or s.nit or "").strip().upper()
    if not reglas.nit_limpio(nit):
        flash("No se conoce el NIT del proveedor de esta solicitud.", "danger")
    elif consulta.tercero_registrado(nit):
        flash(f"El proveedor {nit} ya está en Facturas de terceros.", "success")
    else:
        emisores = (request.form.get("emisores") or "").strip()
        db.session.add(ProveedorTercero(
            nit=nit, nombre=(encabezado.get("proveedor_nombre") or "")[:200] or None,
            motivo=(f"Registrado desde la solicitud #{s.id}" + (f" (factura de {emisores})" if emisores else ""))[:255]))
        db.session.commit()
        log.info("Proveedor de terceros agregado", extra={"evento": "contrasenas.tercero.agregado",
                                                          "datos": {"nit": nit, "solicitud_id": s.id}})
        flash(f"Proveedor {nit} registrado en Facturas de terceros. Sus facturas de terceros seguirán entrando con la "
              "alerta para validar.", "success")
    return redirect(url_for("contrasenas.detalle", solicitud_id=s.id, volver=request.form.get("volver") or None))


@bp.route("/solicitudes/<int:solicitud_id>/vista-previa.pdf")
def vista_previa(solicitud_id: int):
    """PDF con los datos exactos que se grabarían en STOD (con las correcciones de quien valida)."""
    s = db.session.get(Solicitud, solicitud_id) or abort(404)
    validacion = reglas.json_cargar(s.validacion) or {}
    if s.estado_contrasena in ("VALIDADA", "GENERADA") and validacion.get("propuesta_validada"):
        vigente = validacion["propuesta_validada"]
    else:
        vigente, _, _ = consulta.propuesta_vigente(s, views.fuente_stod_o_nada())
    if not vigente:
        return "Esta solicitud no tiene contraseña propuesta.", 404
    generada = validacion.get("stod") or {}
    if s.estado_contrasena == "GENERADA" and generada:
        leyenda = f"GENERADA EN STOD (PRUEBAS) - CONTRASENA {generada.get('serie')}-{generada.get('numero')}"
    elif s.estado_contrasena == "VALIDADA":
        leyenda = "VALIDADA (SIMULACION) - DATOS QUE SE GRABARAN EN STOD"
    else:
        leyenda = "VISTA PREVIA - DATOS QUE SE GRABARAN EN STOD (AUN NO GRABADA)"
    _evento("Vista previa abierta", "vista_previa", s)
    return views.en_marco(Response(documentos.vista_previa_pdf(vigente, leyenda), mimetype="application/pdf",
                                   headers={"Content-Disposition": f'inline; filename="Vista_previa_{s.id}.pdf"',
                                            "Cache-Control": "no-store"}))


@bp.route("/autorizadores/empleado/rechazar", methods=["POST"])
@solo_quien_administra
def empleado_rechazar():
    """Empleado nuevo cuyo gerente no es de la cartera de Tesorería: se rechazan sus solicitudes pendientes (sin
    aviso al proveedor), no se registra en Autorizadores y queda en Excluidos para que el robot rechace las
    próximas."""
    persona = " ".join((request.form.get("persona") or "").split())[:100]
    ids = [int(i) for i in request.form.getlist("registros") if str(i).isdigit()]
    stod, mapeo, rechazadas = views.fuente_stod_o_nada(), Autorizador.query.all(), []
    for s in Solicitud.query.filter(Solicitud.id.in_(ids)).order_by(Solicitud.id).all() if ids else []:
        if s.estado_contrasena in EDITABLES and reglas.persona_sin_gerente(s.propuesta, mapeo) and rechazar_solicitud(
                s, f"No es de Tesorería: el gerente de {persona} no está en la cartera.", stod):
            rechazadas.append(s.id)
    nueva = bool(persona) and not any(reglas.normal_nombre(p.persona) == reglas.normal_nombre(persona)
                                      for p in PersonaExcluida.query.all())
    if nueva:
        db.session.add(PersonaExcluida(persona=persona, usuario=current_user.usuario_stod))
    db.session.commit()
    log.info("Solicitudes de un empleado nuevo rechazadas", extra={"evento": "contrasenas.empleado.rechazado",
                                                                    "datos": {"persona": persona, "solicitudes": rechazadas,
                                                                              "excluida": nueva}})
    flash(f"Se rechazaron {len(rechazadas)} solicitud(es) de {persona}: "
          f"{', '.join(f'#{i}' for i in rechazadas) or 'ninguna'}. Quedó en Excluidos: sus próximas OC se rechazarán "
          "solas.", "success")
    return redirect(url_for("contrasenas.autorizadores", pestana="nuevos"))



@bp.route("/solicitudes/<int:solicitud_id>/enviar-proveedor", methods=["POST"])
def enviar_al_proveedor(solicitud_id: int):
    """Envía (o reenvía) la contraseña grabada al proveedor con el mismo correo y PDF oficial que el envío
    automático. Sirve cuando al generarla no salió (proveedor sin correo en STOD antes del 17/12/2026, o un fallo).
    Los correos se vuelven a leer de STOD en este momento (si no hay, va a quien mandó el correo); qué sale lo
    decide el modo de notificaciones."""
    if not puede_operar():
        abort(403)
    s = db.session.get(Solicitud, solicitud_id) or abort(404)
    destino = redirect(url_for("contrasenas.detalle", solicitud_id=s.id, volver=request.form.get("volver") or None))
    if s.estado_contrasena != "GENERADA":
        flash("Solo se puede enviar una contraseña ya grabada en STOD.", "danger")
        return destino
    from .crystal import CrystalNoDisponible
    from .robot.envio import enviar_contrasena_al_proveedor
    try:
        ruta = documentos.pdf_oficial(s, views.fuente_crystal)
        stod = views.fuente_stod()
        envio = enviar_contrasena_al_proveedor(s, stod, str(ruta), configuracion.leer_avisos(),
                                               configuracion.leer().usuario_robot, origen=f"manual:{current_user.usuario_stod}")
    except (CrystalNoDisponible, ConfiguracionIncompleta, StodNoDisponible) as exc:
        flash(f"No se envió: {exc}", "danger")
        return destino
    db.session.commit()
    resultado = envio.get("resultado") or ""
    _evento("Contraseña enviada al proveedor (manual)", "envio_manual", s, resultado=resultado, para=envio.get("para"))
    fallo = resultado.startswith(("Error", "Pendiente"))
    flash(f"Contraseña {envio.get('contrasena')}: {resultado}", "danger" if fallo else "success")
    return destino
