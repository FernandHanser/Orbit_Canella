"""Reglas de negocio puras del módulo Contraseñas de pago (sin base de datos, STOD ni Flask).

Copia fiel del prototipo ``AUTOMATIZACION_CONTRASEÑAS`` (commit ``6e6193b``):
``app/services/contrasena_service.py`` (``_normal``, ``_nivel``, ``_estado``,
``exigir_forma_de_pago``, ``condiciones_manuales``, ``tipo_emision``) y los filtros de plantilla
``json_cargar``, ``estado_propuesta`` y ``tipo_emision`` de ``app/views/panel_views.py``.
Ninguna regla cambia: lo que muestra el hub tiene que coincidir con lo que mostraba el prototipo.
"""
from __future__ import annotations

import json
import re
import unicodedata
from datetime import date, datetime, time, timedelta, timezone

# Guatemala no tiene horario de verano: la diferencia con UTC es fija (igual que en corte_caja).
ZONA_GUATEMALA = timezone(timedelta(hours=-6))

# Minuta con Tesorería del 27/11/2026 (confirmado el 30/11): solo las contraseñas con condición de pago
# CONTADO u 8 días se revisan a mano; las demás se crean automáticamente.
CONDICIONES_MANUALES = ("CONTADO", "8 DIAS")

ALERTA_SIN_FORMA_DE_PAGO = ("El proveedor no tiene forma de pago en SAP (cheque o transferencia), por eso la contraseña no "
                            "se crea sola. Puede crearla con Aceptar; si no, se crea cuando Cuentas por pagar la registre "
                            "en SAP (el sistema lo revisa solo cada minuto).")


def json_cargar(texto):
    """Dict guardado como JSON (la propuesta o la validación), o ``None`` si falta o no se puede leer."""
    try:
        return json.loads(texto) if texto else None
    except (TypeError, ValueError):
        return None


def normal(texto):
    """Sin tildes, signos ni minúsculas: así se comparan nombres y condiciones de pago de SAP y STOD."""
    texto = unicodedata.normalize("NFKD", str(texto or "")).encode("ascii", "ignore").decode().upper()
    return re.sub(r"[^A-Z0-9]+", " ", texto).strip()


def nivel(alerta):
    """Nivel de una alerta. Las propuestas anteriores guardaban «falta elegir el gerente» como bloqueo,
    pero no bloquea: el gerente se elige al validar."""
    if alerta.get("tipo") == "autorizador" and alerta.get("nivel") == "bloqueo":
        return "gerente"
    return alerta.get("nivel")


def estado(alertas):
    niveles = {nivel(a) for a in alertas}
    if "bloqueo" in niveles:
        return "BLOQUEADA"
    if "gerente" in niveles:
        return "ASIGNAR_GERENTE"
    if "revisar" in niveles:
        return "REVISAR"
    return "LISTA"


def exigir_forma_de_pago(propuesta):
    """Sin forma de pago en SAP la contraseña no se crea sola, pero quien valida la puede aceptar (Tesorería,
    18/12/2026; antes bloqueaba). En memoria, al revisarlas: a las propuestas armadas antes de la regla (01/12/2026)
    se les agrega la alerta, y la que se guardó como bloqueo pasa a revisar con el texto vigente. Devuelve la misma
    propuesta."""
    e = (propuesta or {}).get("encabezado") or {}
    alertas = propuesta.setdefault("alertas", []) if propuesta else []
    if not propuesta:
        return propuesta
    for a in alertas:
        if a.get("tipo") == "forma_pago" and a.get("nivel") == "bloqueo":
            a.update(nivel="revisar", mensaje=ALERTA_SIN_FORMA_DE_PAGO)
    if e.get("codigo_proveedor") and not str(e.get("forma_pago") or "").strip() \
            and not any(a.get("tipo") == "forma_pago" for a in alertas):
        alertas.append({"nivel": "revisar", "tipo": "forma_pago", "referencia": None, "mensaje": ALERTA_SIN_FORMA_DE_PAGO})
    if any(a.get("tipo") == "forma_pago" for a in alertas):
        propuesta["estado"] = estado(alertas)
    return propuesta


def condiciones_manuales(propuesta):
    """``["OC 44022791: 8 días", ...]``: las OC de la propuesta cuya condición de pago se revisa a mano."""
    condiciones = ((propuesta or {}).get("encabezado") or {}).get("condiciones_ocs") or []
    return [f"OC {oc}: {texto}" for oc, texto in condiciones if normal(texto) in CONDICIONES_MANUALES]


# Cuenta contable de las líneas de la OC (primer dígito), según Tesorería el 11/12/2026. En producción CPALACIOS
# hace contraseñas de las cuatro: 1 y 5 se crean solas todo el mes, 2 las revisa siempre Tesorería y 6 se crea sola
# hasta el último día de recepción de facturas. Cualquier otra (o una línea sin cuenta) no la tramita Tesorería.
CUENTAS_ADMITIDAS = {"1", "2", "5", "6"}

# Líneas de la OC que la gestora de placas paga por Canella y cobra en su liquidación sin factura propia: el impuesto
# de circulación (cobros por cuenta ajena) y otros gastos no deducibles. Tesorería graba la factura de sus honorarios
# por el total de la OC (correo._sumar_gastos_de_liquidacion)
CUENTAS_GASTOS_DE_LIQUIDACION = ("21020210", "63010401")


def ultimo_dia_automatico_cuenta_6(dia: date) -> date | None:
    """Último día del mes de ``dia`` en que una OC con cuenta 6 se crea sola, o ``None`` si no hay límite (antes de
    diciembre de 2026). Diciembre de 2026: el 18. Desde 2027: el 23, el último día de recepción de facturas impreso
    en la OC; si cae sábado o domingo, el viernes anterior."""
    if (dia.year, dia.month) < (2026, 12):
        return None
    if (dia.year, dia.month) == (2026, 12):
        return date(2026, 12, 18)
    limite = date(dia.year, dia.month, 23)
    return limite - timedelta(days=max(0, limite.weekday() - 4))


def cuentas_no_admitidas(cuentas) -> list[str]:
    """Primeros dígitos de cuenta contable de una OC que Tesorería no tramita (``""``: línea sin cuenta en SAP)."""
    return sorted(c for c in (cuentas or {}) if c not in CUENTAS_ADMITIDAS)


def describir_cuentas(digitos) -> str:
    return ", ".join("sin cuenta" if not d else f"que empieza con {d}" for d in digitos)


def motivo_por_cuenta(cuentas_ocs, fecha_recepcion) -> str | None:
    """Por qué la cuenta contable de las OC impide crear la contraseña sola, o ``None`` si lo permite. Manda la
    más estricta: una OC trae líneas de varias cuentas (Telefacsimil: 1 IVA y 2 importación) y no se puede partir."""
    por_oc = {str(oc): set(digitos) for oc, digitos in cuentas_ocs}
    con_2 = sorted(oc for oc, d in por_oc.items() if "2" in d)
    if con_2:
        return f"La OC {', '.join(con_2)} tiene cuenta contable que empieza con 2: Tesorería la revisa todo el mes."
    otras = sorted(oc for oc, d in por_oc.items() if not d or cuentas_no_admitidas(dict.fromkeys(d)))
    if otras:
        return f"La OC {', '.join(otras)} tiene una cuenta contable que no es 1, 2, 5 ni 6."
    con_6 = sorted(oc for oc, d in por_oc.items() if "6" in d)
    if not con_6:
        return None
    try:
        dia = date.fromisoformat(str(fecha_recepcion or ""))
    except ValueError:
        return (f"La OC {', '.join(con_6)} tiene cuenta contable que empieza con 6 y no se sabe cuándo llegó el correo "
                "para aplicar el último día de emisión automática.")
    limite = ultimo_dia_automatico_cuenta_6(dia)
    if limite and dia > limite:
        return (f"La OC {', '.join(con_6)} tiene cuenta contable que empieza con 6 y el correo llegó el "
                f"{dia:%d/%m/%Y}, después del último día de emisión automática del mes ({limite:%d/%m/%Y}): "
                "Tesorería la revisa.")
    return None


# El parámetro se llama «estado», como en el prototipo, aunque tape a la función: aquí no se usa.
def sin_correo_en_stod(propuesta) -> bool:
    """Al armar la propuesta, STOD no tenía correo del proveedor. Si no se consultó (sin código de proveedor o
    propuesta anterior), no se da por hecho que falte."""
    return ((propuesta or {}).get("encabezado") or {}).get("correos_proveedor") == 0


def tipo_emision(propuesta, estado=None):
    """``("AUTOMATICA" | "MANUAL" | None, motivo)``. Ante cualquier duda es MANUAL: una contraseña creada
    sola es un compromiso de pago sin revisión humana. ``None``: propuesta anterior al cambio.
    ``estado``: el estado con las correcciones de quien valida (por defecto, el de la propuesta)."""
    e = (propuesta or {}).get("encabezado") or {}
    condiciones = e.get("condiciones_ocs")
    if condiciones is None:
        return None, "Propuesta anterior al cambio: no tiene las condiciones de pago de SAP."
    manuales = condiciones_manuales(propuesta)
    if manuales:
        return "MANUAL", f"Condición de pago {', '.join(manuales)}."
    ocs = {str(l.get("orden_compra")) for l in propuesta.get("lineas") or [] if l.get("orden_compra")}
    sin_condicion = sorted(ocs - {str(oc) for oc, _ in condiciones})
    if sin_condicion or not condiciones:
        return "MANUAL", f"No se encontró en SAP la condición de pago de la OC {', '.join(sin_condicion)}.".replace(" .", ".")
    if (estado or propuesta.get("estado")) != "LISTA":
        return "MANUAL", "Tiene alertas por revisar."
    if e.get("realizado_por"):
        # Quien hizo la OC no está en Autorizadores: el gerente salió del historial de STOD o de su unidad
        return "MANUAL", f"El gerente no salió del panel de Autorizadores ({e['realizado_por']} no está registrado)."
    nuevas = [l for l in propuesta.get("lineas") or [] if not l.get("de_entrega_previa")]
    if any("verificacion" not in l for l in nuevas):
        # Armada antes del 01/12/2026: no se comprobó el número de sus facturas, lo que no quiere decir que esté mal
        return "MANUAL", ("Esta propuesta se armó antes de que el sistema comprobara los números de factura. "
                          "Pulse Recalcular para comprobarlos.")
    sin_verificar = [str(l.get("referencia")) for l in nuevas if not l.get("verificacion")]
    if sin_verificar:
        return "MANUAL", (f"No se pudo comprobar el número de la factura {', '.join(sin_verificar)}: no coincide con su "
                          "Número de Autorización FEL (o no se leyó) y SAP no la tiene registrada. Confírmelo en el documento.")
    cuentas = e.get("cuentas_ocs")
    if cuentas is None:
        return "MANUAL", ("Esta propuesta se armó antes de que el sistema revisara la cuenta contable de las OC. "
                          "Pulse Recalcular para revisarla.")
    sin_cuenta = sorted(ocs - {str(oc) for oc, _ in cuentas})
    if sin_cuenta:
        return "MANUAL", f"No se encontró en SAP la cuenta contable de la OC {', '.join(sin_cuenta)}."
    motivo = motivo_por_cuenta(cuentas, e.get("fecha_recepcion"))
    if motivo:
        return "MANUAL", motivo
    return "AUTOMATICA", f"Condición de pago {', '.join(sorted({t for _, t in condiciones}))}."


def estado_propuesta(propuesta_texto, validacion_texto):
    """Estado visible de la contraseña propuesta, con las correcciones de quien valida (gerente elegido,
    fecha de cheque, facturas quitadas y alertas revisadas). No consulta STOD: las correcciones se
    validaron al guardarlas."""
    p = exigir_forma_de_pago(json_cargar(propuesta_texto))
    if not p:
        return None
    correcciones = (json_cargar(validacion_texto) or {}).get("correcciones") or {}
    alertas = p.get("alertas") or []
    codigo = correcciones.get("autorizador_codigo")
    if codigo and str(codigo) != str((p.get("encabezado") or {}).get("autorizador_codigo") or ""):
        alertas = [a for a in alertas if a.get("tipo") != "autorizador"]
    if correcciones.get("fecha_cheque"):
        alertas = [a for a in alertas if a.get("tipo") != "fecha_cheque"]
    quitar = set(correcciones.get("lineas_quitadas") or [])
    alertas = [a for a in alertas if not (a.get("referencia") and a["referencia"] in quitar)]
    if correcciones.get("revisado"):
        alertas = [a for a in alertas if a.get("nivel") != "revisar"]
    return estado(alertas)


def tipo_emision_de(propuesta_texto, validacion_texto):
    """``(tipo, motivo)`` de emisión que se muestra para una solicitud: la misma regla con que el prototipo
    decidía grabarla sola, para que la pantalla nunca prometa una emisión automática que no iba a ocurrir."""
    p = exigir_forma_de_pago(json_cargar(propuesta_texto))
    if not p:
        return None, None
    correcciones = (json_cargar(validacion_texto) or {}).get("correcciones") or {}
    if correcciones.get("lineas_quitadas") or correcciones.get("lineas_editadas") or correcciones.get("fecha_cheque") \
            or correcciones.get("autorizador_codigo"):
        return "MANUAL", "Tiene correcciones de quien valida: se crea con Aceptar."
    alertas = p.get("alertas") or []
    estado_actual = estado([dict(a, nivel=nivel(a)) for a in alertas])
    if estado_actual == "REVISAR" and correcciones.get("revisado"):
        return "MANUAL", "Tenía alertas que se marcaron como revisadas: se crea con Aceptar."
    return tipo_emision(p, estado_actual)


# Motivos de emisión manual que el detalle ya muestra por su lado: las alertas y la condición de pago
_MOTIVOS_YA_VISIBLES = ("Tiene alertas por revisar.", "Condición de pago ")


def motivo_emision_manual(estado_contrasena, propuesta_texto, validacion_texto) -> str | None:
    """Por qué una solicitud pendiente sin alertas no se crea sola (p. ej. una OC con cuenta 6 después del último día
    de emisión automática), o ``None``. Sin este aviso, una propuesta «Validar» sin alertas parece olvidada por el
    robot (Tesorería, 21/12/2026)."""
    if estado_contrasena not in ("PENDIENTE", "ERROR"):
        return None
    tipo, motivo = tipo_emision_de(propuesta_texto, validacion_texto)
    if tipo != "MANUAL" or not motivo or motivo.startswith(_MOTIVOS_YA_VISIBLES):
        return None
    return motivo


# ---------------------------------------------------------------- lista: rango, orden y conteos
# Mismo comportamiento que el panel del prototipo (dashboard y _rango_panel en panel_views.py).

def hoy_guatemala(ahora_utc: datetime | None = None) -> date:
    ahora = (ahora_utc or datetime.now(timezone.utc).replace(tzinfo=None)).replace(tzinfo=timezone.utc)
    return ahora.astimezone(ZONA_GUATEMALA).date()


def _fecha(texto: str | None, hoy: date) -> date:
    try:
        return date.fromisoformat(texto or "")
    except ValueError:
        return hoy


def rango(desde: str | None, hasta: str | None, hoy: date) -> tuple[date, date]:
    """Fechas del filtro: sin fecha o con una inválida, hoy; si vienen al revés, se intercambian."""
    d, h = _fecha(desde, hoy), _fecha(hasta, hoy)
    return (h, d) if d > h else (d, h)


def limites_utc(desde: date, hasta: date) -> tuple[datetime, datetime]:
    """``[inicio, fin)`` en UTC sin zona, como se guarda la llegada del correo, para los días completos
    de Guatemala entre ``desde`` y ``hasta``."""
    def utc(dia: date) -> datetime:
        return datetime.combine(dia, time.min, ZONA_GUATEMALA).astimezone(timezone.utc).replace(tzinfo=None)
    return utc(desde), utc(hasta + timedelta(days=1))


def a_hora_local(utc: datetime) -> datetime:
    return utc.replace(tzinfo=timezone.utc).astimezone(ZONA_GUATEMALA).replace(tzinfo=None)


def motivo_anterior_al_pase(recibido_utc: datetime | None, es_pruebas: bool, grabar_desde: str) -> str | None:
    """Por qué una solicitud no se puede grabar en STOD de producción, o ``None`` si se puede. Producción arranca
    desde cero: lo que llegó antes del pase (``grabar_desde``, hora de Guatemala) ya lo tramitó Tesorería a mano y
    grabarlo sería un duplicado. Sin la fecha del pase no se graba nada en producción. En STOD de pruebas no aplica."""
    if es_pruebas:
        return None
    try:
        corte = datetime.fromisoformat(grabar_desde) if grabar_desde else None
    except ValueError:
        corte = None
    if corte is None:
        return ("No se graba en STOD de producción: falta la fecha y hora del pase (CONTRASENAS_STOD_GRABAR_DESDE) "
                "o no es válida.")
    if recibido_utc is None or a_hora_local(recibido_utc) < corte:
        llegada = f"del {a_hora_local(recibido_utc):%d/%m/%Y %H:%M}" if recibido_utc else "sin fecha"
        return (f"El correo es {llegada}, anterior al pase a producción ({corte:%d/%m/%Y %H:%M}): Tesorería ya lo "
                "tramitó y no se graba en STOD de producción.")
    return None


# Solicitudes que todavía se están trabajando: pasan al día siguiente mientras sigan así (Tesorería, 17/12/2026)
ESTADOS_EN_TRAMITE = ("PENDIENTE", "ERROR", "GRABANDO", "VALIDADA", "ESPERANDO_OC")
# Contraseña que alguien creó directo en STOD mientras el registro esperaba: ya está procesada y el registro no se
# muestra en el panel (Tesorería, 18/12/2026). No se borra: queda en la base con la contraseña de STOD.
CREADA_EN_STOD = "CREADA_EN_STOD"
# Rechazo de algo que Tesorería no tramita (gestión propia de Grafipronto y los talleres, gerente fuera de su cartera,
# otra empresa del grupo, cuenta contable no admitida): no le interesa verlo en el panel (Tesorería, 21/12/2026).
# Queda en la base con su motivo y sus documentos en Rechazadas.
NO_LA_TRAMITA_TESORERIA = "NO_LA_TRAMITA_TESORERIA"
RECHAZOS_FUERA_DE_TESORERIA = ("GESTION_PROPIA", "FUERA_DE_CARTERA", "OTRA_EMPRESA_GRUPO", "CUENTA_NO_ADMITIDA")
# Reenvío de facturas que ya tienen contraseña con esa misma OC: no hay nada que revisar y en el panel confundía
# (rechazadas N.º 176 y 177 del 30/12/2026, respuestas al correo ya aceptado como N.º 169). Queda en la base con su
# motivo y sus documentos en Rechazadas.
REENVIO_YA_PROCESADO = "REENVIO_YA_PROCESADO"
ESTADOS_OCULTOS = (CREADA_EN_STOD, NO_LA_TRAMITA_TESORERIA, REENVIO_YA_PROCESADO)


def visible(s) -> bool:
    return s.estado_contrasena not in ESTADOS_OCULTOS


def dia_de_llegada(recibido_utc: datetime) -> date:
    return a_hora_local(recibido_utc).date()


def dia_en_lista(s, hoy: date) -> date:
    """El día en que la solicitud aparece en la lista. Mientras sigue en trámite está en el de hoy, aunque haya llegado
    antes; ya resuelta se queda en su día de trabajo, que el robot fue pasando hasta el día en que se resolvió."""
    dia = s.dia_trabajo or dia_de_llegada(s.recibido)
    return hoy if s.estado_contrasena in ESTADOS_EN_TRAMITE and dia < hoy else dia


def ordenar(solicitudes, hoy: date):
    """Por día de la lista, del más reciente al más antiguo; dentro de cada día las que ya tienen la
    contraseña generada van al final, porque ya están completas."""
    def clave(s):
        local = a_hora_local(s.recibido)
        return (-dia_en_lista(s, hoy).toordinal(), s.estado_contrasena == "GENERADA", -local.timestamp())
    return sorted(solicitudes, key=clave)


def _correo(msg_id: str) -> str:
    """Un correo con varias contraseñas tiene una solicitud por cada una: ``<id del correo>#OC-…``."""
    return msg_id.split("#")[0]


def contar_correos(solicitudes) -> dict[str, int]:
    """Las tarjetas cuentan correos: aceptado si todas sus solicitudes se aceptaron, rechazado si ninguna;
    el resto (unas aceptadas y otras no) es mixto."""
    estados: dict[str, set[str]] = {}
    for s in solicitudes:
        estados.setdefault(_correo(s.msg_id), set()).add(s.estado)
    aceptados = sum(1 for e in estados.values() if e == {"Aceptada"})
    rechazados = sum(1 for e in estados.values() if "Aceptada" not in e)
    return {"aceptados": aceptados, "rechazados": rechazados, "mixtos": len(estados) - aceptados - rechazados}


def correos_distintos(solicitudes) -> int:
    return len({_correo(s.msg_id) for s in solicitudes})


# ---------------------------------------------------------------- insignias (las del panel del prototipo)

# Contraseñas ya resueltas: (texto, color, icono). Verde = lista, amarillo = revisar, rojo = bloqueada.
_RESUELTAS = {
    "VALIDADA": ("Validada", "green", "check"),
    "GENERADA": ("Generada", "green", "file-certificate"),
    "RECHAZADA": ("Rechazada", "red", "x"),
    "ANULADA": ("Anulada", "red", "ban"),
    "ESPERANDO_OC": ("Esperando OC", "yellow", "player-pause"),
    "COMPLETADA_EN_OTRO": ("Completada en otro", "yellow", "arrows-split"),
    CREADA_EN_STOD: ("Creada en STOD", "green", "file-certificate"),
    NO_LA_TRAMITA_TESORERIA: ("No la tramita Tesorería", "red", "ban"),
    REENVIO_YA_PROCESADO: ("Reenvío ya procesado", "green", "copy"),
}
_SIN_ENVIO = {"RECHAZADA", "ANULADA", "COMPLETADA_EN_OTRO", CREADA_EN_STOD, NO_LA_TRAMITA_TESORERIA, REENVIO_YA_PROCESADO}
_PENDIENTES = {
    "LISTA": ("Validar", "green", "circle-check"),
    "REVISAR": ("Revisar y validar", "yellow", "alert-triangle"),
    "ASIGNAR_GERENTE": ("Asignar gerente", "yellow", "user-question"),
    "BLOQUEADA": ("Bloqueada", "red", "ban"),
}


def insignia_contrasena(estado_contrasena, propuesta_texto, validacion_texto) -> dict | None:
    """Cómo se muestra la contraseña de una solicitud, o ``None`` si no tiene propuesta."""
    propuesta = json_cargar(propuesta_texto)
    if not propuesta:
        return None
    # En la lista, sin abrir el registro: a ese proveedor no se le puede enviar la contraseña
    sin_correo = sin_correo_en_stod(propuesta) and estado_contrasena not in _SIN_ENVIO
    if estado_contrasena in _RESUELTAS:
        texto, color, icono = _RESUELTAS[estado_contrasena]
        automatica = estado_contrasena == "GENERADA" and (json_cargar(validacion_texto) or {}).get("emision") == "AUTOMATICA"
        return {"texto": texto, "color": color, "icono": icono, "emision": None, "emitida_automatica": automatica,
                "sin_correo": sin_correo}
    texto, color, icono = _PENDIENTES.get(estado_propuesta(propuesta_texto, validacion_texto), _PENDIENTES["BLOQUEADA"])
    tipo, motivo = tipo_emision_de(propuesta_texto, validacion_texto)
    emision = {"tipo": "Automática" if tipo == "AUTOMATICA" else "Manual", "motivo": motivo} if tipo else None
    return {"texto": texto, "color": color, "icono": icono, "emision": emision, "emitida_automatica": False,
            "sin_correo": sin_correo}


def numero_contrasena(validacion_texto) -> str | None:
    """Serie y número con que STOD grabó la contraseña (``A-87927``)."""
    stod = (json_cargar(validacion_texto) or {}).get("stod") or {}
    return f"{stod['serie']}-{stod['numero']}" if stod.get("serie") and stod.get("numero") else None


# ---------------------------------------------------------------- detalle

_NIVELES_ALERTA = {
    "bloqueo": ("Bloquea", "red"), "gerente": ("Falta gerente", "yellow"), "revisar": ("Revisar", "yellow"),
    "revisada": ("Revisada", "green"), "info": ("Información", "azure"),
}


def nivel_alerta(alerta) -> tuple[str, str]:
    """(texto, color) del nivel de una alerta, con la misma regla de niveles que el estado."""
    n = nivel(alerta)
    return _NIVELES_ALERTA.get(n, (str(n or "—").capitalize(), "secondary"))


def volver_seguro(volver: str | None, prefijo: str, inicio: str) -> str:
    """La dirección de la lista a la que se vuelve, solo si es de este módulo: un enlace armado desde
    afuera no puede mandar a la persona a otro sitio."""
    if volver and volver.startswith(prefijo) and "\\" not in volver and not volver.startswith("//"):
        return volver
    return inicio


def fecha_legible(texto) -> str:
    """Fechas guardadas como texto ISO en la propuesta y la validación (``2026-12-11``,
    ``2026-12-01T10:15:00``) en el formato de la pantalla. Lo que no sea una fecha se deja igual."""
    if not texto:
        return "—"
    try:
        valor = datetime.fromisoformat(str(texto))
    except ValueError:
        return str(texto)
    return valor.strftime("%d/%m/%Y") if len(str(texto)) == 10 else valor.strftime("%d/%m/%Y %H:%M")


# ---------------------------------------------------------------- control de correos (spec 004)
# Como control_correos de panel_views.py del prototipo: calendario del mes y correos del día elegido.

MESES = ["Enero", "Febrero", "Marzo", "Abril", "Mayo", "Junio", "Julio", "Agosto",
         "Septiembre", "Octubre", "Noviembre", "Diciembre"]


def mes_elegido(texto: str | None, hoy: date) -> tuple[int, int]:
    """``AAAA-MM`` de la dirección, o el mes de hoy si falta o no es válido."""
    try:
        anio, mes = (int(x) for x in (texto or "").split("-"))
        date(anio, mes, 1)
        if not 2000 <= anio <= 2100:   # en los bordes del calendario el mes siguiente o el paso a UTC no existen
            raise ValueError
        return anio, mes
    except ValueError:
        return hoy.year, hoy.month


def limites_mes_utc(anio: int, mes: int) -> tuple[datetime, datetime]:
    inicio = date(anio, mes, 1)
    fin = (inicio + timedelta(days=32)).replace(day=1)
    return limites_utc(inicio, fin - timedelta(days=1))


def control_mes(solicitudes, anio: int, mes: int, hoy: date, dia: int | None, estado: str | None) -> dict:
    """Calendario y correos del día. Un correo con varias solicitudes cuenta una vez: aceptado si todas se
    aceptaron, rechazado si ninguna y mixto si hay de los dos."""
    import calendar
    correos: dict[str, dict] = {}
    for s in solicitudes:
        local = a_hora_local(s.recibido)
        c = correos.setdefault(_correo(s.msg_id), {"remitente": s.remitente, "asunto": s.asunto, "fecha": local,
                                                   "registros": []})
        c["registros"].append({"id": s.id, "estado": s.estado, "oc": s.ordenes_compra, "facturas": s.facturas,
                               "motivo": s.motivo, "empresa": s.empresa, "nit": s.nit, "contrasena": bool(s.propuesta)})
    por_dia: dict[int, list[dict]] = {}
    for c in correos.values():
        estados = {r["estado"] for r in c["registros"]}
        c["estado"] = "Aceptado" if estados == {"Aceptada"} else ("Rechazado" if "Aceptada" not in estados else "Mixto")
        por_dia.setdefault(c["fecha"].day, []).append(c)

    def color(d: int) -> str:
        if date(anio, mes, d) > hoy:
            return "futuro"
        estados = {c["estado"] for c in por_dia.get(d, [])}
        if not estados:
            return "vacio"
        return "ok" if estados == {"Aceptado"} else ("mal" if estados == {"Rechazado"} else "mixto")

    ultimo = calendar.monthrange(anio, mes)[1]
    if not dia or not 1 <= dia <= ultimo:
        dia = hoy.day if (anio, mes) == (hoy.year, hoy.month) else (max(por_dia) if por_dia else 1)
    correos_dia = sorted(por_dia.get(dia, []), key=lambda c: c["fecha"])
    resumen = {e: sum(1 for c in correos_dia if c["estado"] == e) for e in ("Aceptado", "Rechazado", "Mixto")}
    estado = estado if estado in resumen else None
    inicio = date(anio, mes, 1)
    return {
        "mes_valor": f"{anio}-{mes:02d}", "titulo_mes": f"{MESES[mes - 1]} {anio}",
        "anterior": (inicio - timedelta(days=1)).strftime("%Y-%m"),
        "siguiente": (inicio + timedelta(days=32)).replace(day=1).strftime("%Y-%m"),
        "semanas": [[(d, color(d) if d else None, len(por_dia.get(d, []))) for d in semana]
                    for semana in calendar.Calendar(firstweekday=0).monthdayscalendar(anio, mes)],
        "dia": dia, "fecha_dia": date(anio, mes, dia), "total": len(correos_dia), "resumen": resumen,
        "estado": estado, "correos_dia": [c for c in correos_dia if not estado or c["estado"] == estado],
    }


# ---------------------------------------------------------------- autorizadores
# Como _normal_nombre, _nombre_empleado, _persona_sin_gerente, _empleados_nuevos y _gerente_valido de
# panel_views.py del prototipo.

def normal_nombre(texto) -> str:
    """Minúsculas sin tildes ni signos y con espacios a los lados: así un nombre se busca dentro de otro texto
    como palabra completa ("ana lopez" está en "compras ana lopez", pero no "ana" en "mariana")."""
    texto = unicodedata.normalize("NFKD", str(texto or "")).encode("ascii", "ignore").decode().lower()
    return " " + re.sub(r"[^a-z0-9]+", " ", texto).strip() + " "


def nombre_empleado(texto: str) -> str:
    """Nombre para registrar a partir de "OC realizada por", sin correo ni área:
    "SER - CORP - Julissa Gomez - kgomez @canella .com .gt" → "Julissa Gomez". Si lo último es una sola palabra
    se deja todo, porque un nombre suelto se confundiría con el de otra persona."""
    limpio = re.split(r"\s*-?\s*[\w.]+\s*@", texto)[0].strip(" -")
    limpio = re.sub(r"(\s+\d[\d-]*[kK]?)+$", "", limpio).strip(" -")
    partes = [p.strip() for p in re.split(r"\s+-\s*|\s*-\s+", limpio) if p.strip()]
    if partes and len(partes[-1].split()) >= 2:
        return partes[-1]
    return limpio or texto.strip()


def asignaciones_de(texto: str, mapeo) -> list:
    """Personas del mapeo que el robot reconocería en "OC realizada por: <texto>": su nombre aparece en el texto."""
    buscado = normal_nombre(texto)
    return [m for m in mapeo if normal_nombre(m.persona).strip() and normal_nombre(m.persona) in buscado]


def persona_sin_gerente(propuesta_texto, mapeo) -> str | None:
    """Quién hizo la OC cuando todavía no tiene gerente en Autorizadores, o ``None``."""
    e = (json_cargar(propuesta_texto) or {}).get("encabezado") or {}
    # Propuestas anteriores no guardaban "realizado_por": sin código, el nombre es el de "OC realizada por"
    persona = (e.get("realizado_por") or ("" if e.get("autorizador_codigo") else e.get("autorizador_nombre")) or "").strip()
    if not persona:
        return None
    texto = normal_nombre(persona)
    for m in mapeo:
        if persona.lower() in (m.persona.strip().lower(), m.gerente.strip().lower()):
            return None
        if normal_nombre(m.persona).strip() and normal_nombre(m.persona) in texto:
            return None
    return persona


def persona_excluida(propuesta_texto, mapeo, excluidas) -> str | None:
    """El nombre en Excluidos de quien hizo la OC, o ``None``. Nombre exacto, sin tildes ni mayúsculas: "Ursula
    Morales" excluye "ADMIN - Ursula Morales - umorales@…", pero no "Ursula Morales Pérez"."""
    persona = persona_sin_gerente(propuesta_texto, mapeo)
    if not persona:
        return None
    buscado = normal_nombre(nombre_empleado(persona))
    return next((e for e in excluidas if normal_nombre(e) == buscado), None)


def empleados_nuevos(solicitudes, mapeo, excluidas=()) -> list[dict]:
    """Quienes hicieron las OC de solicitudes pendientes y no están en Autorizadores, agrupados por nombre, con el
    gerente que sugirió el historial de STOD o su unidad. Junta las variantes de la misma persona."""
    from collections import Counter
    cartera = {normal(m.gerente) for m in mapeo}
    grupos: dict[str, dict] = {}
    for s in solicitudes:
        persona = persona_sin_gerente(s.propuesta, mapeo)
        if not persona or persona_excluida(s.propuesta, mapeo, excluidas):
            continue
        e = (json_cargar(s.propuesta) or {}).get("encabezado") or {}
        nombre = nombre_empleado(persona)
        g = grupos.setdefault(normal_nombre(nombre), {"nombre": nombre, "variantes": [], "registros": [],
                                                      "sugeridos": Counter(), "textos": set()})
        g["registros"].append(s.id)
        if persona not in g["variantes"]:
            g["variantes"].append(persona)
        g["textos"].add(normal_nombre(persona))
        if e.get("autorizador_codigo") and e.get("autorizador_nombre"):
            g["sugeridos"][e["autorizador_nombre"].strip()] += 1
    # El nombre más corto aparece dentro de las variantes largas: registrado así, el robot reconoce todas. Con
    # menos de 3 palabras no se une, porque "YAMAHA TALLER" es un área y juntaría a todas sus personas.
    for clave in sorted(grupos, key=len):
        if clave not in grupos or len(clave.split()) < 3:
            continue
        for otra in [o for o in grupos if o != clave and any(clave in t for t in grupos[o]["textos"])]:
            o = grupos.pop(otra)
            grupos[clave]["registros"] = sorted(grupos[clave]["registros"] + o["registros"])
            grupos[clave]["textos"] |= o["textos"]
            grupos[clave]["variantes"] += [v for v in o["variantes"] if v not in grupos[clave]["variantes"]]
            grupos[clave]["sugeridos"] += o["sugeridos"]
    salida = []
    for g in grupos.values():
        g.pop("textos")
        sugerido = g.pop("sugeridos").most_common(1)
        g["sugerido"] = sugerido[0][0] if sugerido else None
        g["sugerido_en_cartera"] = bool(sugerido) and normal(sugerido[0][0]) in cartera
        salida.append(g)
    return sorted(salida, key=lambda g: (-len(g["registros"]), g["nombre"].lower()))


def gerente_valido(nombre: str, gerentes) -> str | None:
    """El nombre exacto de STOD si ``nombre`` es un autorizador activo, sin importar mayúsculas, tildes ni espacios."""
    buscado = normal(nombre)
    return next((n for _, nombres in gerentes for n in nombres if normal(n) == buscado), None)


# ---------------------------------------------------------------- hojas del paquete de impresión
# Como numero_oc y _classify_page de ocr_service.py y _oc_de_hoja de panel_views.py del prototipo: sirven
# para compaginar las hojas de solicitudes anteriores a _paginas_oc.json, sin volver a pasar el OCR.

RE_ETIQUETA_OC = r"[O0]rde[nr]\s?[a-z]{2}\s?c[A-Za-z]{1,3}pra\s?n.?[mn][eéc]r[o0]"
RE_NUMERO_OC = rf"(?:{RE_ETIQUETA_OC}|ORDEN DE COMPRA)[^0-9]{{0,4}}?([0-9]{{8}})(?![0-9])"
# OC escaneadas con ruido ("0rden de csmpra número: 260'1 3894"): un carácter suelto entre los 8 dígitos.
RE_NUMERO_OC_RUIDO = (rf"{RE_ETIQUETA_OC}[^0-9]{{0,4}}?((?:[0-9][’'`´ .,]?){{7}}[0-9])"
                      r"(?![’'`´ .,]?[0-9])")


def numero_oc(texto: str) -> str | None:
    """Número de OC de Canella (8 dígitos) en el texto de una OC."""
    m = re.search(RE_NUMERO_OC, texto, re.IGNORECASE) or re.search(RE_NUMERO_OC_RUIDO, texto, re.IGNORECASE)
    return re.sub(r"\D", "", m.group(1)) if m else None


def clase_de_hoja(texto: str) -> str:
    """``OC``, ``FAC`` o ``UNKNOWN``. La factura gana aunque mencione su OC; la OC exige su encabezado propio,
    para no confundirla con hojas del proveedor que solo dicen «Orden de Compra: NO»."""
    limpio = " ".join(texto.split())
    if re.search(r"N[uú]mero de Autorizaci[oó]n|N[uú]mero Autorizacion|DOCUMENTO TR.?BUTARIO|Factura No\.|"
                 r"FACTURA\s+ELECTR[OÓ]NICA|FACTURA\s+CA.?BIARIA|Serie.*N[uú]mero", limpio, re.IGNORECASE):
        return "FAC"
    if re.search(RE_ETIQUETA_OC + r"|ORDEN DE COMPRA[\s:#]*[0-9]{6}|OC realizada p", limpio, re.IGNORECASE):
        return "OC"
    return "UNKNOWN"


def oc_de_hoja(texto: str, nombre: str, ocs_registro, oc_de_factura) -> tuple[str | None, str]:
    """(OC, clase) de una hoja por su texto digital o, si es escaneada, por el nombre del archivo
    (``OC-<número>.pdf`` / ``FAC-<número>.pdf``). ``oc_de_factura``: ``{referencia: OC}`` de la contraseña."""
    clase = clase_de_hoja(texto) if texto else "UNKNOWN"
    if clase == "OC":
        oc = numero_oc(texto)
        if oc:
            return oc, "OC"
    if clase == "FAC":
        ref = next((r for r in oc_de_factura if re.search(rf"(?<![0-9]){re.escape(r)}(?![0-9])", texto)), None)
        if ref:
            return oc_de_factura[ref], "FAC"
        mencionadas = [oc for oc in re.findall(r"\b([0-9]{8})\b", texto) if oc in ocs_registro]
        if mencionadas:
            return mencionadas[0], "FAC"
    m = re.match(r"OC-([0-9]{8})\b", nombre, re.IGNORECASE)
    if m:
        return m.group(1), (clase if clase != "UNKNOWN" else "OC")
    m = re.match(r"FAC-([0-9]+)", nombre, re.IGNORECASE)
    if m and m.group(1) in oc_de_factura:
        return oc_de_factura[m.group(1)], "FAC"
    return None, clase


# ---------------------------------------------------------------- validación (contrasena_service del prototipo)

def nit_limpio(texto) -> str:
    """NIT solo con dígitos y K: «5596357-9» y «55963579» son el mismo proveedor."""
    return re.sub(r"[^0-9K]", "", str(texto or "").upper())


def alertas_oc_en_sap(ocs, estado_sap: dict, nit=None) -> list[dict]:
    """Bloqueos de las OC con que no se puede crear una contraseña según SAP (``estado_ocs_sap``): la que no existe
    (casi siempre un número mal leído: #7435 leyó 26414154 por 26014154), la anulada (#6954) y la de otro proveedor.
    Sin ``nit`` no se compara el proveedor."""
    alertas = []
    for oc in ocs:
        d = estado_sap.get(str(oc))
        if d is None:
            mensaje = (f"La OC {oc} no existe en SAP: puede ser un número mal leído. Compárelo con el documento; con "
                       "ese número no se puede crear la contraseña.")
        elif d.get("anulada"):
            mensaje = f"La OC {oc} está anulada en SAP: no se le puede crear contraseña."
        elif nit_limpio(nit) and nit_limpio(d.get("nit_proveedor")) and nit_limpio(nit) != nit_limpio(d["nit_proveedor"]):
            mensaje = (f"La OC {oc} es de otro proveedor en SAP (NIT {d['nit_proveedor']}), no del NIT {nit}: no se "
                       "puede crear la contraseña con esa OC.")
        else:
            continue
        alertas.append({"nivel": "bloqueo", "tipo": "oc_sap", "referencia": None, "mensaje": mensaje})
    return alertas


def monto(valor) -> float:
    """Monto de una factura de la propuesta (número, o texto con comas de miles)."""
    return float(str(valor or 0).replace(",", ""))


def es_otra_factura(fila_stod: dict, linea: dict | None) -> bool:
    """True si la factura de otro proveedor que STOD tiene con el mismo número es otra factura: su monto es distinto.
    En FEL el número sale del Número de Autorización, así que dos emisores pueden repetirlo (#7391: la 2977579024 de
    Rosmo, Q19,051.00, y la de 2022 de otro NIT por Q17,973.42 en A-58522). Sin alguno de los dos montos no se descarta."""
    if not linea or fila_stod.get("Total") is None or linea.get("total") in (None, ""):
        return False
    try:
        return abs(float(fila_stod["Total"]) - monto(linea["total"])) > 0.05
    except (TypeError, ValueError):
        return False


def parametros_stod(propuesta: dict, usuario: str) -> dict:
    """Parámetros exactos de CPRO_InsertarContrasenasP1 y CPRO_InsertarContrasenasP2, en el orden y formato de la
    pantalla CPRO_Contrasenas.aspx de STOD. No ejecuta nada: es lo que se graba, o se grabaría en simulación."""
    e = propuesta["encabezado"]
    p1 = {
        "@IdEmpresa": e.get("id_empresa"),
        "@Autorizador": e.get("autorizador_codigo"),
        "@Proveedor": e.get("proveedor_nit"),
        "@Nombre": e.get("proveedor_nombre"),
        "@UsuarioP": usuario,
        "@FechaEntregaCheque": e.get("fecha_cheque"),
        "@usuario": usuario,
        "@Moneda": e.get("moneda"),
    }
    p2 = [{
        "@Contrasena": "(ID devuelto por P1)",
        "@Referencia": l.get("referencia_stod"),
        "@Total": l.get("total"),
        "@OrdenCompra": int(l["orden_compra"]) if re.fullmatch(r"[0-9]{1,9}", str(l.get("orden_compra") or "")) else 0,
        "@usuario": usuario,
    } for l in propuesta["lineas"]]
    return {"p1": p1, "p2": p2}


_RE_DEPARTAMENTO_OC = re.compile(
    r'Departamento\s*[:;.]?\s*(.{2,80}?)\s*(?=OC\s*realizada|N[uú]mero\s+de\s+Identif|Fecha\s*:|Hora\s*:|C[oó]digo\s+de|$)',
    re.IGNORECASE)


def departamento_de_oc(texto: str) -> str | None:
    """El «Departamento:» impreso en la OC de Canella ("TIENDAS HOME OFFICE"), o None."""
    m = _RE_DEPARTAMENTO_OC.search(" ".join(str(texto or "").split()))
    valor = m.group(1).strip(" -:;.") if m else ""
    return valor or None


def gerente_por_departamento(departamento: str | None, tabla, gerentes) -> str | None:
    """De ``gerentes`` (los de quien hizo la OC), el que la tabla Departamento → Gerente asigna a ``departamento``.
    Tolera letras mal escritas o mal leídas ("PERIFERCOS"): se toma el departamento más parecido si se parece al
    menos en un 85 % y no empata con otro. None si no hay uno claro o si su gerente no es de esa persona."""
    from difflib import SequenceMatcher
    buscado = normal(departamento)
    if not buscado or not gerentes:
        return None
    puntajes = sorted(((SequenceMatcher(None, buscado, normal(d.departamento)).ratio(), d) for d in tabla),
                      key=lambda p: -p[0])
    if not puntajes or puntajes[0][0] < 0.85 or (len(puntajes) > 1 and puntajes[1][0] == puntajes[0][0]
                                                  and normal(puntajes[1][1].gerente) != normal(puntajes[0][1].gerente)):
        return None
    elegido = normal(puntajes[0][1].gerente)
    return next((g for g in gerentes if normal(g) == elegido), None)
