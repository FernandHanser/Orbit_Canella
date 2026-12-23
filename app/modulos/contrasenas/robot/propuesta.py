"""
Contraseña propuesta: arma la contraseña EXACTA que se crearía en STOD para un registro del
panel, SIN grabar nada, y la prepara para la validación humana.

  Encabezado  -> datos de CPRO_InsertarContrasenasP1 (empresa, autorizador, proveedor, moneda, fecha de cheque)
  Líneas      -> datos de CPRO_InsertarContrasenasP2 (referencia, total, orden de compra)
  Alertas     -> validaciones contra STOD (solo SELECT):
                 bloqueo: impide generar la contraseña hasta corregirlo
                 revisar: la persona que valida debe confirmarlo
                 info:    dato informativo, no impide generarla
"""
import re
import unicodedata
from collections import Counter
from datetime import date, datetime, timedelta

from app.core.logs import get_logger

from .. import reglas
from ..models import Autorizador
# La alerta, la decisión de emisión y lo que se valida o graba son las de ORBIT (reglas.py, consulta.py)
from ..reglas import ALERTA_SIN_FORMA_DE_PAGO

log = get_logger("contrasenas")


def _normal(texto):
    texto = unicodedata.normalize("NFKD", str(texto or "")).encode("ascii", "ignore").decode().upper()
    return re.sub(r"[^A-Z0-9]+", " ", texto).strip()


def _nit(texto):
    return re.sub(r"[^0-9K]", "", str(texto or "").upper())


_FORMA_SOCIETARIA = re.compile(r"\b(SOCIEDAD ANONIMA|S ?A|LTDA|LIMITADA|S DE R ?L|COMPANIA|CIA)\b")


def _nombre_en_factura(nombre_proveedor, texto_factura):
    """True si el nombre del proveedor validado en STOD aparece en el texto de la factura.
    Confirma al emisor cuando su NIT no se pudo leer. Se ignoran espacios y la forma societaria
    ("S. A.", "Sociedad Anónima"), porque el texto extraído suele pegar palabras."""
    nucleo = re.sub(r"\s+", "", _FORMA_SOCIETARIA.sub(" ", _normal(nombre_proveedor)))
    return len(nucleo) >= 8 and nucleo in re.sub(r"\s+", "", _normal(texto_factura))


# En FEL el número de la factura son 8 caracteres hexadecimales del Número de Autorización: no pasa de 4294967295
_MAXIMO_NUMERO_FEL = 0xFFFFFFFF


def _es_factura_fel(texto):
    """True si el texto de la factura trae un Número de Autorización FEL (UUID). Sin texto (registros antiguos): False."""
    from .ocr import _tiene_autorizacion_fel
    return bool(texto) and _tiene_autorizacion_fel(texto)


def _monto(texto):
    try:
        return float(str(texto).replace(",", ""))
    except ValueError:
        return 0.0


def _nivel(alerta):
    """Nivel de una alerta. "gerente" = falta elegir el gerente autorizador (no bloquea: se elige al validar);
    las propuestas anteriores lo guardaban como "bloqueo"."""
    if alerta.get("tipo") == "autorizador" and alerta.get("nivel") == "bloqueo":
        return "gerente"
    return alerta.get("nivel")


def dias_de_condicion(texto):
    """Días de crédito del nombre de una condición de pago de SAP (OCTG.PymntGroup): "30 DÍAS", "15 días",
    "0" o "CONTADO" (0). None si no indica días ("tramite de cheque", "Contrato Mantenimiento")."""
    t = _normal(texto)
    if not t:
        return None
    if re.search(r"\b(CONTADO|ANTICIPO)\b", t):
        return 0
    m = re.fullmatch(r"(\d{1,3})(?: D\w{0,4}(?: S)?)?", t)
    return int(m.group(1)) if m else None


def _pascua(anio):
    """Domingo de Pascua (algoritmo de Meeus/Jones/Butcher, calendario gregoriano)."""
    a, b, c = anio % 19, anio // 100, anio % 100
    d, e = b // 4, b % 4
    f = (b + 8) // 25
    g = (b - f + 1) // 3
    h = (19 * a + b - d - g + 15) % 30
    i, k = c // 4, c % 4
    l = (32 + 2 * e + 2 * i - h - k) % 7
    m = (a + 11 * h + 22 * l) // 451
    n = h + l - 7 * m + 114
    return date(anio, n // 31, n % 31 + 1)


_FERIADOS_FIJOS = {(1, 1): "Año Nuevo", (5, 1): "Día del Trabajo", (6, 30): "Día del Ejército",
                   (8, 15): "Virgen de la Asunción (Ciudad de Guatemala)", (9, 15): "Día de la Independencia", (10, 20): "Día de la Revolución",
                   (11, 1): "Día de Todos los Santos", (12, 24): "Nochebuena (medio día)",
                   (12, 25): "Navidad", (12, 31): "Fin de año (medio día)"}


def feriado(fecha):
    """Nombre del feriado de Guatemala de esa fecha, o None."""
    if (fecha.month, fecha.day) in _FERIADOS_FIJOS:
        return _FERIADOS_FIJOS[(fecha.month, fecha.day)]
    pascua = _pascua(fecha.year)
    if fecha in (pascua - timedelta(days=3), pascua - timedelta(days=2)):
        return "Semana Santa"
    return None


def viernes_de_pago(recibido, dias):
    """Fecha de cheque: fecha de recepción (fecha local de Guatemala) + días de crédito, llevada al viernes
    siguiente (si ya cae en viernes, ese mismo viernes)."""
    base = recibido + timedelta(days=dias)
    return base + timedelta(days=(4 - base.weekday()) % 7)


def _fecha_segun_sap(encabezado, ocs, metadata, datos_comprobante, alerta):
    """Fecha de cheque con la condición de pago de las OC en SAP (consulta a OPOR/OCTG): es el dato exacto de la OC,
    nunca se lee con OCR. Si ninguna OC la tiene, se queda la fecha provisional con los días del proveedor en STOD."""
    datos_sap = metadata.get("DatosSAP") or {}
    recibido = datos_comprobante.get("fecha_recibido")
    condiciones = [(str(oc), datos_sap[str(oc)].get("condicion_pago")) for oc in ocs
                   if (datos_sap.get(str(oc)) or {}).get("condicion_pago")]
    # Condición de cada OC: decide si la contraseña se revisa a mano o se crea automáticamente (tipo_emision)
    encabezado["condiciones_ocs"] = [list(c) for c in condiciones]
    # Cuenta contable de cada OC y llegada del correo: también deciden la emisión (reglas.motivo_por_cuenta)
    encabezado["cuentas_ocs"] = [[str(oc), sorted(datos_sap[str(oc)]["cuentas"])] for oc in ocs
                                 if "cuentas" in (datos_sap.get(str(oc)) or {})]
    encabezado["fecha_recepcion"] = recibido
    if not condiciones or not recibido:
        # Una OC que no está vigente en SAP ya tiene su bloqueo (oc_sap): la condición de pago no es lo que falta
        no_en_sap = metadata.get("OCsNoEnSAP") or {}
        if datos_comprobante.get("origen_condiciones") == "stod" and any(str(oc) not in no_en_sap for oc in ocs):
            alerta("revisar", f"No se encontró la condición de pago de la OC en SAP; se usó la del proveedor en STOD "
                              f"({encabezado.get('condiciones_pago')}). Confirme la fecha de cheque.",
                   "fecha_cheque")
        return
    recibido = date.fromisoformat(recibido)
    con_dias = [(oc, texto, dias_de_condicion(texto)) for oc, texto in condiciones]
    for oc, texto, dias in con_dias:
        if dias is None:
            alerta("revisar", f"La OC {oc} tiene en SAP la condición de pago '{texto}', que no indica días de crédito. "
                              "Confirme la fecha de cheque.", "fecha_cheque")
    validas = [c for c in con_dias if c[2] is not None]
    if not validas:
        return
    oc, texto, dias = max(validas, key=lambda c: c[2])
    if len({c[2] for c in validas}) > 1:
        detalle = ", ".join(f"OC {o}: {t}" for o, t, _ in validas)
        alerta("revisar", f"Las OC tienen condiciones de pago distintas en SAP ({detalle}); se usó la de más días "
                          f"({texto}). Confirme la fecha de cheque.", "fecha_cheque")
    encabezado["condiciones_pago"] = texto
    encabezado["fecha_cheque"] = viernes_de_pago(recibido, dias).isoformat()


def _estado(alertas):
    niveles = {_nivel(a) for a in alertas}
    if "bloqueo" in niveles:
        return "BLOQUEADA"
    if "gerente" in niveles:
        return "ASIGNAR_GERENTE"
    if "revisar" in niveles:
        return "REVISAR"
    return "LISTA"


def armar_contrasena_propuesta(registro, metadata, datos_comprobante, stod, lineas_previas=None):
    """Devuelve un dict serializable con la contraseña propuesta, o None si el registro fue rechazado.
    `lineas_previas`: líneas de entregas parciales anteriores de las mismas OCs (cuando la OC se completa)."""
    if registro.get("estado") == "Rechazada":
        return None

    alertas = []
    def alerta(nivel, mensaje, tipo="otro", referencia=None):
        alertas.append({"nivel": nivel, "mensaje": mensaje, "tipo": tipo, "referencia": referencia})

    facturas = registro.get("facturas", [])
    ocs = registro.get("ocs", [])
    nit = datos_comprobante.get("nit") or metadata.get("NIT")
    codigo_proveedor = datos_comprobante.get("codigo_proveedor")
    encabezado = {
        "id_empresa": None, "empresa": metadata.get("Empresa"),
        "proveedor_nit": nit, "proveedor_nombre": datos_comprobante.get("nombre"),
        "codigo_proveedor": codigo_proveedor,
        "autorizador_codigo": None, "autorizador_nombre": registro.get("autorizador"),
        "moneda": None, "fecha_cheque": datos_comprobante.get("fecha_cheque"),
        "condiciones_pago": datos_comprobante.get("condiciones_pago"),
        "forma_pago": datos_comprobante.get("forma_pago"),
    }

    # --- Datos que no dependen de STOD ---
    if not codigo_proveedor or not encabezado["proveedor_nombre"]:
        alerta("bloqueo", f"El proveedor NIT {nit} no se validó en STOD.", "proveedor")
    elif not str(encabezado.get("forma_pago") or "").strip():
        # Regla de Tesorería: sin forma de pago en SAP la contraseña no se crea sola; se espera a que Cuentas por pagar
        # la registre (el robot lo vuelve a consultar, revisar_forma_de_pago_pendiente) o a que quien valida la acepte
        alerta("revisar", ALERTA_SIN_FORMA_DE_PAGO, "forma_pago")
    if datos_comprobante.get("nota_proveedor"):   # NIT de la OC comparado con el proveedor de la OC en SAP
        alerta(datos_comprobante["nota_proveedor"]["nivel"], datos_comprobante["nota_proveedor"]["mensaje"], "proveedor_sap")
    no_en_sap = metadata.get("OCsNoEnSAP")
    if no_en_sap is not None:   # se consultó SAP al leer el correo
        estado_sap = {str(oc): {"anulada": no_en_sap.get(str(oc)) == "anulada"} for oc in ocs
                      if no_en_sap.get(str(oc)) != "no existe"}
        alertas.extend(reglas.alertas_oc_en_sap(ocs, estado_sap))
    for corregida, leida in (metadata.get("OCsCorregidasSAP") or {}).items():
        if corregida in ocs:
            alerta("info", f"En el documento se leyó la OC {leida}, que no existe en SAP; se usó la {corregida}: la "
                           "única OC abierta del proveedor con el mismo total y un solo dígito distinto.", "oc_corregida")
    _fecha_segun_sap(encabezado, ocs, metadata, datos_comprobante, alerta)
    if not encabezado["fecha_cheque"]:
        alerta("revisar", "No se pudo calcular la fecha de cheque (faltan los días de crédito del proveedor).", "fecha_cheque")
    else:
        nombre_feriado = feriado(date.fromisoformat(encabezado["fecha_cheque"]))
        if nombre_feriado:
            alerta("revisar", f"La fecha de cheque {encabezado['fecha_cheque']} cae en feriado ({nombre_feriado}). "
                              "Elija otra fecha de pago.", "fecha_cheque")

    monedas = {f.get("moneda") for f in facturas if f.get("moneda")}
    if len(monedas) > 1:
        alerta("bloqueo", "Las facturas vienen en monedas distintas (quetzales y dólares).", "moneda")
        encabezado["moneda"] = "Q"
    elif monedas:
        encabezado["moneda"] = monedas.pop()
    else:
        encabezado["moneda"] = "Q"
        alerta("info", "La factura no indica la moneda; se asume Quetzales (Q).", "moneda")

    for oc in ocs:
        if not re.fullmatch(r"[0-9]{1,9}", str(oc or "")):
            alerta("revisar", f"La orden de compra '{oc}' no es un número válido para STOD.", "oc")
    numeros_oc = {re.sub(r"\D", "", str(oc)) for oc in ocs if oc} | \
                 {re.sub(r"\D", "", str(f.get("orden_compra"))) for f in facturas if f.get("orden_compra")}
    for f in facturas:
        # Números imposibles para una factura: bloquean el Aceptar (de los 12 errores de oct-nov 2026 en STOD de
        # pruebas, 4 fueron el número de la OC tomado como factura y 5 un número con dígitos pegados)
        digitos = re.sub(r"\D", "", str(f.get("referencia") or ""))
        if len(digitos) >= 6 and digitos in numeros_oc:   # las OC de SAP tienen 8 dígitos
            alerta("bloqueo", f"El número de factura {f.get('referencia')} es el número de la orden de compra, no el "
                              "de la factura. Revise el documento: quite esta factura o haga la contraseña a mano.",
                   "referencia", f.get("referencia"))
        elif digitos and int(digitos) > _MAXIMO_NUMERO_FEL and _es_factura_fel(f.get("texto")):
            alerta("bloqueo", f"El número de factura {f.get('referencia')} no puede ser de una factura electrónica "
                              f"(tiene {len(digitos)} dígitos; el máximo es {_MAXIMO_NUMERO_FEL}). Suele ser un dato "
                              "pegado al número (año, NIT, fecha). Revise el documento: quite esta factura o haga la "
                              "contraseña a mano.", "referencia", f.get("referencia"))
        if f.get("nota"):
            alerta("revisar", f["nota"], "nota", f.get("referencia"))
        if f.get("numero_autorizacion"):
            alerta("revisar", f"Revise el número de la factura {f.get('referencia')}: su Número de Autorización FEL "
                              f"corresponde a la factura {f['numero_autorizacion']}. Puede ser un número citado en la "
                              "descripción, un dígito pegado o el escaneo que leyó mal la autorización.",
                              "referencia", f.get("referencia"))
        if f.get("nit_emisor") == "TERCERO":
            permitido = (" El proveedor está en la lista de facturas de terceros." if f.get("tercero_autorizado") else "")
            alerta("revisar", f"Factura de tercero: la factura {f.get('referencia')} la emitió otro NIT "
                              f"({f.get('nit_emisor_leido') or 'no leído'}), no el proveedor de la OC.{permitido} "
                              "Favor validar que corresponde a esta OC.", "tercero", f.get("referencia"))
        if f.get("nit_emisor") == "ILEGIBLE" and not _nombre_en_factura(encabezado["proveedor_nombre"], f.get("texto")):
            leido = f" (se leyó '{f['nit_emisor_leido']}')" if f.get("nit_emisor_leido") else ""
            alerta("revisar", f"No se pudo confirmar que la factura {f.get('referencia')} sea del NIT {nit}{leido}; "
                              "verifique el emisor en el documento.", "nit", f.get("referencia"))
        if f.get("receptor_otro"):
            # No se rechaza: Tesorería grabó a mano facturas a nombre de terceros (A-96149, A-96213) y las de otra
            # empresa del grupo las hace en esa empresa; sin la alerta la contraseña se crearía sola
            otro, ref = f["receptor_otro"], f.get("referencia")
            if otro.get("empresa_stod"):
                mensaje = (f"Factura a nombre de otro: la factura {ref} está a nombre de {otro['nombre']} (NIT "
                           f"{otro['nit']}), no de Canella. Si corresponde, su contraseña se hace en la empresa "
                           f"{otro['empresa_stod']} de STOD.")
            elif otro.get("nit"):
                mensaje = (f"Factura a nombre de otro: la factura {ref} está a nombre del NIT {otro['nit']}, no de "
                           "Canella, S.A. (NIT 32561-9). Confirme con el proveedor antes de crear la contraseña.")
            else:
                mensaje = (f"Factura a nombre de otro: en la factura {ref} no aparece Canella, S.A. ni su NIT 32561-9. "
                           "Confirme a nombre de quién está antes de crear la contraseña.")
            alerta("revisar", mensaje, "receptor", ref)
        if "fecha_emision" in f and not f["fecha_emision"]:
            # Solo se tramitan facturas del mes vigente; sin la fecha el robot no pudo comprobarlo y no la crea solo
            alerta("revisar", f"No se pudo leer la fecha de emisión de la factura {f.get('referencia')}; confirme que "
                              "sea del mes vigente.", "fecha_emision", f.get("referencia"))
        for d in f.get("fel_descartadas") or []:
            # #7201: el PDF traía otra factura (una vieja escondida en su texto); se descartó con una razón clara
            cuando = f" del {'/'.join(reversed(d['fecha'].split('-')))}" if d.get("fecha") else ""
            alerta("info", f"El PDF de la factura {f.get('referencia')} trae además la factura {d['numero']}{cuando}; "
                           f"se descartó ({d['razon']}).", "documentos", f.get("referencia"))
        if f.get("boletas_monto"):
            boletas = f.get("boletas") or []
            cuales = (f" de {len(boletas)} boletas Declaraguate (" + ", ".join(
                f"{n} {c}" for c, n in sorted(Counter(b.get("codigo") or "SAT" for b in boletas).items())) + ")"
                      if boletas else " de boletas Declaraguate")
            alerta("info", f"La factura {f.get('referencia')} va por {_monto(f.get('total')):,.2f}: "
                           f"{_monto(f.get('total_factura')):,.2f} de la factura más {f['boletas_monto']:,.2f}{cuales}, "
                           "los impuestos del trámite que cobra con la misma OC. Así la graba Tesorería.",
                   "boletas", f.get("referencia"))
        if f.get("gastos_liquidacion"):
            alerta("info", f"La factura {f.get('referencia')} va por {_monto(f.get('total')):,.2f}: "
                           f"{_monto(f.get('total_factura')):,.2f} de la factura más {f['gastos_liquidacion']:,.2f} de "
                           "gastos de la liquidación sin factura (impuesto de circulación y otros gastos no deducibles, "
                           "según las líneas de la OC en SAP). Así la graba Tesorería.",
                   "gastos_liquidacion", f.get("referencia"))
        if (f.get("documentos_fel") or 0) > 1:
            # #1304: una hoja con dos facturas FEL; el sistema toma una y la otra podría faltar en la contraseña
            alerta("revisar", f"La hoja de la factura {f.get('referencia')} trae {f['documentos_fel']} facturas FEL "
                              "distintas (dos Números de Autorización). Confirme que el número es el correcto y que no "
                              "falta la otra factura.", "documentos", f.get("referencia"))
    alertas.extend(_alertas_de_emparejamiento(facturas, metadata))
    for oc in ocs:
        apartadas = (metadata.get("FacturasApartadasPorOC") or {}).get(str(oc))
        if apartadas:
            alerta("revisar", f"En el correo venían facturas que no indican su OC ({', '.join(apartadas)}) y quedaron en "
                              f"la OC {oc}; se dejaron aparte. Confirme que esta contraseña lleva solo las facturas de "
                              "su OC.", "apartadas")

    for f in facturas:
        if f.get("referencia_stod") and f["referencia_stod"] != f.get("referencia"):
            alerta("info", f"La factura {f.get('referencia')} se graba en STOD como {f['referencia_stod']}: su número ya "
                           f"está en la contraseña {f.get('repetida_en')} de otro proveedor y STOD no acepta números "
                           "repetidos. Va en una contraseña aparte, como lo hace Tesorería.", "duplicado",
                   f.get("referencia"))
    lineas = [{"referencia": f.get("referencia"), "referencia_stod": f.get("referencia_stod") or f.get("referencia"),
               "serie": f.get("serie"), "total": round(_monto(f.get("total")), 2),
               "orden_compra": f.get("orden_compra"), "de_entrega_previa": False,
               # Número comprobado: "FEL" (su Número de Autorización da el mismo número) o, más abajo, "SAP"
               "verificacion": "FEL" if f.get("numero_verificado") else None} for f in facturas]
    for linea, f in zip(lineas, facturas):
        if f.get("repetida_en"):
            linea["repetida_en"] = f["repetida_en"]
    actuales = {l["referencia"] for l in lineas}
    for previa in (lineas_previas or []):
        if previa.get("referencia") not in actuales:
            lineas.insert(0, dict(previa, de_entrega_previa=True))
    if any(l["de_entrega_previa"] for l in lineas):
        alerta("info", "Incluye facturas de entregas parciales anteriores de la misma OC.", "parcial")

    # --- Validaciones contra STOD (solo SELECT) ---
    try:
        empresa = stod.empresa_stod(metadata.get("Empresa"))
        if not empresa:
            alerta("bloqueo", f"La empresa '{metadata.get('Empresa')}' no se reconoce en STOD.", "empresa")
        else:
            id_empresa = empresa["Id_Empresa"]
            encabezado["id_empresa"] = id_empresa
            encabezado["empresa"] = empresa["Nombre"]

            # Código del autorizador (gerente asignado en el panel de autorizadores)
            nombre_aut = _normal(registro.get("autorizador"))
            codigo = next((a["Autorizador"] for a in stod.autorizadores_stod(id_empresa)
                           if _normal(a["Nombre"]) == nombre_aut), None)
            # Quien hizo la OC tiene varios gerentes en el panel y la OC no dice cuál: lo confirma quien valida
            dudosos = {g for oc, gerentes in (metadata.get("GerentesPosiblesPorOC") or {}).items() if oc in ocs
                       for g in gerentes}
            if dudosos:
                # Al aceptar, el gerente elegido queda para estos departamentos (Departamento → Gerente)
                departamentos = sorted({d for oc, d in (metadata.get("DepartamentoPorOC") or {}).items() if oc in ocs})
                if departamentos:
                    encabezado["aprender_departamento"] = {"departamentos": departamentos, "gerentes": sorted(dudosos)}
                alerta("revisar", f"Quien hizo la OC tiene {len(dudosos)} gerentes autorizadores en el panel "
                                  f"({'; '.join(sorted(dudosos))}) y la OC no indica cuál. Se propuso "
                                  f"{registro.get('autorizador')}: confírmelo o elija otro.", "autorizador")
            if codigo:
                encabezado["autorizador_codigo"] = codigo
            else:
                es_gerente_del_panel = any(_normal(m.gerente) == nombre_aut for m in Autorizador.query.all())
                sugerido = None
                if not es_gerente_del_panel:
                    # Quién hizo la OC (sin gerente en el panel): al validar se puede recordar su gerente
                    encabezado["realizado_por"] = registro.get("autorizador")
                    # Sin gerente en el panel: se busca en STOD/SAP (historial de la persona o su unidad)
                    try:
                        sugerido = stod.autorizador_sugerido(ocs, id_empresa)
                    except Exception as ex:
                        log.warning(f"No se pudo buscar el autorizador en STOD/SAP: {ex}")
                if sugerido:
                    encabezado["autorizador_codigo"], encabezado["autorizador_nombre"] = sugerido["codigo"], sugerido["nombre"]
                    quien = sugerido["realizador"] or registro.get("autorizador")
                    if sugerido["fuente"] == "historial":
                        cuantas = (f"sus {sugerido['total']}" if sugerido["veces"] == sugerido["total"]
                                   else f"{sugerido['veces']} de sus {sugerido['total']}")
                        mensaje = (f"Gerente sugerido: {quien} no está en el panel de Autorizadores; {cuantas} "
                                   f"contraseñas anteriores fueron a {sugerido['nombre']}.")
                        # Si la persona ha usado varios autorizadores, que lo confirme quien valida
                        alerta("info" if sugerido["veces"] >= 0.8 * sugerido["total"] else "revisar", mensaje, "autorizador")
                    else:
                        alerta("revisar", f"Autorizador sugerido por la unidad: {quien} es del departamento "
                                          f"'{sugerido['departamento']}' en SAP y la unidad '{sugerido['unidad']}' de STOD tiene "
                                          f"un solo autorizador ({sugerido['nombre']}). Confírmelo o elija otro.", "autorizador")
                elif es_gerente_del_panel:
                    alerta("gerente", f"El gerente '{registro.get('autorizador')}' no existe o no está activo en STOD.", "autorizador")
                else:
                    alerta("gerente", f"No se encontró el autorizador de '{registro.get('autorizador')}' (ni en el panel, ni en "
                                      "el historial de STOD, ni por su unidad): elíjalo al validar o regístrelo en el "
                                      "módulo de Autorizadores del panel.", "autorizador")

            # Formato de la referencia (igual al que usa el personal de esa empresa). La serie solo se graba en STOD en
            # las empresas que usan SERIE-NUMERO: solo ahí se alerta una serie dudosa (en el resto no cambia nada)
            if stod.formato_referencia_empresa(id_empresa) == "SERIE-NUMERO":
                dudosas = {f.get("referencia") for f in facturas if f.get("serie_dudosa")}
                for linea in lineas:
                    if linea.get("serie") and linea["referencia"] in dudosas:
                        alerta("revisar", f"Revise la serie de la factura {linea['referencia']}: se leyó '{linea['serie']}' "
                                          "y no se pudo confirmar con el Número de Autorización (la serie FEL son 8 "
                                          "caracteres de 0-9 y A-F). Esta empresa graba la referencia como SERIE-NÚMERO.",
                                          "serie", linea["referencia"])
                    if linea.get("serie"):
                        linea["referencia_stod"] = f"{linea['serie']}-{linea['referencia']}"
                    else:
                        alerta("revisar", f"La empresa usa referencias SERIE-NÚMERO y no se leyó la serie de la factura "
                                          f"{linea['referencia']}.", "serie", linea["referencia"])

            alertas.extend(_validar_en_stod(lineas, ocs, nit, id_empresa, stod))
            # Con las OC de todo el correo: así se ve si una factura quedó con la OC de otra (#980, #1009)
            otras_ocs = [str(oc) for oc in (metadata.get("OCTotales") or {}) if str(oc) not in {str(o) for o in ocs}]
            alertas.extend(_verificar_con_sap(lineas, facturas, ocs, id_empresa, stod, otras_ocs))

            # Correos del proveedor (para enviarle la contraseña en la Fase 3)
            if codigo_proveedor:
                correos = stod.correos_proveedor(codigo_proveedor, nit, id_empresa)
                encabezado["correos_proveedor"] = len(correos)
                if not correos:
                    alerta("info", "El proveedor no tiene correo registrado en STOD: la contraseña se enviará a quien "
                                   "mandó el correo.", "correo")
    except Exception as e:
        log.error(f"No se pudo consultar STOD para la contraseña propuesta: {e}")
        alerta("revisar", f"No se pudo consultar STOD ({str(e)[:120]}); validaciones incompletas.", "stod")

    return {
        "generada": datetime.now().isoformat(timespec="seconds"),
        "estado": _estado(alertas),
        "encabezado": encabezado,
        "lineas": lineas,
        "total": round(sum(l["total"] for l in lineas), 2),
        "alertas": alertas,
    }


def _alertas_de_emparejamiento(facturas, metadata):
    """Factura que no nombra su OC y se emparejó por monto (o con la OC del correo) cuando otra OC del correo tiene el
    mismo total: puede quedar cruzada con la otra OC (#980, #1868). Lo confirma quien valida."""
    totales = {str(oc): t for oc, t in (metadata.get("OCTotales") or {}).items() if t is not None}
    alertas = []
    for f in facturas:
        if f.get("vinculo") not in ("monto", "global"):
            continue
        monto = _monto(f.get("total"))
        gemelas = sorted(oc for oc, t in totales.items()
                         if oc != str(f.get("orden_compra")) and abs(float(t) - monto) <= 0.05)
        if gemelas:
            alertas.append({"nivel": "revisar", "tipo": "vinculo", "referencia": f.get("referencia"),
                            "mensaje": f"La factura {f.get('referencia')} no indica su OC y se asignó a la OC "
                                       f"{f.get('orden_compra')} por su monto, pero la OC {', '.join(gemelas)} tiene el mismo "
                                       "total. Confirme que cada factura quedó con su OC."})
    return alertas


def _verificar_con_sap(lineas, facturas, ocs, id_empresa, stod, otras_ocs=()):
    """Compara cada factura con las que Cuentas por pagar ya registró en SAP (solo SELECT):
      - en su OC, mismo número y mismo monto: el número queda verificado ("SAP");
      - en OTRA OC de esta contraseña, mismo número y monto: la factura quedó cruzada (#980, #1009); se pasa a la OC
        que dice SAP y se pide confirmarlo. Si esa OC es de otra contraseña del mismo correo, solo se avisa;
      - en su OC hay una factura por el mismo monto con OTRO número: probable número mal leído (o SAP registró otro
        documento, #398/#5836): se revisa antes de generar;
      - sin factura en SAP: no dice nada (lo normal es que la contraseña se haga antes del registro).
    Después, la factura que no se pudo verificar y cuya hoja no trae un Número de Autorización FEL legible se marca
    para que se confirme su número en el documento."""
    alertas = []
    try:
        en_sap = stod.facturas_sap_de_ocs(list(ocs) + list(otras_ocs), id_empresa)
    except Exception as e:
        log.warning(f"No se pudieron consultar en SAP las facturas de las OC: {e}")
        en_sap = {}
    nuestros = {re.sub(r"\D", "", str(l.get("referencia") or "")).lstrip("0") for l in lineas}
    propias = {str(oc) for oc in ocs}
    for l in lineas:
        if l.get("de_entrega_previa"):
            continue
        numero = re.sub(r"\D", "", str(l.get("referencia") or "")).lstrip("0")
        registradas = en_sap.get(str(l.get("orden_compra")), [])
        mismo_numero = [s for s in registradas if s["numero"] == numero]
        en_otra_oc = [oc for oc, filas in en_sap.items() if oc != str(l.get("orden_compra"))
                      and any(s["numero"] == numero and abs(s["total"] - l["total"]) <= 0.05 for s in filas)]
        if not mismo_numero and len(en_otra_oc) == 1:
            correcta = en_otra_oc[0]
            if correcta in propias:
                alertas.append({"nivel": "revisar", "tipo": "sap", "referencia": l["referencia"],
                                "mensaje": f"La factura {l['referencia']} se había asignado a la OC {l['orden_compra']}, pero en "
                                           f"SAP está registrada en la OC {correcta}: se pasó a la OC {correcta}. Confírmelo."})
                l["orden_compra"] = correcta
                l["verificacion"] = "FEL y SAP" if l.get("verificacion") == "FEL" else "SAP"
            else:
                alertas.append({"nivel": "revisar", "tipo": "sap", "referencia": l["referencia"],
                                "mensaje": f"La factura {l['referencia']} quedó con la OC {l['orden_compra']}, pero en SAP está "
                                           f"registrada en la OC {correcta}, que va en otra contraseña de este correo. "
                                           "Revise qué factura corresponde a cada OC."})
            continue
        if any(abs(s["total"] - l["total"]) <= 0.05 for s in mismo_numero):
            l["verificacion"] = "FEL y SAP" if l.get("verificacion") == "FEL" else "SAP"
        elif mismo_numero:
            alertas.append({"nivel": "revisar", "tipo": "sap", "referencia": l["referencia"],
                            "mensaje": f"En SAP la factura {l['referencia']} de la OC {l['orden_compra']} está registrada por "
                                       f"{mismo_numero[0]['total']:,.2f}, no por {l['total']:,.2f}. Confirme el monto."})
        else:
            otra = next((s for s in registradas if abs(s["total"] - l["total"]) <= 0.05 and s["numero"]
                         and s["numero"] not in nuestros), None)
            if otra:
                alertas.append({"nivel": "revisar", "tipo": "sap", "referencia": l["referencia"],
                                "mensaje": f"En SAP la factura de la OC {l['orden_compra']} por {l['total']:,.2f} está "
                                           f"registrada con el número {otra['texto']}, no {l['referencia']}. Confirme el "
                                           "número en el documento."})
    legibles = {f.get("referencia"): f.get("autorizacion_legible", True) for f in facturas}
    for l in lineas:
        if not l.get("de_entrega_previa") and not l.get("verificacion") and legibles.get(l["referencia"]) is False:
            alertas.append({"nivel": "revisar", "tipo": "fel", "referencia": l["referencia"],
                            "mensaje": f"La factura {l['referencia']} no muestra un Número de Autorización FEL legible, así "
                                       "que su número no se pudo comprobar. Confírmelo en el documento."})
    return alertas


def _validar_en_stod(lineas, ocs, nit, id_empresa, stod):
    """Facturas con contraseña vigente y OCs con anticipo en SAP (solo SELECT)."""
    alertas = []
    refs = {l["referencia"] for l in lineas if l.get("referencia")} | {l["referencia_stod"] for l in lineas if l.get("referencia_stod")}
    for fila in stod.contrasenas_de_facturas(list(refs)):
        contrasena = f"{fila['Serie']}-{fila['Numero']}" if fila.get("Serie") else f"ID {fila['Contrasena']}"
        linea = next((l for l in lineas if fila["Referencia"] in (l.get("referencia"), l.get("referencia_stod"))
                      or str(fila["Referencia"]).endswith("-" + str(l.get("referencia")))), None)
        ref = linea["referencia"] if linea else fila["Referencia"]
        if _nit(fila.get("Proveedor")) == _nit(nit):
            alertas.append({"nivel": "bloqueo", "tipo": "duplicado", "referencia": ref,
                            "mensaje": f"La factura {fila['Referencia']} ya tiene la contraseña {contrasena} (vigente)."})
        elif not reglas.es_otra_factura(fila, linea):
            alertas.append({"nivel": "revisar", "tipo": "duplicado", "referencia": ref,
                            "mensaje": f"La factura {fila['Referencia']} aparece en la contraseña {contrasena} de otro "
                                       f"proveedor (NIT {fila.get('Proveedor')}); confirme que no es la misma."})
    anticipos = stod.anticipos_de_ocs(ocs, id_empresa)
    for oc in ocs:
        for pago in anticipos.get(str(oc), []):
            alertas.append({"nivel": "bloqueo", "tipo": "anticipo", "referencia": None,
                            "mensaje": f"La OC {oc} ya tiene un anticipo en SAP (DocNum {pago['DocNum']}, total {pago['DocTotal']})."})
    return alertas
