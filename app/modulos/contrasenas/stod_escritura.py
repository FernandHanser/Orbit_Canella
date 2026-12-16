"""Escrituras en STOD: cambiar el autorizador, anular una contraseña y grabar una nueva.

Copia fiel de ``cambiar_autorizador`` y ``anular_contrasena`` de ``stod_db_service.py`` del prototipo (commit
``6e6193b``). Autorizado por el responsable el 02/12/2026, solo para STOD de pruebas (constitución, principio 5).
``grabar_contrasena`` (P1 + P2, copia de la del prototipo) solo se usa con ``CONTRASENAS_STOD_GRABAR`` encendido.

Los procedimientos oficiales (``CPRO_CambiarAutorizador``, ``CPRO_AnularContrasenas``) buscan la contraseña por
«Serie-Número» sin mirar empresa ni estado, y el de anular responde «satisfactoriamente» aunque no anule nada. Por
eso, dentro de una transacción y con la fila bloqueada, antes se comprueba lo que ellos no comprueban, y después,
que el cambio quedó grabado. Si algo falla se deshace todo.

Candado doble: el servidor configurado tiene que ser el de pruebas (128.1.200.70) o el de producción
(128.1.200.180), y la conexión real tiene que responder su servidor y base (SRV-DESAIT5 o SRV-STOD2022, STOD_SAPBONE).
Contra cualquier otro servidor no se ejecuta ningún procedimiento. En producción, además, nada se escribe sin la fecha
y hora del pase (``CONTRASENAS_STOD_GRABAR_DESDE``): es la autorización del responsable para grabar allí.
"""
from __future__ import annotations

import time
from collections.abc import Callable
from datetime import datetime
from decimal import Decimal
from typing import Any

from app.core.logs import get_logger

from .configuracion import SERVIDOR_STOD_PRODUCCION, SERVIDOR_STOD_PRUEBAS, ConfiguracionStod
from .stod import _conectar_pyodbc

# Servidor del .env -> lo que tiene que responder la conexión (@@SERVERNAME, DB_NAME()): una dirección mal puesta
# que lleve a otro servidor no escribe.
CONEXIONES_PERMITIDAS = {SERVIDOR_STOD_PRUEBAS: ("SRV-DESAIT5", "STOD_SAPBONE"),
                         SERVIDOR_STOD_PRODUCCION: ("SRV-STOD2022", "STOD_SAPBONE")}
INTENTOS_POR_NUMERO = 3
MENSAJE_NUMERO_EN_DISPUTA = ("Otra persona estaba creando una contraseña en la misma serie de STOD al mismo tiempo. "
                             "No se grabó nada, para no repetir el número. Intente de nuevo.")

log = get_logger("contrasenas")


def _fecha_valida(texto: str) -> bool:
    try:
        datetime.fromisoformat(texto)
    except (TypeError, ValueError):
        return False
    return True


class EscrituraBloqueada(RuntimeError):
    """No se escribió nada en STOD. El mensaje se puede mostrar a la persona."""


class _NumeroEnDisputa(EscrituraBloqueada):
    """Otra grabación de la misma serie corría a la vez: se deshizo la del robot y se puede repetir enseguida."""


class GrabadorStodPruebas:
    def __init__(self, config: ConfiguracionStod, conectar: Callable[..., Any] | None = None,
                 pausa_reintento: float = 1.0):
        self._config = config
        self._conectar = conectar or _conectar_pyodbc
        self._pausa_reintento = pausa_reintento

    def _cadena(self) -> str:
        c = self._config
        return (f"DRIVER={{{c.driver}}};SERVER={c.servidor};DATABASE={c.base};"
                f"UID={c.usuario};PWD={c.contrasena};TrustServerCertificate=yes;")

    def _abrir(self, accion: str):
        esperada = CONEXIONES_PERMITIDAS.get(self._config.servidor)
        if not esperada:
            raise EscrituraBloqueada(
                f"{accion} bloqueado: el servidor configurado no es el de STOD de pruebas ni el de producción.")
        if not self._config.es_pruebas and not _fecha_valida(self._config.grabar_desde):
            raise EscrituraBloqueada(f"{accion} bloqueado: falta la fecha y hora del pase a producción "
                                     "(CONTRASENAS_STOD_GRABAR_DESDE) o no es válida.")
        try:
            conn = self._conectar(self._cadena(), self._config.timeout)
        except Exception as exc:
            raise EscrituraBloqueada(f"No se pudo conectar a {self._config.nombre}.") from exc
        conn.autocommit = False
        cur = conn.cursor()
        cur.execute("SELECT @@SERVERNAME, DB_NAME()")
        servidor, base = cur.fetchone()
        if (str(servidor).upper(), str(base).upper()) != esperada:
            conn.close()
            raise EscrituraBloqueada(f"{accion} bloqueado: la conexión no es la base de {self._config.nombre}.")
        return conn, cur

    @staticmethod
    def _salida_sp(cur):
        """Último resultado del lote (tipo y mensaje del procedimiento); salta los SELECT intermedios."""
        fila = None
        while True:
            if cur.description:
                fila = cur.fetchone()
            if not cur.nextset():
                return fila

    def _unica_y_vigente(self, cur, contrasena_id: int, columnas: str, verbo: str):
        cur.execute(f"SELECT {columnas} FROM CPRO_ContrasenasMaestro WITH (UPDLOCK, HOLDLOCK) WHERE Contrasena = ?",
                    (int(contrasena_id),))
        fila = cur.fetchone()
        if not fila:
            raise EscrituraBloqueada("La contraseña ya no existe en STOD.")
        clave = f"{fila[0]}-{fila[1]}"   # el mismo texto con que el procedimiento busca la contraseña
        cur.execute("SELECT Contrasena FROM CPRO_ContrasenasMaestro WITH (UPDLOCK, HOLDLOCK) "
                    "WHERE (Serie + '-' + CONVERT(VARCHAR(10), Numero)) = ?", (clave,))
        iguales = [r[0] for r in cur.fetchall()]
        if iguales != [int(contrasena_id)]:
            raise EscrituraBloqueada(f"El número {clave.strip()} está repetido en STOD ({len(iguales)} contraseñas): "
                                     f"el procedimiento de STOD {verbo}, así que no se hace.")
        return fila, clave

    def cambiar_autorizador(self, contrasena_id: int, autorizador: int, usuario: str) -> dict:
        """Devuelve ``{"anterior", "nuevo", "nombre_nuevo"}``; lanza ``EscrituraBloqueada`` si no se cambió."""
        conn, cur = self._abrir("Cambio de autorizador")
        try:
            (serie, numero, id_empresa, estado, anterior), clave = self._unica_y_vigente(
                cur, contrasena_id, "Serie, Numero, IdEmpresa, Estado, Autorizador", "las cambiaría todas")
            if str(estado).strip() != "P":
                raise EscrituraBloqueada(f"La contraseña {clave.strip()} no está vigente.")
            cur.execute("SELECT COUNT(*) FROM CPRO_ContrasenasDetalle WHERE Contrasena = ? AND Estado IN (1, 2)",
                        (int(contrasena_id),))
            if cur.fetchone()[0]:
                raise EscrituraBloqueada("La contraseña ya tiene facturas autorizadas o provisionadas: no se puede cambiar su autorizador.")
            if int(autorizador) == int(anterior or 0):
                raise EscrituraBloqueada("El autorizador elegido es el mismo que ya tiene la contraseña.")
            cur.execute("SELECT (T0.Nombre + ' - ' + T1.Nombre) FROM CPRO_Autorizadores T0 "
                        "INNER JOIN CPRO_Unidades T1 ON T0.Unidad = T1.Unidad "
                        "WHERE T0.Autorizador = ? AND T0.Tipo = 'A' AND T0.Estado = 'A' AND T0.Id_Empresa = ? "
                        "AND T0.UsuarioBaja IS NULL", (int(autorizador), int(id_empresa)))
            activo = cur.fetchone()
            if not activo:
                raise EscrituraBloqueada("El autorizador elegido no está activo en la empresa de la contraseña.")
            cur.execute("SET NOCOUNT ON; DECLARE @t INT, @d VARCHAR(200); "
                        "EXEC dbo.CPRO_CambiarAutorizador @Contrasena = ?, @Autorizador = ?, @usuario = ?, "
                        "@MensajeTipo = @t OUTPUT, @MensajeDescripcion = @d OUTPUT; SELECT @t, @d;",
                        (clave, int(autorizador), usuario))
            salida = self._salida_sp(cur)
            if not salida or salida[0] != 1:
                raise EscrituraBloqueada(f"STOD no cambió el autorizador: {salida[1] if salida else 'sin respuesta'}")
            cur.execute("SELECT Autorizador FROM CPRO_ContrasenasMaestro WHERE Contrasena = ?", (int(contrasena_id),))
            if int(cur.fetchone()[0]) != int(autorizador):
                raise EscrituraBloqueada("El autorizador grabado no coincide con el elegido.")
            conn.commit()
            return {"anterior": anterior, "nuevo": int(autorizador), "nombre_nuevo": str(activo[0]).strip()}
        except Exception:
            _deshacer(conn)
            raise
        finally:
            conn.close()

    def anular_contrasena(self, contrasena_id: int, motivo: str, usuario: str) -> dict:
        """Devuelve ``{"contrasena", "fecha"}``; lanza ``EscrituraBloqueada`` si no se anuló."""
        motivo = (motivo or "").strip()
        if not motivo:
            raise EscrituraBloqueada("Escriba el motivo de la anulación.")
        conn, cur = self._abrir("Anulación")
        try:
            (serie, numero, estado), clave = self._unica_y_vigente(cur, contrasena_id, "Serie, Numero, Estado",
                                                                   "podría anular otra")
            if str(estado).strip() != "P":
                raise EscrituraBloqueada(f"La contraseña {clave.strip()} no está vigente.")
            cur.execute("SELECT Estado, COUNT(*) FROM CPRO_ContrasenasDetalle WITH (UPDLOCK, HOLDLOCK) "
                        "WHERE Contrasena = ? GROUP BY Estado", (int(contrasena_id),))
            estados = {int(e or 0): n for e, n in cur.fetchall()}
            if estados.get(1) or estados.get(2):
                raise EscrituraBloqueada("La contraseña ya tiene facturas autorizadas o provisionadas: no se puede anular.")
            if not estados.get(0):
                raise EscrituraBloqueada("La contraseña no tiene facturas pendientes: el procedimiento de STOD no la anularía.")
            cur.execute("SET NOCOUNT ON; DECLARE @t INT, @d VARCHAR(200); "
                        "EXEC dbo.CPRO_AnularContrasenas @Contrasena = ?, @Anu_Descripcion = ?, @Anu_Usuario = ?, @Usuario = ?, "
                        "@MensajeTipo = @t OUTPUT, @MensajeDescripcion = @d OUTPUT; SELECT @t, @d;",
                        (clave, motivo[:250], usuario, usuario))
            salida = self._salida_sp(cur)
            if not salida or salida[0] != 1:
                raise EscrituraBloqueada(f"STOD no anuló la contraseña: {salida[1] if salida else 'sin respuesta'}")
            cur.execute("SELECT Estado, Anu_Fecha FROM CPRO_ContrasenasMaestro WHERE Contrasena = ?", (int(contrasena_id),))
            estado_nuevo, fecha = cur.fetchone()
            if str(estado_nuevo).strip() != "A":
                raise EscrituraBloqueada("STOD respondió que sí, pero la contraseña no quedó anulada.")
            conn.commit()
            return {"contrasena": clave.strip(), "fecha": fecha}
        except Exception:
            _deshacer(conn)
            raise
        finally:
            conn.close()

    def grabar_contrasena(self, parametros: dict) -> dict:
        """Crea la contraseña con CPRO_InsertarContrasenasP1 y una CPRO_InsertarContrasenasP2 por factura, en una
        transacción. Antes comprueba que el usuario del robot tenga una sola serie en la empresa; después, que el
        encabezado y cada factura grabada (número, monto y OC) sean exactamente los validados. Devuelve
        ``{"contrasena", "serie", "numero", "total", "facturas"}``; lanza ``EscrituraBloqueada`` si no se grabó.

        Si otra grabación de la misma serie corría a la vez (ver :meth:`_sin_disputa_por_el_numero`), deshace todo y
        lo repite hasta ``INTENTOS_POR_NUMERO`` veces: la otra termina en milisegundos con su número correcto."""
        for intento in range(1, INTENTOS_POR_NUMERO + 1):
            try:
                return self._grabar_una_vez(parametros)
            except _NumeroEnDisputa as exc:
                log.warning(f"Grabación en STOD deshecha (intento {intento} de {INTENTOS_POR_NUMERO}): {exc}",
                            extra={"evento": "contrasenas.stod.numero_en_disputa"})
                if intento < INTENTOS_POR_NUMERO:
                    time.sleep(self._pausa_reintento)
        raise EscrituraBloqueada(MENSAJE_NUMERO_EN_DISPUTA)

    @staticmethod
    def _sin_disputa_por_el_numero(cur, serie: str, numero: int) -> None:
        """Última revisión antes de confirmar, porque STOD no impide números repetidos.

        ``CPRO_InsertarContrasenasP1`` lee el contador de ``CPRO_Parametros`` sin bloquearlo, y STOD tiene
        ``READ_COMMITTED_SNAPSHOT``: mientras la transacción del robot está abierta, una grabación manual de la misma
        serie lee el contador de antes y recibiría el mismo número (su UPDATE queda esperando al robot). Y si la
        manual confirmó justo antes de que el robot tomara el número, el robot lo repetiría. En los dos casos se
        deshace la del robot: la persona se queda con su número y el robot toma el siguiente al reintentar."""
        cur.execute("SELECT COUNT(*) AS mismo_numero FROM CPRO_ContrasenasMaestro WHERE Serie = ? AND Numero = ?",
                    (serie, numero))
        if int(cur.fetchone()[0]) > 1:
            raise _NumeroEnDisputa(f"el número {serie}-{numero} ya lo tiene otra contraseña")
        cur.execute("SELECT HAS_PERMS_BY_NAME(NULL, NULL, 'VIEW SERVER STATE'), "
                    "(SELECT COUNT(*) FROM sys.dm_exec_requests WHERE blocking_session_id = @@SPID)")
        permiso, esperando = cur.fetchone()
        if not permiso:
            log.warning("El usuario de STOD no tiene VIEW SERVER STATE: no se puede ver si otra grabación espera",
                        extra={"evento": "contrasenas.stod.sin_permiso_sesiones"})
        if int(esperando or 0) > 0:
            raise _NumeroEnDisputa(f"{esperando} sesión(es) de STOD esperaban a esta grabación")

    @staticmethod
    def _sin_otra_vigente(cur, proveedor: str, referencias: list[str]) -> None:
        """STOD no impide grabar una factura que ya está en otra contraseña (P2 inserta directo). Si el robot y Aceptar
        graban la misma solicitud a la vez, los dos pasaron la revisión de duplicados antes de escribir. Por eso las
        grabaciones de ORBIT de un mismo proveedor esperan su turno hasta que la anterior confirme o se deshaga, y con
        el turno se vuelve a buscar cada factura: la segunda ve la contraseña de la primera y no graba."""
        cur.execute("SET NOCOUNT ON; DECLARE @r INT; EXEC @r = sys.sp_getapplock @Resource = ?, @LockMode = 'Exclusive', "
                    "@LockOwner = 'Transaction', @LockTimeout = 30000; SELECT @r;", (f"ORBIT contrasena {proveedor}",))
        turno = cur.fetchone()
        if not turno or turno[0] is None or int(turno[0]) < 0:
            raise EscrituraBloqueada("Otra contraseña del mismo proveedor se estaba grabando y no terminó a tiempo. "
                                     "Intente de nuevo.")
        marcas = ", ".join("?" * len(referencias))
        cur.execute("SELECT TOP 1 T1.Serie, T1.Numero, LTRIM(RTRIM(T0.Referencia)) AS ya_vigente "
                    "FROM CPRO_ContrasenasDetalle T0 INNER JOIN CPRO_ContrasenasMaestro T1 ON T1.Contrasena = T0.Contrasena "
                    f"WHERE T1.Estado = 'P' AND T1.Proveedor = ? AND LTRIM(RTRIM(T0.Referencia)) IN ({marcas})",
                    (proveedor, *referencias))
        fila = cur.fetchone()
        if fila:
            raise EscrituraBloqueada(f"La factura {fila[2]} ya tiene la contraseña {str(fila[0] or '').strip()}-{fila[1]} "
                                     "vigente.")

    def _grabar_una_vez(self, parametros: dict) -> dict:
        p1, p2 = parametros["p1"], parametros["p2"]
        usuario = p1["@usuario"]
        if not p2:
            raise EscrituraBloqueada("La contraseña no tiene facturas.")
        conn, cur = self._abrir("Grabación")
        try:
            self._sin_otra_vigente(cur, p1["@Proveedor"], [str(l["@Referencia"]).strip() for l in p2])
            cur.execute("SELECT T0.Serie, T0.Numero FROM CPRO_Parametros T0 "
                        "INNER JOIN CPRO_ParametrosDetalle T1 ON T0.Id_Parametro = T1.Id_Parametro "
                        "WHERE UPPER(T1.Numero) = UPPER(?) AND T0.Id_Empresa = ?", (usuario, p1["@IdEmpresa"]))
            series = cur.fetchall()
            if len(series) != 1:
                raise EscrituraBloqueada(f"El usuario {usuario} debe tener exactamente una serie en la empresa "
                                         f"{p1['@IdEmpresa']} de STOD (tiene {len(series)}).")
            serie, numero = str(series[0][0]).strip(), int(series[0][1])
            cur.execute("SET NOCOUNT ON; DECLARE @t INT, @d VARCHAR(200); "
                        "EXEC dbo.CPRO_InsertarContrasenasP1 @IdEmpresa = ?, @Autorizador = ?, @Proveedor = ?, @Nombre = ?, "
                        "@UsuarioP = ?, @FechaEntregaCheque = ?, @usuario = ?, @Moneda = ?, "
                        "@MensajeTipo = @t OUTPUT, @MensajeDescripcion = @d OUTPUT; SELECT @t, @d;",
                        (int(p1["@IdEmpresa"]), int(p1["@Autorizador"]), p1["@Proveedor"], p1["@Nombre"], p1["@UsuarioP"],
                         datetime.strptime(p1["@FechaEntregaCheque"], "%Y-%m-%d"), usuario, p1["@Moneda"]))
            salida = self._salida_sp(cur)
            if not salida or salida[0] != 1 or not str(salida[1]).strip().isdigit():
                raise EscrituraBloqueada(f"P1 no creó la contraseña: {salida[1] if salida else 'sin respuesta'}")
            contrasena = int(salida[1])
            cur.execute("SELECT Serie, Numero, IdEmpresa, Proveedor, Usuario FROM CPRO_ContrasenasMaestro WHERE Contrasena = ?",
                        (contrasena,))
            maestro = cur.fetchone()
            if (not maestro or str(maestro[0]).strip() != serie
                    or int(maestro[2]) != int(p1["@IdEmpresa"]) or str(maestro[4]).upper() != usuario.upper()):
                raise EscrituraBloqueada(f"El encabezado grabado no coincide con lo esperado ({serie}-{numero}).")
            if int(maestro[1]) != numero:
                raise _NumeroEnDisputa(f"el contador de la serie {serie} avanzó de {numero} a {maestro[1]} antes de P1")
            total = Decimal("0")
            for linea in p2:
                monto = Decimal(str(linea["@Total"])).quantize(Decimal("0.01"))
                cur.execute("SET NOCOUNT ON; DECLARE @t INT, @d VARCHAR(200); "
                            "EXEC dbo.CPRO_InsertarContrasenasP2 @Contrasena = ?, @Referencia = ?, @Total = ?, @OrdenCompra = ?, "
                            "@usuario = ?, @MensajeTipo = @t OUTPUT, @MensajeDescripcion = @d OUTPUT; SELECT @t, @d;",
                            (contrasena, str(linea["@Referencia"]), monto, int(linea["@OrdenCompra"] or 0), usuario))
                salida = self._salida_sp(cur)
                if not salida or salida[0] != 1:
                    raise EscrituraBloqueada(f"P2 no grabó la factura {linea['@Referencia']}: {salida[1] if salida else 'sin respuesta'}")
                total += monto
            cur.execute("SELECT COUNT(*), ISNULL(SUM(Total), 0) FROM CPRO_ContrasenasDetalle WHERE Contrasena = ?", (contrasena,))
            cantidad, suma = cur.fetchone()
            if cantidad != len(p2) or Decimal(str(suma)).quantize(Decimal("0.01")) != total:
                raise EscrituraBloqueada(f"El detalle grabado no cuadra ({cantidad} facturas por {suma}; "
                                         f"se esperaban {len(p2)} por {total}).")
            cur.execute("SELECT LTRIM(RTRIM(Referencia)), Total, OrdenCompra FROM CPRO_ContrasenasDetalle WHERE Contrasena = ?",
                        (contrasena,))
            grabado = sorted(_linea_comparable(*f) for f in cur.fetchall())
            esperado = sorted(_linea_comparable(l["@Referencia"], l["@Total"], l["@OrdenCompra"]) for l in p2)
            if grabado != esperado:
                raise EscrituraBloqueada(f"El detalle grabado no coincide con lo validado: {sorted(set(grabado) ^ set(esperado))[:3]}")
            self._sin_disputa_por_el_numero(cur, serie, numero)
            conn.commit()
            return {"contrasena": contrasena, "serie": serie, "numero": numero, "total": float(total), "facturas": cantidad}
        except Exception:
            _deshacer(conn)
            raise
        finally:
            conn.close()


def _deshacer(conn) -> None:
    try:
        conn.rollback()
    except Exception:   # si el procedimiento ya hizo ROLLBACK, no queda transacción abierta
        pass


def _linea_comparable(referencia, total, orden_compra):
    """(referencia, total a 2 decimales, OC): para comparar lo grabado con lo validado."""
    return (str(referencia or "").strip().upper(), str(Decimal(str(total or 0)).quantize(Decimal("0.01"))),
            int(orden_compra or 0))
