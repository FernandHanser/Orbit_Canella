"""Reglas del proceso de cada correo (email_service): proveedor, fecha de cheque, agrupación, estados y archivos."""
import os
from datetime import datetime, timedelta
from decimal import Decimal

import pytest

from dataclasses import replace

from app.modulos.contrasenas import reglas
from app.modulos.contrasenas.models import FacturaAcumulada as FacturaBacklog
from app.modulos.contrasenas.models import ProveedorTercero, Solicitud
from app.modulos.contrasenas.robot import avisos
from app.modulos.contrasenas.robot import correo as es
from app.modulos.contrasenas.robot.conciliador import ResultadoConciliacion


def _avisos(monkeypatch, **cambios):
    monkeypatch.setattr(es, "_avisos", replace(es._avisos, **cambios))


class TestDatosDelProveedor:
    def completar(self, stod, metadata=None, fecha=datetime(2026, 11, 9)):
        datos = {}
        es._datos_del_proveedor(metadata or {"NIT": "5596357-9", "Empresa": "CANELLA, S.A."}, datos, stod, fecha)
        return datos

    def test_datos_y_fecha_de_cheque_el_viernes_siguiente(self, stod_falso):
        datos = self.completar(stod_falso())
        assert datos["nombre"] == "DISTRIBUIDORA EJEMPLO, S.A." and datos["codigo_proveedor"] == "P000123"
        assert datos["forma_pago"] == "BI-TRANSF-GTQ" and datos["condiciones_pago"] == 30
        # 9/11/2026 + 30 días = miércoles 9/12/2026 -> viernes 11/12/2026
        assert datos["fecha_cheque"] == "2026-12-11"

    @pytest.mark.parametrize("dia", range(7))
    def test_la_fecha_de_cheque_siempre_cae_en_viernes(self, stod_falso, dia):
        fecha = datetime(2026, 11, 9, 12) + timedelta(days=dia)   # mediodía UTC = mismo día en Guatemala
        cheque = datetime.strptime(self.completar(stod_falso(), fecha=fecha)["fecha_cheque"], "%Y-%m-%d")
        base = fecha.replace(hour=0) + timedelta(days=30)
        assert cheque.weekday() == 4 and timedelta(0) <= cheque - base < timedelta(days=7)

    def test_cuenta_desde_la_fecha_de_guatemala(self, stod_falso):
        # Recibido el jueves 19/11 a las 22:20 en Guatemala = viernes 20/11 04:20 UTC
        datos = self.completar(stod_falso(), fecha=datetime(2026, 11, 20, 4, 20))
        assert datos["fecha_recibido"] == "2026-11-19"

    def test_contado_en_stod_queda_como_origen_stod(self, stod_falso):
        condiciones = {"exito": True, "dias_credito": "CONTADO", "forma_pago": "BI-TRANSF-GTQ", "moneda": "GTQ"}
        datos = self.completar(stod_falso(condiciones=condiciones), fecha=datetime(2026, 11, 20, 4, 20))
        assert datos["origen_condiciones"] == "stod" and datos["fecha_cheque"] == "2026-11-20"


    def test_no_usa_condiciones_leidas_por_ocr(self, stod_falso):
        # La fecha sale de STOD (provisional) y luego de la OC en SAP, nunca del OCR
        datos = self.completar(stod_falso(), {"NIT": "5596357-9", "CondicionesPago": "60"})
        assert datos["condiciones_pago"] == 30 and datos["fecha_cheque"] == "2026-12-11"

    @pytest.mark.parametrize("moneda, esperado", [("USD", "Dolares"), ("$", "Quetzales"), ("", "")])
    def test_moneda(self, stod_falso, moneda, esperado):
        condiciones = {"exito": True, "dias_credito": 0, "forma_pago": "", "moneda": moneda}
        assert self.completar(stod_falso(condiciones=condiciones))["moneda"] == esperado

    def test_nit_desconocido_no_consulta(self, stod_falso):
        assert self.completar(stod_falso(), {"NIT": "NIT_DESCONOCIDO"}) == {}

    def test_proveedor_no_encontrado(self, stod_falso):
        assert self.completar(stod_falso(proveedor={"exito": False})) == {}


class TestProveedorSegunSap:
    SAP = {"42017333": {"codigo_proveedor": "P003649", "proveedor": "PROVEEDOR REAL, S.A.", "nit_proveedor": "9383257-5"}}

    def test_nit_mal_leido_se_corrige_con_sap_si_la_factura_lo_confirma(self):
        metadata = {"NIT": "16693949", "DatosSAP": self.SAP}
        facturas = [{"referencia": "1", "texto": "NIT Emisor: 9383257-5 NIT Receptor: 32561-9"}]
        nota = es._proveedor_segun_sap(metadata, facturas)
        assert nota["nivel"] == "info" and metadata["NIT"] == "9383257-5"
        assert facturas[0]["nit_emisor"] == "COINCIDE"

    def test_si_la_factura_no_lo_confirma_se_deja_lo_leido(self):
        metadata = {"NIT": "5596357-9", "DatosSAP": self.SAP}
        nota = es._proveedor_segun_sap(metadata, [{"referencia": "1", "texto": "NIT Emisor: 5596357-9"}])
        assert nota["nivel"] == "revisar" and metadata["NIT"] == "5596357-9"

    def test_mismo_nit_no_genera_nota(self):
        assert es._proveedor_segun_sap({"NIT": "93832575", "DatosSAP": self.SAP}, []) is None

    def test_ocs_de_proveedores_distintos_no_se_corrigen(self):
        sap = dict(self.SAP, **{"1": {"codigo_proveedor": "P1", "proveedor": "OTRO", "nit_proveedor": "1"}})
        assert es._proveedor_segun_sap({"NIT": "5596357-9", "DatosSAP": sap}, []) is None

    def test_sin_datos_de_sap(self):
        assert es._proveedor_segun_sap({"NIT": "5596357-9"}, []) is None


class TestAgruparPorGerente:
    def test_ocs_de_personas_distintas_con_el_mismo_gerente_van_juntas(self):
        metadata = {"AutorizadorPorOC": {"1": "JUAN PEREZ - COMPRAS", "2": "JUAN PEREZ - COMPRAS"},
                    "RealizadoPorOC": {"1": "LAURA", "2": "PEDRO"}}
        assert es._agrupar_por_realizador(metadata, ["1", "2"]) == [["1", "2"]]

    def test_gerentes_distintos_van_separadas(self):
        metadata = {"AutorizadorPorOC": {"1": "JUAN PEREZ - COMPRAS", "2": "ANA LOPEZ - REPUESTOS"}}
        assert es._agrupar_por_realizador(metadata, ["1", "2"]) == [["1"], ["2"]]

    def test_sin_gerente_agrupa_por_persona_tolerando_el_ocr(self):
        metadata = {"RealizadoPorOC": {"1": "REPUESTOS - Nincy Ortiz", "2": "REPUESTOS - Nincy 0rtiz", "3": "Otro"}}
        assert es._agrupar_por_realizador(metadata, ["1", "2", "3"]) == [["1", "2"], ["3"]]

    def test_mismo_gerente_en_quetzales_y_dolares_van_separadas(self):
        # Caso Prolease: OC 34015297 en GTQ y 34015244 en USD del mismo gerente -> dos contraseñas
        metadata = {"AutorizadorPorOC": {"1": "JUAN PEREZ", "2": "JUAN PEREZ", "3": "JUAN PEREZ"},
                    "DatosSAP": {"1": {"moneda": "QTZ"}, "2": {"moneda": "USD"}, "3": {"moneda": "GTQ"}}}
        assert es._agrupar_por_realizador(metadata, ["1", "2", "3"]) == [["1", "3"], ["2"]]

    def test_oc_sin_moneda_en_sap_se_agrupa_con_su_gerente(self):
        metadata = {"AutorizadorPorOC": {"1": "JUAN PEREZ", "2": "JUAN PEREZ"}, "DatosSAP": {"1": {"moneda": "USD"}}}
        assert es._agrupar_por_realizador(metadata, ["1", "2"]) == [["1", "2"]]


def resultado(estado, acumulado=0, pendiente=0, mensaje="msg", **extra):
    return ResultadoConciliacion(estado, Decimal(str(acumulado)), Decimal(str(pendiente)), mensaje, **extra)


class TestArmarRegistro:
    def test_completo(self):
        r = es._armar_registro("1", "COMPLETO_ACEPTADO", resultado("COMPLETO_ACEPTADO"), [], [], "Q")
        assert r["estado"] == "Aceptada" and r["missing_str"] is None

    def test_faltan_documentos(self):
        r = es._armar_registro("1", "FALTAN_DOCUMENTOS", None, [], ["Orden de Compra"], "Q")
        assert r["estado"] == "Rechazada" and r["tipo_notificacion"] == "RECHAZADA" and "Orden de Compra" in r["missing_str"]

    def test_no_cuadra(self):
        r = es._armar_registro("1", "PENDIENTE_COMPLEMENTO", resultado("PENDIENTE_COMPLEMENTO", pendiente=400), [], [], "Q")
        assert r["estado"] == "Rechazada" and "faltan Q400.00" in r["missing_str"]

    def test_sin_total_de_oc_no_se_notifica_al_proveedor(self):
        r = es._armar_registro("1", "SIN_TOTAL_OC", resultado("SIN_TOTAL_OC", mensaje="No se leyó"), [], [], "Q")
        assert r["estado"] == "Rechazada" and r["tipo_notificacion"] is None

    def test_notas_del_ocr_se_agregan(self):
        r = es._armar_registro("1", "COMPLETO_ACEPTADO", resultado("COMPLETO_ACEPTADO"), [{"nota": "Asignada por monto"}], [], "Q")
        assert r["missing_str"] == "Asignada por monto"

    def por_oc(self, *estados):
        return {str(i): {"resultado": resultado(e, acumulado=100), "facturas": [{"referencia": f"F{i}"}]}
                for i, e in enumerate(estados, 1)}

    def test_grupo_aceptado_si_todas_cuadran(self):
        r = es._armar_registro_grupo(["1", "2"], self.por_oc("COMPLETO_ACEPTADO", "COMPLETO_ACEPTADO"), "Q")
        assert r["estado"] == "Aceptada" and r["ocs"] == ["1", "2"] and len(r["facturas"]) == 2

    def test_grupo_rechazado_si_una_no_cuadra(self):
        r = es._armar_registro_grupo(["1", "2"], self.por_oc("COMPLETO_ACEPTADO", "SOBREMONTO"), "Q")
        assert r["estado"] == "Rechazada" and r["estado_final"] == "SOBREMONTO" and "OC 2" in r["missing_str"]


class TestConciliarPorOc:
    def metadata(self, **totales):
        return {"NIT": "5596357-9", "OrdenCompra": "100", "OCTotales": totales or {"100": 1000.0}}

    def test_oc_completa(self, bd):
        fac = [{"referencia": "F1", "total": "1,000.00", "orden_compra": "100", "nit_emisor": "COINCIDE"}]
        assert es._conciliar_por_oc(self.metadata(), fac, "PROV", "Q", simular=True)["100"]["resultado"].estado == "COMPLETO_ACEPTADO"

    def test_factura_de_otro_nit_se_rechaza(self, bd):
        # Tesorería, 21/12/2026: la factura debe ser del NIT del proveedor de la OC; si no, se rechaza y se avisa
        # (N.º 52 del 18/12: OC de Josué Oropin con factura de KRAS, S.A.)
        fac = [{"referencia": "F1", "total": "1000", "orden_compra": "100", "nit_emisor": "NO_COINCIDE",
                "nit_emisor_leido": "9953903-9"}]
        salida = es._conciliar_por_oc(self.metadata(), fac, "PROV", "Q", simular=True)["100"]
        assert salida["resultado"].estado == "NIT_NO_COINCIDE"
        assert "F1" in salida["resultado"].mensaje_alerta and "9953903-9" in salida["resultado"].mensaje_alerta
        assert salida["facturas"][0]["nit_emisor"] == "NO_COINCIDE"

    def test_proveedor_autorizado_a_facturas_de_terceros(self, bd):
        bd.session.add(ProveedorTercero(nit="5596357-9"))
        bd.session.commit()
        fac = [{"referencia": "F1", "total": "1000", "orden_compra": "100", "nit_emisor": "NO_COINCIDE"}]
        salida = es._conciliar_por_oc(self.metadata(), fac, "PROV", "Q", simular=True)["100"]
        assert salida["resultado"].estado == "COMPLETO_ACEPTADO" and salida["facturas"][0]["nit_emisor"] == "TERCERO"
        assert salida["facturas"][0]["tercero_autorizado"] is True

    def test_oc_adjunta_sin_factura(self, bd):
        fac = [{"referencia": "F1", "total": "1000", "orden_compra": "100", "nit_emisor": "COINCIDE"}]
        salida = es._conciliar_por_oc(self.metadata(**{"100": 1000.0, "200": 50.0}), fac, "PROV", "Q", simular=True)
        assert salida["200"]["resultado"].estado == "SIN_FACTURA"

    def test_factura_de_una_oc_sin_total(self, bd):
        fac = [{"referencia": "F1", "total": "1000", "orden_compra": "300", "nit_emisor": "COINCIDE"}]
        metadata = {"NIT": "1", "OrdenCompra": "OC_DESCONOCIDA", "OCTotales": {"100": 1.0, "200": 2.0}}
        assert es._conciliar_por_oc(metadata, fac, "PROV", "Q", simular=True)["300"]["resultado"].estado == "SIN_TOTAL_OC"


class TestOtraEmpresaDelGrupo:
    """Tesorería (ejemplo15, SOLUSERSA): si la OC o la factura dicen Mauto / Mantenimiento Automotriz no se genera."""

    @pytest.mark.parametrize("texto", [
        "SERVICIOS PRESTADOS EN BODEGA (YOHAN DANIEL HERNÁNDEZ TIJAX), MAUTO ZONA 13",
        "pago de servicios prestados de auxiliares en mauto zona 13",
        "DEPARTAMENTO DE EMPRESA: MANTENIMIENTO  AUTOMOTRIZ DIRECCION DE ENTREGA",
        "CO 407BZT FLOTAS, MAUTO OPCION A COMPRA",
    ])
    def test_detecta_mauto(self, texto):
        from app.modulos.contrasenas.robot.ocr import mencion_otra_empresa
        assert mencion_otra_empresa(texto)

    @pytest.mark.parametrize("texto", ["Canella, S.A. Departamento: OPERACIONES AUTOMOTRIZ", "AUTOMOTRIZ MAUTOS", None])
    def test_no_detecta_otras_palabras(self, texto):
        from app.modulos.contrasenas.robot.ocr import mencion_otra_empresa
        assert mencion_otra_empresa(texto) is None

    def test_factura_que_menciona_mauto_rechaza_sin_aviso(self, bd):
        fac = [{"referencia": "714098978", "total": "1,000.00", "orden_compra": "100", "nit_emisor": "COINCIDE",
                "texto": "SERVICIOS PRESTADOS ... MAUTO ZONA 13"}]
        por_oc = es._conciliar_por_oc({"NIT": "705526-9", "OrdenCompra": "100", "OCTotales": {"100": 1000.0}},
                                      fac, "SOLUSERSA", "Q", simular=True)
        assert por_oc["100"]["resultado"].estado == "OTRA_EMPRESA_GRUPO"
        r = es._armar_registro("100", "OTRA_EMPRESA_GRUPO", por_oc["100"]["resultado"], fac, [], "Q")
        assert r["estado"] == "Rechazada" and r["tipo_notificacion"] is None and "MAUTO" in r["missing_str"]
        assert es._avisos_del_registro(dict(r, ocs=["100"]), por_oc, {"NIT": "705526-9"}) == []

    def test_oc_que_menciona_mauto_rechaza_el_grupo(self, bd):
        fac = [{"referencia": "F1", "total": "1000", "orden_compra": "100", "nit_emisor": "COINCIDE"},
               {"referencia": "F2", "total": "50", "orden_compra": "200", "nit_emisor": "COINCIDE"}]
        md = {"NIT": "1", "OrdenCompra": "100", "OCTotales": {"100": 1000.0, "200": 50.0},
              "OtraEmpresaPorOC": {"200": "EN MAUTO ZONA 13"}}
        por_oc = es._conciliar_por_oc(md, fac, "PROV", "Q", simular=True)
        assert por_oc["100"]["resultado"].estado == "COMPLETO_ACEPTADO"
        r = es._armar_registro_grupo(["100", "200"], por_oc, "Q")
        assert r["estado"] == "Rechazada" and r["estado_final"] == "OTRA_EMPRESA_GRUPO" and r["tipo_notificacion"] is None


class TestGestionPropia:
    """Minuta 27/11/2026: Grafipronto, Taller zona 13 y Taller Isuzu Periférico hacen sus propias contraseñas.
    Se reconocen por el centro de beneficio de las líneas de la OC en SAP y se rechazan sin avisar al proveedor."""

    @pytest.mark.parametrize("centros, esperado", [
        (["1301", "1301"], ("GRAFIPRONTO", 1.0)),             # OC 46003188 (foto)
        (["1313"], ("GRAFIPRONTO", 1.0)),
        (["1602"], ("TALLER ZONA 13", 1.0)),                  # Taller Z13 Compras Pintura
        (["1603", ""], ("TALLER ZONA 13", 1.0)),              # Taller Z13 Entra/Sale; línea sin centro
        (["2202"], ("TALLER ISUZU PERIFÉRICO", 1.0)),
        (["1602", "1605"], ("TALLER ZONA 13", 0.5)),          # mezclada con Isuzu Río Hondo
        ({"1602": 300.0, "1604": 100.0}, ("TALLER ZONA 13", 0.75)),
        ({"1153": 990.0, "1301": 10.0}, ("GRAFIPRONTO", 0.01)),   # gasto de Administración repartido
        (["1301", "2202"], ("GRAFIPRONTO / TALLER ISUZU PERIFÉRICO", 1.0)),
        (["1604"], None),                                     # Taller Móvil: lo hace Tesorería
        (["1701"], None),                                     # Yamaha Taller: lo hace Tesorería
        (["1605", "1915"], None),                             # Isuzu Río Hondo / Huehuetenango (serie 1603)
        ([], None),
    ])
    def test_area_por_centro_de_beneficio(self, centros, esperado):
        from app.modulos.contrasenas.robot.ocr import area_gestion_propia
        assert area_gestion_propia(centros) == esperado

    @pytest.mark.parametrize("texto, esperado", [
        ("Numero de Identificacion:1301- Departamento: GRAFIPRONTO OC realizada por: GRAFIPRONTO - Asistente", "GRAFIPRONTO"),
        ("Bodega Grafi Pronto I (20 Calle)", "GRAFIPRONTO"),
        ("Bodega: Taller Z13 Compras Pintura", "TALLER ZONA 13"),
        ("TALLER ZONA 13 ENTRA/SALE", "TALLER ZONA 13"),
        ("Bodega Taller Isuzu Periférico", "TALLER ISUZU PERIFÉRICO"),
        ("Departamento: TALLER CANELLA Comentarios: TALLER MOVIL QUETZALTENANGO", None),
        ("Departamento: YAMAHA TALLER", None),
        (None, None),
    ])
    def test_area_por_lo_impreso_en_la_oc(self, texto, esperado):
        from app.modulos.contrasenas.robot.ocr import area_gestion_propia_en_texto
        assert area_gestion_propia_en_texto(texto) == esperado

    def _stod(self, datos):
        from types import SimpleNamespace
        return SimpleNamespace(empresa_stod=lambda empresa: {"Id_Empresa": 1},
                               datos_ocs_sap=lambda ocs, id_empresa: {oc: d for oc, d in datos.items() if oc in ocs})

    def _sap(self, total, centros):
        return {"total": total, "realizada_por": None, "centros": centros}

    def test_oc_de_grafipronto_se_rechaza_sin_aviso(self, bd):
        md = {"Empresa": "CANELLA, S.A.", "NIT": "405818-6", "OrdenCompra": "46003188", "OCTotales": {"46003188": 954.24}}
        es._completar_con_sap(md, self._stod({"46003188": self._sap(954.24, ["1301", "1301"])}))
        fac = [{"referencia": "3942663466", "total": "954.24", "orden_compra": "46003188", "nit_emisor": "COINCIDE"}]
        por_oc = es._conciliar_por_oc(md, fac, "MARTA BARRIOS", "Q", simular=True)
        assert por_oc["46003188"]["resultado"].estado == "GESTION_PROPIA"
        r = es._armar_registro_grupo(["46003188"], por_oc, "Q")
        assert r["estado"] == "Rechazada" and r["tipo_notificacion"] is None and "GRAFIPRONTO" in r["missing_str"]
        assert es._avisos_del_registro(dict(r, ocs=["46003188"]), por_oc, md) == []

    @pytest.mark.parametrize("centros", [
        {"1602": 80.0, "1605": 20.0},
        # #32002031: Informática compró 4 impresoras y cargó 2 al 1603 (Taller Mecánica)
        {"1915": 2559.82, "1921": 2559.82, "1603": 5119.65},
    ])
    def test_oc_mixta_es_de_otra_area_y_sigue_sin_alerta(self, bd, centros):
        md = {"Empresa": "CANELLA, S.A.", "NIT": "1", "OrdenCompra": "45000001", "OCTotales": {"45000001": 100.0}}
        es._completar_con_sap(md, self._stod({"45000001": self._sap(100.0, centros)}))
        fac = [{"referencia": "F1", "total": "100", "orden_compra": "45000001", "nit_emisor": "COINCIDE"}]
        salida = es._conciliar_por_oc(md, fac, "PROV", "Q", simular=True)["45000001"]
        assert salida["resultado"].estado == "COMPLETO_ACEPTADO" and not salida["facturas"][0].get("nota")
        assert md["GestionPropiaPorOC"] == {}

    def test_gasto_repartido_entre_muchas_areas_no_se_marca(self, bd):
        # OC 34015281 (Administración): reparte el gasto entre ~100 centros, entre ellos Grafipronto y los talleres
        md = {"Empresa": "CANELLA, S.A.", "NIT": "1", "OrdenCompra": "34015281", "OCTotales": {"34015281": 1000.0}}
        centros = {str(c): 10.0 for c in range(1101, 1191)} | {"1301": 10.0, "1602": 10.0, "2202": 10.0}
        es._completar_con_sap(md, self._stod({"34015281": self._sap(1000.0, centros)}))
        fac = [{"referencia": "F1", "total": "1000", "orden_compra": "34015281", "nit_emisor": "COINCIDE"}]
        salida = es._conciliar_por_oc(md, fac, "PROV", "Q", simular=True)["34015281"]
        assert salida["resultado"].estado == "COMPLETO_ACEPTADO" and not salida["facturas"][0].get("nota")

    def test_taller_movil_y_yamaha_siguen_normal(self, bd):
        md = {"Empresa": "CANELLA, S.A.", "NIT": "1", "OrdenCompra": "45026931", "OCTotales": {"45026931": 135.0}}
        es._completar_con_sap(md, self._stod({"45026931": self._sap(135.0, ["1604"])}))
        fac = [{"referencia": "F1", "total": "135", "orden_compra": "45026931", "nit_emisor": "COINCIDE"}]
        salida = es._conciliar_por_oc(md, fac, "PROV", "Q", simular=True)["45026931"]
        assert salida["resultado"].estado == "COMPLETO_ACEPTADO" and not salida["facturas"][0].get("nota")

    def test_oc_que_no_esta_en_sap_usa_lo_impreso(self, bd):
        # Número de OC mal leído: SAP no la encuentra, pero la OC dice "Departamento: GRAFIPRONTO"
        md = {"Empresa": "CANELLA, S.A.", "NIT": "1", "OrdenCompra": "46OO3188", "OCTotales": {"46OO3188": 954.24},
              "GestionPropiaTextoPorOC": {"46OO3188": "GRAFIPRONTO"}}
        es._completar_con_sap(md, self._stod({}))
        assert md["GestionPropiaPorOC"]["46OO3188"]["area"] == "GRAFIPRONTO"

    def test_si_sap_no_responde_usa_lo_impreso(self, bd):
        md = {"NIT": "1", "OrdenCompra": "100", "OCTotales": {"100": 50.0},
              "GestionPropiaTextoPorOC": {"100": "TALLER ISUZU PERIFÉRICO"}}
        fac = [{"referencia": "F1", "total": "50", "orden_compra": "100", "nit_emisor": "COINCIDE"}]
        assert es._conciliar_por_oc(md, fac, "PROV", "Q", simular=True)["100"]["resultado"].estado == "GESTION_PROPIA"

    def test_oc_sin_factura_de_gestion_propia_no_pide_la_factura(self, bd):
        md = {"NIT": "1", "OrdenCompra": "100", "OCTotales": {"100": 50.0, "200": 10.0},
              "GestionPropiaPorOC": {"200": {"area": "GRAFIPRONTO", "completa": True, "detalle": "x"}}}
        fac = [{"referencia": "F1", "total": "50", "orden_compra": "100", "nit_emisor": "COINCIDE"}]
        assert es._conciliar_por_oc(md, fac, "PROV", "Q", simular=True)["200"]["resultado"].estado == "GESTION_PROPIA"

    def test_la_oc_de_gestion_propia_no_rechaza_las_demas_de_la_persona(self, bd, stod_falso):
        """Rechazada N.º 168 del 28/12/2026: una OC del Taller zona 13 rechazó otras siete de la gestora que cuadraban."""
        md = {"NIT": "2670362-9", "OrdenCompra": "1", "FacturaReferencia": "F1 / F2", "Empresa": "CANELLA",
              "Autorizador": "GERENTE", "OCTotales": {"1": 100.0, "2": 50.0},
              "GestionPropiaPorOC": {"2": {"area": "TALLER ZONA 13", "completa": True, "detalle": "centro de beneficio"}}}
        facturas = [{"referencia": "F1", "total": "100.00", "orden_compra": "1", "nit_emisor": "COINCIDE"},
                    {"referencia": "F2", "total": "50.00", "orden_compra": "2", "nit_emisor": "COINCIDE"}]
        registros = {tuple(r["ocs"]): r for r in es._evaluar_registros(md, facturas, stod_falso(), datetime.now())}
        assert set(registros) == {("1",), ("2",)}
        assert registros[("1",)]["estado"] == "Aceptada"
        assert registros[("2",)]["estado_final"] == "GESTION_PROPIA" and es._no_la_tramita_tesoreria(registros[("2",)])


class TestArchivos:
    @pytest.mark.parametrize("texto, esperado", [
        ('CANELLA/S.A.: "OC"*  ', "CANELLA S.A. OC"), ("", "DESCONOCIDO"), ("...", "DESCONOCIDO"), ("A" * 100, "A" * 80),
    ])
    def test_nombre_de_carpeta_valido_en_windows(self, texto, esperado):
        assert es._segmento_carpeta(texto) == esperado

    def test_nombre_de_documento(self):
        assert es._nombre_documento("42017333", [{"tipo": "OC"}, {"tipo": "FAC", "ref": "1"}], "x.pdf") == "OC-42017333.pdf"
        assert es._nombre_documento("42017333", [{"tipo": "FAC", "ref": "123"}], "x.pdf") == "FAC-123.pdf"
        assert es._nombre_documento("42017333", [{"tipo": "UNK"}], "c:/tmp/original.pdf") == "original.pdf"

    def test_adjunto_identico_no_se_duplica(self, tmp_path):
        carpeta = tmp_path / "carpeta"
        carpeta.mkdir()
        (carpeta / "FAC-1.pdf").write_bytes(b"%PDF igual")
        nuevo = tmp_path / "nuevo.pdf"
        nuevo.write_bytes(b"%PDF igual")
        assert es._mover_a_carpeta(str(nuevo), str(carpeta), "FAC-1.pdf") == "FAC-1.pdf"
        assert len(list(carpeta.iterdir())) == 1

    def test_mismo_nombre_con_otro_contenido_se_numera(self, tmp_path):
        carpeta = tmp_path / "carpeta"
        carpeta.mkdir()
        (carpeta / "FAC-1.pdf").write_bytes(b"%PDF uno")
        nuevo = tmp_path / "nuevo.pdf"
        nuevo.write_bytes(b"%PDF dos")
        assert es._mover_a_carpeta(str(nuevo), str(carpeta), "FAC-1.pdf") == "FAC-1 (1).pdf"
        assert not nuevo.exists()

    INFORME = "Canella_informe de revisión de cumplimiento ISR Rentas del Trabajo_mes noviembre 2026.pdf"

    def carpeta_de(self, tmp_path, largo):
        carpeta = tmp_path / ("c" * (largo - len(str(tmp_path)) - 1))
        carpeta.mkdir()
        return carpeta

    def test_nombre_que_no_cabe_en_la_ruta_de_windows_se_acorta(self, tmp_path):
        """El informe de TEZO (OC 37001423, 29/12/2026) quedaba en una ruta de 261 caracteres: Windows no la abre, el
        correo fallaba y se reintentaba cada minuto sin registrarse."""
        carpeta = self.carpeta_de(tmp_path, 200)
        nuevo = tmp_path / "nuevo.pdf"
        nuevo.write_bytes(b"%PDF informe")
        final = es._mover_a_carpeta(str(nuevo), str(carpeta), self.INFORME)
        assert final.endswith(".pdf") and self.INFORME.startswith(final[:-4]) and len(final) < len(self.INFORME)
        assert len(os.path.join(str(carpeta), final)) <= 259 and (carpeta / final).read_bytes() == b"%PDF informe"

    def test_el_numerado_tambien_cabe(self, tmp_path):
        carpeta = self.carpeta_de(tmp_path, 200)
        for contenido in (b"%PDF uno", b"%PDF dos"):
            nuevo = tmp_path / "nuevo.pdf"
            nuevo.write_bytes(contenido)
            final = es._mover_a_carpeta(str(nuevo), str(carpeta), self.INFORME)
        assert final.endswith(" (1).pdf") and len(os.path.join(str(carpeta), final)) <= 259

    def test_el_nombre_que_cabe_no_cambia(self, tmp_path):
        carpeta = self.carpeta_de(tmp_path, 150)
        nuevo = tmp_path / "nuevo.pdf"
        nuevo.write_bytes(b"%PDF informe")
        assert es._mover_a_carpeta(str(nuevo), str(carpeta), self.INFORME) == self.INFORME

    def test_imagenes_no_se_procesan(self):
        assert es.es_imagen("firma.PNG") and not es.es_imagen("factura.pdf")


class TestCompletarConSap:
    """Totales de las OC según SAP (solo lectura)."""

    def _stod(self, totales):
        from types import SimpleNamespace
        return SimpleNamespace(
            empresa_stod=lambda empresa: {"Id_Empresa": 1},
            datos_ocs_sap=lambda ocs, id_empresa: {oc: {"total": t, "realizada_por": None} for oc, t in totales.items()
                                                    if oc in ocs})

    def test_oc_adjunta_sin_total_legible_toma_el_de_sap(self, bd):
        # Caso #284: la OC 44021347 venía adjunta pero sus montos salían pegados ("2,073.2119,350.00")
        from app.modulos.contrasenas.robot.correo import _completar_con_sap
        metadata = {"Empresa": "CANELLA, S.A.", "OrdenCompra": "44021653", "OCTotales": {"44021653": 16329.0},
                    "OCsSinTotal": ["44021347"]}
        _completar_con_sap(metadata, self._stod({"44021653": 16329.0, "44021347": 19350.0}))
        assert metadata["OCTotales"] == {"44021653": 16329.0, "44021347": 19350.0}

    def test_oc_que_no_vino_adjunta_no_toma_total(self, bd):
        from app.modulos.contrasenas.robot.correo import _completar_con_sap
        metadata = {"Empresa": "CANELLA, S.A.", "OrdenCompra": "44021653", "OCTotales": {"44021653": 16329.0},
                    "RealizadoPorOC": {"44021347": "REPUESTOS - Nincy Ortiz"}}
        _completar_con_sap(metadata, self._stod({"44021653": 16329.0, "44021347": 19350.0}))
        assert metadata["OCTotales"] == {"44021653": 16329.0}

    def test_oc_con_total_cero_en_sap_no_se_completa(self, bd):
        from app.modulos.contrasenas.robot.correo import _completar_con_sap
        metadata = {"Empresa": "CANELLA, S.A.", "OrdenCompra": "26013792", "OCTotales": {}, "OCsSinTotal": ["26013792"]}
        _completar_con_sap(metadata, self._stod({"26013792": 0.0}))
        assert metadata["OCTotales"] == {} and "26013792" in metadata["OCsEnCero"]

    @staticmethod
    def _correo_gruas(totales_ocr):
        """#7732: OC escaneadas y cada factura en su propio PDF, sin decir su OC: todas quedan en la primera OC."""
        hoja = lambda pdf, idx, tipo, ref=None: {"pdf": pdf, "idx": idx, "tipo": tipo, "ref": ref}
        return {"Empresa": "CANELLA SOCIEDAD ANONIMA", "OrdenCompra": "23002685", "OCTotales": dict(totales_ocr),
                "FacturasIndividuales": [
                    {"referencia": "705907202", "total": "6,582.09", "orden_compra": "23002685", "vinculo": "global"},
                    {"referencia": "553074876", "total": "6,418.92", "orden_compra": "23002685", "vinculo": "global"}],
                "PaginasPorOC": {
                    "23002685": [hoja("oc685.pdf", 0, "OC"), hoja("oc685.pdf", 1, "UNK"),
                                 hoja("fac705.pdf", 0, "FAC", "705907202"), hoja("fac553.pdf", 0, "FAC", "553074876"),
                                 hoja("fac553.pdf", 1, "UNK")],
                    "23002692": [hoja("oc692.pdf", 0, "OC"), hoja("oc692.pdf", 1, "UNK")]}}

    def test_total_mal_leido_corregido_por_sap_lleva_la_factura_a_su_oc(self, bd):
        # El OCR leyó 6.41 en la OC 23002692 (es 6,418.92): su factura quedó en la 23002685, que salía con
        # sobremonto, y la 23002692 sin factura
        from app.modulos.contrasenas.robot.correo import _completar_con_sap
        metadata = self._correo_gruas({"23002685": 6582.09, "23002692": 6.41})
        _completar_con_sap(metadata, self._stod({"23002685": 6582.09, "23002692": 6418.92}))
        assert {f["referencia"]: f["orden_compra"] for f in metadata["FacturasIndividuales"]} == {
            "705907202": "23002685", "553074876": "23002692"}
        hojas = {oc: sorted((h["pdf"], h["idx"]) for h in hs) for oc, hs in metadata["PaginasPorOC"].items()}
        assert hojas == {"23002685": [("fac705.pdf", 0), ("oc685.pdf", 0), ("oc685.pdf", 1)],
                         "23002692": [("fac553.pdf", 0), ("fac553.pdf", 1), ("oc692.pdf", 0), ("oc692.pdf", 1)]}

    def test_sin_total_corregido_por_sap_no_se_mueve_ninguna_factura(self, bd):
        # Si SAP no cambia ningún total, lo que decidió el OCR queda igual
        from app.modulos.contrasenas.robot.correo import _completar_con_sap
        metadata = self._correo_gruas({"23002685": 6582.09, "23002692": 6.41})
        _completar_con_sap(metadata, self._stod({"23002685": 6582.09, "23002692": 6.41}))
        assert [f["orden_compra"] for f in metadata["FacturasIndividuales"]] == ["23002685", "23002685"]


class TestSepararPorProveedor:
    """Caso 3: un correo con OC de varios proveedores (#289: Polaris, Perinola...) se separa por proveedor."""
    def metadata(self, **cambios):
        md = {"NIT": "1111111-1", "OrdenCompra": "100", "FacturaReferencia": "F1 / F2",
              "OCTotales": {"100": 500.0, "200": 300.0, "201": 200.0},
              "ProveedorPorOC": {"100": {"nit": "1111111-1", "nombre": "POLARIS"},
                                 "200": {"nit": "2222222-2", "nombre": "PERINOLA"},
                                 "201": {"nit": "2222222-2", "nombre": "PERINOLA"}},
              "DatosSAP": {"100": {"codigo_proveedor": "P1"}, "200": {"codigo_proveedor": "P2"}, "201": {"codigo_proveedor": "P2"}}}
        md.update(cambios)
        return md

    FACTURAS = [{"referencia": "F1", "total": "500.00", "orden_compra": "100", "texto": "NIT Emisor: 1111111-1",
                 "nit_emisor": "COINCIDE"},
                {"referencia": "F2", "total": "300.00", "orden_compra": "200", "texto": "NIT Emisor: 2222222-2",
                 "nit_emisor": "NO_COINCIDE", "nit_emisor_leido": "2222222-2"},
                {"referencia": "F3", "total": "200.00", "orden_compra": "999", "texto": "NIT Emisor: 2222222-2",
                 "nit_emisor": "NO_COINCIDE"}]

    def test_una_parte_por_proveedor_con_sus_oc_y_facturas(self):
        partes = es._separar_por_proveedor(self.metadata(), [dict(f) for f in self.FACTURAS])
        por_nit = {md["NIT"]: (md, facs) for md, facs in partes}
        assert set(por_nit) == {"1111111-1", "2222222-2"}
        md, facs = por_nit["2222222-2"]
        assert md["OCTotales"] == {"200": 300.0, "201": 200.0} and set(md["DatosSAP"]) == {"200", "201"}
        # F3 menciona una OC que no vino adjunta: va con el proveedor que la emitió
        assert [f["referencia"] for f in facs] == ["F2", "F3"]
        # El emisor se vuelve a comprobar contra el NIT de su proveedor (antes salía NO_COINCIDE)
        assert {f["nit_emisor"] for f in facs} == {"COINCIDE"}
        assert [f["referencia"] for f in por_nit["1111111-1"][1]] == ["F1"]

    def test_factura_emparejada_con_oc_de_otro_proveedor_va_con_su_emisor(self):
        # #289: factura de Perinola que el OCR emparejó por monto con una OC de Polaris
        ajena = {"referencia": "F4", "total": "200.00", "orden_compra": "100", "texto": "NIT Emisor: 2222222-2"}
        partes = es._separar_por_proveedor(self.metadata(), [dict(f) for f in self.FACTURAS[:2]] + [ajena])
        por_nit = {md["NIT"]: facs for md, facs in partes}
        movida = [f for f in por_nit["2222222-2"] if f["referencia"] == "F4"][0]
        assert movida["orden_compra"] == "201" and movida["nit_emisor"] == "COINCIDE"   # la OC de Perinola de Q200
        assert [f["referencia"] for f in por_nit["1111111-1"]] == ["F1"]
        assert ajena["orden_compra"] == "100"

    def test_no_altera_las_facturas_originales(self):
        originales = [dict(f) for f in self.FACTURAS]
        es._separar_por_proveedor(self.metadata(), originales)
        assert originales[1]["nit_emisor"] == "NO_COINCIDE"

    def test_un_solo_proveedor_no_se_separa(self):
        md = self.metadata(ProveedorPorOC={oc: {"nit": "1111111-1"} for oc in ("100", "200", "201")})
        assert es._separar_por_proveedor(md, self.FACTURAS) is None

    def test_oc_que_no_esta_en_sap_queda_con_el_nit_del_correo(self):
        md = self.metadata(ProveedorPorOC={"100": {"nit": "1111111-1"}, "201": {"nit": "1111111-1"}})
        assert es._separar_por_proveedor(md, self.FACTURAS) is None

    @pytest.mark.parametrize("cambio", [{"OrdenCompra": "OC_DESCONOCIDA"}, {"FacturaReferencia": "FACTURA_DESCONOCIDA"}])
    def test_sin_oc_o_sin_factura_no_se_separa(self, cambio):
        assert es._separar_por_proveedor(self.metadata(**cambio), self.FACTURAS) is None

    def test_factura_de_otro_proveedor_va_a_su_unica_oc_y_se_confirma_su_total(self):
        """Rechazada N.º 169 del 28/12/2026: la factura escaneada de Disatel cayó en una OC de la gestora. Con su
        proveedor va a su única OC del correo, y su total y su IVA escritos confirman el total de SAP."""
        md = self.metadata(OCTotales={"100": 500.0, "300": 10430.0},
                           ProveedorPorOC={"100": {"nit": "1111111-1"}, "300": {"nit": "3333333-3"}},
                           DatosSAP={"100": {"total": 500.0}, "300": {"total": 10430.0}}, PaginasPorOC={})
        disatel = {"referencia": "1015959260", "total": "250.00", "orden_compra": "100", "vinculo": "global",
                   "texto": "NIT Emisor: 3333333-3 MONITOREO GTQ 250.00", "texto_hoja_siguiente": "GT01,117.50 GTQ 10,430.00"}
        partes = es._separar_por_proveedor(md, [dict(self.FACTURAS[0]), disatel])
        [movida] = {m["NIT"]: facs for m, facs in partes}["3333333-3"]
        assert (movida["orden_compra"], movida["total"]) == ("300", "10,430.00")

    def test_en_la_parte_de_la_gestora_se_suman_los_gastos_de_su_liquidacion(self):
        """Rechazada N.º 167 del 28/12/2026: con facturas de otros proveedores en la OC de la gestora, la OC no tenía una
        sola factura y no se le sumaron los gastos de la liquidación; en la parte de la gestora sí."""
        md = self.metadata(OCTotales={"100": 1000.0, "200": 50.0},
                           ProveedorPorOC={"100": {"nit": "1111111-1"}, "200": {"nit": "2222222-2"}},
                           DatosSAP={"100": {"total": 1000.0, "gastos_sin_factura": 600.0}, "200": {"total": 50.0}},
                           PaginasPorOC={})
        facturas = [{"referencia": "F1", "total": "400.00", "orden_compra": "100", "vinculo": "global",
                     "texto": "NIT Emisor: 1111111-1"},
                    {"referencia": "F2", "total": "50.00", "orden_compra": "100", "vinculo": "global",
                     "texto": "NIT Emisor: 2222222-2"}]
        por_nit = {m["NIT"]: facs for m, facs in es._separar_por_proveedor(md, facturas)}
        assert [(f["referencia"], f["orden_compra"], f["total"]) for f in por_nit["1111111-1"]] == [("F1", "100", "1,000.00")]
        assert [(f["referencia"], f["orden_compra"]) for f in por_nit["2222222-2"]] == [("F2", "200")]


class TestOcsYaConContrasena:
    """Caso 4: las OC que ya tienen contraseña se dejan fuera y la contraseña se arma con las nuevas."""
    METADATA = {"NIT": "3037029-9", "OrdenCompra": "1", "FacturaReferencia": "F1 / F2", "Empresa": "CANELLA",
                "Autorizador": "GERENTE", "OCTotales": {"1": 100.0, "2": 50.0}}
    FACTURAS = [{"referencia": "F1", "total": "100.00", "orden_compra": "1", "nit_emisor": "COINCIDE"},
                {"referencia": "F2", "total": "50.00", "orden_compra": "2", "nit_emisor": "COINCIDE"}]

    def en_stod(self, ref, nit="3037029-9"):
        return {"Contrasena": 9, "Serie": "A", "Numero": 95917, "Proveedor": nit, "Referencia": ref}

    def evaluar(self, stod):
        return es._evaluar_registros(dict(self.METADATA), [dict(f) for f in self.FACTURAS], stod, datetime.now())

    def test_oc_registrada_por_el_robot_se_omite_y_la_nueva_se_acepta(self, bd, stod_falso):
        # #233: la factura de la OC 1 ya había entrado en otro correo
        es._conciliar_una_oc(self.METADATA, "1", self.FACTURAS[:1], 100.0, "PROV", "Q", simular=False)
        [r] = self.evaluar(stod_falso())
        assert r["estado"] == "Aceptada" and r["ocs"] == ["2"] and r["ocs_omitidas"] == ["1"]
        assert [f["referencia"] for f in r["facturas"]] == ["F2"]
        assert "OC 1: F1 ya ingresada(s) previamente" in r["missing_str"]

    def test_oc_hecha_a_mano_en_stod_se_omite(self, bd, stod_falso):
        [r] = self.evaluar(stod_falso(duplicados=[self.en_stod("F1")]))
        assert r["estado"] == "Aceptada" and r["ocs"] == ["2"]
        assert "F1 ya en la contraseña A-95917 de STOD" in r["missing_str"]

    def test_factura_en_stod_con_serie_tambien_cuenta(self, bd, stod_falso):
        [r] = self.evaluar(stod_falso(duplicados=[self.en_stod("FACE-F1")]))
        assert r["ocs"] == ["2"]

    def test_todas_con_contrasena_se_rechaza_como_duplicado(self, bd, stod_falso):
        [r] = self.evaluar(stod_falso(duplicados=[self.en_stod("F1"), self.en_stod("F2")]))
        assert r["estado"] == "Rechazada" and r["estado_final"] == "DUPLICADO" and r["ocs"] == ["1", "2"]
        assert {d["factura"] for d in r["duplicadas"]} == {"F1", "F2"}
        assert FacturaBacklog.query.count() == 0

    def test_la_aceptada_registra_solo_las_facturas_nuevas(self, bd, stod_falso):
        self.evaluar(stod_falso(duplicados=[self.en_stod("F1")]))
        assert [f.numero_factura for f in FacturaBacklog.query.all()] == ["F2"]

    def test_factura_en_stod_de_otro_proveedor_no_se_omite(self, bd, stod_falso):
        [r] = self.evaluar(stod_falso(duplicados=[self.en_stod("F1", nit="1111111-1")]))
        assert r["ocs"] == ["1", "2"] and not r.get("ocs_omitidas")

    def test_oc_con_una_sola_de_sus_facturas_en_stod_no_se_omite(self, bd, stod_falso):
        md = dict(self.METADATA, OCTotales={"1": 150.0})
        facturas = [dict(f, orden_compra="1") for f in self.FACTURAS]
        [r] = es._evaluar_registros(md, facturas, stod_falso(duplicados=[self.en_stod("F1")]), datetime.now())
        assert r["ocs"] == ["1"] and r["estado"] == "Aceptada" and not r.get("ocs_omitidas")

    def test_si_stod_no_responde_solo_cuenta_el_backlog(self, bd, stod_falso):
        class StodCaido(stod_falso):
            def contrasenas_de_facturas(self, referencias):
                raise ConnectionError("STOD no responde")
        [r] = self.evaluar(StodCaido())
        assert r["estado"] == "Aceptada" and r["ocs"] == ["1", "2"]


class TestReenvioDeLoYaProcesado:
    """Rechazadas N.º 176 y 177 del 30/12/2026: respuestas al correo de NEXSOFTWARE ya aceptado como N.º 169 (A-96843),
    con la misma factura 634734298 y la misma OC 20005150. Eran rechazos sin nada que revisar y confundían en el panel.
    Si la factura había entrado con otra OC puede ser un cobro doble, y ese rechazo sí se muestra."""
    METADATA = {"NIT": "4626768-9", "OrdenCompra": "1", "FacturaReferencia": "F1", "Empresa": "CANELLA",
                "Autorizador": "GERENTE", "OCTotales": {"1": 100.0}}
    F1 = {"referencia": "F1", "total": "100.00", "orden_compra": "1", "nit_emisor": "COINCIDE"}

    def en_stod(self, oc, ref="F1"):
        return {"Contrasena": 9, "Serie": "A", "Numero": 96843, "Proveedor": "4626768-9", "Referencia": ref,
                "Total": 100.0, "OrdenCompra": oc, "Fecha": datetime(2026, 12, 30, 17, 6)}

    def evaluar(self, stod):
        return es._evaluar_registros(dict(self.METADATA), [dict(self.F1)], stod, datetime(2026, 12, 30, 23, 15))

    def registrar_antes(self, oc):
        es._conciliar_una_oc(dict(self.METADATA, OCTotales={oc: 100.0}), oc, [dict(self.F1, orden_compra=oc)], 100.0,
                             "PROV", "Q", simular=False)

    def test_la_misma_factura_con_la_misma_oc_que_acepto_el_robot_es_un_reenvio(self, bd, stod_falso):
        self.registrar_antes("1")
        [r] = self.evaluar(stod_falso())
        assert (r["estado"], r["estado_final"]) == ("Rechazada", "DUPLICADO") and es._es_reenvio(r)

    def test_la_misma_factura_con_otra_oc_no_es_un_reenvio(self, bd, stod_falso):
        self.registrar_antes("2")
        [r] = self.evaluar(stod_falso())
        assert r["estado_final"] == "DUPLICADO" and not es._es_reenvio(r)

    def test_la_misma_factura_con_la_misma_oc_en_stod_es_un_reenvio(self, bd, stod_falso):
        [r] = self.evaluar(stod_falso(duplicados=[self.en_stod(1)]))
        assert r["estado_final"] == "DUPLICADO" and es._es_reenvio(r)

    def test_en_stod_con_serie_tambien_cuenta(self, bd, stod_falso):
        [r] = self.evaluar(stod_falso(duplicados=[self.en_stod(1, ref="FACE-F1")]))
        assert es._es_reenvio(r)

    def test_en_stod_con_otra_oc_no_es_un_reenvio(self, bd, stod_falso):
        [r] = self.evaluar(stod_falso(duplicados=[self.en_stod(2)]))
        assert r["estado_final"] == "DUPLICADO" and not es._es_reenvio(r)

    def test_si_una_de_sus_oc_tiene_factura_nueva_no_es_un_reenvio(self, bd, stod_falso):
        # La OC con la factura nueva sigue su trámite; la repetida se omite
        self.registrar_antes("1")
        md = dict(self.METADATA, OCTotales={"1": 100.0, "2": 50.0})
        f2 = {"referencia": "F2", "total": "50.00", "orden_compra": "2", "nit_emisor": "COINCIDE"}
        [r] = es._evaluar_registros(md, [dict(self.F1), f2], stod_falso(), datetime(2026, 12, 30, 23, 15))
        assert r["estado"] == "Aceptada" and not es._es_reenvio(r)


class TestContrasenaCreadaMientrasEsperaba:
    """Rechazadas N.º 76 a 81 y 85 del 18/12/2026: el robot estuvo detenido y Tesorería creó a mano en STOD las
    contraseñas de esos correos (A-96768 a A-96776); al procesarlos después, el robot los rechazó como duplicados."""
    METADATA = {"NIT": "7530358-2", "OrdenCompra": "1", "FacturaReferencia": "F1 / F2", "Empresa": "CANELLA",
                "Autorizador": "GERENTE", "OCTotales": {"1": 100.0, "2": 50.0}}
    FACTURAS = [{"referencia": "F1", "total": "100.00", "orden_compra": "1", "nit_emisor": "COINCIDE"},
                {"referencia": "F2", "total": "50.00", "orden_compra": "2", "nit_emisor": "COINCIDE"}]
    LLEGADA_UTC = datetime(2026, 12, 18, 20, 48)    # 14:48 en Guatemala

    def en_stod(self, ref, hora_local, numero=96774):
        return {"Contrasena": 9, "Serie": "A", "Numero": numero, "Proveedor": "7530358-2", "Referencia": ref,
                "Fecha": datetime(2026, 12, 18, *hora_local)}

    def evaluar(self, stod):
        return es._evaluar_registros(dict(self.METADATA), [dict(f) for f in self.FACTURAS], stod, self.LLEGADA_UTC)

    def test_creada_despues_de_que_llego_el_correo_no_es_un_duplicado(self, bd, stod_falso):
        [r] = self.evaluar(stod_falso(duplicados=[self.en_stod("F1", (15, 41)), self.en_stod("F2", (15, 41))]))
        assert r["estado"] == "Aceptada" and r["estado_final"] == reglas.CREADA_EN_STOD
        assert r["creada_en_stod"] == ["A-96774"] and r["tipo_notificacion"] is None
        assert "A-96774" in r["missing_str"] and not r["duplicadas"]

    def test_creada_antes_es_un_reenvio_y_sigue_siendo_duplicado(self, bd, stod_falso):
        [r] = self.evaluar(stod_falso(duplicados=[self.en_stod("F1", (14, 30)), self.en_stod("F2", (14, 30))]))
        assert r["estado"] == "Rechazada" and r["estado_final"] == "DUPLICADO"

    def test_si_alguna_ya_estaba_antes_sigue_siendo_duplicado(self, bd, stod_falso):
        [r] = self.evaluar(stod_falso(duplicados=[self.en_stod("F1", (15, 41)), self.en_stod("F2", (9, 0), 96700)]))
        assert r["estado"] == "Rechazada" and r["estado_final"] == "DUPLICADO"

    def test_sin_fecha_de_stod_sigue_siendo_duplicado(self, bd, stod_falso):
        sin_fecha = [dict(self.en_stod(ref, (15, 41)), Fecha=None) for ref in ("F1", "F2")]
        [r] = self.evaluar(stod_falso(duplicados=sin_fecha))
        assert r["estado_final"] == "DUPLICADO"

    def test_si_solo_una_oc_la_tiene_la_otra_sigue_su_tramite(self, bd, stod_falso):
        [r] = self.evaluar(stod_falso(duplicados=[self.en_stod("F1", (15, 41))]))
        assert r["estado"] == "Aceptada" and r["ocs"] == ["2"] and r["estado_final"] == "COMPLETO_ACEPTADO"

    def test_no_la_registra_en_el_backlog(self, bd, stod_falso):
        # Su contraseña está en STOD: un reenvío se reconoce allí, con los montos que grabó Tesorería
        self.evaluar(stod_falso(duplicados=[self.en_stod("F1", (15, 41)), self.en_stod("F2", (15, 41))]))
        assert FacturaBacklog.query.count() == 0


class TestOcYaConContrasenaPorSuTotal:
    """Rechazadas N.º 97 a 100 del 21/12/2026: escaneo interno de New Holland con 4 OC que ya tenían contraseña del
    18/12 por su total exacto en SAP (A-96749, A-96750, A-96782 y A-96787). Salían como «no se pudo leer» o
    «sobremonto» porque el duplicado solo se reconocía con el número de factura bien leído."""
    METADATA = {"NIT": "5150723-4", "OrdenCompra": "1", "FacturaReferencia": "F9", "Empresa": "CANELLA",
                "Autorizador": "GERENTE", "OCTotales": {"1": 1600.0}}
    FACTURAS = [{"referencia": "F9", "total": "20000.00", "orden_compra": "1", "nit_emisor": "COINCIDE"}]

    def en_stod(self, total=1600.0, nit="5150723-4", numero=96749):
        return {"Contrasena": 9, "Serie": "A", "Numero": numero, "Proveedor": nit, "Referencia": "383209353",
                "Total": total, "OrdenCompra": 1, "Fecha": datetime(2026, 12, 18, 11, 43)}

    def evaluar(self, stod, metadata=None, facturas=None):
        return es._evaluar_registros(dict(metadata or self.METADATA),
                                     [dict(f) for f in (self.FACTURAS if facturas is None else facturas)],
                                     stod, datetime(2026, 12, 21, 19, 23))

    def test_sobremonto_de_una_oc_ya_cubierta_es_duplicado(self, bd, stod_falso):
        [r] = self.evaluar(stod_falso(duplicados=[self.en_stod()]))
        assert r["estado"] == "Rechazada" and r["estado_final"] == "DUPLICADO"
        assert r["missing_str"].startswith("DUPLICADO: la OC 1 ya tiene contraseña por su total (A-96749)")
        assert r["tipo_notificacion"] is None and not r["duplicadas"]

    def test_no_avisa_al_proveedor(self, bd, stod_falso):
        [r] = self.evaluar(stod_falso(duplicados=[self.en_stod()]))
        assert es._avisos_del_registro(r, r["por_oc"], r["metadata"]) == []

    def test_escaneo_ilegible_de_una_oc_ya_cubierta_es_duplicado(self, bd, stod_falso):
        metadata = dict(self.METADATA, FacturaReferencia="FACTURA_DESCONOCIDA",
                        PaginasIlegibles=["2989_001.pdf (página 9)"])
        [r] = self.evaluar(stod_falso(duplicados=[self.en_stod(800.0), self.en_stod(800.0, numero=96750)]),
                           metadata, [])
        assert r["estado_final"] == "DUPLICADO" and "(A-96749, A-96750)" in r["missing_str"]
        assert not r["ilegibles"]

    def test_sin_factura_nueva_es_un_reenvio(self, bd, stod_falso):
        # El correo de TEZO del 29/12/2026: la OC 37001423 y un informe, sin factura; la OC ya tenía la A-96840
        metadata = dict(self.METADATA, FacturaReferencia="FACTURA_DESCONOCIDA")
        [r] = self.evaluar(stod_falso(duplicados=[self.en_stod()]), metadata, [])
        assert r["estado_final"] == "DUPLICADO" and es._es_reenvio(r)

    def test_una_factura_nueva_en_una_oc_ya_cubierta_no_es_un_reenvio(self, bd, stod_falso):
        # Puede ser un cobro doble: el rechazo se muestra
        [r] = self.evaluar(stod_falso(duplicados=[self.en_stod()]))
        assert r["estado_final"] == "DUPLICADO" and not es._es_reenvio(r)

    def test_si_la_contrasena_no_cubre_el_total_sigue_su_motivo(self, bd, stod_falso):
        [r] = self.evaluar(stod_falso(duplicados=[self.en_stod(1000.0)]))
        assert r["estado_final"] == "SOBREMONTO"

    def test_la_contrasena_de_otro_proveedor_no_cuenta(self, bd, stod_falso):
        [r] = self.evaluar(stod_falso(duplicados=[self.en_stod(nit="8615538-5")]))
        assert r["estado_final"] == "SOBREMONTO"

    def test_un_rechazo_por_regla_de_tesoreria_no_cambia(self, bd, stod_falso):
        metadata = dict(self.METADATA, FueraDeCarteraPorOC={"1": {"gerente": "DOUGLAS MALDONADO", "detalle": "x"}})
        [r] = self.evaluar(stod_falso(duplicados=[self.en_stod()]), metadata)
        assert r["estado_final"] == "FUERA_DE_CARTERA"

class TestNumeroDeFacturaDeOtroProveedor:
    """#7422 (Dual Investments): la 2977579024 ya estaba en A-58522 de INVEROC (2022, otro monto). STOD no acepta un
    número repetido, así que Tesorería la grabó en una contraseña aparte como 29775790241 (A-96496)."""
    METADATA = {"NIT": "4402910-1", "OrdenCompra": "1", "FacturaReferencia": "F1 / F2 / F3", "Empresa": "CANELLA",
                "Autorizador": "GERENTE", "OCTotales": {"1": 100.0, "2": 50.0, "3": 70.0}}
    FACTURAS = [{"referencia": "F1", "total": "100.00", "orden_compra": "1", "nit_emisor": "COINCIDE"},
                {"referencia": "F2", "total": "50.00", "orden_compra": "2", "nit_emisor": "COINCIDE"},
                {"referencia": "F3", "total": "70.00", "orden_compra": "3", "nit_emisor": "COINCIDE"}]

    def ajena(self, ref, total=17973.42, nit="8615538-5"):
        return {"Contrasena": 39168, "Serie": "A", "Numero": 58522, "Proveedor": nit, "Referencia": ref, "Total": total}

    def evaluar(self, stod):
        return es._evaluar_registros(dict(self.METADATA), [dict(f) for f in self.FACTURAS], stod, datetime.now())

    def test_va_en_una_contrasena_aparte_con_un_uno_al_final(self, bd, stod_falso):
        normal, aparte = self.evaluar(stod_falso(duplicados=[self.ajena("F2")]))
        assert normal["estado"] == aparte["estado"] == "Aceptada"
        assert normal["ocs"] == ["1", "3"] and aparte["ocs"] == ["2"]
        [f] = aparte["facturas"]
        assert f["referencia"] == "F2" and f["referencia_stod"] == "F21" and f["repetida_en"] == "A-58522"
        assert all("referencia_stod" not in f for f in normal["facturas"])

    def test_si_el_numero_con_uno_tambien_existe_usa_el_siguiente(self, bd, stod_falso):
        _, aparte = self.evaluar(stod_falso(duplicados=[self.ajena("F2"), self.ajena("F21")]))
        assert aparte["facturas"][0]["referencia_stod"] == "F22"

    def test_mismo_monto_no_se_separa(self, bd, stod_falso):
        [r] = self.evaluar(stod_falso(duplicados=[self.ajena("F2", total=50.0)]))
        assert r["ocs"] == ["1", "2", "3"] and all("referencia_stod" not in f for f in r["facturas"])

    def test_del_mismo_proveedor_no_es_este_caso(self, bd, stod_falso):
        [r] = self.evaluar(stod_falso(duplicados=[self.ajena("F2", nit="4402910-1")]))
        assert r["ocs"] == ["1", "3"] and r["ocs_omitidas"] == ["2"]

    def test_empresa_con_serie_numero_no_se_separa(self, bd, stod_falso):
        [r] = self.evaluar(stod_falso(formato="SERIE-NUMERO", duplicados=[self.ajena("F2")]))
        assert r["ocs"] == ["1", "2", "3"]

    def test_si_stod_no_responde_no_se_separa(self, bd, stod_falso):
        class StodCaido(stod_falso):
            def contrasenas_de_facturas(self, referencias):
                raise ConnectionError("STOD no responde")
        [r] = self.evaluar(StodCaido())
        assert r["ocs"] == ["1", "2", "3"]

    def test_la_propuesta_graba_el_numero_con_uno_y_lo_avisa(self, bd, stod_falso):
        from app.modulos.contrasenas import reglas
        from app.modulos.contrasenas.robot.propuesta import armar_contrasena_propuesta
        stod = stod_falso(duplicados=[self.ajena("F2")])
        _, aparte = self.evaluar(stod)
        p = armar_contrasena_propuesta(aparte, aparte["metadata"], aparte["datos_comprobante"], stod)
        [linea] = p["lineas"]
        assert linea["referencia"] == "F2" and linea["referencia_stod"] == "F21"
        assert reglas.parametros_stod(p, "ROBOT")["p2"][0]["@Referencia"] == "F21"
        [aviso] = [a for a in p["alertas"] if a["tipo"] == "duplicado"]
        assert aviso["nivel"] == "info" and "F21" in aviso["mensaje"] and "A-58522" in aviso["mensaje"]


class TestNoResponderEnCiclo:
    """Protecciones para que los avisos al proveedor nunca formen un ciclo de correos."""
    class Buzon:
        def __init__(self, automatico=False):
            self.automatico = automatico

        def es_automatico(self, msg_id):
            if isinstance(self.automatico, Exception):
                raise self.automatico
            return self.automatico

    def motivo(self, remitente="ventas@proveedor.com", asunto="Factura OC 42017333", buzon=None):
        return es._motivo_para_no_responder(remitente, asunto, "id", buzon or self.Buzon())

    def test_proveedor_normal_si_recibe_respuesta(self, bd):
        assert self.motivo() is None

    @pytest.mark.parametrize("remitente", ["tesoreria.qa@canella.com.gt", "x@ventas.canella.com.gt", "no-reply-cofalnet@cofal.com.gt",
                                           "noreply@fel.com", "MAILER-DAEMON@prov.com", "dcarrillo=ccg.gt@camaradecomercio.com.gt",
                                           "SRS0=abc=xy@reenvio.com", "sin-arroba"])
    def test_direcciones_que_no_reciben_respuesta(self, bd, remitente):
        assert self.motivo(remitente) is not None

    @pytest.mark.parametrize("asunto", ["Respuesta automática: Factura", "Automatic reply: OC", "Out of Office: ventas",
                                        "Fuera de la oficina", "Undeliverable: Aviso", "No se puede entregar: Aviso"])
    def test_respuestas_automaticas_y_rebotes_por_asunto(self, bd, asunto):
        assert "automática" in self.motivo(asunto=asunto)

    def test_respuesta_automatica_por_encabezados(self, bd):
        assert "encabezados" in self.motivo(buzon=self.Buzon(automatico=True))

    def test_si_no_se_pueden_revisar_los_encabezados_no_se_responde(self, bd):
        assert self.motivo(buzon=self.Buzon(automatico=ConnectionError("OWA caído"))) is not None

    def registrar(self, bd, n, notificacion, remitente="ventas@proveedor.com", horas=1):
        bd.session.add(Solicitud(msg_id=f"m{n}", remitente=remitente, asunto="s", estado="Rechazada",
                                 recibido=datetime.now(), creado_en=es._ahora_local() - timedelta(hours=horas),
                                 notificacion=notificacion))
        bd.session.commit()

    def test_tope_de_avisos_al_mismo_remitente_en_24_horas(self, bd, monkeypatch):
        _avisos(monkeypatch, avisos_max_por_dia=3)
        for n in range(2):
            self.registrar(bd, n, "Aviso monto: Enviada")
        self.registrar(bd, 9, "Aviso monto: Enviada", horas=30)          # de ayer: no cuenta
        self.registrar(bd, 8, "Aviso monto: Enviada", remitente="otro@prov.com")
        assert self.motivo() is None
        self.registrar(bd, 2, "Aviso duplicados: Enviada [F1]")
        assert "24 horas" in self.motivo()

    def test_aviso_de_duplicado_una_sola_vez_por_factura(self, bd, monkeypatch):
        enviados = []
        _avisos(monkeypatch, avisos_proveedor=frozenset({"duplicados"}))
        _avisos(monkeypatch, modo="produccion")   # el envío real está simulado
        monkeypatch.setattr(avisos, "enviar_aviso", lambda para, aviso, config: enviados.append(para) or "Enviada")
        for n in (1, 2):
            self.registrar(bd, n, None)
        log1, log2 = Solicitud.query.order_by(Solicitud.id).all()
        filas = [{"factura": "F1", "oc": "1"}]
        es._avisar_proveedor(log1, "ventas@proveedor.com", "duplicados", filas, "Asunto", datetime.now())
        assert log1.notificacion == "Aviso duplicados: Enviada [F1]"
        # El proveedor reenvía el mismo correo: ya no se le vuelve a avisar de F1
        es._avisar_proveedor(log2, "ventas@proveedor.com", "duplicados", filas, "Asunto", datetime.now())
        assert enviados == ["ventas@proveedor.com"] and log2.notificacion is None
        # Una factura nueva sí se avisa, sin repetir la anterior
        es._avisar_proveedor(log2, "ventas@proveedor.com", "duplicados", filas + [{"factura": "F2", "oc": "2"}],
                             "Asunto", datetime.now())
        assert log2.notificacion == "Aviso duplicados: Enviada [F2]"

    def test_sin_envios_activos_no_se_revisa_nada(self, monkeypatch):
        _avisos(monkeypatch, avisos_proveedor=frozenset())
        _avisos(monkeypatch, modo="log")
        assert es._envia_correos() is False

    def test_el_modo_log_bloquea_los_avisos_aunque_esten_activos(self, bd, monkeypatch):
        """NOTIFICACIONES_MODO es el interruptor general: en 'log' no sale ningún aviso aunque AVISOS_PROVEEDOR
        tenga tipos activos (antes sí salían al proveedor real)."""
        enviados = []
        _avisos(monkeypatch, avisos_proveedor=frozenset({"duplicados", "monto"}))
        _avisos(monkeypatch, modo="log")
        monkeypatch.setattr(avisos, "enviar_aviso", lambda para, aviso, config: enviados.append(para) or "Enviada")
        assert es._envia_correos() is False
        self.registrar(bd, 1, None)
        log1 = Solicitud.query.one()
        es._avisar_proveedor(log1, "ventas@proveedor.com", "duplicados", [{"factura": "F1", "oc": "1"}], "A", datetime.now())
        assert enviados == [] and log1.notificacion is None

    def test_en_modo_prueba_el_aviso_va_solo_a_la_direccion_de_prueba(self, bd, monkeypatch):
        enviados = []
        _avisos(monkeypatch, avisos_proveedor=frozenset({"monto"}))
        _avisos(monkeypatch, modo="prueba")
        _avisos(monkeypatch, correo_prueba="prueba@canella.com.gt")
        monkeypatch.setattr(avisos, "enviar_aviso", lambda para, aviso, config: enviados.append(para) or "Enviada")
        self.registrar(bd, 1, None)
        es._avisar_proveedor(Solicitud.query.one(), "ventas@proveedor.com", "monto", [["1", "100", "120", "+20"]],
                             "A", datetime.now())
        assert enviados == ["prueba@canella.com.gt"]
        # Sin dirección de prueba no sale nada (nunca cae al proveedor)
        _avisos(monkeypatch, correo_prueba="")
        es._avisar_proveedor(Solicitud.query.one(), "ventas@proveedor.com", "monto", [["1", "100", "120", "+20"]],
                             "A", datetime.now())
        assert enviados == ["prueba@canella.com.gt"]


class TestRegistroCompleto:
    """Del resultado del OCR al registro del panel (_evaluar_registros), con STOD simulado."""
    METADATA = {"NIT": "3037029-9", "OrdenCompra": "1", "FacturaReferencia": "F1", "Empresa": "CANELLA",
                "Autorizador": "GERENTE", "OCTotales": {"1": 100.0}}
    FACTURA = {"referencia": "F1", "total": "100.00", "orden_compra": "1", "nit_emisor": "COINCIDE"}

    def evaluar(self, stod, metadata=None, **factura):
        return es._evaluar_registros(dict(self.METADATA, **(metadata or {})), [dict(self.FACTURA, **factura)], stod,
                                     datetime.now())

    def test_factura_sin_numero_seguro_deja_la_nota_revisar(self, bd, stod_falso):
        [r] = self.evaluar(stod_falso(), metadata={"FacturasSinNumero": ["FAC-2.pdf (página 1)", "FAC-3.pdf (página 2)"]})
        assert r["estado"] == "Aceptada"
        assert r["missing_str"].startswith(
            "REVISAR: no se pudo leer con seguridad el número de factura en FAC-2.pdf (página 1), FAC-3.pdf (página 2)")

    def test_la_nota_revisar_se_suma_al_motivo_del_rechazo(self, bd, stod_falso):
        [r] = self.evaluar(stod_falso(), metadata={"FacturasSinNumero": ["FAC-2.pdf (página 1)"]}, total="150.00")
        assert r["estado"] == "Rechazada"
        nota, motivo = r["missing_str"].split(" | ", 1)
        assert nota.startswith("REVISAR:") and motivo.startswith("SOBREMONTO") and len(r["missing_str"]) <= 255

    def test_sin_facturas_dudosas_no_hay_nota(self, bd, stod_falso):
        [r] = self.evaluar(stod_falso())
        assert "REVISAR" not in (r.get("missing_str") or "")

    def test_la_nota_revisar_va_solo_en_la_contrasena_de_su_oc(self, bd, stod_falso):
        # #5734: la hoja dudosa era del PDF de la OC 2 y salía también en la contraseña de la OC 1
        metadata = dict(self.METADATA, OCTotales={"1": 100.0, "2": 50.0},
                        AutorizadorPorOC={"1": "GERENTE A", "2": "GERENTE B"},
                        PaginasPorOC={"1": [{"pdf": "C:/t/OC-1.pdf", "idx": 0}],
                                      "2": [{"pdf": "C:/t/OC-2.pdf", "idx": 0}, {"pdf": "C:/t/OC-2.pdf", "idx": 1}]},
                        FacturasSinNumero=["OC-2.pdf (página 2)"])
        facturas = [dict(self.FACTURA), dict(self.FACTURA, referencia="F2", total="50.00", orden_compra="2")]
        registros = es._evaluar_registros(metadata, facturas, stod_falso(), datetime.now())
        notas = {tuple(r["ocs"]): "REVISAR" in (r.get("missing_str") or "") for r in registros}
        assert notas == {("1",): False, ("2",): True}

    def test_factura_de_otro_nit_se_rechaza_y_se_avisa(self, bd, stod_falso):
        [r] = self.evaluar(stod_falso(), nit_emisor="NO_COINCIDE", nit_emisor_leido="9999999-9")
        assert r["estado"] == "Rechazada" and r["estado_final"] == "NIT_NO_COINCIDE"
        assert r["tipo_notificacion"] == "RECHAZADA" and "9999999-9" in r["missing_str"]
        avisos = es._avisos_del_registro(r, r["por_oc"], r["metadata"])
        assert [tipo for tipo, _ in avisos] == ["nit"] and avisos[0][1][0][1] == "9999999-9"

    @pytest.mark.parametrize("en_lista", [True])
    def test_factura_de_tercero_entra_aceptada_con_alerta(self, bd, stod_falso, en_lista):
        from app.modulos.contrasenas.robot.propuesta import armar_contrasena_propuesta
        if en_lista:
            bd.session.add(ProveedorTercero(nit="3037029-9"))
            bd.session.commit()
        [r] = self.evaluar(stod_falso(), nit_emisor="NO_COINCIDE", nit_emisor_leido="9999999-9")
        assert r["estado"] == "Aceptada" and r["estado_final"] == "COMPLETO_ACEPTADO"
        datos = {"nit": "3037029-9", "nombre": "DISTRIBUIDORA EJEMPLO, S.A.", "codigo_proveedor": "P000123", "forma_pago": "BI-TRANSF-GTQ",
                 "fecha_cheque": "2026-12-11"}
        propuesta = armar_contrasena_propuesta(dict(r, autorizador="JUAN PEREZ - COMPRAS"), {"Empresa": "CANELLA"},
                                               datos, stod_falso())
        [alerta] = [a for a in propuesta["alertas"] if a["tipo"] == "tercero"]
        assert alerta["nivel"] == "revisar" and alerta["referencia"] == "F1"
        assert "Factura de tercero" in alerta["mensaje"] and "9999999-9" in alerta["mensaje"]
        assert "Favor validar" in alerta["mensaje"]
        assert ("lista de facturas de terceros" in alerta["mensaje"]) is en_lista
        assert propuesta["estado"] != "BLOQUEADA"      # la alerta no impide aceptar

    def test_factura_a_nombre_de_otro_entra_aceptada_y_no_se_crea_sola(self, bd, stod_falso):
        from app.modulos.contrasenas.robot.propuesta import armar_contrasena_propuesta
        otro = {"nit": "33592-4", "empresa_stod": "MAQUIPOS", "nombre": "Maquinaria y Equipos, S.A."}
        [r] = self.evaluar(stod_falso(), receptor_otro=otro)
        assert r["estado"] == "Aceptada" and r["estado_final"] == "COMPLETO_ACEPTADO"
        datos = {"nit": "3037029-9", "nombre": "DISTRIBUIDORA EJEMPLO, S.A.", "codigo_proveedor": "P000123",
                 "forma_pago": "BI-TRANSF-GTQ", "fecha_cheque": "2026-12-11"}
        propuesta = armar_contrasena_propuesta(dict(r, autorizador="JUAN PEREZ - COMPRAS"), {"Empresa": "CANELLA"},
                                               datos, stod_falso())
        [alerta] = [a for a in propuesta["alertas"] if a["tipo"] == "receptor"]
        assert alerta["nivel"] == "revisar" and "empresa MAQUIPOS de STOD" in alerta["mensaje"]
        assert propuesta["estado"] == "REVISAR"


class TestOcEnCero:
    """Caso 7 (#248 Daveco): la OC adjunta tiene total 0 en SAP. Nunca se genera contraseña con ella, el robot no la
    cambia por otra OC y la posible OC correcta solo se muestra como pista en el panel."""
    METADATA = {"NIT": "3037029-9", "OrdenCompra": "26013792", "FacturaReferencia": "3828893768", "Empresa": "CANELLA",
                "Autorizador": "GERENTE", "OCTotales": {"26013792": 0.0}}
    FACTURA = {"referencia": "3828893768", "total": "1,404.40", "orden_compra": "26013792", "nit_emisor": "COINCIDE"}
    GEMELA = {"oc": "26013791", "total": 1434.40, "moneda": "GTQ"}

    def _stod_sap(self, posibles=None):
        from types import SimpleNamespace
        datos = {"26013792": {"total": 0.0, "realizada_por": None, "codigo_proveedor": "P004014", "proveedor": "DAVECO, S.A.",
                              "nit_proveedor": "3037029-9", "abierta": False, "fecha": datetime(2026, 11, 3),
                              "comentario": "STOCK TALLERES YAMAHA"}}
        return SimpleNamespace(
            empresa_stod=lambda empresa: {"Id_Empresa": 1},
            datos_ocs_sap=lambda ocs, id_empresa: {oc: d for oc, d in datos.items() if oc in ocs},
            ocs_parecidas_sap=lambda oc, codigo, fecha, comentario, id_empresa: list(posibles or []))

    def _metadata_con_sap(self, posibles=None):
        md = dict(self.METADATA, OCTotales=dict(self.METADATA["OCTotales"]))
        es._completar_con_sap(md, self._stod_sap(posibles))
        return md

    def test_sap_marca_la_oc_en_cero_con_su_posible_oc_correcta(self, bd):
        md = self._metadata_con_sap([self.GEMELA])
        assert md["OCsEnCero"] == {"26013792": {"abierta": False, "posibles": [self.GEMELA]}}

    def test_si_falla_la_busqueda_de_parecidas_igual_queda_en_cero(self, bd):
        stod = self._stod_sap()
        stod.ocs_parecidas_sap = lambda *a: (_ for _ in ()).throw(ConnectionError("SAP no responde"))
        md = dict(self.METADATA)
        es._completar_con_sap(md, stod)
        assert md["OCsEnCero"]["26013792"]["posibles"] == []

    def test_la_factura_de_una_oc_en_cero_se_rechaza(self, bd):
        md = self._metadata_con_sap([self.GEMELA])
        salida = es._conciliar_por_oc(md, [dict(self.FACTURA)], "DAVECO", "Q", simular=True)["26013792"]
        r = salida["resultado"]
        assert r.estado == "OC_EN_CERO"
        assert r.detalle_interno == ("OC EN CERO: la OC 26013792 tiene total Q0.00 en SAP (cerrada). "
                                     "Posible OC correcta: 26013791 (Q1,434.40, abierta).")
        # Al proveedor se le pide la OC correcta, pero no se le dice cuál cree el robot que es
        assert "26013791" not in r.mensaje_alerta and "Orden de Compra correcta" in r.mensaje_alerta

    def test_total_cero_impreso_en_la_oc_sin_datos_de_sap(self, bd):
        salida = es._conciliar_por_oc(dict(self.METADATA), [dict(self.FACTURA)], "DAVECO", "Q", simular=True)
        assert salida["26013792"]["resultado"].estado == "OC_EN_CERO"
        assert "Posible OC" not in salida["26013792"]["resultado"].detalle_interno

    def test_oc_en_cero_adjunta_sin_factura(self, bd):
        md = dict(self.METADATA, OrdenCompra="100", OCTotales={"100": 1000.0, "26013792": 0.0})
        fac = [{"referencia": "F1", "total": "1000.00", "orden_compra": "100", "nit_emisor": "COINCIDE"}]
        salida = es._conciliar_por_oc(md, fac, "DAVECO", "Q", simular=True)
        assert salida["100"]["resultado"].estado == "COMPLETO_ACEPTADO"
        assert salida["26013792"]["resultado"].estado == "OC_EN_CERO"

    def test_registro_del_panel_rechazado_sin_usar_otra_oc(self, bd, stod_falso):
        md = self._metadata_con_sap([self.GEMELA])
        [r] = es._evaluar_registros(md, [dict(self.FACTURA)], stod_falso(), datetime.now())
        assert r["estado"] == "Rechazada" and r["estado_final"] == "OC_EN_CERO"
        assert r["ocs"] == ["26013792"] and [f["orden_compra"] for f in r["facturas"]] == ["26013792"]
        assert r["missing_str"].startswith("OC EN CERO: la OC 26013792") and "Posible OC correcta: 26013791" in r["missing_str"]
        assert r["tipo_notificacion"] == "RECHAZADA" and "26013791" not in r["mensaje_notificacion"]
        assert FacturaBacklog.query.count() == 0       # la factura queda libre para cuando llegue con la OC correcta

    def test_en_un_grupo_la_oc_en_cero_rechaza_la_contrasena(self):
        from types import SimpleNamespace as N
        por_oc = {"1": {"resultado": es._resultado_oc_en_cero("1", {"abierta": False, "posibles": []}, "Q"),
                        "facturas": [{"referencia": "F1"}], "total": 0.0},
                  "2": {"resultado": N(estado="COMPLETO_ACEPTADO", monto_acumulado=50, monto_pendiente=0, mensaje_alerta="",
                                       facturas_duplicadas=[], detalle_interno=""),
                        "facturas": [{"referencia": "F2"}], "total": 50.0}}
        r = es._armar_registro_grupo(["1", "2"], por_oc, "Q")
        assert r["estado"] == "Rechazada" and r["estado_final"] == "OC_EN_CERO" and "OC 1: OC EN CERO" in r["missing_str"]

    def test_aviso_al_proveedor(self, app):
        from types import SimpleNamespace as N
        from app.modulos.contrasenas.robot.avisos import aviso_proveedor
        por_oc = {"26013792": {"total": 0.0, "facturas": [{"referencia": "3828893768"}], "resultado": N(estado="OC_EN_CERO")}}
        registro = {"estado": "Rechazada", "ocs": ["26013792"]}
        avisos = es._avisos_del_registro(registro, por_oc, {"NIT": "3037029-9"})
        assert avisos == [("oc_en_cero", [["26013792", "3828893768"]])]
        with app.app_context():
            aviso = aviso_proveedor("oc_en_cero", "Contraseña", "10/11/2026", avisos[0][1])
        assert "total cero" in aviso["asunto"] and "26013792" in aviso["html"] and "26013791" not in aviso["html"]


class TestFacturaFueraDeMes:
    """Tesorería, 21/12/2026: solo se tramitan facturas emitidas en el mes en que llega el correo, sea cual sea la cuenta
    contable de la OC; la de un mes anterior se rechaza y se avisa al proveedor."""
    METADATA = {"NIT": "3037029-9", "OrdenCompra": "1", "FacturaReferencia": "F1", "Empresa": "CANELLA",
                "Autorizador": "GERENTE", "OCTotales": {"1": 100.0}}
    FACTURA = {"referencia": "F1", "total": "100.00", "orden_compra": "1", "nit_emisor": "COINCIDE"}

    def conciliar(self, fecha_correo, fecha_emision):
        md = dict(self.METADATA, FechaCorreo=fecha_correo)
        return es._conciliar_por_oc(md, [dict(self.FACTURA, fecha_emision=fecha_emision)], "PROV", "Q", simular=True)["1"]

    def evaluar(self, stod, llegada_utc, fecha_emision):
        return es._evaluar_registros(dict(self.METADATA), [dict(self.FACTURA, fecha_emision=fecha_emision)], stod,
                                     llegada_utc)

    def test_factura_de_un_mes_anterior_se_rechaza(self, bd):
        salida = self.conciliar("2026-12-21", "2026-11-30")
        assert salida["resultado"].estado == "FACTURA_FUERA_DE_MES"
        assert "F1 (emitida el 30/11/2026)" in salida["resultado"].mensaje_alerta
        assert "diciembre de 2026" in salida["resultado"].mensaje_alerta

    @pytest.mark.parametrize("fecha_correo, fecha_emision", [("2026-12-21", "2026-12-01"), ("2027-01-04", "2027-01-02")])
    def test_factura_del_mes_sigue(self, bd, fecha_correo, fecha_emision):
        assert self.conciliar(fecha_correo, fecha_emision)["resultado"].estado == "COMPLETO_ACEPTADO"

    def test_en_enero_la_factura_de_diciembre_se_rechaza(self, bd):
        assert self.conciliar("2027-01-04", "2026-12-31")["resultado"].estado == "FACTURA_FUERA_DE_MES"

    def test_sin_fecha_legible_no_se_rechaza(self, bd):
        assert self.conciliar("2026-12-21", None)["resultado"].estado == "COMPLETO_ACEPTADO"

    def test_se_rechaza_y_se_avisa_al_proveedor(self, bd, stod_falso, app):
        from app.modulos.contrasenas.robot.avisos import aviso_proveedor
        [r] = self.evaluar(stod_falso(), datetime(2026, 12, 21, 16, 0), "2026-11-20")
        assert r["estado"] == "Rechazada" and r["estado_final"] == "FACTURA_FUERA_DE_MES"
        assert r["tipo_notificacion"] == "RECHAZADA" and r["missing_str"].startswith("FACTURA FUERA DE MES: F1")
        avisos = es._avisos_del_registro(r, r["por_oc"], r["metadata"])
        assert avisos == [("factura_fuera_de_mes", [["F1", "20/11/2026", "1"]])]
        with app.app_context():
            aviso = aviso_proveedor("factura_fuera_de_mes", "Contraseña", "21/12/2026 10:00", avisos[0][1])
        assert "no es del mes vigente" in aviso["asunto"] and "20/11/2026" in aviso["html"]
        assert "No procede la gestión de su contraseña de pago" in aviso["html"]
        assert "hasta que se corrija" not in aviso["html"]

    def test_el_mes_es_el_de_la_llegada_en_guatemala(self, bd, stod_falso):
        # 1/12 00:30 UTC es 30/11 18:30 en Guatemala: la factura del 30/11 es del mes del correo
        [r] = self.evaluar(stod_falso(), datetime(2026, 12, 1, 0, 30), "2026-11-30")
        assert r["estado"] == "Aceptada"

    def test_en_un_grupo_rechaza_la_contrasena(self):
        from types import SimpleNamespace as N
        fuera = N(estado="FACTURA_FUERA_DE_MES", mensaje_alerta="La(s) factura(s) F1 ...",
                  detalle_interno="FACTURA FUERA DE MES: F1 (emitida el 20/11/2026)", facturas_duplicadas=[])
        bien = N(estado="COMPLETO_ACEPTADO", monto_acumulado=50, monto_pendiente=0, mensaje_alerta="",
                 facturas_duplicadas=[], detalle_interno="")
        por_oc = {"1": {"resultado": fuera, "facturas": [{"referencia": "F1"}], "total": 100.0},
                  "2": {"resultado": bien, "facturas": [{"referencia": "F2"}], "total": 50.0}}
        r = es._armar_registro_grupo(["1", "2"], por_oc, "Q")
        assert r["estado"] == "Rechazada" and r["estado_final"] == "FACTURA_FUERA_DE_MES"
        assert r["tipo_notificacion"] == "RECHAZADA" and "OC 1: FACTURA FUERA DE MES" in r["missing_str"]

    @pytest.mark.parametrize("factura, alerta", [({"fecha_emision": None}, True), ({"fecha_emision": "2026-12-03"}, False),
                                                 ({}, False)])
    def test_sin_fecha_legible_la_propuesta_pide_revisarla(self, bd, stod_falso, factura, alerta):
        from app.modulos.contrasenas.robot.propuesta import armar_contrasena_propuesta
        registro = {"estado": "Aceptada", "ocs": ["1"], "autorizador": "JUAN PEREZ - COMPRAS",
                    "facturas": [dict(self.FACTURA, **factura)]}
        datos = {"nit": "3037029-9", "nombre": "DISTRIBUIDORA EJEMPLO, S.A.", "codigo_proveedor": "P000123",
                 "forma_pago": "BI-TRANSF-GTQ", "fecha_cheque": "2026-12-11"}
        propuesta = armar_contrasena_propuesta(registro, {"Empresa": "CANELLA"}, datos, stod_falso())
        alertas = [a for a in propuesta["alertas"] if a["tipo"] == "fecha_emision"]
        assert bool(alertas) is alerta
        if alerta:
            assert alertas[0]["nivel"] == "revisar" and alertas[0]["referencia"] == "F1"


class TestFacturaSinSuOc:
    """#7723 (Compro, 16/12/2026): la OC de una factura venía escaneada de cabeza y no se leyó; la factura cayó en
    otra OC del correo (vínculo «global»), que salió con sobremonto y tumbó las 8 OC, aunque todas cuadraban.
    Ahora, si sin esa factura la OC cuadra exacto, la factura se aparta para revisión y las demás siguen."""

    def metadata(self, **cambios):
        md = {"NIT": "5596357-9", "OrdenCompra": "505", "FacturaReferencia": "F504 / F505 / FX", "Empresa": "CANELLA",
              "Autorizador": "GERENTE", "OCTotales": {"504": 498.36, "505": 3996.71},
              "PaginasPorOC": {"504": [{"pdf": "C:/t/OC-504.pdf", "idx": 0, "tipo": "FAC", "ref": "F504"}],
                               "505": [{"pdf": "C:/t/OC-505.pdf", "idx": 0, "tipo": "FAC", "ref": "F505"},
                                       {"pdf": "C:/t/FX.pdf", "idx": 0, "tipo": "FAC", "ref": "FX"},
                                       {"pdf": "C:/t/FX.pdf", "idx": 1, "tipo": "UNK", "ref": None}]},
              "FacturasSinNumero": ["FX.pdf (página 2)"]}
        md.update(cambios)
        return md

    def facturas(self, **suelta):
        return [{"referencia": "F504", "total": "498.36", "orden_compra": "504", "nit_emisor": "COINCIDE",
                 "vinculo": "documento"},
                {"referencia": "F505", "total": "3,996.68", "orden_compra": "505", "nit_emisor": "COINCIDE",
                 "vinculo": "documento"},
                dict({"referencia": "FX", "total": "999.48", "orden_compra": "505", "nit_emisor": "COINCIDE",
                      "vinculo": "global"}, **suelta)]

    def test_la_factura_sin_su_oc_queda_aparte_y_las_demas_se_aceptan(self, bd, stod_falso):
        md = self.metadata()
        registros = es._evaluar_registros(md, self.facturas(), stod_falso(), datetime.now())
        por_ocs = {tuple(r["ocs"]): r for r in registros}
        assert set(por_ocs) == {("504", "505"), ("OC_DESCONOCIDA",)}
        aceptada, aparte = por_ocs[("504", "505")], por_ocs[("OC_DESCONOCIDA",)]
        assert aceptada["estado"] == "Aceptada" and [f["referencia"] for f in aceptada["facturas"]] == ["F504", "F505"]
        assert "REVISAR" not in (aceptada.get("missing_str") or "")
        assert aparte["estado"] == "Rechazada" and aparte["estado_final"] == "FACTURA_SIN_OC"
        assert [f["referencia"] for f in aparte["facturas"]] == ["FX"]
        assert "factura FX" in aparte["missing_str"] and "FX.pdf (página 2)" in aparte["missing_str"]
        assert len(aparte["missing_str"]) <= 255
        # Sus hojas (la factura y la que la sigue en su PDF) van con ella, no con la contraseña de la OC 505
        assert [(p["pdf"], p["idx"]) for p in md["PaginasPorOC"]["OC_DESCONOCIDA"]] == [("C:/t/FX.pdf", 0), ("C:/t/FX.pdf", 1)]
        assert [p["ref"] for p in md["PaginasPorOC"]["505"]] == ["F505"]

    def test_la_factura_apartada_no_avisa_al_proveedor(self, bd, stod_falso):
        registros = es._evaluar_registros(self.metadata(), self.facturas(), stod_falso(), datetime.now())
        aparte = next(r for r in registros if r["ocs"] == ["OC_DESCONOCIDA"])
        assert aparte["tipo_notificacion"] is None and not aparte["faltantes"] and not aparte["ilegibles"]

    def test_la_factura_que_nombra_su_oc_no_se_aparta(self, bd, stod_falso):
        [r] = es._evaluar_registros(self.metadata(), self.facturas(vinculo="documento"), stod_falso(), datetime.now())
        assert r["estado"] == "Rechazada" and r["estado_final"] == "SOBREMONTO"

    def test_si_sin_ella_la_oc_no_cuadra_exacto_no_se_aparta(self, bd, stod_falso):
        facturas = self.facturas()
        facturas[1]["total"] = "3,500.00"
        [r] = es._evaluar_registros(self.metadata(), facturas, stod_falso(), datetime.now())
        assert r["estado"] == "Rechazada" and r["estado_final"] == "SOBREMONTO"

    def test_con_dos_sueltas_que_podrian_sobrar_no_se_adivina(self, bd, stod_falso):
        facturas = self.facturas() + [{"referencia": "FY", "total": "999.48", "orden_compra": "505",
                                       "nit_emisor": "COINCIDE", "vinculo": "global"}]
        facturas[1]["vinculo"] = "global"
        [r] = es._evaluar_registros(self.metadata(), facturas, stod_falso(), datetime.now())
        assert r["estado"] == "Rechazada" and r["estado_final"] == "SOBREMONTO"

    def test_la_factura_apartada_deja_la_aceptada_para_revisar(self, bd, stod_falso):
        registros = es._evaluar_registros(self.metadata(), self.facturas(), stod_falso(), datetime.now())
        assert registros[0]["metadata"]["FacturasApartadasPorOC"] == {"505": ["FX"]}


class TestVariasFacturasSinSuOc:
    """#8010 (Universal de Motos, rechazada N.º 111 del 21/12/2026): con la OC 26012552 y su factura en el mismo PDF
    venían tres facturas nuevas de OC viejas, cada una con la contraseña que ya tenían (sin el número de su OC). Las
    tres cayeron en la 26012552 y la rechazaron por sobremonto. Si las facturas de su propio documento cubren la OC
    exacto, las que no nombran su OC se apartan todas para revisión."""

    def metadata(self):
        return {"NIT": "10138821-7", "OrdenCompra": "26012552", "Empresa": "CANELLA", "Autorizador": "OPERACIONES AUT",
                "FacturaReferencia": "3228713909 / 2354334965 / 2388675354 / 2534032328",
                "OCTotales": {"26012552": 1305.0},
                "PaginasPorOC": {"26012552": [{"pdf": "C:/t/OC.pdf", "idx": 0, "tipo": "OC", "ref": None},
                                              {"pdf": "C:/t/OC.pdf", "idx": 1, "tipo": "FAC", "ref": "3228713909"},
                                              {"pdf": "C:/t/A.pdf", "idx": 1, "tipo": "FAC", "ref": "2354334965"},
                                              {"pdf": "C:/t/B.pdf", "idx": 1, "tipo": "FAC", "ref": "2388675354"},
                                              {"pdf": "C:/t/C.pdf", "idx": 1, "tipo": "FAC", "ref": "2534032328"}]}}

    def facturas(self, propia="1,305.00"):
        def fac(ref, total, vinculo):
            return {"referencia": ref, "total": total, "orden_compra": "26012552", "nit_emisor": "COINCIDE",
                    "vinculo": vinculo}
        return [fac("3228713909", propia, "documento"), fac("2354334965", "2,009.98", "global"),
                fac("2388675354", "745.00", "global"), fac("2534032328", "2,040.00", "global")]

    def test_la_oc_se_acepta_con_su_factura_y_las_demas_quedan_aparte(self, bd, stod_falso):
        md = self.metadata()
        registros = es._evaluar_registros(md, self.facturas(), stod_falso(), datetime.now())
        por_ocs = {tuple(r["ocs"]): r for r in registros}
        assert set(por_ocs) == {("26012552",), ("OC_DESCONOCIDA",)}
        aceptada, aparte = por_ocs[("26012552",)], por_ocs[("OC_DESCONOCIDA",)]
        assert aceptada["estado"] == "Aceptada" and [f["referencia"] for f in aceptada["facturas"]] == ["3228713909"]
        assert aparte["estado_final"] == "FACTURA_SIN_OC" and aparte["tipo_notificacion"] is None
        assert [f["referencia"] for f in aparte["facturas"]] == ["2354334965", "2388675354", "2534032328"]
        assert "2354334965" in aparte["missing_str"] and "2534032328" in aparte["missing_str"]
        assert [p["ref"] for p in md["PaginasPorOC"]["26012552"]] == [None, "3228713909"]
        assert md["FacturasApartadasPorOC"] == {"26012552": ["2354334965", "2388675354", "2534032328"]}

    def test_si_su_propia_factura_no_cubre_la_oc_exacto_no_se_aparta_nada(self, bd, stod_falso):
        [r] = es._evaluar_registros(self.metadata(), self.facturas(propia="1,200.00"), stod_falso(), datetime.now())
        assert r["estado"] == "Rechazada" and r["estado_final"] == "SOBREMONTO"

    def test_sin_factura_de_su_propio_documento_no_se_aparta_nada(self, bd, stod_falso):
        facturas = self.facturas()
        facturas[0]["vinculo"] = "global"
        [r] = es._evaluar_registros(self.metadata(), facturas, stod_falso(), datetime.now())
        assert r["estado"] == "Rechazada" and r["estado_final"] == "SOBREMONTO"


class TestCopiaDelAvisoEnLaCarpetaDeRechazos:
    """Tesorería, 16/12/2026: el aviso de rechazo sale por SMTP y no queda en ningún buzón. Se guarda una copia en la
    carpeta «Correo de rechazos» del buzón de Tesorería."""

    class Buzon:
        def __init__(self, carpetas=("Correo de rechazos",), falla=None):
            self.carpetas, self.falla, self.copias = set(carpetas), falla, []

        def carpeta(self, nombre):
            return f"carpeta:{nombre}" if nombre in self.carpetas else None

        def guardar_copia(self, carpeta, asunto, html, para, remitente, imagenes):
            if self.falla:
                raise self.falla
            self.copias.append((carpeta, asunto, para, remitente, [cid for _, _, cid in imagenes]))

    def avisar(self, bd, monkeypatch, buzon, modo="produccion", resultado="Enviada"):
        _avisos(monkeypatch, avisos_proveedor=frozenset({"monto"}), modo=modo, correo_prueba="prueba@canella.com.gt",
                remitente="stod@canella.test")
        monkeypatch.setattr(avisos, "enviar_aviso", lambda para, aviso, config: resultado)
        bd.session.add(Solicitud(msg_id="m1", remitente="ventas@proveedor.com", asunto="s", estado="Rechazada",
                                 recibido=datetime.now()))
        bd.session.commit()
        s = Solicitud.query.one()
        es._avisar_proveedor(s, "ventas@proveedor.com", "monto", [["1", "100", "120", "+20"]], "Trámite OC 1",
                             datetime.now(), buzon=buzon)
        return s

    def test_el_aviso_enviado_queda_copiado_en_la_carpeta(self, bd, monkeypatch):
        buzon = self.Buzon()
        s = self.avisar(bd, monkeypatch, buzon)
        [(carpeta, asunto, para, remitente, imagenes)] = buzon.copias
        assert (carpeta, para, remitente) == ("carpeta:Correo de rechazos", "ventas@proveedor.com", "stod@canella.test")
        assert asunto.startswith("Canella, S.A. - ") and "Trámite OC 1" in asunto and imagenes == ["logo_canella"]
        assert s.notificacion == "Aviso monto: Enviada"

    @pytest.mark.parametrize("modo, resultado", [("prueba", "Enviada"), ("produccion", "Error: SMTP caído")])
    def test_sin_aviso_real_al_proveedor_no_hay_copia(self, bd, monkeypatch, modo, resultado):
        buzon = self.Buzon()
        self.avisar(bd, monkeypatch, buzon, modo=modo, resultado=resultado)
        assert buzon.copias == []

    def test_sin_la_carpeta_el_aviso_sale_igual(self, bd, monkeypatch):
        buzon = self.Buzon(carpetas=())
        assert self.avisar(bd, monkeypatch, buzon).notificacion == "Aviso monto: Enviada" and buzon.copias == []

    def test_si_la_copia_falla_el_aviso_queda_enviado(self, bd, monkeypatch):
        s = self.avisar(bd, monkeypatch, self.Buzon(falla=ConnectionError("OWA caído")))
        assert s.notificacion == "Aviso monto: Enviada"

    def test_con_la_carpeta_vacia_en_la_configuracion_no_se_copia(self, bd, monkeypatch):
        monkeypatch.setattr(es, "_config", replace(es._config, carpeta_rechazos=""))
        buzon = self.Buzon()
        self.avisar(bd, monkeypatch, buzon)
        assert buzon.copias == []


class TestAvisoDeDocumentosYaRecibidos:
    """Caso 13 (#7799/#7800, 16/12/2026): el proveedor reenvía un trámite que ya fue aceptado. No es un rechazo: se le
    confirma que lo recibimos y que su contraseña está en trámite."""
    DUPLICADO = {"estado": "Rechazada", "estado_final": "DUPLICADO", "ocs": ["42017879"],
                 "duplicadas": [{"factura": "1956925092", "oc": "42017879"}]}

    def tramite(self, bd, n, estado, facturas="1956925092", recibido=datetime(2026, 12, 17, 1, 40)):
        bd.session.add(Solicitud(msg_id=f"m{n}", remitente="ventas@proveedor.com", asunto="OT Y FACT", estado=estado,
                                 recibido=recibido, facturas=facturas))
        bd.session.commit()

    def test_reenvio_de_un_tramite_aceptado(self, bd):
        self.tramite(bd, 1, "Aceptada", facturas="F0 / 1956925092")
        assert es._avisos_del_registro(self.DUPLICADO, {}, {}) == [
            ("ya_recibidos", [{"factura": "1956925092", "oc": "42017879", "recibida": "16/12/2026 19:40"}])]

    @pytest.mark.parametrize("estado, facturas", [("Rechazada", "1956925092"), ("Aceptada", "19569250921")])
    def test_si_no_hay_un_tramite_aceptado_con_la_factura_sigue_el_rechazo(self, bd, estado, facturas):
        self.tramite(bd, 1, estado, facturas=facturas)
        assert es._avisos_del_registro(self.DUPLICADO, {}, {}) == [("duplicados", self.DUPLICADO["duplicadas"])]

    def test_si_el_correo_trae_tambien_documentos_nuevos_sigue_el_rechazo(self, bd):
        self.tramite(bd, 1, "Aceptada")
        registro = dict(self.DUPLICADO, estado_final="SOBREMONTO")
        assert es._avisos_del_registro(registro, {}, {})[0] == ("duplicados", self.DUPLICADO["duplicadas"])

    def test_el_aviso_confirma_y_no_rechaza(self, app):
        fila = {"factura": "1956925092", "oc": "42017879", "recibida": "16/12/2026 19:40"}
        with app.app_context():
            aviso = avisos.aviso_ya_recibidos("Fwd: OT Y FACT", "16/12/2026 19:44", [dict(fila, contrasena=None)])
            generada = avisos.aviso_ya_recibidos("Fwd: OT Y FACT", "16/12/2026 19:44", [dict(fila, contrasena="A-96690")])
        assert aviso["asunto"] == ("Canella, S.A. - Documentos ya recibidos: su contraseña de pago está en trámite "
                                   "(Ref: Fwd: OT Y FACT)")
        for texto in ("Ya recibimos sus documentos", "su trámite fue aceptado", "1956925092", "42017879",
                      "16/12/2026 19:40", "contraseña en trámite", "cid:logo_canella"):
            assert texto in aviso["html"]
        assert "no será aceptado" not in aviso["html"] and "no fue aceptado" not in aviso["html"]
        assert "ya fue generada" in generada["asunto"] and "A-96690" in generada["html"]

    def test_se_envia_con_el_interruptor_de_duplicados_y_una_vez_por_factura(self, bd, monkeypatch):
        enviados = []
        _avisos(monkeypatch, avisos_proveedor=frozenset({"duplicados"}), modo="produccion")
        monkeypatch.setattr(avisos, "enviar_aviso", lambda para, aviso, config: enviados.append(aviso["asunto"]) or "Enviada")
        for n in (1, 2):
            self.tramite(bd, n + 10, "Rechazada", facturas=None)
        log1, log2 = Solicitud.query.order_by(Solicitud.id).all()
        filas = [{"factura": "F1", "oc": "1", "recibida": "16/12/2026 19:40"}]
        es._avisar_proveedor(log1, "ventas@proveedor.com", "ya_recibidos", filas, "Asunto", datetime.now())
        assert log1.notificacion == "Aviso ya_recibidos: Enviada [F1]" and "Documentos ya recibidos" in enviados[0]
        # Ni otro aviso igual ni el de rechazo por la misma factura
        es._avisar_proveedor(log2, "ventas@proveedor.com", "ya_recibidos", filas, "Asunto", datetime.now())
        es._avisar_proveedor(log2, "ventas@proveedor.com", "duplicados", filas, "Asunto", datetime.now())
        assert len(enviados) == 1 and log2.notificacion is None

    def test_sin_el_interruptor_de_duplicados_no_sale(self, bd, monkeypatch):
        _avisos(monkeypatch, avisos_proveedor=frozenset({"monto"}), modo="produccion")
        monkeypatch.setattr(avisos, "enviar_aviso", lambda *a: (_ for _ in ()).throw(AssertionError("no debía enviar")))
        self.tramite(bd, 1, "Rechazada", facturas=None)
        es._avisar_proveedor(Solicitud.query.one(), "ventas@proveedor.com", "ya_recibidos",
                             [{"factura": "F1", "oc": "1", "recibida": "x"}], "Asunto", datetime.now())
        assert Solicitud.query.one().notificacion is None


class TestContrasenasAnterioresEnStod:
    """Cofiño (rechazada N.º 34 del 17/12): la OC 44021165 (Q357,120) ya tenía 3 facturas en contraseñas hechas a mano
    antes del pase (A-95497 y A-95971, Q283,350). La nueva (Q73,770) la completaba exacta, pero el robot solo sumaba lo
    que él había registrado y la rechazó: «faltan Q283,350»."""
    METADATA = {"NIT": "33291-7", "OrdenCompra": "44021165", "FacturaReferencia": "1056917138", "Empresa": "CANELLA",
                "Autorizador": "GERENTE", "OCTotales": {"44021165": 357120.0}}
    FACTURAS = [{"referencia": "1056917138", "total": "73,770.00", "orden_compra": "44021165", "nit_emisor": "COINCIDE"}]

    def previa(self, ref, total, numero=95497, nit="33291-7"):
        return {"Contrasena": numero, "Serie": "A", "Numero": numero, "Proveedor": nit, "Referencia": ref,
                "Total": total, "OrdenCompra": 44021165}

    def anteriores(self, **cambios):
        return [self.previa("1411992869", 28335.0, **cambios), self.previa("18694350", 158676.0, **cambios),
                self.previa("2689878047", 96339.0, 95971, **cambios)]

    def evaluar(self, stod):
        return es._evaluar_registros(dict(self.METADATA), [dict(f) for f in self.FACTURAS], stod, datetime.now())

    def test_las_contrasenas_anteriores_de_la_oc_cuentan(self, bd, stod_falso):
        [r] = self.evaluar(stod_falso(duplicados=self.anteriores()))
        assert r["estado"] == "Aceptada" and r["ocs"] == ["44021165"]
        assert [f["referencia"] for f in r["facturas"]] == ["1056917138"]
        assert [f.numero_factura for f in FacturaBacklog.query.all()] == ["1056917138"]

    def test_sin_contrasenas_anteriores_sigue_faltando(self, bd, stod_falso):
        [r] = self.evaluar(stod_falso())
        assert r["estado"] == "Rechazada" and r["estado_final"] == "PENDIENTE_COMPLEMENTO"

    def test_las_de_otro_proveedor_no_cuentan(self, bd, stod_falso):
        [r] = self.evaluar(stod_falso(duplicados=self.anteriores(nit="1111111-1")))
        assert r["estado"] == "Rechazada"

    def test_lo_que_ya_registro_el_robot_no_se_cuenta_dos_veces(self, bd, stod_falso):
        # Las facturas que el robot ya registró también están en STOD (él grabó su contraseña)
        for ref, total, n in (("1411992869", 28335, 1), ("18694350", 158676, 2), ("2689878047", 96339, 3)):
            es._conciliar_una_oc(self.METADATA, "44021165", [{"referencia": ref, "total": str(total)}], 357120.0,
                                 "PROV", "Q", simular=False)
        [r] = self.evaluar(stod_falso(duplicados=self.anteriores()))
        assert r["estado"] == "Aceptada"

    def test_si_la_suma_se_pasa_es_sobremonto(self, bd, stod_falso):
        anteriores = self.anteriores() + [self.previa("999", 500.0)]
        [r] = self.evaluar(stod_falso(duplicados=anteriores))
        assert r["estado"] == "Rechazada" and r["estado_final"] == "SOBREMONTO"

    def test_si_stod_no_responde_solo_cuenta_el_backlog(self, bd, stod_falso):
        class StodCaido(stod_falso):
            def contrasenas_de_ocs(self, ocs):
                raise ConnectionError("STOD no responde")
        [r] = self.evaluar(StodCaido(duplicados=self.anteriores()))
        assert r["estado"] == "Rechazada" and r["estado_final"] == "PENDIENTE_COMPLEMENTO"


class TestTotalEnLetrasConfirmadoPorSap:
    """Globustek (rechazada N.º 71 del 18/12/2026): el total de la factura escaneada no se pudo leer; el total en
    letras, aunque destrozado, da el total de la OC en SAP."""
    TEXTO = ("TOTAL EN LETRAS: TRES MIL SEISC/E/VIOS CINCUENTA Y UNO CON O/1OO@t§[[ Q3,os1.ooSERIE:47882877 "
             "NO.: 1015366506")

    def _metadata(self, *facturas):
        return {"FacturasIndividuales": [dict(f) for f in facturas], "OCTotales": {"44022792": 3651.0}}

    def test_la_factura_toma_el_total_de_sap_que_confirman_sus_letras(self):
        m = self._metadata({"referencia": "1015366506", "total": "2,761.00", "orden_compra": "44022792", "texto": self.TEXTO})
        es._confirmar_totales_con_letras(m, {"44022792": {"total": 3651.0}})
        assert m["FacturasIndividuales"][0]["total"] == "3,651.00"

    def test_si_las_letras_no_dan_el_total_de_sap_no_se_toca(self):
        m = self._metadata({"referencia": "1015366506", "total": "2,761.00", "orden_compra": "44022792",
                            "texto": self.TEXTO.replace("Y UNO", "Y DOS")})
        es._confirmar_totales_con_letras(m, {"44022792": {"total": 3651.0}})
        assert m["FacturasIndividuales"][0]["total"] == "2,761.00"

    def test_la_que_ya_cuadra_no_se_toca(self):
        m = self._metadata({"referencia": "1015366506", "total": "3,651.00", "orden_compra": "44022792", "texto": ""})
        es._confirmar_totales_con_letras(m, {"44022792": {"total": 3651.0}})
        assert m["FacturasIndividuales"][0]["total"] == "3,651.00"

    def test_con_otra_factura_de_la_oc_se_confirma_solo_lo_que_falta(self):
        m = self._metadata({"referencia": "1", "total": "651.00", "orden_compra": "44022792", "texto": ""},
                           {"referencia": "2", "total": "2,761.00", "orden_compra": "44022792",
                            "texto": "TOTAL EN LETRAS: TRES MIL QUETZALES CON 00/100"})
        es._confirmar_totales_con_letras(m, {"44022792": {"total": 3651.0}})
        assert [f["total"] for f in m["FacturasIndividuales"]] == ["651.00", "3,000.00"]


class TestLiquidacionDeGestora:
    """Rechazadas N.º 86 y 88 a 92 del 18/12/2026: la gestora de placas factura sus honorarios y cobra con la misma OC
    el impuesto de circulación y otros gastos que pagó por Canella, sin factura. Tesorería graba la factura por el
    total de la OC."""
    # OC 44023175: honorarios 12,096.00 + no deducibles 4,734.55 + impuesto de circulación 6,117.59
    def _metadata(self, *facturas, totales=None):
        return {"FacturasIndividuales": [dict(f) for f in facturas],
                "OCTotales": totales or {"44023175": 22948.14}, "PaginasPorOC": {}}

    def _factura(self, ref="1883652243", total="12,096.00", oc="44023175", vinculo="documento"):
        return {"referencia": ref, "total": total, "orden_compra": oc, "vinculo": vinculo}

    def test_a_la_factura_de_honorarios_se_le_suman_los_gastos_sin_factura(self):
        m = self._metadata(self._factura())
        [(fac, gastos)] = es._sumar_gastos_de_liquidacion(m, {"44023175": {"total": 22948.14, "gastos_sin_factura": 10852.14}})
        assert gastos == 10852.14 and fac["total"] == "22,948.14" and fac["total_factura"] == "12,096.00"

    def test_si_la_factura_no_da_lo_facturable_no_se_toca(self):
        m = self._metadata(self._factura(total="12,000.00"))
        assert es._sumar_gastos_de_liquidacion(m, {"44023175": {"total": 22948.14, "gastos_sin_factura": 10852.14}}) == []
        assert m["FacturasIndividuales"][0]["total"] == "12,000.00"

    def test_con_dos_facturas_en_la_oc_no_se_adivina(self):
        m = self._metadata(self._factura(total="6,048.00"), self._factura(ref="2", total="6,048.00"))
        assert es._sumar_gastos_de_liquidacion(m, {"44023175": {"total": 22948.14, "gastos_sin_factura": 10852.14}}) == []

    def test_oc_sin_gastos_de_liquidacion_no_cambia(self):
        m = self._metadata(self._factura())
        assert es._sumar_gastos_de_liquidacion(m, {"44023175": {"total": 22948.14}}) == []

    def test_cada_factura_que_no_nombra_su_oc_va_a_la_de_sus_honorarios(self):
        """N.º 86: tres OC de la gestora y sus tres facturas, todas en la primera OC del correo."""
        totales = {"44023164": 55802.50, "44023172": 40778.61, "44023175": 22948.14}
        datos = {"44023164": {"gastos_sin_factura": 33850.50}, "44023172": {"gastos_sin_factura": 23530.61},
                 "44023175": {"gastos_sin_factura": 10852.14}}
        m = self._metadata(self._factura("1883652243", "12,096.00", "44023164", "global"),
                           self._factura("2919386605", "17,248.00", "44023164", "global"),
                           self._factura("3133883966", "21,952.00", "44023164", "global"), totales=totales)
        assert len(es._sumar_gastos_de_liquidacion(m, datos)) == 3
        assert {f["referencia"]: (f["orden_compra"], f["total"]) for f in m["FacturasIndividuales"]} == {
            "1883652243": ("44023175", "22,948.14"), "2919386605": ("44023172", "40,778.61"),
            "3133883966": ("44023164", "55,802.50")}

    def test_la_factura_que_nombra_su_oc_no_se_mueve(self):
        totales = {"1": 100.0, "2": 300.0}
        m = self._metadata(self._factura("F", "100.00", "1", "documento"), totales=totales)
        assert es._sumar_gastos_de_liquidacion(m, {"2": {"gastos_sin_factura": 200.0}}) == []
        assert m["FacturasIndividuales"][0]["orden_compra"] == "1"

    def test_volver_a_calcular_no_suma_dos_veces(self):
        m = self._metadata(self._factura())
        datos = {"44023175": {"total": 22948.14, "gastos_sin_factura": 10852.14}}
        es._sumar_gastos_de_liquidacion(m, datos)
        assert es._sumar_gastos_de_liquidacion(m, datos) == []
        assert m["FacturasIndividuales"][0]["total"] == "22,948.14"

    def _hoja(self, idx, tipo, ref=None):
        return {"pdf": "escaneo.pdf", "idx": idx, "tipo": tipo, "ref": ref}

    def test_con_el_mismo_facturable_va_a_la_oc_pegada_a_su_factura(self):
        """Rechazada N.º 168 del 28/12/2026: varias OC de la gestora con honorarios de Q448, cada una escaneada junto a
        su factura (factura, OC y un anexo)."""
        totales = {"44023164": 55802.50, "44023182": 1919.36, "44023179": 1327.14}
        datos = {"44023164": {"gastos_sin_factura": 33850.50}, "44023182": {"gastos_sin_factura": 1471.36},
                 "44023179": {"gastos_sin_factura": 879.14}}
        m = self._metadata(self._factura("3133883966", "21,952.00", "44023164", "global"),
                           self._factura("945572831", "448.00", "44023164", "global"),
                           self._factura("4172041535", "448.00", "44023164", "global"), totales=totales)
        m["PaginasPorOC"] = {
            "44023164": [self._hoja(0, "FAC", "3133883966"), self._hoja(1, "OC"), self._hoja(2, "FAC", "945572831"),
                         self._hoja(5, "FAC", "4172041535")],
            "44023182": [self._hoja(3, "OC"), self._hoja(4, "UNK")],
            "44023179": [self._hoja(6, "OC"), self._hoja(7, "UNK")]}
        assert len(es._sumar_gastos_de_liquidacion(m, datos)) == 3
        assert {f["referencia"]: (f["orden_compra"], f["total"]) for f in m["FacturasIndividuales"]} == {
            "3133883966": ("44023164", "55,802.50"), "945572831": ("44023182", "1,919.36"),
            "4172041535": ("44023179", "1,327.14")}
        assert sorted(h["idx"] for h in m["PaginasPorOC"]["44023182"]) == [2, 3, 4]

    def test_con_el_mismo_facturable_y_una_oc_a_cada_lado_no_se_adivina(self):
        totales = {"1": 548.0, "2": 548.0}
        datos = {"1": {"gastos_sin_factura": 100.0}, "2": {"gastos_sin_factura": 100.0}}
        m = self._metadata(self._factura("F", "448.00", "9", "global"), totales=totales)
        m["PaginasPorOC"] = {"1": [self._hoja(0, "OC")], "9": [self._hoja(1, "FAC", "F")], "2": [self._hoja(2, "OC")]}
        assert es._sumar_gastos_de_liquidacion(m, datos) == []
        assert m["FacturasIndividuales"][0]["orden_compra"] == "9"


class TestTotalSinPuntoConfirmadoPorSap:
    """Rechazadas N.º 59 y 64 del 18/12/2026 (Marcelo Ardón): el escaneo leyó «12,527 53» sin el punto decimal y el
    total de la factura quedó en Q15.52, la hora de emisión «15.52.30»."""
    TEXTO = ("Fecha y hora de emision: 16-dic-2026 15.52.30 ... Servicio Servicios profesionales de 12,527 53 0 00 0 00 "
             "12,527 53 [VA 1,342 235357 ... TOTALES: 0.00 0 00 12,527 53 [VA 1,342 235351")

    def test_la_fila_de_totales_confirma_el_total_de_sap(self):
        m = {"FacturasIndividuales": [{"referencia": "3897116512", "total": "15.52", "orden_compra": "38000232",
                                       "texto": self.TEXTO}], "OCTotales": {"38000232": 12527.53}}
        es._confirmar_totales_con_letras(m, {"38000232": {"total": 12527.53}})
        assert m["FacturasIndividuales"][0]["total"] == "12,527.53"

    @pytest.mark.parametrize("texto", [
        "TOTALES: 0.00 0 00 12,527 58",              # otros centavos
        "Servicios profesionales de 12,527 53",       # no está en la fila de totales
        "TOTAL A PAGAR: AL CONTADO 12,527 53",        # hay texto entre la etiqueta y el monto
    ])
    def test_sin_la_fila_de_totales_con_ese_monto_no_se_toca(self, texto):
        m = {"FacturasIndividuales": [{"referencia": "1", "total": "15.52", "orden_compra": "38000232", "texto": texto}],
             "OCTotales": {"38000232": 12527.53}}
        es._confirmar_totales_con_letras(m, {"38000232": {"total": 12527.53}})
        assert m["FacturasIndividuales"][0]["total"] == "15.52"


class TestTotalConIvaConfirmadoPorSap:
    """Disatel escaneada (rechazada N.º 169 del 28/12/2026): el total en números se tomó de una línea de Q250 y el de
    letras salió destrozado; la hoja sin número que sigue a la factura trae el total y su IVA."""
    HOJA_1 = "FACTURA ELECTRÓNICA SERIE: 94173826 NÚMERO 1015959260 Servicio de marchamo GTQ 250.00 GTQ 26.79 GTQ 250 00"
    HOJA_3 = "Valren Lebas; DIEZ VIL cuaTROCIEHTOS TRENTA Ouh0d QUETZALES esa Reterencia 7 80 GT01,117.50 GTQ 10,430.00"

    def _confirmar(self, **factura):
        m = {"FacturasIndividuales": [dict({"referencia": "1015959260", "total": "250.00", "orden_compra": "26014301",
                                            "texto": self.HOJA_1}, **factura)], "OCTotales": {"26014301": 10430.0}}
        es._confirmar_totales_con_letras(m, {"26014301": {"total": 10430.0}})
        return m["FacturasIndividuales"][0]["total"]

    def test_la_hoja_que_sigue_a_la_factura_confirma_el_total_de_sap(self):
        assert self._confirmar(texto_hoja_siguiente=self.HOJA_3) == "10,430.00"

    def test_sin_el_iva_del_monto_no_se_toca(self):
        assert self._confirmar(texto_hoja_siguiente=self.HOJA_3.replace("01,117.50", "01,171.50")) == "250.00"
        assert self._confirmar() == "250.00"
