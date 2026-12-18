"""Pruebas del robot de contraseñas, trasladadas de ``tests/unitarias`` del prototipo (spec 005).

No salen de esta máquina: si algún código intenta conectarse a STOD o SAP (pyodbc), al buzón (exchangelib) o
mandar algo por HTTP, la prueba falla en lugar de conectarse. STOD se reemplaza por ``StodFalso``, que responde lo
que cada prueba le indique (mismas firmas que la fuente de STOD del módulo).
"""
import os

import pytest

from app.extensions import db


class ConexionBloqueada(RuntimeError):
    pass


@pytest.fixture(autouse=True)
def sin_conexiones_externas(monkeypatch, tmp_path):
    def bloqueada(*args, **kwargs):
        raise ConexionBloqueada("Prueba del robot: no se permite conectar a sistemas externos")
    for nombre in [n for n in os.environ if n.startswith("CONTRASENAS_")]:
        monkeypatch.delenv(nombre)
    import pyodbc
    import requests
    monkeypatch.setattr(pyodbc, "connect", bloqueada)
    monkeypatch.setattr(requests, "post", bloqueada)
    monkeypatch.setattr(requests, "get", bloqueada)
    from app.modulos.contrasenas import crystal, stod, stod_escritura
    monkeypatch.setattr(stod, "_conectar_pyodbc", bloqueada)
    monkeypatch.setattr(stod_escritura, "_conectar_pyodbc", bloqueada)
    monkeypatch.setattr(crystal, "_ejecutar_programa", bloqueada)
    # La caché del OCR de cada prueba va a su carpeta temporal
    from app.modulos.contrasenas.robot import ocr
    monkeypatch.setattr(ocr, "OCR_CACHE_FOLDER", str(tmp_path / "cache_ocr"))


@pytest.fixture
def bd(app):
    """Base temporal vacía (SQLite) con el contexto de la aplicación activo."""
    assert db.engine.dialect.name == "sqlite", "Las pruebas solo corren sobre la SQLite temporal"
    return db


class StodFalso:
    """Respuestas fijas de STOD/SAP para armar la contraseña propuesta."""

    def __init__(self, empresa=None, autorizadores=None, formato="NUMERO", duplicados=None, anticipos=None,
                 correos=None, sugerido=None, proveedor=None, condiciones=None):
        self.empresa = {"Id_Empresa": 1, "Nombre": "CANELLA, S.A."} if empresa is None else empresa
        self.lista_autorizadores = autorizadores if autorizadores is not None else [
            {"Autorizador": 15, "Nombre": "JUAN PEREZ - COMPRAS"},
            {"Autorizador": 22, "Nombre": "ANA LOPEZ - REPUESTOS"},
        ]
        self.formato = formato
        self.duplicados = duplicados or []
        self.anticipos = anticipos or {}
        self.correos = ["proveedor@ejemplo.com"] if correos is None else correos
        self.sugerido = sugerido
        self.proveedor = proveedor or {"exito": True, "nombre_proveedor": "DISTRIBUIDORA EJEMPLO, S.A.",
                                       "codigo_proveedor": "P000123"}
        self.condiciones = condiciones or {"exito": True, "dias_credito": 30, "forma_pago": "BI-TRANSF-GTQ",
                                           "moneda": "$"}

    def empresa_stod(self, nombre):
        return self.empresa

    def autorizadores_stod(self, id_empresa):
        return self.lista_autorizadores

    def autorizadores(self, id_empresa):
        return self.lista_autorizadores

    def autorizador_sugerido(self, ocs, id_empresa):
        return self.sugerido

    def formato_referencia_empresa(self, id_empresa):
        return self.formato

    def contrasenas_de_facturas(self, referencias):
        return [d for d in self.duplicados if d["Referencia"] in referencias
                or any(str(d["Referencia"]).endswith("-" + str(r)) for r in referencias)]

    def contrasenas_de_ocs(self, ocs):
        return [d for d in self.duplicados if str(d.get("OrdenCompra")) in {str(oc) for oc in ocs}]

    def anticipos_de_ocs(self, ocs, id_empresa):
        return {oc: pagos for oc, pagos in self.anticipos.items() if oc in {str(o) for o in ocs}}

    def correos_proveedor(self, codigo, nit, id_empresa):
        return self.correos

    # Estado de las OC en SAP ({oc: {'anulada', 'nit_proveedor'}}); None: toda OC existe y está vigente
    ocs_sap = None

    def estado_ocs_sap(self, ocs, id_empresa):
        if self.ocs_sap is None:
            return {str(oc): {"anulada": False, "nit_proveedor": ""} for oc in ocs}
        return {str(oc): self.ocs_sap[str(oc)] for oc in ocs if str(oc) in self.ocs_sap}

    # OC abiertas del proveedor en SAP ([{'oc', 'total'}]), para corregir una OC mal leída
    abiertas_sap = []

    def ocs_abiertas_de_proveedor_sap(self, nit, id_empresa):
        return list(self.abiertas_sap)

    # Facturas ya registradas en SAP por OC ({oc: [{'numero', 'serie', 'total', 'texto'}]}); vacío por defecto
    facturas_sap = {}

    def facturas_sap_de_ocs(self, ocs, id_empresa):
        return {oc: f for oc, f in self.facturas_sap.items() if oc in {str(o) for o in ocs}}

    def validar_proveedor_por_nit(self, nit, empresa):
        return self.proveedor

    def obtener_condiciones_por_codigo(self, codigo, empresa):
        return self.condiciones


@pytest.fixture
def stod_falso():
    return StodFalso
