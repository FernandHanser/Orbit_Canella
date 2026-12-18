"""contrasenas: paquete completo impreso

``paquete_impreso_en`` (hora de Guatemala) en CONTRASENAS_SOLICITUDES: la última vez que se imprimió desde el panel
el paquete completo de una contraseña generada; con ella la fila de la lista pasa de azul a amarillo (Tesorería,
18/12/2026). ``impreso_en`` anota cualquier impresión, también de unas hojas o sin contraseña, y no sirve para esto.
Se agrega solo si falta y queda vacía: las ya impresas se pintan al volver a imprimir su paquete completo.

Al deshacerla la columna queda: el código anterior no la usa y en la base compartida no se borra nada.

Revision ID: b7d2e94c1a60
Revises: 9e777c0d09a2
Create Date: 2026-12-18 14:30:00

"""
from alembic import op
import sqlalchemy as sa
from sqlalchemy.dialects import mssql


revision = 'b7d2e94c1a60'
down_revision = '9e777c0d09a2'
branch_labels = None
depends_on = None

TABLA = 'CONTRASENAS_SOLICITUDES'
_FECHA = sa.DateTime().with_variant(mssql.DATETIME2(), 'mssql')


def upgrade():
    if 'paquete_impreso_en' not in {c['name'] for c in sa.inspect(op.get_bind()).get_columns(TABLA)}:
        op.add_column(TABLA, sa.Column('paquete_impreso_en', _FECHA, nullable=True))


def downgrade():
    pass
