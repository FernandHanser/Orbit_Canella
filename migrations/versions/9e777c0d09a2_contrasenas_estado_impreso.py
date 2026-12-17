"""contrasenas: estado «Impreso» de cada solicitud

``impreso_en`` (hora de Guatemala) e ``impreso_por`` (usuario de ORBIT) en CONTRASENAS_SOLICITUDES: la última vez que
se imprimió el paquete de una aceptada desde el panel (Tesorería, 17/12/2026). Se agregan solo si faltan, por si se
agregaron a mano con respaldo antes del despliegue; las solicitudes que ya había quedan sin imprimir.

Al deshacerla las columnas quedan: el código anterior no las usa y en la base compartida no se borra nada.

Revision ID: 9e777c0d09a2
Revises: 3ae955fca8c3
Create Date: 2026-12-17 09:00:00

"""
from alembic import op
import sqlalchemy as sa
from sqlalchemy.dialects import mssql


revision = '9e777c0d09a2'
down_revision = '3ae955fca8c3'
branch_labels = None
depends_on = None

TABLA = 'CONTRASENAS_SOLICITUDES'
_FECHA = sa.DateTime().with_variant(mssql.DATETIME2(), 'mssql')


def upgrade():
    columnas = {c['name'] for c in sa.inspect(op.get_bind()).get_columns(TABLA)}
    if 'impreso_en' not in columnas:
        op.add_column(TABLA, sa.Column('impreso_en', _FECHA, nullable=True))
    if 'impreso_por' not in columnas:
        op.add_column(TABLA, sa.Column('impreso_por', sa.Unicode(60), nullable=True))


def downgrade():
    pass
