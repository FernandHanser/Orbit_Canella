"""Consultas de STOD y SAP que usa el robot (spec 005, T3), con una conexión simulada."""
from datetime import datetime

import pytest

from app.modulos.contrasenas.configuracion import ConfiguracionStod
from app.modulos.contrasenas.stod import StodNoDisponible, StodPruebas


class Cursor:
    def __init__(self, conexion):
        self.conexion, self.description, self._filas = conexion, None, []

    def execute(self, sql, params=()):
        self.conexion.ejecutadas.append((sql, tuple(params)))
        columnas, filas = self.conexion.responder(sql, tuple(params))
        self.description = [(c,) for c in columnas] if columnas else None
        self._filas = list(filas)

    def fetchone(self):
        return self._filas.pop(0) if self._filas else None

    def fetchall(self):
        filas, self._filas = self._filas, []
        return filas


class Conexion:
    def __init__(self, responder):
        self.responder, self.ejecutadas, self.revertida, self.cerrada, self.autocommit = responder, [], False, False, True

    def cursor(self):
        return Cursor(self)

    def rollback(self):
        self.revertida = True

    def close(self):
        self.cerrada = True


def stod_con(responder):
    conexiones = []

    def conectar(cadena, timeout):
        conexiones.append(Conexion(responder))
        return conexiones[-1]
    config = ConfiguracionStod(servidor="128.1.200.70", base="STOD_SAPBONE", usuario="robot", contrasena="x")
    return StodPruebas(config, conectar=conectar), conexiones


def _empresas(sql):
    if "FROM CPRO_Empresa" in sql and "WHERE Id_Empresa = ?" not in sql:
        return ["Id_Empresa", "Nombre"], [(1, "CANELLA, S.A."), (5, "VESA")]
    return None


def test_validar_proveedor_prueba_el_nit_leido_sin_signos_y_con_guion_y_siempre_revierte():
    def responder(sql, params):
        if (filas := _empresas(sql)) is not None:
            return filas
        assert "EXEC CPRO_ValidarProveedor" in sql and params[1:] == (5, "ROBOT_STOD")
        return (["STOD_Mensaje", "Codigo"], [("DISTRIBUIDORA", "P1")]) if params[0] == "5596357-9" else (["STOD_Mensaje", "Codigo"], [("", None)])
    stod, conexiones = stod_con(responder)
    r = stod.validar_proveedor_por_nit("5596357 9", "VESA")
    assert r == {"exito": True, "nombre_proveedor": "DISTRIBUIDORA", "codigo_proveedor": "P1"}
    procedimientos = [c for c in conexiones if any("EXEC" in s for s, _ in c.ejecutadas)]
    assert [c.ejecutadas[0][1][0] for c in procedimientos] == ["5596357 9", "55963579", "5596357-9"]
    assert all(c.revertida and c.cerrada and c.autocommit is False for c in procedimientos)


def test_condiciones_del_proveedor_y_sin_respuesta_de_stod():
    def responder(sql, params):
        if (filas := _empresas(sql)) is not None:
            return filas
        return ["Dias", "STOD_Mensaje", "Moneda"], [(30, "BI-TRANSF-GTQ", "QTZ")]
    stod, _ = stod_con(responder)
    assert stod.obtener_condiciones_por_codigo("P1", "CANELLA, S.A.") == {
        "exito": True, "dias_credito": 30, "forma_pago": "BI-TRANSF-GTQ", "moneda": "QTZ"}

    def caido(cadena, timeout):
        raise OSError("sin red")
    stod._conectar = caido
    assert stod.obtener_condiciones_por_codigo("P1", "CANELLA")["exito"] is False
    assert stod.buscar_id_empresa("CANELLA") == 1


def test_solo_se_ejecutan_los_procedimientos_de_lectura_permitidos():
    stod, _ = stod_con(lambda sql, params: ([], []))
    with pytest.raises(KeyError):
        stod._procedimiento("CPRO_InsertarContrasenasP1", ())
    with pytest.raises(ValueError):
        stod._consultar("EXEC CPRO_AnularContrasenas 1")


def test_empresa_por_nombre_completo_o_por_su_palabra_principal():
    stod, _ = stod_con(lambda sql, params: (["Id_Empresa", "Nombre"], [(1, "CANELLA, S.A."), (5, "VESA")]))
    assert stod.empresa_stod("Canella Sociedad Anonima")["Id_Empresa"] == 1
    assert stod.empresa_stod("EMPRESA_DESCONOCIDA") is None
    assert stod.empresa_stod("OTRA") is None


def test_una_empresa_sin_sap_no_le_quita_sus_oc_a_canella():
    """STOD de producción (16/12/2026): «CANELLA » (Id 8) sin servidor de SAP; INVERCA repetida, una dada de baja."""
    def responder(sql, params):
        filas = [(1, "CANELLA S.A.", "128.1.200.167", 0), (6, "INVERCA", "128.1.200.85", 1),
                 (7, "INVERCA", "128.1.200.85", 3), (8, "CANELLA ", "", 1)]
        if "Status <> 3" in sql:
            filas = [f for f in filas if f[3] != 3]
        if "ISNULL(Servidor, '')" in sql:
            filas = [f for f in filas if f[2].strip()]
        return ["Id_Empresa", "Nombre"], [(i, n) for i, n, _, _ in filas]
    stod, _ = stod_con(responder)
    assert stod.buscar_id_empresa("CANELLA SOCIEDAD ANONIMA") == 1
    assert stod.empresa_stod("CANELLA SOCIEDAD ANONIMA")["Id_Empresa"] == 1
    assert stod.buscar_id_empresa("INVERCA") == 6


def test_datos_de_las_oc_en_sap_con_moneda_proveedor_y_centros():
    def responder(sql, params):
        if "Servidor, Base_Datos" in sql:
            return ["Servidor", "Base_Datos"], [("SRV-SAP", "SBO_CANELLA")]
        if "FROM [SRV-SAP].[SBO_CANELLA].dbo.OPOR O" in sql and "OcrCode" not in sql:
            assert params == (42017333,)
            return (["DocNum", "DocCur", "DocTotal", "DocTotalFC", "CardCode", "CardName", "U_NAME", "AddID", "DocStatus",
                     "DocDate", "Comentario", "PymntGroup"],
                    [(42017333, "USD", 7700.0, 1000.0, "P1", "DISTRIBUIDORA", "COMPRAS - Ana", "5596357-9", "O",
                      datetime(2026, 12, 1), "Repuestos", "30 DÍAS")])
        if "AS Cuenta" in sql:
            assert "OACT" in sql and params == (42017333,)
            return ["DocNum", "Cuenta", "Monto"], [(42017333, "6", 700.0), (42017333, None, 300.0)]
        if "AS GastosLocal" in sql:
            assert "LIKE '21020210%'" in sql and "LIKE '63010401%'" in sql and params == (42017333,)
            return ["DocNum", "GastosLocal", "GastosExtranjera"], [(42017333, 2310.0, 300.0)]
        return ["DocNum", "OcrCode", "Monto"], [(42017333, "GRAFI", 600.0), (42017333, "ADMIN", 400.0)]
    stod, _ = stod_con(responder)
    d = stod.datos_ocs_sap(["42017333", "no-es-oc"], 1)["42017333"]
    assert (d["total"], d["moneda"], d["nit_proveedor"], d["realizada_por"], d["abierta"], d["condicion_pago"]) == \
        (1000.0, "USD", "5596357-9", "COMPRAS - Ana", True, "30 DÍAS")
    assert d["centros"] == {"GRAFI": 600.0, "ADMIN": 400.0}
    assert d["cuentas"] == {"6": 700.0, "": 300.0}
    assert d["gastos_sin_factura"] == 300.0     # en la moneda de la OC, como su total


def test_sin_servidor_de_sap_valido_no_se_consulta():
    stod, _ = stod_con(lambda sql, params: (["Servidor", "Base_Datos"], [("SRV;DROP", "X")]))
    with pytest.raises(ValueError):
        stod.datos_ocs_sap(["1"], 1)


def test_stod_caido_en_una_consulta_del_robot():
    stod, _ = stod_con(lambda sql, params: ([], []))

    def caido(cadena, timeout):
        raise OSError("sin red")
    stod._conectar = caido
    with pytest.raises(StodNoDisponible):
        stod.empresa_stod("CANELLA")


def test_texto_del_correo_sale_del_sp_por_el_servidor_vinculado_de_utils():
    def responder(sql, params):
        if "sys.servers" in sql:
            assert params == ("128.1.200.167",)
            return ["name"], [("SAP_CANELLA",)]
        if "OPENQUERY" in sql:
            return ["BodyHtml"], [("<p>último día para la recepción de documentos: 18 de diciembre de 2026</p>",)]
        raise AssertionError(sql)
    stod, conexiones = stod_con(responder)
    assert "18 de diciembre de 2026" in stod.cuerpo_correo_contrasena()
    ejecutada = conexiones[-1].ejecutadas[-1][0]
    assert "OPENQUERY([SAP_CANELLA], 'EXEC UTILS.dbo.usp_GetEmailBody ''ContrasenaProveedor''')" in ejecutada


@pytest.mark.parametrize("servidores", [[], [("X]; DROP TABLE T --",)]])
def test_texto_del_correo_sin_servidor_vinculado_valido_no_ejecuta_nada(servidores):
    def responder(sql, params):
        if "sys.servers" in sql:
            return ["name"], servidores
        raise AssertionError("no debía ejecutar el SP")
    stod, _ = stod_con(responder)
    with pytest.raises(StodNoDisponible):
        stod.cuerpo_correo_contrasena()
