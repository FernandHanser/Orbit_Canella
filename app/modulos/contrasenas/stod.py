"""STOD de pruebas, solo lectura: el gerente vigente de las contraseñas que grabó el prototipo y lo que el robot
consulta de STOD y de SAP.

Las consultas son las del prototipo (``stod_db_service.contrasenas_actuales`` y
``autorizadores_stod``, commit ``6e6193b``). Como allí, ``_consultar`` rechaza todo lo que no sea un
``SELECT``: esta conexión nunca modifica STOD.
"""
from __future__ import annotations

import re
from collections.abc import Callable, Iterable
from typing import Any, Protocol

from . import reglas
from .configuracion import ConfiguracionStod

# SQL Server admite hasta 2,100 parámetros por consulta: un rango largo puede traer más contraseñas.
LOTE = 500

_PALABRAS_PROHIBIDAS = re.compile(
    r"\b(INSERT|UPDATE|DELETE|MERGE|DROP|ALTER|EXEC|EXECUTE|TRUNCATE|CREATE|GRANT|INTO)\b", re.I)

_SQL_CONTRASENAS = (
    "SELECT M.Contrasena, M.Estado, M.Fecha, M.IdEmpresa, M.Moneda, M.Serie, M.Numero, M.Autorizador, "
    "(UPPER(A.Nombre) + ' - ' + U.Nombre) AS AutorizadorNombre "
    "FROM CPRO_ContrasenasMaestro M WITH (NOLOCK) "
    "LEFT JOIN CPRO_Autorizadores A WITH (NOLOCK) ON A.Autorizador = M.Autorizador "
    "LEFT JOIN CPRO_Unidades U WITH (NOLOCK) ON U.Unidad = A.Unidad "
    "WHERE M.Contrasena IN ({marcas})")

_SQL_AUTORIZADORES = (
    "SELECT T0.Autorizador, (T0.Nombre + ' - ' + T1.Nombre) AS Nombre, T0.Correo, T0.EnviarCorreo "
    "FROM CPRO_Autorizadores T0 WITH (NOLOCK) INNER JOIN CPRO_Unidades T1 WITH (NOLOCK) ON T0.Unidad = T1.Unidad "
    "WHERE T0.Tipo = 'A' AND T0.Estado = 'A' AND T0.Id_Empresa = ? AND T0.UsuarioBaja IS NULL")


_SQL_EMPRESAS = ("SELECT Id_Empresa, LTRIM(RTRIM(Nombre)) AS Nombre FROM CPRO_Empresa WITH (NOLOCK) "
                 "WHERE Status <> 3 ORDER BY Id_Empresa")

# Para reconocer la empresa de una OC solo cuentan las que tienen SAP: STOD de producción tiene una fila «CANELLA »
# sin servidor (Id 8, creada el 03/09/2026) que por parecido de nombre le quitaba a Canella S.A. (Id 1) sus OC.
_SQL_EMPRESAS_CON_SAP = ("SELECT Id_Empresa, Nombre FROM CPRO_Empresa WITH (NOLOCK) "
                         "WHERE Status <> 3 AND LTRIM(RTRIM(ISNULL(Servidor, ''))) <> '' ORDER BY Id_Empresa")

# «Rep. Diario de Contraseña» de STOD (CPRO_RepContrasenasPA en quetzales y CPRO_RepContrasenasPA$ en dólares),
# más los códigos de contraseña y autorizador para agrupar, como reporte_diario del prototipo.
_SQL_REPORTE = (
    "SELECT T0.Contrasena AS Id, T0.Serie + '-' + CONVERT(VARCHAR, T0.Numero) AS Contrasena, T0.Fecha, "
    "LTRIM(RTRIM(T0.Proveedor)) AS Proveedor, LTRIM(RTRIM(T0.Nombre)) AS ProveedorNombre, T0.Usuario, "
    "LTRIM(RTRIM(T1.Referencia)) AS Referencia, T1.Total, T1.OrdenCompra, T0.Autorizador, "
    "T0.FechaEntregaCheque AS FechaPago, "
    "(UPPER(T2.Nombre) + ' - ' + T3.Nombre) AS AutorizadorNombre "
    "FROM CPRO_ContrasenasMaestro T0 WITH (NOLOCK) "
    "INNER JOIN CPRO_ContrasenasDetalle T1 WITH (NOLOCK) ON T0.Contrasena = T1.Contrasena "
    "INNER JOIN CPRO_Autorizadores T2 WITH (NOLOCK) ON T0.Autorizador = T2.Autorizador "
    "INNER JOIN CPRO_Unidades T3 WITH (NOLOCK) ON T2.Unidad = T3.Unidad "
    "INNER JOIN CPRO_Empresa T4 WITH (NOLOCK) ON T4.Id_Empresa = T0.IdEmpresa "
    "WHERE T0.Fecha >= ? AND T0.Fecha < ? {grupo}"
    "AND T1.Estado = 0 AND T0.Estado = 'P' AND T0.Serie IS NOT NULL AND T0.IdEmpresa = ? AND T0.Moneda = ? "
    "ORDER BY AutorizadorNombre, T0.Serie, T0.Numero, T1.IdDetalle")
# En quetzales, solo los usuarios del grupo del robot (personal de contraseñas); en dólares, sin filtro, como STOD.
_SQL_GRUPO = ("AND UPPER(T0.Usuario) IN (SELECT UPPER(Numero) FROM CPRO_ParametrosDetalle WITH (NOLOCK) WHERE Id_Parametro = "
              "(SELECT TOP 1 Id_Parametro FROM CPRO_ParametrosDetalle WITH (NOLOCK) WHERE UPPER(Numero) = UPPER(?))) ")


class StodNoDisponible(RuntimeError):
    """STOD no respondió. El mensaje se puede mostrar tal cual: no lleva detalles técnicos."""


class FuenteStod(Protocol):
    def contrasenas_actuales(self, ids: Iterable[Any]) -> dict[int, dict]: ...

    def autorizadores(self, id_empresa: int) -> list[dict]: ...

    def empresas_activas(self) -> list[dict]: ...

    def reporte_diario(self, moneda: str, desde, hasta, id_empresa: int, usuario: str) -> list[dict]: ...

    def contrasenas_por_numero(self, serie: str, numero) -> list[dict]: ...

    def creadores_de_ocs(self, ocs, id_empresa: int) -> list[str]: ...

    def contrasenas_de_facturas(self, referencias) -> list[dict]: ...

    def anticipos_de_ocs(self, ordenes_compra, id_empresa: int) -> dict[str, list[dict]]: ...

    def estado_ocs_sap(self, ocs, id_empresa: int) -> dict[str, dict]: ...

    def datos_ocs_sap(self, ocs, id_empresa: int) -> dict[str, dict]: ...


def _conectar_pyodbc(cadena: str, timeout: int):
    import pyodbc

    return pyodbc.connect(cadena, timeout=timeout)


# ---------------------------------------------------------------- consultas del robot (spec 005)
# Copia de stod_db_service.py del prototipo. Además de los SELECT, el robot llama dos procedimientos de lectura de
# STOD (los mismos que usa su pantalla de contraseñas). Se ejecutan solo esos dos, dentro de una transacción que
# siempre se revierte: aunque un procedimiento escribiera algo, no queda en STOD.
_PROCEDIMIENTOS_DE_LECTURA = {
    "CPRO_ValidarProveedor": (
        "DECLARE @MensajeTipo INT; DECLARE @MensajeDescripcion VARCHAR(200); "
        "EXEC CPRO_ValidarProveedor @NIT = ?, @IDEMPRESA = ?, @Usuario = ?, "
        "@MensajeTipo = @MensajeTipo OUTPUT, @MensajeDescripcion = @MensajeDescripcion OUTPUT;"),
    "CPRO_ObtenerDiasPagoCode": (
        "DECLARE @MensajeTipo INT; DECLARE @MensajeDescripcion VARCHAR(200); "
        "EXEC CPRO_ObtenerDiasPagoCode @CODE = ?, @IDEMPRESA = ?, @Usuario = ?, "
        "@MensajeTipo = @MensajeTipo OUTPUT, @MensajeDescripcion = @MensajeDescripcion OUTPUT;"),
}

# Tabla de correos de proveedores según la empresa (misma lógica que CPRO_ObtenerCorreoProveedor)
_TABLAS_CORREO = {1: "CPRO_ContrasenasProveedores", 2: "CPRO_ContrasenasProveedores_TALLER",
                  3: "CPRO_ContrasenasProveedores_SOLUCIONES", 4: "CPRO_ContrasenasProveedores_MAQUIPOS",
                  5: "CPRO_ContrasenasProveedores_Vesa", 6: "CPRO_ContrasenasProveedores_INVERCA"}


def _normal_empresa(texto) -> str:
    import unicodedata
    texto = unicodedata.normalize("NFKD", str(texto or "")).encode("ascii", "ignore").decode().upper()
    return re.sub(r"[^A-Z0-9]+", " ", texto).strip()


class ConsultasRobot:
    """Lo que el robot lee de STOD y de SAP (por los servidores vinculados de STOD). Se mezcla en ``StodPruebas``."""

    def _procedimiento(self, nombre: str, params: Iterable[Any]) -> dict | None:
        """Primera fila de uno de los procedimientos de lectura permitidos, o None."""
        sql = _PROCEDIMIENTOS_DE_LECTURA[nombre]
        try:
            conexion = self._conectar(self._cadena(), self._config.timeout)
        except Exception as exc:
            raise StodNoDisponible(f"No se pudo consultar {self._config.nombre}.") from exc
        try:
            conexion.autocommit = False
            cursor = conexion.cursor()
            cursor.execute(sql, tuple(params))
            fila = cursor.fetchone() if cursor.description else None
            return dict(zip([d[0] for d in cursor.description], fila)) if fila else None
        except Exception as exc:
            raise StodNoDisponible(f"No se pudo consultar {self._config.nombre}.") from exc
        finally:
            for paso in (conexion.rollback, conexion.close):
                try:
                    paso()
                except Exception:
                    pass

    def obtener_empresas(self) -> dict[str, int]:
        """Catálogo de CPRO_Empresa: nombre en mayúsculas → Id_Empresa. Vacío si STOD no responde. Con dos filas del
        mismo nombre queda la de menor Id_Empresa."""
        try:
            empresas: dict[str, int] = {}
            for f in self._consultar(_SQL_EMPRESAS_CON_SAP):
                empresas.setdefault(str(f["Nombre"]).strip().upper(), f["Id_Empresa"])
            return empresas
        except StodNoDisponible:
            return {}

    def buscar_id_empresa(self, nombre_empresa_ocr) -> int:
        """Id_Empresa del nombre leído en la OC; si no se reconoce, 1 (Canella), como el prototipo."""
        if not nombre_empresa_ocr or nombre_empresa_ocr == "EMPRESA_DESCONOCIDA":
            return 1
        empresas = self.obtener_empresas()
        ocr_upper = nombre_empresa_ocr.upper()
        if ocr_upper in empresas:
            return empresas[ocr_upper]
        for nombre_db, id_emp in empresas.items():
            if nombre_db in ocr_upper or ocr_upper in nombre_db:
                return id_emp
        return 1

    def validar_proveedor_por_nit(self, nit, nombre_empresa_ocr) -> dict:
        """CPRO_ValidarProveedor con el NIT tal como se leyó, sin signos y con el guion antes del último dígito.
        Devuelve ``{exito, nombre_proveedor, codigo_proveedor}`` o ``{exito: False, error}``."""
        id_empresa = self.buscar_id_empresa(nombre_empresa_ocr)
        try:
            nit_limpio = "".join(c for c in nit if c.isalnum())
            intentos = [nit] + ([nit_limpio] if nit_limpio else []) + \
                ([nit_limpio[:-1] + "-" + nit_limpio[-1]] if len(nit_limpio) > 1 else [])
            for valor in intentos:
                fila = self._procedimiento("CPRO_ValidarProveedor", (valor, id_empresa, self.usuario_robot))
                if fila and fila.get("STOD_Mensaje") and str(fila["STOD_Mensaje"]).strip() != "":
                    return {"exito": True, "nombre_proveedor": fila["STOD_Mensaje"], "codigo_proveedor": fila.get("Codigo")}
            return {"exito": False, "error": "Proveedor no encontrado o inactivo en STOD."}
        except StodNoDisponible as exc:
            return {"exito": False, "error": str(exc)}

    def obtener_condiciones_por_codigo(self, codigo, nombre_empresa_ocr) -> dict:
        """CPRO_ObtenerDiasPagoCode: días de crédito, forma de pago y moneda del proveedor."""
        id_empresa = self.buscar_id_empresa(nombre_empresa_ocr)
        try:
            fila = self._procedimiento("CPRO_ObtenerDiasPagoCode", (codigo, id_empresa, self.usuario_robot))
        except StodNoDisponible as exc:
            return {"exito": False, "error": str(exc)}
        if not fila:
            return {"exito": False, "error": "No se encontraron condiciones para este Código."}
        return {"exito": True, "dias_credito": fila.get("Dias"), "forma_pago": fila.get("STOD_Mensaje"),
                "moneda": fila.get("Moneda")}

    def empresa_stod(self, nombre_empresa_ocr) -> dict | None:
        """Empresa de STOD del nombre leído en la OC, o None si no se reconoce (sin suponer Canella)."""
        nombre = _normal_empresa(nombre_empresa_ocr)
        if not nombre or nombre == "EMPRESA DESCONOCIDA":
            return None
        empresas = self._consultar(_SQL_EMPRESAS_CON_SAP)
        for e in empresas:
            if _normal_empresa(e["Nombre"]) == nombre:
                return e
        # Por la palabra principal ("CANELLA S.A." y "CANELLA SOCIEDAD ANONIMA")
        for e in empresas:
            principal = _normal_empresa(e["Nombre"]).split(" ")[0]
            if len(principal) >= 4 and principal in nombre.split(" "):
                return e
        return None

    def autorizadores_stod(self, id_empresa: int) -> list[dict]:
        return self.autorizadores(id_empresa)

    def datos_ocs_sap(self, ocs, id_empresa: int) -> dict[str, dict]:
        """Datos de las OC en SAP: quién la hizo, total, moneda, condición de pago, proveedor (NIT = OCRD.AddID, el
        campo con que CPRO_ValidarProveedor busca al proveedor), el monto por centro de beneficio y los gastos de una
        liquidación sin factura (``gastos_sin_factura``, si los hay). Las que no están en SAP no aparecen."""
        ocs = sorted({int(oc) for oc in ocs if re.fullmatch(r"[0-9]{1,9}", str(oc or ""))})
        sap = self._sap_empresa(id_empresa) if ocs else None
        if not sap:
            return {}
        datos: dict[str, dict] = {}
        for inicio in range(0, len(ocs), LOTE):
            bloque = ocs[inicio:inicio + LOTE]
            for f in self._consultar(
                    f"SELECT O.DocNum, O.DocCur, O.DocTotal, O.DocTotalFC, O.CardCode, O.CardName, U.U_NAME, C.AddID, "
                    f"O.DocStatus, O.DocDate, CAST(O.Comments AS NVARCHAR(254)) AS Comentario, T.PymntGroup "
                    f"FROM {sap}.OPOR O WITH (NOLOCK) LEFT JOIN {sap}.OUSR U WITH (NOLOCK) ON U.USERID = O.UserSign "
                    f"LEFT JOIN {sap}.OCRD C WITH (NOLOCK) ON C.CardCode = O.CardCode "
                    f"LEFT JOIN {sap}.OCTG T WITH (NOLOCK) ON T.GroupNum = O.GroupNum "
                    f"WHERE O.CANCELED = 'N' AND O.DocNum IN ({','.join('?' * len(bloque))})", bloque):
                local = str(f["DocCur"] or "").strip().upper() in ("GTQ", "QTZ", "Q", "")
                total = f["DocTotal"] if local or not f["DocTotalFC"] else f["DocTotalFC"]
                datos[str(f["DocNum"])] = {"realizada_por": str(f["U_NAME"] or "").strip() or None,
                                           "total": float(total or 0), "moneda": str(f["DocCur"] or "").strip(),
                                           "codigo_proveedor": str(f["CardCode"] or "").strip(),
                                           "proveedor": str(f["CardName"] or "").strip(),
                                           "nit_proveedor": str(f["AddID"] or "").strip(),
                                           "abierta": str(f["DocStatus"] or "").strip().upper() == "O",
                                           "fecha": f["DocDate"], "comentario": str(f["Comentario"] or "").strip(),
                                           "condicion_pago": str(f["PymntGroup"] or "").strip() or None,
                                           "centros": {}, "cuentas": {}}
            for f in self._consultar(
                    f"SELECT O.DocNum, L.OcrCode, SUM(ABS(L.LineTotal)) AS Monto FROM {sap}.POR1 L WITH (NOLOCK) "
                    f"JOIN {sap}.OPOR O WITH (NOLOCK) ON O.DocEntry = L.DocEntry "
                    f"WHERE O.CANCELED = 'N' AND O.DocNum IN ({','.join('?' * len(bloque))}) "
                    f"GROUP BY O.DocNum, L.OcrCode", bloque):
                centro = str(f["OcrCode"] or "").strip()
                if str(f["DocNum"]) in datos and centro:
                    datos[str(f["DocNum"])]["centros"][centro] = float(f["Monto"] or 0)
            # Primer dígito de la cuenta contable de cada línea (el código que se ve en SAP es OACT.FormatCode):
            # decide si la contraseña se crea sola, espera a Tesorería o se rechaza (reglas.motivo_por_cuenta)
            cuenta = "LEFT(ISNULL(NULLIF(A.FormatCode, ''), L.AcctCode), 1)"
            for f in self._consultar(
                    f"SELECT O.DocNum, {cuenta} AS Cuenta, SUM(ABS(L.LineTotal)) AS Monto FROM {sap}.POR1 L WITH (NOLOCK) "
                    f"JOIN {sap}.OPOR O WITH (NOLOCK) ON O.DocEntry = L.DocEntry "
                    f"LEFT JOIN {sap}.OACT A WITH (NOLOCK) ON A.AcctCode = L.AcctCode "
                    f"WHERE O.CANCELED = 'N' AND O.DocNum IN ({','.join('?' * len(bloque))}) "
                    f"GROUP BY O.DocNum, {cuenta}", bloque):
                if str(f["DocNum"]) in datos:
                    datos[str(f["DocNum"])]["cuentas"][str(f["Cuenta"] or "").strip()] = float(f["Monto"] or 0)
            # Gastos de la liquidación de la gestora de placas (reglas.CUENTAS_GASTOS_DE_LIQUIDACION), con impuesto y
            # en la moneda de la OC, como su total
            formato = "ISNULL(NULLIF(A.FormatCode, ''), L.AcctCode)"
            de_liquidacion = " OR ".join(f"{formato} LIKE '{c}%'" for c in reglas.CUENTAS_GASTOS_DE_LIQUIDACION)
            for f in self._consultar(
                    f"SELECT O.DocNum, SUM(L.GTotal) AS GastosLocal, SUM(L.GTotalFC) AS GastosExtranjera "
                    f"FROM {sap}.POR1 L WITH (NOLOCK) JOIN {sap}.OPOR O WITH (NOLOCK) ON O.DocEntry = L.DocEntry "
                    f"LEFT JOIN {sap}.OACT A WITH (NOLOCK) ON A.AcctCode = L.AcctCode "
                    f"WHERE O.CANCELED = 'N' AND O.DocNum IN ({','.join('?' * len(bloque))}) AND ({de_liquidacion}) "
                    f"GROUP BY O.DocNum", bloque):
                d = datos.get(str(f["DocNum"]))
                if d:
                    local = d["moneda"].upper() in ("GTQ", "QTZ", "Q", "") or not f["GastosExtranjera"]
                    d["gastos_sin_factura"] = round(float((f["GastosLocal"] if local else f["GastosExtranjera"]) or 0), 2)
        return datos

    def estado_ocs_sap(self, ocs, id_empresa: int) -> dict[str, dict]:
        """Si cada OC existe en SAP, aunque esté anulada: ``{oc: {"anulada", "nit_proveedor"}}``. Las que no existen
        no aparecen. Es el candado antes de grabar: una contraseña solo se crea con OC vigentes de su proveedor."""
        ocs = sorted({int(oc) for oc in ocs if re.fullmatch(r"[0-9]{1,9}", str(oc or ""))})
        sap = self._sap_empresa(id_empresa) if ocs else None
        if not sap:
            return {}
        datos: dict[str, dict] = {}
        for inicio in range(0, len(ocs), LOTE):
            bloque = ocs[inicio:inicio + LOTE]
            for f in self._consultar(
                    f"SELECT O.DocNum, O.CANCELED, C.AddID FROM {sap}.OPOR O WITH (NOLOCK) "
                    f"LEFT JOIN {sap}.OCRD C WITH (NOLOCK) ON C.CardCode = O.CardCode "
                    f"WHERE O.DocNum IN ({','.join('?' * len(bloque))})", bloque):
                anulada = str(f["CANCELED"] or "").strip().upper() != "N"
                previa = datos.get(str(f["DocNum"]))
                # Con el mismo DocNum puede haber una anulada y otra vigente: cuenta la vigente
                if previa is None or (previa["anulada"] and not anulada):
                    datos[str(f["DocNum"])] = {"anulada": anulada, "nit_proveedor": str(f["AddID"] or "").strip()}
        return datos

    def ocs_abiertas_de_proveedor_sap(self, nit, id_empresa: int) -> list[dict]:
        """OC abiertas y no anuladas en SAP del proveedor de ese NIT (OCRD.AddID): ``[{"oc", "total"}]``."""
        nit = re.sub(r"[^0-9K]", "", str(nit or "").upper())
        sap = self._sap_empresa(id_empresa) if nit else None
        if not sap:
            return []
        salida = []
        for f in self._consultar(
                f"SELECT O.DocNum, O.DocCur, O.DocTotal, O.DocTotalFC FROM {sap}.OPOR O WITH (NOLOCK) "
                f"JOIN {sap}.OCRD C WITH (NOLOCK) ON C.CardCode = O.CardCode "
                f"WHERE O.CANCELED = 'N' AND O.DocStatus = 'O' "
                f"AND REPLACE(REPLACE(UPPER(C.AddID), '-', ''), ' ', '') = ?", (nit,)):
            local = str(f["DocCur"] or "").strip().upper() in ("GTQ", "QTZ", "Q", "")
            total = f["DocTotal"] if local or not f["DocTotalFC"] else f["DocTotalFC"]
            salida.append({"oc": str(f["DocNum"]), "total": float(total or 0)})
        return salida

    def facturas_sap_de_ocs(self, ocs, id_empresa: int) -> dict[str, list[dict]]:
        """Facturas de proveedor ya registradas en SAP (OPCH no canceladas) que vienen de esas OC:
        ``{oc: [{numero, serie, total, texto}]}``. El total incluye las retenciones, como el de la factura."""
        ocs = sorted({str(int(oc)) for oc in ocs if re.fullmatch(r"[0-9]{1,9}", str(oc or ""))})
        sap = self._sap_empresa(id_empresa) if ocs else None
        if not sap:
            return {}
        salida: dict[str, list[dict]] = {}
        for inicio in range(0, len(ocs), LOTE):
            bloque = ocs[inicio:inicio + LOTE]
            for f in self._consultar(
                    f"SELECT DISTINCT P.BaseRef, O.DocEntry, O.NumAtCard, O.DocCur, O.DocTotal, O.DocTotalFC, O.WTSum, O.WTSumFC "
                    f"FROM {sap}.PCH1 P WITH (NOLOCK) JOIN {sap}.OPCH O WITH (NOLOCK) ON O.DocEntry = P.DocEntry "
                    f"WHERE P.BaseType = 22 AND O.CANCELED = 'N' AND P.BaseRef IN ({','.join('?' * len(bloque))})", bloque):
                texto = str(f["NumAtCard"] or "").strip().upper()
                numero = re.search(r"(\d+)\s*$", texto)
                serie = re.match(r"^([0-9A-F]{8})\W", texto)
                local = str(f["DocCur"] or "").strip().upper() in ("GTQ", "QTZ", "Q", "")
                total = (float(f["DocTotal"] or 0) + float(f["WTSum"] or 0)) if local else \
                    (float(f["DocTotalFC"] or 0) + float(f["WTSumFC"] or 0))
                salida.setdefault(str(f["BaseRef"]).strip(), []).append({
                    "numero": numero.group(1).lstrip("0") if numero else None, "serie": serie.group(1) if serie else None,
                    "total": round(total, 2), "texto": texto})
        return salida

    def ocs_parecidas_sap(self, oc, codigo_proveedor, fecha, comentario, id_empresa: int) -> list[dict]:
        """OC abiertas con total del mismo proveedor, día y comentario: pista cuando llega una OC en cero (suele
        tener una «gemela» con el total real). Hasta 5."""
        sap = self._sap_empresa(id_empresa) if codigo_proveedor and fecha else None
        if not sap:
            return []
        filas = self._consultar(
            f"SELECT TOP 5 O.DocNum, O.DocCur, O.DocTotal, O.DocTotalFC FROM {sap}.OPOR O WITH (NOLOCK) "
            f"WHERE O.CANCELED = 'N' AND O.DocStatus = 'O' AND O.DocTotal > 0 AND O.CardCode = ? AND O.DocDate = ? "
            f"AND ISNULL(CAST(O.Comments AS NVARCHAR(254)), '') = ? AND O.DocNum <> ? ORDER BY O.DocNum",
            (codigo_proveedor, fecha, comentario or "", int(oc)))
        salida = []
        for f in filas:
            local = str(f["DocCur"] or "").strip().upper() in ("GTQ", "QTZ", "Q", "")
            salida.append({"oc": str(f["DocNum"]), "moneda": str(f["DocCur"] or "").strip(),
                           "total": float((f["DocTotal"] if local or not f["DocTotalFC"] else f["DocTotalFC"]) or 0)})
        return salida

    def autorizador_sugerido(self, ocs, id_empresa: int) -> dict | None:
        """Gerente para las OC de una persona sin gerente en Autorizadores: el más usado en las contraseñas vigentes de
        sus OC de los últimos 2 años o, si no hay, la unidad de STOD de su departamento en SAP si tiene un solo
        autorizador activo."""
        import unicodedata
        ocs = [int(oc) for oc in ocs if re.fullmatch(r"[0-9]{1,9}", str(oc or ""))]
        sap = self._sap_empresa(id_empresa) if ocs else None
        if not sap:
            return None
        creadores = self._consultar(
            f"SELECT DISTINCT O.UserSign, U.U_NAME, D.Name AS Depto FROM {sap}.OPOR O WITH (NOLOCK) "
            f"LEFT JOIN {sap}.OUSR U WITH (NOLOCK) ON U.USERID = O.UserSign "
            f"LEFT JOIN {sap}.OUDP D WITH (NOLOCK) ON D.Code = U.Department "
            f"WHERE O.DocNum IN ({','.join('?' * len(ocs))})", ocs)
        if len(creadores) != 1:
            return None
        creador = creadores[0]
        realizador = str(creador["U_NAME"] or "").strip()
        activos = {a["Autorizador"]: a["Nombre"].strip() for a in self.autorizadores_stod(id_empresa)}
        historia = self._consultar(
            "SELECT M.Autorizador, COUNT(DISTINCT M.Contrasena) AS Veces, MAX(M.Fecha) AS Ultima "
            "FROM CPRO_ContrasenasDetalle D WITH (NOLOCK) "
            "INNER JOIN CPRO_ContrasenasMaestro M WITH (NOLOCK) ON M.Contrasena = D.Contrasena "
            "WHERE M.IdEmpresa = ? AND M.Estado = 'P' AND D.OrdenCompra IN ("
            f"  SELECT DocNum FROM {sap}.OPOR WITH (NOLOCK) WHERE UserSign = ? AND DocDate >= DATEADD(YEAR, -2, GETDATE())) "
            "GROUP BY M.Autorizador ORDER BY COUNT(DISTINCT M.Contrasena) DESC, MAX(M.Fecha) DESC",
            (id_empresa, creador["UserSign"]))
        total = sum(h["Veces"] for h in historia)
        for h in historia:
            if h["Autorizador"] in activos:
                return {"codigo": h["Autorizador"], "nombre": activos[h["Autorizador"]], "fuente": "historial",
                        "realizador": realizador, "veces": h["Veces"], "total": total}

        def palabras(texto):
            texto = unicodedata.normalize("NFKD", str(texto or "")).encode("ascii", "ignore").decode().upper()
            return set(re.sub(r"[^A-Z0-9]+", " ", texto).split())
        area = palabras(creador["Depto"]) | palabras(realizador.split(" - ")[0] if " - " in realizador else "")
        unidades: dict[str, list] = {}
        for f in self._consultar(
                "SELECT T1.Nombre AS Unidad, T0.Autorizador FROM CPRO_Autorizadores T0 WITH (NOLOCK) "
                "INNER JOIN CPRO_Unidades T1 WITH (NOLOCK) ON T0.Unidad = T1.Unidad "
                "WHERE T0.Tipo = 'A' AND T0.Estado = 'A' AND T0.Id_Empresa = ? AND T0.UsuarioBaja IS NULL", (id_empresa,)):
            unidades.setdefault(f["Unidad"].strip(), []).append(f["Autorizador"])
        # Gana la unidad de más palabras cuyo nombre completo está en el área ("MERCADEO ISUZU" sobre "ISUZU")
        candidatas = [u for u in unidades if palabras(u) and palabras(u) <= area]
        mayor = max((len(palabras(u)) for u in candidatas), default=0)
        candidatas = [u for u in candidatas if len(palabras(u)) == mayor]
        if len(candidatas) == 1 and len(unidades[candidatas[0]]) == 1:
            codigo = unidades[candidatas[0]][0]
            return {"codigo": codigo, "nombre": activos.get(codigo, candidatas[0]), "fuente": "unidad",
                    "realizador": realizador, "departamento": str(creador["Depto"] or "").strip(), "unidad": candidatas[0]}
        return None

    def correos_proveedor(self, codigo_proveedor, nit, id_empresa) -> list[str]:
        return self.datos_correo_proveedor(codigo_proveedor, nit, id_empresa)["correos"]

    def datos_correo_proveedor(self, codigo_proveedor, nit, id_empresa) -> dict:
        """Nombre y correos del proveedor de la tabla por empresa que lee CPRO_ObtenerCorreoProveedor."""
        tabla = _TABLAS_CORREO.get(int(id_empresa or 0))
        if not tabla:
            return {"nombre": None, "correos": []}
        filas = self._consultar(
            f"SELECT TOP 1 NombreProveedor, CorreoElectronico FROM {tabla} WITH (NOLOCK) "
            "WHERE CodigoProveedor = ? AND Id_Empresa = ? AND (Nit = ? OR Nit IS NULL)", (codigo_proveedor, id_empresa, nit))
        texto = str(filas[0]["CorreoElectronico"] or "") if filas else ""
        return {"nombre": str(filas[0]["NombreProveedor"] or "").strip() or None if filas else None,
                "correos": [c.strip() for c in texto.replace(";", ",").split(",") if "@" in c]}

    def correo_usuario_stod(self, usuario) -> str | None:
        """Correo del usuario de STOD, como lo busca CPRO_ObtenerCorreoProveedor."""
        if not usuario:
            return None
        filas = self._consultar(
            "SELECT TOP 1 T1.Email FROM aspnet_Users T0 WITH (NOLOCK) "
            "INNER JOIN aspnet_Membership T1 WITH (NOLOCK) ON T1.UserId = T0.UserId WHERE T0.LoweredUserName = ?",
            (str(usuario).strip().lower(),))
        return (str(filas[0]["Email"] or "").strip() or None) if filas else None

    def formato_referencia_empresa(self, id_empresa) -> str:
        """'SERIE-NUMERO' o 'NUMERO': el formato de referencia que más usa la empresa en sus últimas contraseñas."""
        filas = self._consultar(
            "SELECT SUM(CASE WHEN X.Referencia LIKE '%-%' THEN 1 ELSE 0 END) AS con_serie, COUNT(*) AS total "
            "FROM (SELECT TOP 300 T0.Referencia FROM CPRO_ContrasenasDetalle T0 WITH (NOLOCK) "
            "INNER JOIN CPRO_ContrasenasMaestro T1 WITH (NOLOCK) ON T1.Contrasena = T0.Contrasena "
            "WHERE T1.IdEmpresa = ? AND T1.Serie IS NOT NULL ORDER BY T1.Contrasena DESC) X", (id_empresa,))
        if not filas or not filas[0]["total"]:
            return "NUMERO"
        return "SERIE-NUMERO" if filas[0]["con_serie"] * 2 > filas[0]["total"] else "NUMERO"


class StodPruebas(ConsultasRobot):
    def __init__(self, config: ConfiguracionStod, conectar: Callable[..., Any] | None = None):
        self._config = config
        self._conectar = conectar or _conectar_pyodbc

    def _cadena(self) -> str:
        c = self._config
        return (f"DRIVER={{{c.driver}}};SERVER={c.servidor};DATABASE={c.base};"
                f"UID={c.usuario};PWD={c.contrasena};TrustServerCertificate=yes;")

    def _consultar(self, sql: str, params: Iterable[Any] = ()) -> list[dict]:
        if not re.match(r"^\s*SELECT\b", sql, re.I) or ";" in sql or _PALABRAS_PROHIBIDAS.search(sql):
            raise ValueError("En STOD solo se permiten consultas SELECT.")
        return self._leer(sql, params)

    def cuerpo_correo_contrasena(self) -> str:
        """HTML del correo de la contraseña tal como lo arma hoy STOD: UTILS.dbo.usp_GetEmailBody('ContrasenaProveedor'),
        que solo lee (revisado el 15/12/2026). Es la única ejecución de un procedimiento que se permite en esta clase."""
        filas = self._consultar("SELECT TOP 1 name FROM sys.servers WHERE data_source = ? AND is_data_access_enabled = 1",
                                (self._config.servidor_utils,))
        nombre = str(filas[0]["name"]).strip() if filas else ""
        if not re.fullmatch(r"[\w.\-]+", nombre):
            raise StodNoDisponible("STOD no tiene acceso al servidor donde arma el texto de sus correos.")
        filas = self._leer(f"SELECT BodyHtml FROM OPENQUERY([{nombre}], "
                           "'EXEC UTILS.dbo.usp_GetEmailBody ''ContrasenaProveedor''')")
        html = str(filas[0]["BodyHtml"] or "") if filas else ""
        if "recepción de documentos" not in html:
            raise StodNoDisponible("STOD devolvió el texto del correo vacío o con otro formato.")
        return html

    def _leer(self, sql: str, params: Iterable[Any] = ()) -> list[dict]:
        try:
            conexion = self._conectar(self._cadena(), self._config.timeout)
        except Exception as exc:
            # El error del driver puede traer la cadena de conexión: no se propaga su texto.
            raise StodNoDisponible(f"No se pudo consultar {self._config.nombre}.") from exc
        try:
            cursor = conexion.cursor()
            cursor.execute(sql, tuple(params))
            columnas = [d[0] for d in cursor.description or ()]
            return [dict(zip(columnas, fila)) for fila in cursor.fetchall()]
        except Exception as exc:
            raise StodNoDisponible(f"No se pudo consultar {self._config.nombre}.") from exc
        finally:
            try:
                conexion.close()
            except Exception:
                pass

    def contrasenas_actuales(self, ids: Iterable[Any]) -> dict[int, dict]:
        """Estado actual y gerente vigente de cada contraseña por su id interno de STOD."""
        ids = sorted({int(i) for i in ids if str(i or "").isdigit()})
        actuales: dict[int, dict] = {}
        for inicio in range(0, len(ids), LOTE):
            lote = ids[inicio:inicio + LOTE]
            filas = self._consultar(_SQL_CONTRASENAS.format(marcas=",".join("?" * len(lote))), lote)
            actuales.update({f["Contrasena"]: f for f in filas})
        return actuales

    def autorizadores(self, id_empresa: int) -> list[dict]:
        """Autorizadores tipo A activos de la empresa, con su nombre y unidad."""
        return self._consultar(_SQL_AUTORIZADORES, (id_empresa,))


    @property
    def usuario_robot(self) -> str:
        return self._config.usuario_robot

    def empresas_activas(self) -> list[dict]:
        return self._consultar(_SQL_EMPRESAS)

    def reporte_diario(self, moneda: str, desde, hasta, id_empresa: int, usuario: str) -> list[dict]:
        """Facturas de las contraseñas vigentes del rango, de todos los gerentes."""
        from datetime import datetime, timedelta
        # El controlador ODBC no acepta parámetros de tipo date: van como datetime a medianoche.
        desde = datetime(desde.year, desde.month, desde.day)
        hasta = datetime(hasta.year, hasta.month, hasta.day) + timedelta(days=1)
        grupo = "" if moneda == "$" else _SQL_GRUPO
        return self._consultar(_SQL_REPORTE.format(grupo=grupo),
                               (desde, hasta, *([usuario] if grupo else []), int(id_empresa), moneda))


    def contrasenas_por_numero(self, serie: str, numero) -> list[dict]:
        """Contraseñas con esa serie y número, con su detalle. Puede haber más de una: STOD tiene números
        repetidos, y sus procedimientos de cambio y anulación las tocarían todas."""
        filas = self._consultar(
            "SELECT M.Contrasena, M.IdEmpresa, E.Nombre AS Empresa, M.Serie, M.Numero, M.Estado, M.Fecha, "
            "M.Proveedor, M.Nombre, M.Moneda, M.Usuario, M.Autorizador, (A.Nombre + ' - ' + U.Nombre) AS AutorizadorNombre, "
            "M.Anu_Descripcion, M.Anu_Fecha, M.Anu_Usuario "
            "FROM CPRO_ContrasenasMaestro M WITH (NOLOCK) "
            "LEFT JOIN CPRO_Empresa E WITH (NOLOCK) ON E.Id_Empresa = M.IdEmpresa "
            "LEFT JOIN CPRO_Autorizadores A WITH (NOLOCK) ON A.Autorizador = M.Autorizador "
            "LEFT JOIN CPRO_Unidades U WITH (NOLOCK) ON U.Unidad = A.Unidad "
            "WHERE LTRIM(RTRIM(M.Serie)) = ? AND M.Numero = ? ORDER BY M.Contrasena", (str(serie).strip(), int(numero)))
        for f in filas:
            f["lineas"] = self._consultar(
                "SELECT LTRIM(RTRIM(Referencia)) AS Referencia, Total, OrdenCompra, Estado "
                "FROM CPRO_ContrasenasDetalle WITH (NOLOCK) WHERE Contrasena = ? ORDER BY IdDetalle", (f["Contrasena"],))
        return filas

    def _sap_empresa(self, id_empresa: int) -> str | None:
        """Prefijo ``[servidor].[base].dbo`` del SAP de la empresa (servidor vinculado de STOD), o ``None``."""
        empresa = self._consultar("SELECT Servidor, Base_Datos FROM CPRO_Empresa WHERE Id_Empresa = ?", (id_empresa,))
        if not empresa:
            return None
        servidor, base = str(empresa[0]["Servidor"] or "").strip(), str(empresa[0]["Base_Datos"] or "").strip()
        # Vienen de CPRO_Empresa y se usan como identificadores: se validan antes.
        if not re.fullmatch(r"[\w.\-]+", servidor) or not re.fullmatch(r"[\w.\-]+", base):
            raise ValueError(f"Servidor o base de SAP no válidos para la empresa {id_empresa}")
        return f"[{servidor}].[{base}].dbo"

    def creadores_de_ocs(self, ocs, id_empresa: int) -> list[str]:
        """Usuarios de SAP («OC realizada por») que crearon esas OC."""
        ocs = sorted({int(oc) for oc in ocs if re.fullmatch(r"[0-9]{1,9}", str(oc or ""))})
        sap = self._sap_empresa(id_empresa) if ocs else None
        if not sap:
            return []
        filas = self._consultar(
            f"SELECT DISTINCT U.U_NAME FROM {sap}.OPOR O WITH (NOLOCK) "
            f"INNER JOIN {sap}.OUSR U WITH (NOLOCK) ON U.USERID = O.UserSign "
            f"WHERE O.DocNum IN ({','.join('?' * len(ocs))})", ocs)
        return sorted({str(f["U_NAME"]).strip() for f in filas if str(f["U_NAME"] or "").strip()})

    def contrasenas_de_facturas(self, referencias) -> list[dict]:
        """Contraseñas vigentes (Estado 'P') que ya incluyen alguna de las facturas, con la referencia exacta o
        con el formato «SERIE-NÚMERO»."""
        refs = [str(r).strip() for r in referencias if str(r or "").strip()]
        filas = []
        for inicio in range(0, len(refs), LOTE // 2):   # dos parámetros por factura
            lote = refs[inicio:inicio + LOTE // 2]
            condiciones = " OR ".join(["LTRIM(RTRIM(T0.Referencia)) = ? OR LTRIM(RTRIM(T0.Referencia)) LIKE ?"] * len(lote))
            filas += self._consultar(
                "SELECT T1.Contrasena, T1.IdEmpresa, T1.Serie, T1.Numero, T1.Proveedor, T1.Fecha, "
                "LTRIM(RTRIM(T0.Referencia)) AS Referencia, T0.Total, T0.OrdenCompra "
                "FROM CPRO_ContrasenasDetalle T0 WITH (NOLOCK) "
                "INNER JOIN CPRO_ContrasenasMaestro T1 WITH (NOLOCK) ON T1.Contrasena = T0.Contrasena "
                f"WHERE T1.Estado = 'P' AND ({condiciones})", [p for r in lote for p in (r, f"%-{r}")])
        return filas

    def contrasenas_de_ocs(self, ocs) -> list[dict]:
        """Facturas que ya están en contraseñas vigentes (Estado 'P', aunque ya estén pagadas) de estas OC."""
        numeros = sorted({int(oc) for oc in ocs if re.fullmatch(r"[0-9]{1,9}", str(oc or "").strip())})
        filas = []
        for inicio in range(0, len(numeros), LOTE):
            lote = numeros[inicio:inicio + LOTE]
            filas += self._consultar(
                "SELECT T1.Contrasena, T1.Serie, T1.Numero, T1.Proveedor, LTRIM(RTRIM(T0.Referencia)) AS Referencia, "
                "T0.Total, T0.OrdenCompra FROM CPRO_ContrasenasDetalle T0 WITH (NOLOCK) "
                "INNER JOIN CPRO_ContrasenasMaestro T1 WITH (NOLOCK) ON T1.Contrasena = T0.Contrasena "
                f"WHERE T1.Estado = 'P' AND T0.OrdenCompra IN ({','.join('?' * len(lote))})", lote)
        return filas

    def anticipos_de_ocs(self, ordenes_compra, id_empresa: int) -> dict[str, list[dict]]:
        """Pagos (anticipos) no cancelados en SAP por OC, como CPRO_FacturaContrasenaDetalle_vali de STOD:
        ``{oc: [hasta 5 pagos]}``."""
        ocs = sorted({str(oc) for oc in ordenes_compra if str(oc or "").strip()})
        sap = self._sap_empresa(id_empresa) if ocs else None
        if not sap:
            return {}
        anticipos: dict[str, list[dict]] = {}
        for inicio in range(0, len(ocs), LOTE):
            lote = ocs[inicio:inicio + LOTE]
            for fila in self._consultar(f"SELECT DocNum, DocTotal, DocDate, U_OCDocNum FROM {sap}.OVPM WITH (NOLOCK) "
                                        f"WHERE Canceled = 'N' AND U_OCDocNum IN ({','.join('?' * len(lote))})", lote):
                pagos = anticipos.setdefault(str(fila.pop("U_OCDocNum")).strip(), [])
                if len(pagos) < 5:
                    pagos.append(fila)
        return anticipos
