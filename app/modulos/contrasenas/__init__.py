"""Contraseñas de pago.

Traslado al hub del prototipo ``AUTOMATIZACION_CONTRASEÑAS`` (commit ``6e6193b``): lee las solicitudes de los
proveedores en el buzón de Tesorería, arma la contraseña propuesta y la graba en STOD de pruebas.

* ``models.py``  → las tablas del prototipo, adoptadas sin cambios.
* ``views.py``, ``validacion.py``, ``acciones.py``… → pantallas (specs 001 y 004).
* ``crystal.py`` y ``paquete_gerente.py`` → PDF con los formatos Crystal de STOD.
* ``robot/`` y ``tareas.py`` → el robot del buzón (spec 005): tareas ``revisar_buzon`` y ``revisar_forma_pago``.
* ``pase.py`` y ``cli.py`` → ``flask contrasenas pase-produccion revisar|respaldar|limpiar`` (día del pase).

Plan del traslado: docs/PLAN_INTEGRACION_CONTRASENAS.md.
"""
from app.core.registro import DefinicionModulo

from . import models  # noqa: F401  (registra las tablas para las migraciones)
from .views import bp
from . import acciones, autorizadores, paquete_gerente, tareas, terceros, validacion  # noqa: F401,E402  (registran sus pantallas en el Blueprint)
from . import cli  # noqa: F401,E402  (registra los comandos del módulo en el Blueprint)

MODULO = DefinicionModulo(
    id="contrasenas",
    nombre="Contraseñas de pago",
    descripcion="Solicitudes de contraseña de pago de los proveedores y su estado en STOD.",
    icono="file-invoice",
    blueprint=bp,
    # Robot del buzón (spec 005), desde el Programador de tareas: flask tareas ejecutar contrasenas <tarea>
    tareas={"revisar_buzon": tareas.revisar_buzon, "revisar_forma_pago": tareas.revisar_forma_pago},
    vista_inicio="inicio",
    # Quien supervisa ve las mismas pantallas, sin los botones de validar ni de las acciones en STOD.
    admite_supervision=True,
    version="0.2.0",
)
