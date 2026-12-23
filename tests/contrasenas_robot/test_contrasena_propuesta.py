"""Contraseña propuesta (contrasena_service): alertas, estado, correcciones al validar y parámetros de P1/P2."""
import pytest

from app.modulos.contrasenas import consulta, reglas
from app.modulos.contrasenas.robot import propuesta as cs


def factura(referencia="123456", total="1,120.00", oc="42017333", **extra):
    return {"referencia": referencia, "serie": "ABCD1234", "total": total, "orden_compra": oc, "moneda": "Q",
            "nit_emisor": "COINCIDE", **extra}


def armar(stod, facturas=None, ocs=("42017333",), autorizador="JUAN PEREZ - COMPRAS", previas=None, **comprobante):
    registro = {"estado": "Aceptada", "ocs": list(ocs), "facturas": facturas or [factura()], "autorizador": autorizador}
    metadata = {"Empresa": "CANELLA, S.A.", "NIT": "5596357-9"}
    datos = {"nit": "5596357-9", "nombre": "DISTRIBUIDORA EJEMPLO, S.A.", "codigo_proveedor": "P000123",
             "fecha_cheque": "2026-12-11", "condiciones_pago": 30, "forma_pago": "BI-TRANSF-GTQ", **comprobante}
    return cs.armar_contrasena_propuesta(registro, metadata, datos, stod, lineas_previas=previas)


def tipos(propuesta, nivel=None):
    return [a["tipo"] for a in propuesta["alertas"] if nivel is None or a["nivel"] == nivel]


class TestEstado:
    @pytest.mark.parametrize("niveles, estado", [
        ([], "LISTA"), (["info"], "LISTA"), (["revisada"], "LISTA"), (["revisar"], "REVISAR"),
        (["revisar", "gerente"], "ASIGNAR_GERENTE"), (["gerente", "bloqueo", "revisar"], "BLOQUEADA"),
    ])
    def test_prioridad(self, niveles, estado):
        assert cs._estado([{"nivel": n} for n in niveles]) == estado

    def test_bloqueo_de_autorizador_antiguo_cuenta_como_gerente(self):
        assert cs._nivel({"tipo": "autorizador", "nivel": "bloqueo"}) == "gerente"

    def test_nombre_del_proveedor_en_la_factura(self):
        assert cs._nombre_en_factura("DISTRIBUIDORA EJEMPLO, S.A.", "...DISTRIBUIDORAEJEMPLO SOCIEDAD ANONIMA...")
        assert not cs._nombre_en_factura("DISTRIBUIDORA EJEMPLO, S.A.", "OTRO PROVEEDOR")
        assert not cs._nombre_en_factura("ABC, S.A.", "ABC")   # nombre muy corto: no confirma


class TestArmarPropuesta:
    def test_propuesta_lista(self, stod_falso):
        p = armar(stod_falso())
        assert p["estado"] == "LISTA"
        assert p["encabezado"]["id_empresa"] == 1
        assert p["encabezado"]["autorizador_codigo"] == 15
        assert p["encabezado"]["moneda"] == "Q"
        assert p["total"] == 1120.0
        assert p["lineas"][0]["referencia_stod"] == "123456"

    def test_rechazada_no_tiene_propuesta(self, stod_falso):
        assert cs.armar_contrasena_propuesta({"estado": "Rechazada"}, {}, {}, stod_falso()) is None

    def test_proveedor_no_validado_bloquea(self, stod_falso):
        p = armar(stod_falso(), codigo_proveedor=None)
        assert p["estado"] == "BLOQUEADA" and "proveedor" in tipos(p, "bloqueo")

    def test_monedas_distintas_bloquean(self, stod_falso):
        p = armar(stod_falso(), facturas=[factura("1", moneda="Q"), factura("2", moneda="$")])
        assert "moneda" in tipos(p, "bloqueo")

    def test_sin_moneda_asume_quetzales(self, stod_falso):
        p = armar(stod_falso(), facturas=[factura(moneda=None)])
        assert p["encabezado"]["moneda"] == "Q" and "moneda" in tipos(p, "info") and p["estado"] == "LISTA"

    def test_oc_no_numerica(self, stod_falso):
        assert "oc" in tipos(armar(stod_falso(), ocs=["OC-12A"]), "revisar")

    def _con_apartadas(self, stod, apartadas):
        registro = {"estado": "Aceptada", "ocs": ["42017333"], "facturas": [factura()], "autorizador": "JUAN PEREZ - COMPRAS"}
        metadata = {"Empresa": "CANELLA, S.A.", "NIT": "5596357-9", "FacturasApartadasPorOC": apartadas}
        datos = {"nit": "5596357-9", "nombre": "DISTRIBUIDORA EJEMPLO, S.A.", "codigo_proveedor": "P000123",
                 "fecha_cheque": "2026-12-11", "condiciones_pago": 30, "forma_pago": "BI-TRANSF-GTQ"}
        return cs.armar_contrasena_propuesta(registro, metadata, datos, stod)

    def test_facturas_apartadas_de_su_oc_la_dejan_para_revisar(self, stod_falso):
        # #8010: no se crea sola; quien valida confirma que la contraseña lleva la factura correcta
        p = self._con_apartadas(stod_falso(), {"42017333": ["2354334965", "2388675354"]})
        alerta = next(a for a in p["alertas"] if a["tipo"] == "apartadas")
        assert alerta["nivel"] == "revisar" and p["estado"] == "REVISAR"
        assert "2354334965, 2388675354" in alerta["mensaje"] and "42017333" in alerta["mensaje"]

    def test_facturas_apartadas_de_otra_oc_no_alertan(self, stod_falso):
        p = self._con_apartadas(stod_falso(), {"42017999": ["2354334965"]})
        assert "apartadas" not in tipos(p) and p["estado"] == "LISTA"

    def test_sin_fecha_de_cheque(self, stod_falso):
        assert "fecha_cheque" in tipos(armar(stod_falso(), fecha_cheque=None), "revisar")

    def test_factura_ya_en_contrasena_vigente_del_mismo_proveedor(self, stod_falso):
        dup = [{"Contrasena": 1, "Serie": "A", "Numero": 87798, "Proveedor": "5596357-9", "Referencia": "123456"}]
        p = armar(stod_falso(duplicados=dup))
        assert p["estado"] == "BLOQUEADA" and "A-87798" in p["alertas"][0]["mensaje"]

    def test_factura_en_contrasena_de_otro_proveedor_solo_se_revisa(self, stod_falso):
        dup = [{"Contrasena": 1, "Serie": "A", "Numero": 1, "Proveedor": "1111111-1", "Referencia": "123456"}]
        assert armar(stod_falso(duplicados=dup))["estado"] == "REVISAR"

    def test_oc_con_anticipo_bloquea(self, stod_falso):
        p = armar(stod_falso(anticipos={"42017333": [{"DocNum": 9, "DocTotal": 100}]}))
        assert "anticipo" in tipos(p, "bloqueo")

    def test_referencia_serie_numero(self, stod_falso):
        p = armar(stod_falso(formato="SERIE-NUMERO"))
        assert p["lineas"][0]["referencia_stod"] == "ABCD1234-123456"

    def test_serie_numero_sin_serie_se_revisa(self, stod_falso):
        p = armar(stod_falso(formato="SERIE-NUMERO"), facturas=[factura(serie=None)])
        assert "serie" in tipos(p, "revisar")

    def test_serie_dudosa_se_revisa_si_la_empresa_graba_serie_numero(self, stod_falso):
        p = armar(stod_falso(formato="SERIE-NUMERO"), facturas=[factura(serie="EFC7BOFG", serie_dudosa=True)])
        assert "serie" in tipos(p, "revisar")

    def test_serie_dudosa_no_importa_si_la_empresa_graba_solo_el_numero(self, stod_falso):
        # MG Rental 01/12/2026: Canella graba solo el número; la serie no llega a STOD, no se alerta
        p = armar(stod_falso(formato="NUMERO"), facturas=[factura(serie="1A296675", serie_dudosa=True)])
        assert "serie" not in tipos(p)

    def test_serie_confiable_sin_alerta(self, stod_falso):
        assert "serie" not in tipos(armar(stod_falso(), facturas=[factura(serie_dudosa=False)]))

    def test_numero_distinto_al_de_la_autorizacion_se_revisa(self, stod_falso):
        p = armar(stod_falso(), facturas=[factura(referencia="410207805", numero_autorizacion=3618065641)])
        assert "referencia" in tipos(p, "revisar")
        assert any("3618065641" in a["mensaje"] for a in p["alertas"])

    def test_nit_ilegible_confirmado_por_el_nombre(self, stod_falso):
        f = factura(nit_emisor="ILEGIBLE", texto="DISTRIBUIDORA EJEMPLO, S.A. Factura 123456")
        assert "nit" not in tipos(armar(stod_falso(), facturas=[f]))

    def test_nit_ilegible_sin_nombre_se_revisa(self, stod_falso):
        f = factura(nit_emisor="ILEGIBLE", nit_emisor_leido="1234", texto="Factura 123456")
        assert "nit" in tipos(armar(stod_falso(), facturas=[f]), "revisar")

    def test_factura_de_tercero_se_revisa(self, stod_falso):
        p = armar(stod_falso(), facturas=[factura(nit_emisor="TERCERO", nit_emisor_leido="777")])
        assert "tercero" in tipos(p, "revisar")

    @pytest.mark.parametrize("otro, texto", [
        ({"nit": "57487-2", "empresa_stod": "INVERCA", "nombre": "Inverca, S.A."},
         "está a nombre de Inverca, S.A. (NIT 57487-2), no de Canella. Si corresponde, su contraseña se hace en la "
         "empresa INVERCA de STOD."),
        ({"nit": "4651658-1", "empresa_stod": None, "nombre": None}, "está a nombre del NIT 4651658-1"),
        ({"nit": None, "empresa_stod": None, "nombre": None}, "no aparece Canella, S.A. ni su NIT 32561-9"),
    ])
    def test_factura_a_nombre_de_otro_no_se_crea_sola(self, stod_falso, otro, texto):
        p = armar(stod_falso(), facturas=[factura(receptor_otro=otro)])
        [alerta] = [a for a in p["alertas"] if a["tipo"] == "receptor"]
        assert alerta["nivel"] == "revisar" and alerta["referencia"] == "123456" and p["estado"] == "REVISAR"
        assert alerta["mensaje"].startswith("Factura a nombre de otro:") and texto in alerta["mensaje"]

    def test_nota_del_proveedor_segun_sap(self, stod_falso):
        p = armar(stod_falso(), nota_proveedor={"nivel": "info", "mensaje": "Proveedor tomado de SAP"})
        assert "proveedor_sap" in tipos(p, "info") and p["estado"] == "LISTA"

    def test_lineas_de_entregas_previas_van_primero(self, stod_falso):
        previa = {"referencia": "999", "referencia_stod": "999", "total": 50.0, "orden_compra": "42017333"}
        p = armar(stod_falso(), previas=[previa])
        assert [l["referencia"] for l in p["lineas"]] == ["999", "123456"]
        assert p["lineas"][0]["de_entrega_previa"] and p["total"] == 1170.0
        assert "parcial" in tipos(p, "info")

    def test_proveedor_sin_correo(self, stod_falso):
        p = armar(stod_falso(correos=[]))
        assert "correo" in tipos(p, "info")
        assert any("se enviará a quien mandó el correo" in a["mensaje"] for a in p["alertas"])

    def test_empresa_no_reconocida(self, stod_falso):
        assert "empresa" in tipos(armar(stod_falso(empresa=False)), "bloqueo")

    def test_falla_de_stod_no_rompe_la_propuesta(self, stod_falso):
        class StodCaido(stod_falso):
            def empresa_stod(self, nombre):
                raise ConnectionError("sin red")
        p = armar(StodCaido())
        assert p["estado"] == "REVISAR" and "stod" in tipos(p, "revisar")


class TestAutorizador:
    def test_sin_gerente_en_panel_ni_en_stod(self, bd, stod_falso):
        p = armar(stod_falso(), autorizador="COMPRAS - PEDRO SOLIS")
        assert p["estado"] == "ASIGNAR_GERENTE"
        assert p["encabezado"]["realizado_por"] == "COMPRAS - PEDRO SOLIS"

    def test_gerente_del_panel_inactivo_en_stod(self, bd, stod_falso):
        from app.modulos.contrasenas.models import Autorizador as AuthorizerMap
        bd.session.add(AuthorizerMap(persona="Pedro Solis", gerente="GERENTE RETIRADO - VENTAS"))
        bd.session.commit()
        p = armar(stod_falso(), autorizador="GERENTE RETIRADO - VENTAS")
        assert p["estado"] == "ASIGNAR_GERENTE" and "no existe o no está activo" in p["alertas"][0]["mensaje"]

    @pytest.mark.parametrize("veces, nivel", [(9, "info"), (5, "revisar")])
    def test_sugerido_por_historial(self, bd, stod_falso, veces, nivel):
        sugerido = {"codigo": 22, "nombre": "ANA LOPEZ - REPUESTOS", "fuente": "historial", "realizador": "PEDRO",
                    "veces": veces, "total": 10}
        p = armar(stod_falso(sugerido=sugerido), autorizador="PEDRO SOLIS")
        assert p["encabezado"]["autorizador_codigo"] == 22
        assert [a["nivel"] for a in p["alertas"] if a["tipo"] == "autorizador"] == [nivel]

    @pytest.mark.parametrize("veces, cuantas", [(10, "sus 10"), (9, "9 de sus 10")])
    def test_texto_del_gerente_sugerido_por_historial(self, bd, stod_falso, veces, cuantas):
        sugerido = {"codigo": 22, "nombre": "ANA LOPEZ - REPUESTOS", "fuente": "historial", "realizador": "PEDRO",
                    "veces": veces, "total": 10}
        p = armar(stod_falso(sugerido=sugerido), autorizador="PEDRO SOLIS")
        assert [a["mensaje"] for a in p["alertas"] if a["tipo"] == "autorizador"] == [
            f"Gerente sugerido: PEDRO no está en el panel de Autorizadores; {cuantas} contraseñas anteriores "
            "fueron a ANA LOPEZ - REPUESTOS."]

    def test_sugerido_por_unidad_se_revisa(self, bd, stod_falso):
        sugerido = {"codigo": 22, "nombre": "ANA LOPEZ - REPUESTOS", "fuente": "unidad", "realizador": "PEDRO",
                    "departamento": "BO-Repuestos", "unidad": "REPUESTOS"}
        assert armar(stod_falso(sugerido=sugerido), autorizador="PEDRO SOLIS")["estado"] == "REVISAR"


class TestCorrecciones:
    def propuesta(self, stod):
        return armar(stod, facturas=[factura("1", "100.00"), factura("2", "200.00")], autorizador="NADIE")

    def test_elegir_autorizador_valido(self, bd, stod_falso):
        p, errores = consulta.aplicar_correcciones(self.propuesta(stod_falso()), {"autorizador_codigo": "22"}, stod_falso())
        assert not errores and p["encabezado"]["autorizador_codigo"] == 22 and p["estado"] == "LISTA"

    def test_autorizador_que_no_esta_en_stod(self, bd, stod_falso):
        _, errores = consulta.aplicar_correcciones(self.propuesta(stod_falso()), {"autorizador_codigo": "999"}, stod_falso())
        assert errores

    def test_fecha_de_cheque_invalida(self, stod_falso):
        _, errores = consulta.aplicar_correcciones(armar(stod_falso()), {"fecha_cheque": "31/12/2026"}, stod_falso())
        assert errores == ["La fecha de cheque no es válida."]

    def test_fecha_de_cheque_valida_quita_la_alerta(self, stod_falso):
        p, _ = consulta.aplicar_correcciones(armar(stod_falso(), fecha_cheque=None), {"fecha_cheque": "2026-12-18"}, stod_falso())
        assert p["encabezado"]["fecha_cheque"] == "2026-12-18" and p["estado"] == "LISTA"

    def test_quitar_una_linea_recalcula_el_total(self, bd, stod_falso):
        p, errores = consulta.aplicar_correcciones(self.propuesta(stod_falso()), {"lineas_quitadas": ["1"]}, stod_falso())
        assert not errores and p["total"] == 200.0 and [l["referencia"] for l in p["lineas"]] == ["2"]

    def test_no_se_pueden_quitar_todas(self, bd, stod_falso):
        _, errores = consulta.aplicar_correcciones(self.propuesta(stod_falso()), {"lineas_quitadas": ["1", "2"]}, stod_falso())
        assert "al menos una factura" in errores[0]

    def test_revisado_marca_las_alertas_como_revisadas(self, stod_falso):
        original = armar(stod_falso(), ocs=["OC-X"])
        p, _ = consulta.aplicar_correcciones(original, {"revisado": True}, stod_falso())
        assert original["estado"] == "REVISAR" and p["estado"] == "LISTA"
        assert original["alertas"][0]["nivel"] == "revisar"   # no modifica la propuesta original


class TestRevalidarYParametros:
    def test_revalidar_detecta_duplicado_nuevo(self, stod_falso):
        p = armar(stod_falso())
        dup = [{"Contrasena": 5, "Serie": "A", "Numero": 1, "Proveedor": "5596357-9", "Referencia": "123456"}]
        assert consulta.revalidar_en_stod(p, stod_falso(duplicados=dup))["estado"] == "BLOQUEADA"

    def test_revalidar_quita_duplicado_que_ya_no_existe(self, stod_falso):
        dup = [{"Contrasena": 5, "Serie": "A", "Numero": 1, "Proveedor": "5596357-9", "Referencia": "123456"}]
        p = armar(stod_falso(duplicados=dup))
        assert consulta.revalidar_en_stod(p, stod_falso())["estado"] == "LISTA"

    # #7391 (Rosmo): la 2977579024 por 1,120.00 coincidía en número con la de A-58522, de 2022, de otro NIT y otro monto
    OTRO_NIT = {"Contrasena": 39168, "Serie": "A", "Numero": 58522, "Proveedor": "8615538-5", "Referencia": "123456"}

    def test_otro_proveedor_con_otro_monto_no_es_la_misma_factura(self, stod_falso):
        dup = [{**self.OTRO_NIT, "Total": 17973.42}]
        p = armar(stod_falso(duplicados=dup))
        assert p["estado"] == "LISTA" and "duplicado" not in tipos(p)
        assert consulta.revalidar_en_stod(p, stod_falso(duplicados=dup))["estado"] == "LISTA"

    @pytest.mark.parametrize("total", [1120.0, 1120.04, None])
    def test_otro_proveedor_con_el_mismo_monto_o_sin_monto_se_revisa(self, stod_falso, total):
        dup = [{**self.OTRO_NIT, "Total": total}]
        p = armar(stod_falso(duplicados=dup))
        assert p["estado"] == "REVISAR" and tipos(p, "revisar") == ["duplicado"]
        assert consulta.revalidar_en_stod(p, stod_falso(duplicados=dup))["estado"] == "REVISAR"

    def test_el_mismo_proveedor_bloquea_aunque_el_monto_sea_otro(self, stod_falso):
        dup = [{"Contrasena": 5, "Serie": "A", "Numero": 1, "Proveedor": "5596357-9", "Referencia": "123456", "Total": 1.0}]
        assert armar(stod_falso(duplicados=dup))["estado"] == "BLOQUEADA"

    def test_parametros_de_p1_y_p2(self, stod_falso):
        p = armar(stod_falso(), facturas=[factura("1", "100.00"), factura("2", "50.00", oc="OC-X")], ocs=["42017333"])
        params = reglas.parametros_stod(p, "ROBOT_STOD")
        assert params["p1"] == {"@IdEmpresa": 1, "@Autorizador": 15, "@Proveedor": "5596357-9",
                                "@Nombre": "DISTRIBUIDORA EJEMPLO, S.A.", "@UsuarioP": "ROBOT_STOD",
                                "@FechaEntregaCheque": "2026-12-11", "@usuario": "ROBOT_STOD", "@Moneda": "Q"}
        assert [(l["@Referencia"], l["@Total"], l["@OrdenCompra"]) for l in params["p2"]] == [("1", 100.0, 42017333),
                                                                                             ("2", 50.0, 0)]


class TestTipoEmision:
    """Minuta 27/11/2026: solo CONTADO y 8 días se revisan a mano; las demás se crean automáticamente."""

    def propuesta(self, condiciones, estado="LISTA", ocs=("42017333",)):
        return {"estado": estado, "encabezado": {"condiciones_ocs": [list(c) for c in condiciones],
                                                 "cuentas_ocs": [[oc, ["1"]] for oc in ocs]},
                "lineas": [{"orden_compra": oc, "referencia": f"F{oc}", "verificacion": "FEL"} for oc in ocs]}

    @pytest.mark.parametrize("condicion, tipo", [
        ("CONTADO", "MANUAL"), ("8 días", "MANUAL"), ("8 dias", "MANUAL"),
        ("30 dias", "AUTOMATICA"), ("15 días", "AUTOMATICA"), ("30 DÍAS", "AUTOMATICA"), ("3 días", "AUTOMATICA"),
        ("tramite de cheque", "AUTOMATICA"), ("ANTICIPO CONTADO", "AUTOMATICA"),
    ])
    def test_segun_condicion_de_pago_de_sap(self, condicion, tipo):
        assert reglas.tipo_emision(self.propuesta([("42017333", condicion)]))[0] == tipo

    def test_una_oc_de_contado_hace_manual_toda_la_contrasena(self):
        p = self.propuesta([("1", "30 dias"), ("2", "CONTADO")], ocs=("1", "2"))
        assert reglas.tipo_emision(p) == ("MANUAL", "Condición de pago OC 2: CONTADO.")

    def test_con_alertas_es_manual(self):
        assert reglas.tipo_emision(self.propuesta([("42017333", "30 dias")], estado="REVISAR")) == \
            ("MANUAL", "Tiene alertas por revisar.")

    def test_estado_con_las_correcciones_de_quien_valida(self):
        p = self.propuesta([("42017333", "30 dias")], estado="REVISAR")
        assert reglas.tipo_emision(p, estado="LISTA")[0] == "AUTOMATICA"

    def test_oc_sin_condicion_en_sap_es_manual(self):
        p = self.propuesta([("1", "30 dias")], ocs=("1", "2"))
        assert reglas.tipo_emision(p) == ("MANUAL", "No se encontró en SAP la condición de pago de la OC 2.")

    @pytest.mark.parametrize("verificacion, tipo", [("FEL", "AUTOMATICA"), ("SAP", "AUTOMATICA"),
                                                    ("FEL y SAP", "AUTOMATICA"), (None, "MANUAL")])
    def test_solo_con_todos_los_numeros_comprobados(self, verificacion, tipo):
        p = self.propuesta([("1", "30 dias"), ("2", "30 dias")], ocs=("1", "2"))
        p["lineas"][1]["verificacion"] = verificacion
        assert reglas.tipo_emision(p)[0] == tipo
        if tipo == "MANUAL":
            assert "F2" in reglas.tipo_emision(p)[1]

    def test_propuesta_anterior_a_la_verificacion_pide_recalcular(self):
        """Propuestas armadas antes del 01/12/2026 no traen la verificación: no es que el número esté mal."""
        p = self.propuesta([("1", "30 dias")], ocs=("1",))
        p["lineas"][0].pop("verificacion")
        tipo, motivo = reglas.tipo_emision(p)
        assert tipo == "MANUAL" and "Recalcular" in motivo and "antes" in motivo

    def test_factura_de_entrega_anterior_no_se_exige(self):
        p = self.propuesta([("1", "30 dias")], ocs=("1",))
        p["lineas"].append({"orden_compra": "1", "referencia": "VIEJA", "de_entrega_previa": True})
        assert reglas.tipo_emision(p)[0] == "AUTOMATICA"

    def test_proveedor_sin_correo_en_stod_tambien_se_emite_sola(self):
        """Tesorería, 17/12/2026: sin correo en STOD la contraseña va a quien mandó el correo, así que le llega a alguien
        y puede crearse sola (desde el 15/12/2026 quedaba para Aceptar)."""
        p = self.propuesta([("42017333", "30 dias")])
        p["encabezado"]["correos_proveedor"] = 0
        assert reglas.tipo_emision(p)[0] == "AUTOMATICA"

    @pytest.mark.parametrize("correos", [1, 2, None])
    def test_con_correo_o_sin_consultarlo_no_cambia(self, correos):
        p = self.propuesta([("42017333", "30 dias")])
        p["encabezado"]["correos_proveedor"] = correos
        assert reglas.tipo_emision(p)[0] == "AUTOMATICA"

    def test_propuesta_anterior_no_se_marca(self):
        assert reglas.tipo_emision({"estado": "LISTA", "encabezado": {}, "lineas": []})[0] is None

    def test_la_propuesta_guarda_las_condiciones(self, stod_falso):
        p = armar(stod_falso())
        assert p["encabezado"]["condiciones_ocs"] == [] and reglas.tipo_emision(p)[0] == "MANUAL"


class TestNumeroImposible:
    """Números que no pueden ser de una factura: bloquean el Aceptar (errores de oct-nov 2026 en STOD de pruebas)."""
    FEL = "Número de Autorización: 6F6893B3-FEDD-43E5-A1E6-950AF0E7761F"

    def test_numero_de_la_oc_bloquea(self, stod_falso):
        # A-87793 / A-87838 / A-87841: se grabó el número de la OC como número de factura
        p = armar(stod_falso(), facturas=[factura("42017333")])
        [a] = [a for a in p["alertas"] if a["tipo"] == "referencia"]
        assert a["nivel"] == "bloqueo" and a["referencia"] == "42017333" and p["estado"] == "BLOQUEADA"

    def test_numero_mas_largo_que_fel_bloquea(self, stod_falso):
        # A-87932: "20263431485355" (año pegado al número 3431485355)
        p = armar(stod_falso(), facturas=[factura("20263431485355", texto=self.FEL)])
        assert "referencia" in tipos(p, "bloqueo")

    def test_numero_largo_sin_fel_no_bloquea(self, stod_falso):
        # Un documento sin Número de Autorización FEL puede tener otra numeración
        p = armar(stod_falso(), facturas=[factura("20263431485355", texto="Factura comercial No. 20263431485355")])
        assert "referencia" not in tipos(p, "bloqueo")

    def test_numero_fel_valido_no_bloquea(self, stod_falso):
        p = armar(stod_falso(), facturas=[factura("4275913701", texto=self.FEL)])
        assert "referencia" not in tipos(p) and p["estado"] == "LISTA"

    def test_quitar_la_factura_quita_el_bloqueo(self, stod_falso):
        p = armar(stod_falso(), facturas=[factura("42017333"), factura("4275913701", total="100.00")])
        corregida, errores = consulta.aplicar_correcciones(p, {"lineas_quitadas": ["42017333"]}, stod_falso())
        assert not errores and corregida["estado"] == "LISTA" and len(corregida["lineas"]) == 1


def test_la_factura_con_boletas_avisa_de_donde_sale_su_monto(stod_falso):
    boletas = [{"numero": "1", "monto": 300.0, "codigo": "SAT-2311"}, {"numero": "2", "monto": 60.0, "codigo": "SAT-8028"},
               {"numero": "3", "monto": 300.0, "codigo": "SAT-2311"}]
    p = armar(stod_falso(), facturas=[factura("3125692496", "3,360.00", total_factura="2,700.00", boletas_monto=660.0,
                                              boletas=boletas)])
    [a] = [a for a in p["alertas"] if a["tipo"] == "boletas"]
    assert a["nivel"] == "info" and p["total"] == 3360.0
    assert "2,700.00 de la factura más 660.00 de 3 boletas Declaraguate (2 SAT-2311, 1 SAT-8028)" in a["mensaje"]


def test_la_factura_de_la_gestora_avisa_de_los_gastos_sin_factura(stod_falso):
    # Rechazada N.º 86 del 18/12/2026: honorarios Q12,096.00 + gastos de la liquidación Q10,852.14 = OC Q22,948.14
    p = armar(stod_falso(), facturas=[factura("1883652243", "22,948.14", total_factura="12,096.00",
                                              gastos_liquidacion=10852.14)])
    [a] = [a for a in p["alertas"] if a["tipo"] == "gastos_liquidacion"]
    assert a["nivel"] == "info" and p["total"] == 22948.14
    assert "12,096.00 de la factura más 10,852.14 de gastos de la liquidación" in a["mensaje"]
