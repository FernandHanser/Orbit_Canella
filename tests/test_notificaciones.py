"""Avisos por correo de usuarios y permisos (docs/NOTIFICACIONES.md), con el enviador simulado."""
import smtplib

import pytest

from app.core.correo import CorreoNoEnviado
from app.core.models import Notificacion, PermisoModulo, Usuario
from app.extensions import db

from .conftest import CONTRASENA, crear_usuario, entrar, stod

NOMBRE = {"nombres": "Ana María", "apellidos": "López Pérez"}


@pytest.fixture
def buzon(app):
    """El enviador simulado: ``buzon.enviados`` son los correos que habrían salido."""
    return app.extensions["automate_enviador"]


def _cuerpo(mensaje, tipo="html") -> str:
    parte = mensaje.get_body(preferencelist=(tipo,))
    return parte.get_content()


# ---------------------------------------------------------------- a quién y qué

def test_registrar_avisa_a_la_persona_con_copia_a_los_administradores(app, entrar_como, admin, superadmin, buzon):
    crear_usuario("futura", en_hub=False)
    stod().registrar("futura", CONTRASENA, email="futura@canella.test")
    entrar_como(admin).post("/admin/usuarios/nuevo", data={**NOMBRE, "usuario_stod": "futura", "nivel_ejemplo": "opera"})
    (m,) = buzon.enviados
    assert m["To"] == "futura@canella.test"
    assert set(m["Cc"].split(", ")) == {"admin1@canella.test", "superadmin@canella.test"}
    assert m["Subject"] == "Ya tienes acceso a ORBIT Canella" and "ORBIT Canella" in m["From"]
    html = _cuerpo(m)
    assert "Hola, Ana." in html and "Módulo de ejemplo" in html and ">Opera<" in html and "Entrar a ORBIT" in html
    assert "Cambio hecho por" in html
    assert any(p.get_content_type() == "image/png" for p in m.walk())      # logo incrustado
    assert "Módulo de ejemplo: Opera" in _cuerpo(m, "plain")
    assert Notificacion.query.one().estado == "enviada"


def test_asignar_quitar_y_cambiar_nivel_van_en_un_solo_aviso(app, entrar_como, admin, buzon):
    persona = crear_usuario("persona", modulos=["ejemplo", "corte_caja"])
    entrar_como(admin).post(f"/admin/usuarios/{persona.id}", data={
        **NOMBRE, "activo": "y", "nivel_ejemplo": "administra", "nivel_expedientes_seguros": "opera"})
    (m,) = buzon.enviados
    texto = _cuerpo(m, "plain")
    assert m["Subject"] == "Cambiaron tus accesos en ORBIT Canella"
    assert "Expedientes de Seguros (Taller): ahora tienes acceso (Opera)." in texto
    assert "Corte de caja diario: ya no tienes acceso." in texto
    assert "Módulo de ejemplo: tu nivel pasó de Opera a Administra." in texto


def test_cambiar_solo_el_nombre_no_avisa(app, entrar_como, admin, autorizado, buzon):
    entrar_como(admin).post(f"/admin/usuarios/{autorizado.id}", data={**NOMBRE, "activo": "y", "nivel_ejemplo": "opera"})
    assert buzon.enviados == [] and Notificacion.query.count() == 0


def test_deshabilitar_y_volver_a_habilitar(app, entrar_como, admin, autorizado, buzon):
    c = entrar_como(admin)
    c.post(f"/admin/usuarios/{autorizado.id}", data={**NOMBRE, "nivel_ejemplo": "opera"})
    assert buzon.enviados[-1]["Subject"] == "Se deshabilitó tu acceso a ORBIT Canella"
    assert "Entrar a ORBIT" not in _cuerpo(buzon.enviados[-1])
    c.post(f"/admin/usuarios/{autorizado.id}", data={**NOMBRE, "activo": "y", "nivel_ejemplo": "opera"})
    assert "Se habilitó de nuevo tu acceso." in _cuerpo(buzon.enviados[-1], "plain")


def test_hacerlo_administrador_del_hub_avisa(app, entrar_como, superadmin, autorizado, buzon):
    entrar_como(superadmin).post(f"/admin/usuarios/{autorizado.id}",
                                 data={**NOMBRE, "activo": "y", "rol": "admin", "nivel_ejemplo": "opera"})
    assert "Tu rol ahora es Administrador del hub." in _cuerpo(buzon.enviados[-1], "plain")


def test_primer_ingreso_da_la_bienvenida_y_avisa_a_los_administradores(app, client, admin, buzon):
    crear_usuario("nueva", en_hub=False)
    assert entrar(client, "nueva").status_code == 302
    (m,) = buzon.enviados
    assert m["To"] == "nueva@canella.test" and m["Cc"] == "admin1@canella.test"
    assert m["Subject"] == "Bienvenido a ORBIT Canella" and "Todavía no tienes módulos" in _cuerpo(m)
    client.post("/salir")
    entrar(client, "nueva")
    assert len(buzon.enviados) == 1                                   # solo la primera vez


def test_sin_correo_en_stod_avisa_solo_a_los_administradores(app, entrar_como, admin, buzon):
    persona = crear_usuario("sincorreo", modulos=["ejemplo"])
    persona.email = None
    db.session.commit()
    r = entrar_como(admin).post(f"/admin/usuarios/{persona.id}", data={**NOMBRE, "activo": "y", "nivel_ejemplo": "administra"},
                                follow_redirects=True)
    (m,) = buzon.enviados
    assert m["To"] == "admin1@canella.test" and m["Cc"] is None
    assert "no tiene correo en STOD" in _cuerpo(m) and "no tiene correo en STOD" in r.get_data(as_text=True)


# ---------------------------------------------------------------- fallas y modos

def test_si_el_correo_falla_el_cambio_se_guarda_y_el_aviso_queda_pendiente(app, entrar_como, admin, autorizado, buzon):
    from app.core.notificaciones import reintentar

    buzon.fallar = True
    r = entrar_como(admin).post(f"/admin/usuarios/{autorizado.id}", data={**NOMBRE, "activo": "y", "nivel_ejemplo": "administra"})
    assert r.status_code == 302 and db.session.get(Usuario, autorizado.id).nivel_en("ejemplo") == "administra"
    aviso = Notificacion.query.one()
    assert (aviso.estado, aviso.intentos) == ("pendiente", 1) and "no se pudo conectar" in aviso.error
    buzon.fallar = False
    assert reintentar() == (1, 0)
    assert Notificacion.query.one().estado == "enviada" and len(buzon.enviados) == 1


def test_tras_varios_intentos_queda_fallida(app, autorizado, buzon):
    from app.core import notificaciones

    buzon.fallar = True
    aviso = notificaciones.preparar("accesos", autorizado, [notificaciones.Cambio("agregado", "x")])
    db.session.commit()
    for _ in range(Notificacion.MAX_INTENTOS):
        notificaciones.enviar(aviso)
    assert aviso.estado == "fallida" and notificaciones.reintentar() == (0, 0)


def test_modo_apagado_no_envia_nada_pero_deja_el_historial(app, entrar_como, admin, autorizado, buzon):
    app.config["NOTIFICACIONES_MODO"] = "apagado"
    entrar_como(admin).post(f"/admin/usuarios/{autorizado.id}", data={**NOMBRE, "activo": "y", "nivel_ejemplo": "administra"})
    assert buzon.enviados == [] and Notificacion.query.one().estado == "omitida"


def test_modo_redirigir_manda_todo_a_una_direccion_y_dice_a_quien_iba(app, entrar_como, admin, autorizado, buzon):
    app.config.update(NOTIFICACIONES_MODO="redirigir", NOTIFICACIONES_REDIRIGIR_A="pruebas@canella.test")
    entrar_como(admin).post(f"/admin/usuarios/{autorizado.id}", data={**NOMBRE, "activo": "y", "nivel_ejemplo": "administra"})
    (m,) = buzon.enviados
    assert m["To"] == "pruebas@canella.test" and m["Cc"] is None
    assert m["Subject"].startswith("[Para: autorizado@canella.test · CC: admin1@canella.test]")


# ---------------------------------------------------------------- vista previa y consola

def test_vista_previa_solo_para_administradores(app, entrar_como, admin, autorizado):
    c = entrar_como(admin)
    for evento in ("registrado", "primer_ingreso", "accesos", "deshabilitado", "inventado"):
        html = c.get(f"/admin/notificaciones/vista-previa?evento={evento}").get_data(as_text=True)
        assert "ORBIT" in html and "cid:" not in html                 # el logo se ve en el navegador
    c.post("/salir")
    assert entrar_como(autorizado).get("/admin/notificaciones/vista-previa").status_code == 403


def test_consola_reintentar_y_probar(app, autorizado, buzon):
    from app.core import notificaciones

    runner = app.test_cli_runner()
    buzon.fallar = True
    aviso = notificaciones.preparar("accesos", autorizado, [notificaciones.Cambio("agregado", "x")])
    db.session.commit()
    notificaciones.enviar(aviso)
    resultado = runner.invoke(args=["notificaciones", "reintentar"])
    assert resultado.exit_code == 1 and "siguen sin salir: 1" in resultado.output
    buzon.fallar = False
    assert runner.invoke(args=["notificaciones", "reintentar"]).exit_code == 0
    resultado = runner.invoke(args=["notificaciones", "probar", "yo@canella.test"])
    assert resultado.exit_code == 0 and buzon.enviados[-1]["Subject"].startswith("[Prueba]")


# ---------------------------------------------------------------- SMTP real, con el servidor simulado

class _SmtpFalso:
    llamadas: list = []
    fallas: list = []

    def __init__(self, servidor, puerto, timeout):
        self.llamadas.append(("conectar", servidor, puerto))

    def __enter__(self):
        if self.fallas:
            raise self.fallas.pop(0)
        return self

    def __exit__(self, *exc):
        return False

    def ehlo(self):
        pass

    def starttls(self):
        self.llamadas.append(("starttls",))

    def login(self, usuario, contrasena):
        self.llamadas.append(("login", usuario))

    def send_message(self, mensaje):
        self.llamadas.append(("enviar", mensaje["To"]))


def test_enviador_smtp_usa_tls_autentica_y_reintenta_fallas_temporales(monkeypatch):
    from email.message import EmailMessage

    from app.integraciones import smtp

    _SmtpFalso.llamadas, _SmtpFalso.fallas = [], [smtplib.SMTPServerDisconnected("se cayó")]
    monkeypatch.setattr(smtp.smtplib, "SMTP", _SmtpFalso)
    monkeypatch.setattr(smtp, "PAUSA_REINTENTO_S", 0)
    m = EmailMessage()
    m["To"] = "ana@canella.test"
    smtp.EnviadorSmtp("128.1.200.106", 587, "buzon", "clave", True, 3).enviar(m)
    assert ("starttls",) in _SmtpFalso.llamadas and ("login", "buzon") in _SmtpFalso.llamadas
    assert _SmtpFalso.llamadas[-1] == ("enviar", "ana@canella.test")
    assert [l[0] for l in _SmtpFalso.llamadas].count("conectar") == 2       # reintentó una vez


def test_enviador_smtp_explica_el_error_en_espanol(monkeypatch):
    from email.message import EmailMessage

    from app.integraciones import smtp

    _SmtpFalso.llamadas, _SmtpFalso.fallas = [], [smtplib.SMTPAuthenticationError(535, b"no")]
    monkeypatch.setattr(smtp.smtplib, "SMTP", _SmtpFalso)
    with pytest.raises(CorreoNoEnviado, match="rechazó el usuario o la contraseña del buzón"):
        smtp.EnviadorSmtp("128.1.200.106", 587, "buzon", "clave", True, 3).enviar(EmailMessage())
    with pytest.raises(CorreoNoEnviado, match="falta CORREO_SMTP_SERVIDOR"):
        smtp.EnviadorSmtp("", 587, "", "", True, 1).enviar(EmailMessage())


def test_el_enviador_simulado_no_se_permite_fuera_de_pruebas():
    from flask import Flask

    from app.integraciones import smtp

    app = Flask(__name__)
    app.config.update(CORREO_PROVEEDOR="simulado", TESTING=False)
    with pytest.raises(RuntimeError, match="solo se permite en el ambiente de pruebas"):
        smtp.instalar(app)


def test_un_permiso_nuevo_no_avisa_si_no_cambio_nada(app, autorizado):
    from app.core import notificaciones

    assert notificaciones.preparar("accesos", autorizado, []) is None
    assert PermisoModulo.query.count() == 1


def test_en_segundo_plano_el_aviso_sale_sin_hacer_esperar(tmp_path):
    """El camino de producción: el hilo abre su propia sesión y lee el aviso ya confirmado."""
    import threading

    from app import create_app
    from app.core import notificaciones

    app = create_app("testing", SQLALCHEMY_DATABASE_URI=f"sqlite:///{(tmp_path / 'hilos.db').as_posix()}",
                     LOG_DIR=str(tmp_path / "logs"), NOTIFICACIONES_EN_SEGUNDO_PLANO=True)
    with app.app_context():
        db.create_all()
        persona = Usuario(usuario_stod="hilo", nombre="HILO", email="hilo@canella.test", rol="usuario", activo=True)
        db.session.add(persona)
        db.session.flush()
        aviso = notificaciones.preparar("primer_ingreso", persona)
        db.session.commit()
        notificaciones.despachar(aviso)
        for hilo in [h for h in threading.enumerate() if h.name == "avisos-correo"]:
            hilo.join(timeout=10)
        db.session.expire_all()
        assert db.session.get(Notificacion, aviso.id).estado == "enviada"
        assert app.extensions["automate_enviador"].enviados[0]["To"] == "hilo@canella.test"
        db.session.remove()
        db.engine.dispose()


# ---------------------------------------------------------------- pantalla Avisos (Administración)

def test_la_pantalla_de_avisos_lista_filtra_y_muestra_el_detalle(app, entrar_como, admin, autorizado, buzon):
    c = entrar_como(admin)
    c.post(f"/admin/usuarios/{autorizado.id}", data={**NOMBRE, "activo": "y", "nivel_ejemplo": "administra"})
    aviso = Notificacion.query.one()
    lista = c.get("/admin/avisos").get_data(as_text=True)
    assert "Cambiaron tus accesos en ORBIT Canella" in lista and "autorizado@canella.test" in lista and "Enviado" in lista
    assert "Avisos por correo" in lista                                           # en el menú
    assert "No hay avisos con esos filtros." in c.get("/admin/avisos?estado=pendiente").get_data(as_text=True)
    assert "autorizado@canella.test" in c.get(f"/admin/avisos?usuario_id={autorizado.id}").get_data(as_text=True)
    assert "No hay avisos" in c.get("/admin/avisos?texto=nadie").get_data(as_text=True)
    detalle = c.get(f"/admin/avisos/{aviso.id}").get_data(as_text=True)
    assert "Ver el correo" in detalle and "Reintentar ahora" not in detalle and "QUÉ CAMBIÓ" in detalle
    correo = c.get(f"/admin/avisos/{aviso.id}/correo").get_data(as_text=True)
    assert "Módulo de ejemplo" in correo and "cid:" not in correo


def test_reintentar_desde_la_pantalla(app, entrar_como, admin, autorizado, buzon):
    c = entrar_como(admin)
    buzon.fallar = True
    c.post(f"/admin/usuarios/{autorizado.id}", data={**NOMBRE, "activo": "y", "nivel_ejemplo": "administra"})
    aviso = Notificacion.query.one()
    assert "Reintentar ahora" in c.get(f"/admin/avisos/{aviso.id}").get_data(as_text=True)
    r = c.post(f"/admin/avisos/{aviso.id}/reintentar", follow_redirects=True)
    assert "Sigue sin salir" in r.get_data(as_text=True)
    buzon.fallar = False
    r = c.post(f"/admin/avisos/{aviso.id}/reintentar", follow_redirects=True)
    assert "Aviso enviado a autorizado@canella.test" in r.get_data(as_text=True)
    assert db.session.get(Notificacion, aviso.id).estado == "enviada"
    r = c.post(f"/admin/avisos/{aviso.id}/reintentar", follow_redirects=True)
    assert "no hay nada que reintentar" in r.get_data(as_text=True)


def test_avisos_solo_para_administradores(app, entrar_como, autorizado):
    assert entrar_como(autorizado).get("/admin/avisos").status_code == 403


def test_una_direccion_invalida_de_stod_queda_registrada_y_no_rompe_nada(app, autorizado, buzon):
    from app.core import notificaciones

    autorizado.email = "ana@canella.test\r\nBcc: espia@otro.test"
    aviso = notificaciones.preparar("accesos", autorizado, [notificaciones.Cambio("agregado", "x")])
    db.session.commit()
    assert notificaciones.enviar(aviso) is False
    assert aviso.estado == "pendiente" and aviso.error.startswith("Dirección de correo no válida")
    assert buzon.enviados == []
