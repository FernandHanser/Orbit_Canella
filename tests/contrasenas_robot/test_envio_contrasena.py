"""Correo de la contraseña al proveedor (Fase 3): igual al de STOD y controlado por NOTIFICACIONES_MODO.
Nunca se conecta al SMTP: el envío está simulado."""
import json
import os
from datetime import date
from email import message_from_bytes, policy

import pytest

from dataclasses import replace

from app.modulos.contrasenas.configuracion import ConfiguracionAvisos
from app.modulos.contrasenas.models import Solicitud
from app.modulos.contrasenas.robot import avisos as n
from app.modulos.contrasenas.robot import envio as ec

CFG = ConfiguracionAvisos(copias_canella=("tesoreria.qa@canella.com.gt", "stod@canella.com.gt"),
                          copias_otras_empresas=("tesoreria.qa@canella.com.gt", "stod@canella.com.gt", "otras.qa@canella.com.gt"))
_CFG = {"actual": CFG}


class TestFechaLimite:
    """Copia de UTILS.dbo.usp_GetEmailBody (versión del 25/11/2026): el 23 del mes (en diciembre de 2026, el 18);
    sábado o domingo pasan al viernes; si ya pasó, el del mes siguiente."""

    @pytest.mark.parametrize("hoy, esperada", [
        (date(2026, 11, 24), date(2026, 12, 18)),   # ya pasó el 23 → diciembre de 2026, que es el 18
        (date(2026, 11, 23), date(2026, 11, 23)),   # el mismo 23 todavía cuenta
        (date(2026, 11, 2), date(2026, 11, 23)),
        (date(2026, 12, 15), date(2026, 12, 18)),   # lo que devolvió el SP el 15/12/2026
        (date(2026, 12, 18), date(2026, 12, 18)),
        (date(2026, 12, 19), date(2027, 1, 22)),    # 23/01/2027 es sábado → viernes 22
    ])
    def test_casos(self, hoy, esperada):
        assert n.fecha_limite_recepcion(hoy) == esperada

    def test_domingo_pasa_al_viernes_anterior(self):
        # 23/08/2026 es domingo
        assert date(2026, 8, 23).weekday() == 6
        assert n.fecha_limite_recepcion(date(2026, 8, 1)) == date(2026, 8, 21)

    def test_sabado_pasa_al_viernes_anterior(self):
        assert date(2027, 1, 23).weekday() == 5
        assert n.fecha_limite_recepcion(date(2027, 1, 2)) == date(2027, 1, 22)

    def test_si_el_viernes_ya_paso_es_el_mes_siguiente(self):
        # El límite de enero de 2027 es el viernes 22: el sábado 23 ya pasó
        assert n.fecha_limite_recepcion(date(2027, 1, 23)) == date(2027, 2, 23)

    def test_texto_del_correo(self, app):
        with app.test_request_context():
            html = n.cuerpo_contrasena_proveedor(date(2026, 11, 24))
        assert "será el 18 de diciembre de 2026.”" in html
        assert "Estimados proveedores de Canella:" in html and "Creando e Innovando Soluciones" in html


class TestDestinatarios:
    """Los mismos de STOD: Para = proveedor + copias de Canella (del SP); CC = stod@ + usuario que la generó."""

    def test_canella(self):
        para, cc = n.destinatarios_contrasena(["ventas@prov.com", " pagos@prov.com"], 1, CFG, "usuario.qa@canella.com.gt")
        assert para == ["ventas@prov.com", "pagos@prov.com", "tesoreria.qa@canella.com.gt", "stod@canella.com.gt"]
        assert cc == ["stod@canella.com.gt", "usuario.qa@canella.com.gt"]

    def test_otras_empresas_llevan_su_copia_extra(self):
        para, _ = n.destinatarios_contrasena(["ventas@prov.com"], 2, CFG)
        assert para[-1] == "otras.qa@canella.com.gt" and "tesoreria.qa@canella.com.gt" in para

    def test_sin_correo_del_proveedor_no_se_envia(self):
        assert n.destinatarios_contrasena([], 1, CFG, "usuario.qa@canella.com.gt") == ([], [])
        assert n.destinatarios_contrasena(["sin-arroba", " "], 1, CFG) == ([], [])

    def test_sin_repetidos(self):
        para, cc = n.destinatarios_contrasena(["Tesoreria.QA@canella.com.gt", "v@p.com", "v@p.com"], 1, CFG, None)
        assert [c.lower() for c in para] == ["tesoreria.qa@canella.com.gt", "v@p.com", "stod@canella.com.gt"]
        assert cc == ["stod@canella.com.gt"]


@pytest.fixture
def pdf(tmp_path):
    ruta = tmp_path / "Contrasena_STOD_A-1.pdf"
    ruta.write_bytes(b"%PDF-1.4 contrasena")
    return str(ruta)


class TestMensaje:
    def test_igual_al_de_stod(self, app, pdf, tmp_path, monkeypatch):
        resolucion = tmp_path / "Resolucion.pdf"
        resolucion.write_bytes(b"%PDF-1.4 resolucion")
        monkeypatch.setattr(n, "RESOLUCION_PDF", str(resolucion))
        with app.test_request_context():
            m = n.mensaje_contrasena(["v@p.com", "tesoreria.qa@canella.com.gt"], ["stod@canella.com.gt"], pdf,
                                     "PROVEEDOR: S.A.", CFG)
        assert m["Subject"] == "Contraseña de pago"
        assert m["From"] == "Canella-Proveedores <stod@canella.com.gt>"
        assert m["To"] == "v@p.com, tesoreria.qa@canella.com.gt" and m["Cc"] == "stod@canella.com.gt"
        assert [a.get_filename() for a in m.iter_attachments()] == ["Resolución.pdf", "PROVEEDOR S.A.pdf"]
        assert m["Auto-Submitted"] == "auto-generated"

    def test_sin_resolucion_sale_solo_con_la_contrasena(self, app, pdf, monkeypatch):
        monkeypatch.setattr(n, "RESOLUCION_PDF", "C:/no/existe/Resolucion.pdf")
        with app.test_request_context():
            m = n.mensaje_contrasena(["v@p.com"], [], pdf, None, CFG)
        assert [a.get_filename() for a in m.iter_attachments()] == ["Contraseña.pdf"] and m["Cc"] is None


class StodCorreos:
    def __init__(self, correos=("ventas@prov.com",), nombre="PROVEEDOR S.A."):
        self.correos, self.nombre = list(correos), nombre

    def datos_correo_proveedor(self, codigo, nit, id_empresa):
        return {"nombre": self.nombre, "correos": self.correos}

    def correo_usuario_stod(self, usuario):
        return {"ROBOT_STOD": "persona.del.robot@canella.com.gt", "CPALACIOS": "usuario.qa@canella.com.gt"}.get(usuario)


class TestEnvio:
    """Lo que hace el panel al generar (o al pulsar "Enviar al proveedor"), en cada modo."""

    @pytest.fixture
    def registro(self, bd, tmp_path):
        validacion = {"stod": {"serie": "A", "numero": 1, "contrasena": 99},
                      "parametros": {"p1": {"@usuario": "ROBOT_STOD"}},
                      "propuesta_validada": {"encabezado": {"codigo_proveedor": "P1", "proveedor_nit": "123-4",
                                                            "id_empresa": 1, "proveedor_nombre": "PROV"}}}
        r = Solicitud(msg_id="m1", remitente="v@p.com", asunto="s", estado="Aceptada", recibido=date.today(),
                      estado_contrasena="GENERADA", carpeta=str(tmp_path), validacion=json.dumps(validacion))
        bd.session.add(r)
        bd.session.commit()
        return r

    @pytest.fixture
    def smtp(self, monkeypatch):
        enviados = []
        monkeypatch.setattr(n, "enviar_smtp", lambda m, para, config, cc=(): enviados.append((m, list(para), list(cc))) or "Enviada")
        return enviados

    def test_modo_log_no_envia_y_guarda_la_copia(self, app, registro, pdf, smtp, monkeypatch):
        monkeypatch.setitem(_CFG, "actual", replace(_CFG["actual"], modo="log"))
        with app.test_request_context():
            envio = ec.enviar_contrasena_al_proveedor(registro, StodCorreos(), pdf, _CFG["actual"], "ROBOT_STOD")
        assert smtp == [] and envio["resultado"].startswith("Solo log")
        assert envio["para"][:1] == ["ventas@prov.com"] and os.path.isfile(envio["eml"])
        copia = message_from_bytes(open(envio["eml"], "rb").read(), policy=policy.default)
        assert copia["Subject"] == "Contraseña de pago"
        assert json.loads(registro.validacion)["envio_proveedor"]["resultado"] == envio["resultado"]

    def test_modo_prueba_solo_a_la_direccion_de_prueba(self, app, registro, pdf, smtp, monkeypatch):
        monkeypatch.setitem(_CFG, "actual", replace(_CFG["actual"], modo="prueba"))
        monkeypatch.setitem(_CFG, "actual", replace(_CFG["actual"], correo_prueba="usuario.qa@canella.com.gt"))
        with app.test_request_context():
            envio = ec.enviar_contrasena_al_proveedor(registro, StodCorreos(), pdf, _CFG["actual"], "ROBOT_STOD")
        [(mensaje, para, cc)] = smtp
        assert para == ["usuario.qa@canella.com.gt"] and cc == []
        assert mensaje["To"] == "usuario.qa@canella.com.gt" and mensaje["Cc"] is None
        assert mensaje["Subject"].startswith("[PRUEBA → ventas@prov.com, tesoreria.qa@canella.com.gt")
        assert envio["resultado"] == "Prueba: enviada a usuario.qa@canella.com.gt"

    def test_modo_prueba_sin_direccion_no_envia(self, app, registro, pdf, smtp, monkeypatch):
        monkeypatch.setitem(_CFG, "actual", replace(_CFG["actual"], modo="prueba"))
        monkeypatch.setitem(_CFG, "actual", replace(_CFG["actual"], correo_prueba=""))
        with app.test_request_context():
            envio = ec.enviar_contrasena_al_proveedor(registro, StodCorreos(), pdf, _CFG["actual"], "ROBOT_STOD")
        assert smtp == [] and envio["resultado"] == "Error: falta CONTRASENAS_NOTIFICACIONES_CORREO_PRUEBA"

    def test_modo_produccion_a_los_destinatarios_de_stod(self, app, registro, pdf, smtp, monkeypatch):
        monkeypatch.setitem(_CFG, "actual", replace(_CFG["actual"], modo="produccion"))
        with app.test_request_context():
            envio = ec.enviar_contrasena_al_proveedor(registro, StodCorreos(), pdf, _CFG["actual"], "ROBOT_STOD")
        [(mensaje, para, cc)] = smtp
        assert para == ["ventas@prov.com", "tesoreria.qa@canella.com.gt", "stod@canella.com.gt"]
        assert cc == ["stod@canella.com.gt"]
        assert envio["resultado"] == "Enviada"
        assert [a.get_filename() for a in mensaje.iter_attachments()][-1] == "PROVEEDOR S.A.pdf"

    def test_la_crea_el_robot_no_copia_al_correo_de_su_usuario(self, app, registro, pdf, smtp, monkeypatch):
        # Tesorería, 21/12/2026: el usuario ROBOT_STOD de STOD tiene el correo de una persona, que recibía copia de
        # todas las contraseñas del robot
        monkeypatch.setitem(_CFG, "actual", replace(_CFG["actual"], modo="produccion"))
        with app.test_request_context():
            ec.enviar_contrasena_al_proveedor(registro, StodCorreos(), pdf, _CFG["actual"], "robot_stod")
        [(mensaje, para, cc)] = smtp
        assert "persona.del.robot@canella.com.gt" not in para + cc + [mensaje["Cc"] or ""]

    def test_la_crea_una_persona_va_con_copia_a_ella(self, app, registro, pdf, smtp, monkeypatch):
        monkeypatch.setitem(_CFG, "actual", replace(_CFG["actual"], modo="produccion"))
        validacion = json.loads(registro.validacion)
        validacion["parametros"]["p1"]["@usuario"] = "CPALACIOS"
        registro.validacion = json.dumps(validacion)
        with app.test_request_context():
            ec.enviar_contrasena_al_proveedor(registro, StodCorreos(), pdf, _CFG["actual"], "ROBOT_STOD")
        [(mensaje, para, cc)] = smtp
        assert cc == ["stod@canella.com.gt", "usuario.qa@canella.com.gt"]

    def test_el_texto_sale_de_stod(self, app, registro, pdf, smtp, monkeypatch):
        monkeypatch.setitem(_CFG, "actual", replace(_CFG["actual"], modo="produccion"))
        stod = StodCorreos()
        stod.cuerpo_correo_contrasena = lambda: "<p>Texto de STOD: recepción de documentos el 18 de diciembre</p>"
        with app.test_request_context():
            envio = ec.enviar_contrasena_al_proveedor(registro, stod, pdf, _CFG["actual"], "ROBOT_STOD")
        [(mensaje, _, _)] = smtp
        assert "Texto de STOD" in mensaje.get_body(("html",)).get_content() and envio["texto"] == "STOD"

    def test_si_stod_no_da_el_texto_sale_la_copia_de_orbit(self, app, registro, pdf, smtp, monkeypatch):
        monkeypatch.setitem(_CFG, "actual", replace(_CFG["actual"], modo="produccion"))
        stod = StodCorreos()

        def falla():
            raise RuntimeError("sin acceso")
        stod.cuerpo_correo_contrasena = falla
        with app.test_request_context():
            envio = ec.enviar_contrasena_al_proveedor(registro, stod, pdf, _CFG["actual"], "ROBOT_STOD")
        [(mensaje, _, _)] = smtp
        assert "Estimados proveedores de Canella:" in mensaje.get_body(("html",)).get_content()
        assert envio["resultado"] == "Enviada" and envio["texto"] == "copia de ORBIT"

    def test_sin_correo_en_stod_va_a_quien_mando_el_correo(self, app, registro, pdf, smtp, monkeypatch):
        # Tesorería, 17/12/2026: el proveedor sin correo en STOD la recibe en la dirección desde la que llegaron la OC
        # y la factura (o la persona de Canella que la reenvió), con las mismas copias de siempre
        monkeypatch.setitem(_CFG, "actual", replace(_CFG["actual"], modo="produccion"))
        with app.test_request_context():
            envio = ec.enviar_contrasena_al_proveedor(registro, StodCorreos(correos=[]), pdf, _CFG["actual"], "ROBOT_STOD")
        [(_, para, cc)] = smtp
        assert para == ["v@p.com", "tesoreria.qa@canella.com.gt", "stod@canella.com.gt"]
        assert cc == ["stod@canella.com.gt"]
        assert envio["resultado"] == "Enviada" and envio["destino"] == "remitente"

    def test_con_correo_en_stod_no_va_al_remitente(self, app, registro, pdf, smtp, monkeypatch):
        monkeypatch.setitem(_CFG, "actual", replace(_CFG["actual"], modo="produccion"))
        with app.test_request_context():
            envio = ec.enviar_contrasena_al_proveedor(registro, StodCorreos(), pdf, _CFG["actual"], "ROBOT_STOD")
        assert "v@p.com" not in envio["para"] and envio["destino"] == "stod"

    def test_sin_correo_en_stod_ni_remitente_valido_queda_pendiente_de_entrega(self, app, registro, pdf, smtp, monkeypatch):
        monkeypatch.setitem(_CFG, "actual", replace(_CFG["actual"], modo="produccion"))
        registro.remitente = "Desconocido"
        with app.test_request_context():
            envio = ec.enviar_contrasena_al_proveedor(registro, StodCorreos(correos=[]), pdf, _CFG["actual"], "ROBOT_STOD")
        assert smtp == [] and envio["resultado"] == ec.SIN_CORREO and envio["eml"] is None

    def test_sin_pdf_no_envia(self, app, registro, smtp, monkeypatch):
        monkeypatch.setitem(_CFG, "actual", replace(_CFG["actual"], modo="produccion"))
        with app.test_request_context():
            envio = ec.enviar_contrasena_al_proveedor(registro, StodCorreos(), "C:/no/existe.pdf", _CFG["actual"], "ROBOT_STOD")
        assert smtp == [] and envio["resultado"] == "Error: falta el PDF de la contraseña"

    def test_cada_intento_queda_registrado(self, app, registro, pdf, smtp, monkeypatch):
        monkeypatch.setitem(_CFG, "actual", replace(_CFG["actual"], modo="log"))
        with app.test_request_context():
            ec.enviar_contrasena_al_proveedor(registro, StodCorreos(), pdf, _CFG["actual"], "ROBOT_STOD", "automatico")
            ec.enviar_contrasena_al_proveedor(registro, StodCorreos(), pdf, _CFG["actual"], "ROBOT_STOD", "manual")
        v = json.loads(registro.validacion)
        assert [e["origen"] for e in v["envios_proveedor"]] == ["automatico", "manual"]


def test_la_firma_de_los_avisos_sale_del_env(app, monkeypatch):
    """El contacto de Tesorería no está en el código: sin variables la firma es solo el departamento."""
    for nombre in ("NOMBRE", "TELEFONOS", "CORREO"):
        monkeypatch.delenv(f"CONTRASENAS_AVISOS_CONTACTO_{nombre}", raising=False)
    with app.app_context():
        html = n.aviso_duplicados("x")["html"]
    assert "Departamento de Tesorería · Canella, S.A." in html and "mailto:" not in html
    monkeypatch.setenv("CONTRASENAS_AVISOS_CONTACTO_NOMBRE", "Persona QA")
    monkeypatch.setenv("CONTRASENAS_AVISOS_CONTACTO_TELEFONOS", "Directo 0000-0000")
    monkeypatch.setenv("CONTRASENAS_AVISOS_CONTACTO_CORREO", "contacto.qa@canella.com.gt")
    with app.app_context():
        for aviso in (n.aviso_duplicados("x"), n.aviso_documentos_incompletos("x")):
            assert "Persona QA" in aviso["html"] and "Directo 0000-0000" in aviso["html"]
            assert 'href="mailto:contacto.qa@canella.com.gt"' in aviso["html"]
