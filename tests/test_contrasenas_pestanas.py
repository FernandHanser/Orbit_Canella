"""Contraseñas de pago: las siete pestañas aguantan lo que una persona (o un enlace viejo) les mande.

Ninguna combinación de parámetros malformados puede terminar en un error 500 ni escribir en STOD. Sin STOD,
base ni carpeta reales: SQLite temporal y los dobles de ``test_contrasenas``.
"""
import pytest

from app.extensions import db
from app.modulos.contrasenas import views
from app.modulos.contrasenas.models import Autorizador, ProveedorTercero, Solicitud

from .test_contrasenas import (INICIO, _con_nivel, _contrasena_stod, _guardar, administra,  # noqa: F401
                               sin_stod_real, stod_acciones)

PESTANAS = {
    "Solicitudes": INICIO,
    "Control de correos": INICIO + "control-correos",
    "Reporte por gerente": INICIO + "reporte-gerentes",
    "Cambiar autorizador": INICIO + "cambiar-autorizador",
    "Anular contraseña": INICIO + "anular",
    "Autorizadores": INICIO + "autorizadores",
    "Facturas de terceros": INICIO + "terceros",
}

RAROS = ["", " ", "abc", "-1", "0", "99999999999999999999", "2026-13-45", "31/02/2026", "1e9", "NaN",
         "' OR 1=1 --", "<script>alert(1)</script>", "%00", "../../etc/passwd", "Ñandú ✓", "x" * 3000]

PARAMETROS = ["desde", "hasta", "estado", "gerente", "pagina", "mes", "dia", "moneda", "empresa", "autorizador",
              "serie", "numero", "pestana", "volver", "compaginar", "paginas", "notas", "grande", "descargar"]


@pytest.fixture
def todo(app, administra, stod_acciones, monkeypatch):
    """Quien administra (ve las siete pestañas) con datos en la base y STOD simulado."""
    _guardar(1)
    _guardar(2, estado="Rechazada", estado_contrasena=None)
    _guardar(3, estado_contrasena="GENERADA", gerente=(15, "ANA LOPEZ - COMPRAS"), contrasena="A-87927")
    db.session.add(ProveedorTercero(nit="5596357-9", nombre="DISTRIBUIDORA"))
    db.session.add(Autorizador(persona="Julissa Gomez", gerente="ANA LOPEZ - COMPRAS"))
    db.session.commit()
    return administra


def _sin_error(r, que):
    """Nunca un error no controlado. Un PDF sin Crystal configurado responde 503 con su motivo, que es correcto."""
    controlado = r.status_code == 503 and r.get_data(as_text=True).startswith("No se pudo generar")
    assert r.status_code < 500 or controlado, f"{que} → {r.status_code}"
    if r.status_code == 200 and r.mimetype == "text/html":
        html = r.get_data(as_text=True)
        assert "Traceback" not in html and "<script>alert(1)</script>" not in html, que


@pytest.mark.parametrize("pestana", PESTANAS)
def test_cada_pestana_abre_y_se_marca_como_activa(todo, pestana):
    r = todo.get(PESTANAS[pestana])
    assert r.status_code == 200, pestana
    html = r.get_data(as_text=True)
    for nombre in PESTANAS:
        assert nombre in html, f"{pestana}: falta la pestaña {nombre}"
    assert 'aria-current="page"' in html, pestana


@pytest.mark.parametrize("pestana", PESTANAS)
@pytest.mark.parametrize("valor", RAROS, ids=lambda v: repr(v)[:20])
def test_ningun_parametro_raro_rompe_una_pestana(todo, pestana, valor):
    consulta = {p: valor for p in PARAMETROS}
    _sin_error(todo.get(PESTANAS[pestana], query_string=consulta), f"{pestana} con {valor!r}")


@pytest.mark.parametrize("pestana", PESTANAS)
@pytest.mark.parametrize("parametro", PARAMETROS)
def test_cada_parametro_suelto_con_valor_invalido(todo, pestana, parametro):
    for valor in ("abc", "-5", "2026-02-30"):
        _sin_error(todo.get(PESTANAS[pestana], query_string={parametro: valor}), f"{pestana} {parametro}={valor}")


@pytest.mark.parametrize("ruta", ["control-correos", "reporte-gerentes"])
@pytest.mark.parametrize("consulta", [{"mes": "2026-00"}, {"mes": "2026-12", "dia": "2026-11-31"},
                                      {"mes": "1899-01"}, {"mes": "9999-12"}, {"desde": "2026-12-03", "hasta": "1900-01-01"},
                                      {"desde": "0001-01-01", "hasta": "9999-12-31"}, {"moneda": "EUR"}])
def test_fechas_y_monedas_fuera_de_rango(todo, ruta, consulta):
    _sin_error(todo.get(INICIO + ruta, query_string=consulta), f"{ruta} {consulta}")


FORMULARIOS = [
    ("terceros", {"nit": "x" * 600, "nombre": "y" * 600, "motivo": "z" * 3000}),
    ("terceros", {"nit": "<b>1</b>", "nombre": "' OR 1=1 --"}),
    ("terceros", {}),
    ("terceros/NO-EXISTE/quitar", {}),
    ("terceros/..%2F..%2Fetc/quitar", {}),
    ("autorizadores/agregar", {}),
    ("autorizadores/agregar", {"persona": "x" * 600, "gerente": "ANA LOPEZ - COMPRAS"}),
    ("autorizadores/agregar", {"persona": " ", "gerente": " "}),
    ("autorizadores/999999/editar", {"persona": "Otra", "gerente": "LUIS PAZ - VENTAS"}),
    ("autorizadores/999999/quitar", {}),
    ("autorizadores/gerente/cambiar", {}),
    ("autorizadores/gerente/cambiar", {"anterior": "NO EXISTE", "nuevo": "TAMPOCO"}),
    ("autorizadores/gerente/quitar", {"gerente": "NO EXISTE"}),
    ("autorizadores/empleado/rechazar", {}),
    ("autorizadores/excluidos/999999/quitar", {}),
    ("autorizadores/departamentos/agregar", {}),
    ("autorizadores/departamentos/agregar", {"departamento": "x" * 600, "gerente": "ANA LOPEZ - COMPRAS"}),
    ("autorizadores/departamentos/999999/editar", {"gerente": "LUIS PAZ - VENTAS"}),
    ("autorizadores/departamentos/999999/quitar", {}),
    ("solicitudes/999999/enviar-proveedor", {}),
    ("solicitudes/1/enviar-proveedor", {"volver": "https://otro.sitio"}),
    ("cambiar-autorizador", {}),
    ("cambiar-autorizador", {"contrasena_id": "abc", "autorizador": "xyz"}),
    ("cambiar-autorizador", {"contrasena_id": "-1", "autorizador": "99999999999999999999"}),
    ("anular", {}),
    ("anular", {"contrasena_id": "abc", "motivo": ""}),
    ("anular", {"contrasena_id": "99999999999999999999", "motivo": "x" * 5000}),
    ("solicitudes/999999/validar", {"accion": "aceptar"}),
    ("solicitudes/1/validar", {"accion": "no-existe"}),
    ("solicitudes/1/validar", {"accion": "aplicar", "fecha_cheque": "2026-02-30", "autorizador_codigo": "abc",
                               "registros": "{no es json", "quitar": "abc"}),
    ("solicitudes/1/validar", {"accion": "rechazar", "motivo": ""}),
    ("solicitudes/2/validar", {"accion": "aceptar"}),
    ("solicitudes/3/validar", {"accion": "aceptar"}),
    ("solicitudes/1/tercero", {}),
]


@pytest.mark.parametrize("ruta,datos", FORMULARIOS, ids=[f"{r}-{i}" for i, (r, _) in enumerate(FORMULARIOS)])
def test_ningun_formulario_raro_da_error_ni_escribe_en_stod(todo, stod_acciones, ruta, datos):
    _sin_error(todo.post(INICIO + ruta, data=datos, follow_redirects=True), f"POST {ruta}")
    assert stod_acciones.grabador.llamadas == [], f"POST {ruta} escribió en STOD"


@pytest.mark.parametrize("ruta", ["solicitudes/999999", "solicitudes/999999/documentos", "solicitudes/999999/contrasena.pdf",
                                  "solicitudes/999999/archivos.json", "solicitudes/999999/paquete.json",
                                  "solicitudes/999999/paquete.pdf", "solicitudes/999999/paquete/1.png",
                                  "solicitudes/999999/vista-previa.pdf", "solicitudes/999999/archivos/x.pdf"])
def test_una_solicitud_que_no_existe_da_404(todo, ruta):
    assert todo.get(INICIO + ruta).status_code == 404, ruta


@pytest.mark.parametrize("ruta", ["paquete-gerente", "paquete-gerente.json", "paquete-gerente.pdf", "paquete-gerente/1.png",
                                  "reporte-gerentes/reporte.pdf", "solicitudes/1/documentos", "solicitudes/1/paquete.json",
                                  "solicitudes/1/archivos.json", "solicitudes/1/paquete/0.png", "solicitudes/1/paquete/-1.png"])
@pytest.mark.parametrize("consulta", [{}, {"gerente": "abc", "desde": "x", "hasta": "y", "paginas": "a,b", "notas": "{",
                                           "moneda": "EUR", "empresa": "x", "autorizador": "x"}],
                         ids=["sin-parametros", "parametros-raros"])
def test_documentos_y_paquetes_con_datos_raros(todo, ruta, consulta):
    _sin_error(todo.get(INICIO + ruta, query_string=consulta), f"{ruta} {consulta}")


@pytest.mark.parametrize("nivel,visibles", [
    ("supervisa", {"Solicitudes", "Control de correos", "Reporte por gerente"}),
    ("opera", {"Solicitudes", "Control de correos", "Reporte por gerente"}),
    ("administra", set(PESTANAS)),
])
def test_cada_nivel_ve_y_abre_solo_sus_pestanas(app, entrar_como, stod_acciones, nivel, visibles):
    c = entrar_como(_con_nivel(nivel))
    html = c.get(INICIO).get_data(as_text=True)
    for nombre, ruta in PESTANAS.items():
        codigo = c.get(ruta).status_code
        if nombre in visibles:
            assert codigo == 200, f"{nivel} no abre {nombre}"
        else:
            assert codigo == 403 and f">{nombre}<" not in html.replace("\n", "").replace("  ", ""), \
                f"{nivel} ve o abre {nombre}"


def test_quien_supervisa_no_cambia_nada_por_ninguna_pestana(app, entrar_como, stod_acciones):
    _guardar(1)
    c = entrar_como(_con_nivel("supervisa"))
    antes = (Solicitud.query.count(), Autorizador.query.count(), ProveedorTercero.query.count())
    for ruta, datos in FORMULARIOS:
        assert c.post(INICIO + ruta, data=datos).status_code in (403, 404, 405), ruta
    assert (Solicitud.query.count(), Autorizador.query.count(), ProveedorTercero.query.count()) == antes
    assert db.session.get(Solicitud, 1).estado_contrasena == "PENDIENTE"
    assert stod_acciones.grabador.llamadas == []


@pytest.mark.parametrize("pestana", PESTANAS)
def test_si_stod_no_responde_ninguna_pestana_se_cae(todo, monkeypatch, pestana):
    from app.modulos.contrasenas.stod import StodNoDisponible

    class StodCaido:
        def __getattr__(self, nombre):
            def falla(*_a, **_k):
                raise StodNoDisponible("STOD no responde")
            return falla
    monkeypatch.setattr(views, "fuente_stod", lambda: StodCaido())
    consulta = {"serie": "A", "numero": "87927", "gerente": "15", "mes": "2026-12"}
    _sin_error(todo.get(PESTANAS[pestana], query_string=consulta), f"{pestana} con STOD caído")
