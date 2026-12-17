"""Configuración del módulo: variables ``CONTRASENAS_*`` del entorno (``.env``).

Se leen al usarse, no al importar: el hub carga el módulo aunque falten, y la pantalla avisa con un
mensaje claro. Las credenciales no tienen valor por defecto.

STOD es el de **pruebas** (128.1.200.70) hasta el pase a producción, en que ``CONTRASENAS_STOD_SERVIDOR`` pasa a
128.1.200.180. No es la conexión del inicio de sesión del hub, que siempre apunta a STOD de producción.
"""
from __future__ import annotations

import os
from dataclasses import dataclass, field


class ConfiguracionIncompleta(RuntimeError):
    pass


SERVIDOR_STOD_PRUEBAS = "128.1.200.70"
SERVIDOR_STOD_PRODUCCION = "128.1.200.180"


@dataclass(frozen=True)
class ConfiguracionStod:
    servidor: str
    base: str
    usuario: str
    contrasena: str = field(repr=False)
    driver: str = "ODBC Driver 17 for SQL Server"
    timeout: int = 10
    # Usuario con el que el robot graba en STOD: el reporte por gerente toma las contraseñas de su grupo.
    usuario_robot: str = "ROBOT_STOD"
    # Aceptar graba la contraseña en STOD de pruebas solo si se enciende; apagado, queda VALIDADA en simulación.
    grabar: bool = False
    # Fecha y hora del pase a producción (hora de Guatemala): en STOD de producción solo se graban las solicitudes
    # de correos que llegaron desde entonces. Producción arranca desde cero; sin esta fecha no se graba nada allí.
    grabar_desde: str = ""
    # Servidor de la base UTILS, donde STOD arma el texto de sus correos (usp_GetEmailBody). Cada STOD lo tiene
    # vinculado con otro nombre (SAP_CANELLA en producción, 128.1.200.167 en pruebas): se busca por su dirección.
    servidor_utils: str = "128.1.200.167"

    @property
    def es_pruebas(self) -> bool:
        return self.servidor == SERVIDOR_STOD_PRUEBAS

    @property
    def nombre(self) -> str:
        """Cómo se nombra STOD en pantalla: el pase a producción solo cambia el servidor del ``.env``, y ningún
        texto debe seguir diciendo «de pruebas» cuando ya se graba en producción."""
        return "STOD de pruebas" if self.es_pruebas else "STOD"


def _valor(nombre: str) -> str:
    return (os.environ.get(nombre) or "").strip()


def nombre_stod() -> str:
    """``ConfiguracionStod.nombre`` sin fallar si falta la configuración (entonces no se sabe cuál es: «STOD»)."""
    try:
        return leer().nombre
    except ConfiguracionIncompleta:
        return "STOD"


def leer() -> ConfiguracionStod:
    obligatorias = {nombre: _valor(nombre) for nombre in (
        "CONTRASENAS_STOD_SERVIDOR", "CONTRASENAS_STOD_BASE", "CONTRASENAS_STOD_USUARIO", "CONTRASENAS_STOD_CONTRASENA")}
    faltantes = [nombre for nombre, valor in obligatorias.items() if not valor]
    if faltantes:
        raise ConfiguracionIncompleta(f"Faltan variables en .env: {', '.join(faltantes)}")
    return ConfiguracionStod(
        servidor=obligatorias["CONTRASENAS_STOD_SERVIDOR"],
        base=obligatorias["CONTRASENAS_STOD_BASE"],
        usuario=obligatorias["CONTRASENAS_STOD_USUARIO"],
        contrasena=obligatorias["CONTRASENAS_STOD_CONTRASENA"],
        driver=_valor("CONTRASENAS_STOD_DRIVER") or "ODBC Driver 17 for SQL Server",
        timeout=int(_valor("CONTRASENAS_STOD_TIMEOUT") or "10"),
        usuario_robot=_valor("CONTRASENAS_STOD_USUARIO_ROBOT") or "ROBOT_STOD",
        grabar=_valor("CONTRASENAS_STOD_GRABAR").lower() in ("1", "true", "si", "sí"),
        grabar_desde=_valor("CONTRASENAS_STOD_GRABAR_DESDE"),
        servidor_utils=_valor("CONTRASENAS_STOD_SERVIDOR_UTILS") or "128.1.200.167",
    )


@dataclass(frozen=True)
class ConfiguracionCrystal:
    carpeta: str   # los dos ayudantes .exe y la copia local de los .rpt
    formatos_stod: str = ""   # carpeta de formatos de STOD de donde se trae el .rpt que cambió (solo lectura)


def leer_crystal() -> ConfiguracionCrystal:
    carpeta = _valor("CONTRASENAS_CRYSTAL_DIR")
    if not carpeta:
        raise ConfiguracionIncompleta("Faltan variables en .env: CONTRASENAS_CRYSTAL_DIR")
    return ConfiguracionCrystal(carpeta=carpeta, formatos_stod=_valor("CONTRASENAS_STOD_FORMATOS_DIR"))


def _si(nombre: str, defecto: bool = False) -> bool:
    valor = _valor(nombre).lower()
    return defecto if not valor else valor in ("1", "true", "si", "sí")


@dataclass(frozen=True)
class ConfiguracionRobot:
    """Robot del buzón (spec 005). Mismos valores por defecto que el prototipo: mover y marcar apagados."""
    carpeta: str                                  # raíz de las carpetas de los trámites (STORAGE_FOLDER del prototipo)
    owa_servidor: str = ""
    owa_usuario: str = ""
    owa_contrasena: str = field(default="", repr=False)
    owa_correo: str = ""
    mover_generados: bool = False
    carpeta_generados: str = "Contraseñas generadas"
    carpeta_rechazos: str = "Correo de rechazos"  # copia de los avisos de rechazo; vacía = sin copia
    marcar_leidos: bool = False
    dias_revision: int = 7
    desde: str = ""                               # hora de Guatemala; no se lee lo que llegó antes
    # Trámites por corrida. La tarea confirma al final: con 1, lo que escribe un trámite no queda bloqueado mientras
    # el OCR lee el siguiente (una OC escaneada tarda cerca de medio minuto por hoja).
    lote: int = 1
    emision_automatica: bool = False
    emision_max_por_dia: int = 0                  # 0 = sin límite
    # Personas internas cuyos correos traen OC y factura pero son de otro trámite (anticipos de Administración,
    # Tesorería 17/12/2026). Viven en el .env para no dejar nombres de personas en el código.
    remitentes_otro_tramite: frozenset = frozenset()

    def exigir_buzon(self) -> None:
        faltan = [n for n, v in (("CONTRASENAS_OWA_SERVIDOR", self.owa_servidor), ("CONTRASENAS_OWA_USUARIO", self.owa_usuario),
                                 ("CONTRASENAS_OWA_CONTRASENA", self.owa_contrasena), ("CONTRASENAS_OWA_CORREO", self.owa_correo)) if not v]
        if faltan:
            raise ConfiguracionIncompleta(f"Faltan variables en .env: {', '.join(faltan)}")


def leer_robot() -> ConfiguracionRobot:
    carpeta = _valor("CONTRASENAS_CARPETA")
    if not carpeta:
        raise ConfiguracionIncompleta("Faltan variables en .env: CONTRASENAS_CARPETA")
    return ConfiguracionRobot(
        carpeta=carpeta,
        owa_servidor=_valor("CONTRASENAS_OWA_SERVIDOR"),
        owa_usuario=_valor("CONTRASENAS_OWA_USUARIO"),
        owa_contrasena=os.environ.get("CONTRASENAS_OWA_CONTRASENA") or "",
        owa_correo=_valor("CONTRASENAS_OWA_CORREO"),
        mover_generados=_si("CONTRASENAS_CORREO_MOVER_GENERADOS"),
        carpeta_generados=_valor("CONTRASENAS_CORREO_CARPETA_GENERADOS") or "Contraseñas generadas",
        # Sin la variable, la carpeta de Tesorería; con la variable vacía, sin copia
        carpeta_rechazos=os.environ.get("CONTRASENAS_CORREO_CARPETA_RECHAZOS", "Correo de rechazos").strip(),
        marcar_leidos=_si("CONTRASENAS_CORREO_MARCAR_LEIDOS"),
        dias_revision=int(_valor("CONTRASENAS_CORREO_DIAS_REVISION") or "7"),
        desde=_valor("CONTRASENAS_CORREO_DESDE"),
        lote=int(_valor("CONTRASENAS_CORREO_LOTE") or "1"),
        emision_automatica=_si("CONTRASENAS_EMISION_AUTOMATICA"),
        emision_max_por_dia=int(_valor("CONTRASENAS_EMISION_MAX_POR_DIA") or "0"),
        remitentes_otro_tramite=frozenset(c.lower() for c in _lista("CONTRASENAS_CORREO_REMITENTES_OTRO_TRAMITE", ())),
    )


@dataclass(frozen=True)
class ConfiguracionAvisos:
    """Correos hacia afuera (avisos de rechazo y la contraseña al proveedor). Interruptor general ``modo``:
    ``log`` (por defecto, no sale nada), ``prueba`` (todo a ``correo_prueba``) o ``produccion``."""
    modo: str = "log"
    correo_prueba: str = ""
    avisos_proveedor: frozenset = frozenset()     # vacío: ningún aviso de rechazo
    enviar_contrasena_proveedor: bool = False
    dominio_interno: str = "canella.com.gt"
    avisos_max_por_dia: int = 3
    envio_medio: str = "smtp"
    smtp_servidor: str = "srv-ex2010"
    remitente: str = "stod@canella.com.gt"
    contrasena_remitente: str = "stod@canella.com.gt"
    contrasena_remitente_nombre: str = "Canella-Proveedores"
    # Personas reales: viven en el .env, no en el código (copias de la contraseña y firma de los avisos).
    copias_canella: tuple = ()
    copias_otras_empresas: tuple = ()
    contacto_nombre: str = ""
    contacto_telefonos: str = ""
    contacto_correo: str = ""


def _lista(nombre: str, defecto: tuple) -> tuple:
    valor = _valor(nombre)
    return tuple(c.strip() for c in valor.split(",") if c.strip()) if valor else defecto


def leer_avisos() -> ConfiguracionAvisos:
    modo = _valor("CONTRASENAS_NOTIFICACIONES_MODO").lower()
    d = ConfiguracionAvisos()
    return ConfiguracionAvisos(
        modo=modo if modo in ("prueba", "produccion") else "log",
        correo_prueba=_valor("CONTRASENAS_NOTIFICACIONES_CORREO_PRUEBA"),
        avisos_proveedor=frozenset(a.strip().lower() for a in _valor("CONTRASENAS_AVISOS_PROVEEDOR").split(",") if a.strip()),
        enviar_contrasena_proveedor=_si("CONTRASENAS_ENVIAR_CONTRASENA_PROVEEDOR"),
        dominio_interno=(_valor("CONTRASENAS_CORREO_DOMINIO_INTERNO") or d.dominio_interno).lower(),
        avisos_max_por_dia=int(_valor("CONTRASENAS_AVISOS_MAX_POR_DIA") or d.avisos_max_por_dia),
        envio_medio=(_valor("CONTRASENAS_CORREO_ENVIO_MEDIO") or d.envio_medio).lower(),
        smtp_servidor=_valor("CONTRASENAS_CORREO_SMTP_SERVIDOR") or d.smtp_servidor,
        remitente=_valor("CONTRASENAS_CORREO_REMITENTE") or d.remitente,
        contrasena_remitente=_valor("CONTRASENAS_CONTRASENA_REMITENTE") or d.contrasena_remitente,
        contrasena_remitente_nombre=_valor("CONTRASENAS_CONTRASENA_REMITENTE_NOMBRE") or d.contrasena_remitente_nombre,
        copias_canella=_lista("CONTRASENAS_CONTRASENA_COPIAS_CANELLA", d.copias_canella),
        copias_otras_empresas=_lista("CONTRASENAS_CONTRASENA_COPIAS_OTRAS_EMPRESAS", d.copias_otras_empresas),
        contacto_nombre=_valor("CONTRASENAS_AVISOS_CONTACTO_NOMBRE"),
        contacto_telefonos=_valor("CONTRASENAS_AVISOS_CONTACTO_TELEFONOS"),
        contacto_correo=_valor("CONTRASENAS_AVISOS_CONTACTO_CORREO"),
    )
