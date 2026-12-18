"""Conciliación de las facturas contra el total de la OC (conciliador_service) sobre la BD temporal."""
from decimal import Decimal

from app.modulos.contrasenas.robot.conciliador import ConciliadorLogico, DatosFacturaExtraidos

NIT, OC = "5596357-9", "42017333"


def facturas(*pares):
    return [DatosFacturaExtraidos(NIT, ref, Decimal(str(monto)), "DISTRIBUIDORA", OC, "GERENTE", "CANELLA")
            for ref, monto in pares]


def conciliar(pares, esperado=1000, simular=False):
    return ConciliadorLogico.procesar_lote_facturas(facturas(*pares), Decimal(str(esperado)), OC, "Q", simular=simular)


def backlog():
    from app.modulos.contrasenas.models import FacturaAcumulada as FacturaBacklog
    return {f.numero_factura: f for f in FacturaBacklog.query.all()}


def test_cubre_la_oc_completa(bd):
    r = conciliar([("F1", 600), ("F2", 400)])
    assert r.estado == "COMPLETO_ACEPTADO" and r.monto_pendiente == 0
    assert set(backlog()) == {"F1", "F2"}
    assert {f.estado for f in backlog().values()} == {"COMPLETO_ACEPTADO"}


def test_diferencia_de_hasta_5_centavos_se_tolera(bd):
    assert conciliar([("F1", "999.95")], simular=True).estado == "COMPLETO_ACEPTADO"
    assert conciliar([("F1", "1000.05")], simular=True).estado == "COMPLETO_ACEPTADO"
    r = conciliar([("F1", "999.94")], simular=True)
    assert r.estado == "PENDIENTE_COMPLEMENTO" and r.monto_pendiente == Decimal("0.06")
    assert conciliar([("F1", "1000.06")], simular=True).estado == "SOBREMONTO"


def test_entrega_parcial_y_luego_el_complemento(bd):
    r = conciliar([("F1", 600)])
    assert r.estado == "PENDIENTE_COMPLEMENTO" and r.monto_pendiente == Decimal("400")
    r = conciliar([("F2", 400)])
    assert r.estado == "COMPLETO_ACEPTADO" and r.monto_acumulado == Decimal("1000")


def test_sobremonto_no_registra_las_facturas(bd):
    r = conciliar([("F1", 1200)])
    assert r.estado == "SOBREMONTO" and r.monto_pendiente == Decimal("-200")
    assert backlog() == {}


def test_reenvio_de_la_misma_factura_es_duplicado(bd):
    conciliar([("F1", 1000)])
    r = conciliar([("F1", 1000)])
    assert r.estado == "DUPLICADO" and r.facturas_duplicadas == ["F1"]
    assert len(backlog()) == 1


def test_misma_factura_y_oc_con_otro_nit_es_duplicado(bd):
    # #222 / #252: el segundo correo se leyó con el NIT de Canella mal leído ("32581-8")
    conciliar([("1736658311", 1000)])
    otra = [DatosFacturaExtraidos("32581-8", "1736658311", Decimal("1000"), "DISTRIBUIDORA", OC, "GERENTE", "CANELLA")]
    r = ConciliadorLogico.procesar_lote_facturas(otra, Decimal("1000"), OC, "Q")
    assert r.estado == "DUPLICADO" and r.facturas_duplicadas == ["1736658311"]
    assert len(backlog()) == 1


def test_mismo_numero_de_otro_proveedor_y_otra_oc_no_es_duplicado(bd):
    conciliar([("F1", 1000)])
    otra = [DatosFacturaExtraidos("8332890-4", "F1", Decimal("1000"), "OTRO", "42017999", "GERENTE", "CANELLA")]
    r = ConciliadorLogico.procesar_lote_facturas(otra, Decimal("1000"), "42017999", "Q", simular=True)
    assert r.estado == "COMPLETO_ACEPTADO" and r.facturas_duplicadas == []


def test_misma_factura_dos_veces_en_el_correo(bd):
    r = conciliar([("F1", 500), ("F1", 500)])
    assert r.facturas_nuevas == ["F1"] and r.facturas_duplicadas == ["F1"]


def test_simular_no_registra_nada(bd):
    assert conciliar([("F1", 1000)], simular=True).estado == "COMPLETO_ACEPTADO"
    assert backlog() == {}


def test_paginas_sin_referencia_no_inflan_el_acumulado(bd):
    r = conciliar([("Desconocida", 500), ("F1", 1000)])
    assert r.estado == "COMPLETO_ACEPTADO" and set(backlog()) == {"F1"}


def test_lo_que_ya_esta_en_stod_cuenta_en_el_acumulado(bd):
    # Cofiño (rechazada N.º 34 del 17/12): la OC ya tenía contraseñas hechas a mano por el resto de su total
    r = ConciliadorLogico.procesar_lote_facturas(facturas(("F9", 400)), Decimal("1000"), OC, "Q",
                                                 acumulado_externo=Decimal("600"))
    assert r.estado == "COMPLETO_ACEPTADO" and r.monto_pendiente == 0 and set(backlog()) == {"F9"}
    r = ConciliadorLogico.procesar_lote_facturas(facturas(("F8", 400)), Decimal("1000"), "OTRA", "Q",
                                                 acumulado_externo=Decimal("700"), simular=True)
    assert r.estado == "SOBREMONTO"
