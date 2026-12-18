"""Conciliación de las facturas de una OC contra su total, con lo ya recibido antes (entregas parciales y
duplicados). Copia de ``conciliador_service.py`` del prototipo, sobre la tabla del módulo ``FacturaAcumulada``."""
from dataclasses import dataclass, field
from datetime import datetime, timezone
from decimal import Decimal
from typing import List

from sqlalchemy import func

from app.core.logs import get_logger
from app.extensions import db

from .. import reglas
from ..models import FacturaAcumulada as FacturaBacklog

log = get_logger("contrasenas")


def _ahora():
    return reglas.a_hora_local(datetime.now(timezone.utc).replace(tzinfo=None))

# Diferencia máxima para considerar que la OC quedó cubierta: redondeos del IVA entre la OC de SAP y la
# factura del proveedor (p. ej. COMPRO, 1-2 centavos). Una diferencia mayor se rechaza (NO CUADRA o SOBREMONTO).
TOLERANCIA = Decimal('0.05')

@dataclass(frozen=True)
class DatosFacturaExtraidos:
    nit_proveedor: str
    numero_factura: str
    monto_total: Decimal
    nombre_proveedor: str
    orden_compra: str
    autorizador: str
    empresa_destino: str

@dataclass(frozen=True)
class ResultadoConciliacion:
    estado: str                    # PENDIENTE_COMPLEMENTO, COMPLETO_ACEPTADO, SOBREMONTO o DUPLICADO
    monto_acumulado: Decimal       # Acumulado de la OC (incluye las facturas nuevas si se registraron)
    monto_pendiente: Decimal       # Saldo por cubrir (negativo = excedente)
    mensaje_alerta: str            # Texto listo para notificar al proveedor
    facturas_nuevas: List[str] = field(default_factory=list)
    facturas_duplicadas: List[str] = field(default_factory=list)
    detalle_interno: str = ""      # Pista para quien valida en el panel (nunca se envía al proveedor)

def _fmt(simbolo: str, monto: Decimal) -> str:
    return f"{simbolo}{monto:,.2f}"

class ConciliadorLogico:
    @staticmethod
    def procesar_lote_facturas(datos_facturas: List[DatosFacturaExtraidos], monto_esperado_oc: Decimal,
                               orden_compra_global: str, simbolo_moneda: str = "Q",
                               simular: bool = False,
                               acumulado_externo: Decimal = Decimal('0.00')) -> ResultadoConciliacion:
        """
        Procesa las facturas de un correo contra el backlog (Máquina de Estados).

        Claves:
          - Idempotencia: NIT + número de factura, o número de factura + OC (una factura nunca se registra dos veces).
          - Acumulado:    NIT + Orden de Compra (las entregas parciales son facturas distintas), más
                          ``acumulado_externo``: lo que la OC ya tiene en contraseñas de STOD que el robot no registró.

        Reglas:
          - Todas las facturas ya existían     -> DUPLICADO (no altera nada).
          - Acumulado + nuevas > esperado      -> SOBREMONTO. Las facturas nuevas NO se registran,
                                                  para que el proveedor pueda reenviarlas corregidas
                                                  con el mismo número sin caer en DUPLICADO.
          - Acumulado + nuevas == esperado     -> COMPLETO_ACEPTADO.
          - Acumulado + nuevas <  esperado     -> PENDIENTE_COMPLEMENTO.

        IMPORTANTE: Este método NO hace commit. Solo deja los cambios en la sesión
        (flush) para que el llamador los confirme junto con el EmailLog cuando
        todo el procesamiento del correo haya sido exitoso.
        Con simular=True solo calcula el resultado, sin registrar ni modificar nada
        (se usa para decidir primero el estado de toda la contraseña).
        """
        nit_global = datos_facturas[0].nit_proveedor if datos_facturas else "DEFAULT"

        # 1. Separar facturas nuevas de duplicadas (sin tocar la BD todavía)
        nuevas: List[DatosFacturaExtraidos] = []
        duplicadas: List[str] = []
        for factura in datos_facturas:
            if not factura.numero_factura or not factura.monto_total:
                continue

            # FIX 3: Nunca registrar entradas con número "Desconocida" en el backlog.
            # Estas provienen de páginas de relleno que el OCR no pudo identificar.
            # Registrarlas inflaria el acumulado de la OC y causaria SOBREMONTO falso.
            if factura.numero_factura.strip().lower() in ("desconocida", "desconocido", ""):
                log.warning(f"Entrada '{factura.numero_factura}' ignorada en backlog (página de relleno/sin referencia).")
                continue

            id_transaccion = f"{factura.nit_proveedor}_{factura.numero_factura}"
            # También por número de factura + OC sin importar el NIT: si el NIT se leyó mal en un correo
            # (ej. el de Canella "32581-8" en lugar del proveedor) la misma factura no debe entrar dos veces
            misma_factura_y_oc = FacturaBacklog.query.filter_by(numero_factura=factura.numero_factura,
                                                                orden_compra=orden_compra_global).first()
            if (db.session.get(FacturaBacklog, id_transaccion) or misma_factura_y_oc
                    or any(n.numero_factura == factura.numero_factura for n in nuevas)):
                duplicadas.append(factura.numero_factura)
                log.warning(f"DUPLICADO: La factura {factura.numero_factura} del NIT {factura.nit_proveedor} ya existe.")
            else:
                nuevas.append(factura)

        # 2. Acumulado previo de esta OC para este proveedor
        acumulado_previo = db.session.query(func.sum(FacturaBacklog.monto_recibido_acumulado))\
                                     .filter(FacturaBacklog.nit_proveedor == nit_global,
                                             FacturaBacklog.orden_compra == orden_compra_global).scalar()
        acumulado_previo = Decimal(str(acumulado_previo)) if acumulado_previo else Decimal('0.00')
        # Facturas de la OC que ya están en contraseñas de STOD que el robot no registró (hechas a mano en Tesorería)
        acumulado_previo += acumulado_externo

        # Regla 3: reenvío completo -> no se altera nada
        if duplicadas and not nuevas:
            saldo = monto_esperado_oc - acumulado_previo
            refs = ", ".join(f"#{d}" for d in duplicadas)
            return ResultadoConciliacion(
                "DUPLICADO", acumulado_previo, saldo,
                f"Alerta de Duplicado: El documento {refs} del proveedor NIT {nit_global} ya fue registrado "
                f"previamente en el sistema. Se omite el procesamiento de este archivo.",
                facturas_duplicadas=duplicadas
            )

        monto_nuevas = sum((f.monto_total for f in nuevas), Decimal('0.00'))
        nuevo_acumulado = acumulado_previo + monto_nuevas
        saldo_pendiente = monto_esperado_oc - nuevo_acumulado
        refs = ", ".join(f"#{f.numero_factura}" for f in nuevas)
        esperado_txt = _fmt(simbolo_moneda, monto_esperado_oc)

        # 3. Determinar el estado
        if abs(saldo_pendiente) <= TOLERANCIA:
            estado = "COMPLETO_ACEPTADO"
            saldo_pendiente = Decimal('0.00')
            mensaje = (f"Confirmación de Recepción Completa: El expediente de la Orden de Compra {orden_compra_global} "
                       f"(documento {refs}) ha sido cubierto al 100% ({esperado_txt}). "
                       f"Su transacción ha pasado a la cola de autorización de pago.")
        elif saldo_pendiente > 0:
            estado = "PENDIENTE_COMPLEMENTO"
            mensaje = (f"Confirmación de Recepción Parcial: Se ha recibido el documento {refs} por un monto de "
                       f"{_fmt(simbolo_moneda, monto_nuevas)}. El monto total esperado de la Orden de Compra "
                       f"{orden_compra_global} es {esperado_txt}. Falta por cubrir un saldo de "
                       f"{_fmt(simbolo_moneda, saldo_pendiente)}. Su expediente permanece en espera del complemento.")
        else:
            estado = "SOBREMONTO"
            mensaje = (f"Alerta de Exceso de Monto: El documento recibido {refs} por {_fmt(simbolo_moneda, monto_nuevas)} "
                       f"excede el valor esperado de la Orden de Compra {orden_compra_global} ({esperado_txt}). "
                       f"El monto sobrepasado es de {_fmt(simbolo_moneda, abs(saldo_pendiente))}. "
                       f"Por favor corregir y reenviar el documento.")

        # 4. Persistir (solo flush). En SOBREMONTO no se registran las facturas nuevas.
        if simular:
            pass
        elif estado != "SOBREMONTO":
            for factura in nuevas:
                db.session.add(FacturaBacklog(
                    id_transaccion=f"{factura.nit_proveedor}_{factura.numero_factura}",
                    nit_proveedor=factura.nit_proveedor,
                    numero_factura=factura.numero_factura,
                    orden_compra=orden_compra_global,
                    monto_esperado=monto_esperado_oc,
                    monto_recibido_acumulado=factura.monto_total,
                    monto_pendiente=Decimal('0.00'),
                    estado="REGISTRADA",
                    fecha_ultimo_ingreso=_ahora()
                ))
                log.info(f"Registrada nueva factura {factura.numero_factura} por {simbolo_moneda}{factura.monto_total}")
            db.session.flush()

            # Actualizar estado (solo las facturas de ESTE proveedor y ESTA OC)
            for f in FacturaBacklog.query.filter_by(nit_proveedor=nit_global, orden_compra=orden_compra_global).all():
                f.estado = estado
                f.monto_pendiente = saldo_pendiente
                f.fecha_ultimo_ingreso = _ahora()
            db.session.flush()
        else:
            log.warning(f"SOBREMONTO en OC {orden_compra_global}: facturas {refs} NO registradas (pendientes de corrección).")

        return ResultadoConciliacion(
            estado,
            nuevo_acumulado if estado != "SOBREMONTO" else acumulado_previo,
            saldo_pendiente,
            mensaje,
            facturas_nuevas=[f.numero_factura for f in nuevas],
            facturas_duplicadas=duplicadas
        )
