"""Contraseñas de pago.

Traslado al hub del prototipo ``AUTOMATIZACION_CONTRASEÑAS`` (commit ``6e6193b``), que lee las
solicitudes de los proveedores, arma la contraseña propuesta y la graba en STOD. Esta primera
entrega solo consulta las solicitudes que el prototipo ya registró.

* ``models.py`` → la tabla de solicitudes del prototipo, adoptada sin cambios.
* ``views.py``  → lista y detalle de las solicitudes (solo lectura).

Spec: specs/001-contrasenas-consulta. Plan del traslado: docs/PLAN_INTEGRACION_CONTRASENAS.md.
"""
from app.core.registro import DefinicionModulo

from . import models  # noqa: F401  (registra las tablas para las migraciones)
from .views import bp
from . import acciones, autorizadores, terceros  # noqa: F401,E402  (registran sus pantallas en el Blueprint)

MODULO = DefinicionModulo(
    id="contrasenas",
    nombre="Contraseñas de pago",
    descripcion="Solicitudes de contraseña de pago de los proveedores y su estado en STOD.",
    icono="file-invoice",
    blueprint=bp,
    vista_inicio="inicio",
    # Todas sus pantallas son de consulta: quien supervisa ve lo mismo que quien opera.
    admite_supervision=True,
    version="0.1.0",
)
