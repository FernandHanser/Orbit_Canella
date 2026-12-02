"""contrasenas: adopta los historiales de cambios de autorizador y anulaciones del prototipo

CONTRASENAS_CAMBIOS_AUTORIZADOR y CONTRASENAS_ANULACIONES: STOD solo guarda el último cambio, así que el
historial vive aquí. Igual que 03faba6c56e6: en AUTOMATE_CANELLA ya existen y no se tocan; en una base nueva se
crean iguales. Al deshacerla, cada tabla se borra solo si está vacía.

Revision ID: e43b6cef0b50
Revises: b267c8464c09
Create Date: 2026-12-02 17:00:00

"""
from alembic import op
import sqlalchemy as sa
from sqlalchemy.dialects import mssql


revision = 'e43b6cef0b50'
down_revision = 'b267c8464c09'
branch_labels = None
depends_on = None

_FECHA = sa.DateTime().with_variant(mssql.DATETIME2(), 'mssql')


def _existe(tabla: str) -> bool:
    return sa.inspect(op.get_bind()).has_table(tabla)


def upgrade():
    if not _existe('CONTRASENAS_CAMBIOS_AUTORIZADOR'):
        op.create_table('CONTRASENAS_CAMBIOS_AUTORIZADOR',
        sa.Column('id', sa.Integer(), nullable=False),
        sa.Column('contrasena', sa.Unicode(length=30), nullable=False),
        sa.Column('id_contrasena', sa.Integer(), nullable=False),
        sa.Column('id_empresa', sa.Integer(), nullable=True),
        sa.Column('proveedor', sa.Unicode(length=200), nullable=True),
        sa.Column('autorizador_anterior', sa.Unicode(length=200), nullable=True),
        sa.Column('autorizador_nuevo', sa.Unicode(length=200), nullable=False),
        sa.Column('personas', sa.Unicode(length=500), nullable=True),
        sa.Column('equipo', sa.Unicode(length=60), nullable=True),
        sa.Column('fecha', _FECHA, nullable=True),
        sa.PrimaryKeyConstraint('id', name='PK_CONTRASENAS_CAMBIOS_AUTORIZADOR')
        )
    if not _existe('CONTRASENAS_ANULACIONES'):
        op.create_table('CONTRASENAS_ANULACIONES',
        sa.Column('id', sa.Integer(), nullable=False),
        sa.Column('contrasena', sa.Unicode(length=30), nullable=False),
        sa.Column('id_contrasena', sa.Integer(), nullable=False),
        sa.Column('id_empresa', sa.Integer(), nullable=True),
        sa.Column('proveedor', sa.Unicode(length=200), nullable=True),
        sa.Column('total', sa.Unicode(length=40), nullable=True),
        sa.Column('autorizador', sa.Unicode(length=200), nullable=True),
        sa.Column('motivo', sa.Unicode(length=250), nullable=False),
        sa.Column('log_id', sa.Integer(), nullable=True),
        sa.Column('equipo', sa.Unicode(length=60), nullable=True),
        sa.Column('fecha', _FECHA, nullable=True),
        sa.PrimaryKeyConstraint('id', name='PK_CONTRASENAS_ANULACIONES')
        )


def downgrade():
    for tabla in ('CONTRASENAS_ANULACIONES', 'CONTRASENAS_CAMBIOS_AUTORIZADOR'):
        if _existe(tabla) and not op.get_bind().execute(sa.select(sa.func.count()).select_from(sa.table(tabla))).scalar():
            op.drop_table(tabla)
