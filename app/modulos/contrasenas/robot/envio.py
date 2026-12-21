"""Envío de la contraseña al proveedor (Fase 3), como lo hace STOD al generarla. Copia de
``envio_contrasena_service.py`` del prototipo.

Qué sale y a quién lo decide ``CONTRASENAS_NOTIFICACIONES_MODO``:
  - log        : no se envía; se guarda el correo (.eml) en la carpeta del trámite para revisarlo.
  - prueba     : se envía SOLO a NOTIFICACIONES_CORREO_PRUEBA (asunto "[PRUEBA → destinatarios reales] ...").
  - produccion : se envía a los correos del proveedor registrados en STOD + las copias fijas de Canella. Si STOD no
                 tiene ninguno, a quien mandó el correo con la OC y la factura (Tesorería, 17/12/2026).
``CONTRASENAS_ENVIAR_CONTRASENA_PROVEEDOR`` encendido hace que se envíe al generar la contraseña (con Aceptar o la
emisión automática), siempre según el modo.

Cada intento queda en validacion['envios_proveedor'] (y el último en validacion['envio_proveedor']):
fecha, modo, destinatarios, resultado y la ruta del .eml. Un fallo nunca afecta la contraseña ya grabada.
"""
import json
import os

from app.core.logs import get_logger

from .. import reglas
from ..configuracion import ConfiguracionAvisos
from ..documentos import ubicar_carpeta
from . import avisos as correos

log = get_logger("contrasenas")

SIN_CORREO = "Pendiente de entrega: el proveedor no tiene correo registrado en STOD"


def _ahora() -> str:
    from datetime import datetime, timezone
    return reglas.a_hora_local(datetime.now(timezone.utc).replace(tzinfo=None)).isoformat(timespec="seconds")


def enviar_si_corresponde(s, stod, origen: str) -> None:
    """Después de grabar: envía la contraseña al proveedor solo si ``CONTRASENAS_ENVIAR_CONTRASENA_PROVEEDOR`` está
    encendido (y siempre según el modo). Un fallo nunca afecta la contraseña grabada."""
    from .. import configuracion, documentos, views
    try:
        config = configuracion.leer_avisos()
        if not config.enviar_contrasena_proveedor:
            return
        ruta = documentos.pdf_oficial(s, views.fuente_crystal)
        enviar_contrasena_al_proveedor(s, stod, str(ruta), config, configuracion.leer().usuario_robot, origen)
    except Exception as exc:
        log.error(f"La contraseña de la solicitud #{s.id} quedó grabada, pero no se pudo preparar el correo al proveedor: {exc}")


def _guardar_eml(mensaje, carpeta, stod_info):
    """Copia del correo (tal como iría al proveedor) en la carpeta del trámite. Devuelve la ruta o None."""
    carpeta = ubicar_carpeta(carpeta)
    if carpeta is None:
        return None
    ruta = os.path.join(carpeta, f"Correo_Contrasena_STOD_{stod_info['serie']}-{stod_info['numero']}.eml")
    try:
        with open(ruta, "wb") as f:
            f.write(bytes(mensaje))
        return ruta
    except OSError as e:
        log.warning("No se pudo guardar la copia del correo en %s: %s", ruta, e)
        return None


def enviar_contrasena_al_proveedor(log_entry, stod, ruta_pdf, config: ConfiguracionAvisos, usuario_robot: str,
                                   origen="automatico"):
    """Arma y envía (según el modo) el correo de la contraseña GENERADA de `log_entry`, adjuntando `ruta_pdf`.
    Guarda el resultado en log_entry.validacion (el llamador hace el commit) y lo devuelve como dict."""
    validacion = json.loads(log_entry.validacion or "{}")
    stod_info = validacion.get("stod") or {}
    e = ((validacion.get("propuesta_validada") or {}).get("encabezado")
         or (json.loads(log_entry.propuesta or "{}").get("encabezado")) or {})
    modo = config.modo
    envio = {"fecha": _ahora(), "modo": modo, "origen": origen,
             "contrasena": f"{stod_info.get('serie')}-{stod_info.get('numero')}", "para": [], "cc": [], "eml": None}

    def terminar(resultado):
        envio["resultado"] = resultado
        validacion.setdefault("envios_proveedor", []).append(envio)
        validacion["envio_proveedor"] = envio
        log_entry.validacion = json.dumps(validacion, ensure_ascii=False, default=str)
        log.info("Correo de la contraseña %s (#%s, %s): %s", envio["contrasena"], log_entry.id, modo, resultado)
        return envio

    if not stod_info:
        return terminar("Error: la contraseña no está generada en STOD")
    if not ruta_pdf or not os.path.isfile(ruta_pdf):
        return terminar("Error: falta el PDF de la contraseña")
    try:
        datos = stod.datos_correo_proveedor(e.get("codigo_proveedor"), e.get("proveedor_nit"), e.get("id_empresa"))
        usuario = ((validacion.get("parametros") or {}).get("p1") or {}).get("@usuario") or usuario_robot
        # Tesorería, 21/12/2026: el usuario del robot en STOD tiene el correo de una persona, que recibía copia de
        # todas las contraseñas; solo va la copia al usuario cuando la creó una persona
        es_el_robot = str(usuario).strip().lower() == str(usuario_robot or "").strip().lower()
        correo_usuario = None if es_el_robot else stod.correo_usuario_stod(usuario)
    except Exception as ex:
        return terminar(f"Error: no se pudieron consultar los correos en STOD ({str(ex)[:150]})")

    proveedor, envio["destino"] = datos["correos"], "stod"
    if not correos.limpiar_correos(proveedor):
        # Tesorería, 17/12/2026: sin correo en STOD la contraseña va a la dirección desde la que llegaron la OC y la
        # factura, sea el proveedor o la persona de Canella que la reenvió (ella se la hace llegar)
        proveedor, envio["destino"] = [log_entry.remitente], "remitente"
    para, cc = correos.destinatarios_contrasena(proveedor, e.get("id_empresa"), config, correo_usuario)
    envio.update(para=para, cc=cc)
    if not para:
        return terminar(SIN_CORREO)

    cuerpo = None
    try:
        cuerpo = stod.cuerpo_correo_contrasena()
        envio["texto"] = "STOD"
    except Exception as ex:
        # Sin el texto de STOD el correo igual sale, con la copia de ORBIT; queda anotado para revisarlo
        envio["texto"] = "copia de ORBIT"
        log.warning(f"Correo de la contraseña #{log_entry.id}: STOD no dio el texto del correo, se usa la copia de ORBIT: {ex}")
    mensaje = correos.mensaje_contrasena(para, cc, ruta_pdf, datos.get("nombre") or e.get("proveedor_nombre"), config,
                                         cuerpo_html=cuerpo)
    envio["adjuntos"] = [p.get_filename() for p in mensaje.iter_attachments()]
    envio["eml"] = _guardar_eml(mensaje, log_entry.carpeta, stod_info)

    if modo == "log":
        return terminar("Solo log: no se envió (CONTRASENAS_NOTIFICACIONES_MODO=log)")
    if modo == "prueba":
        prueba = config.correo_prueba
        if not prueba or "@" not in prueba:
            return terminar("Error: falta CONTRASENAS_NOTIFICACIONES_CORREO_PRUEBA")
        # Mismo correo, pero solo a la dirección de prueba (nunca al proveedor ni a las copias)
        del mensaje["To"], mensaje["Cc"], mensaje["Subject"]
        mensaje["Subject"] = f"[PRUEBA → {', '.join(para)}] {correos.ASUNTO_CONTRASENA}"
        mensaje["To"] = prueba
        resultado = correos.enviar_smtp(mensaje, [prueba], config)
        envio["enviado_a"] = [prueba]
        return terminar("Prueba: enviada a " + prueba if resultado == "Enviada" else resultado)
    resultado = correos.enviar_smtp(mensaje, para, config, cc)
    envio["enviado_a"] = para + cc
    return terminar(resultado)
