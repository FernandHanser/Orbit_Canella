"""contrasenas: gerente por departamento de la OC

``CONTRASENAS_GERENTE_POR_DEPARTAMENTO``: qué gerente autoriza las OC de cada departamento, para quien tiene varios
gerentes en Autorizadores. Trae las dos de Ingrid Velásquez que confirmó Tesorería. Al deshacerla se borra solo si
no tiene más filas que esas.

Revision ID: d8f1b3c5a702
Revises: c6d4e2a8f913
Create Date: 2026-12-07 12:40:00

"""
from alembic import op
import sqlalchemy as sa
from sqlalchemy.dialects import mssql


revision = 'd8f1b3c5a702'
down_revision = 'c6d4e2a8f913'
branch_labels = None
depends_on = None

TABLA = 'CONTRASENAS_GERENTE_POR_DEPARTAMENTO'
_FECHA = sa.DateTime().with_variant(mssql.DATETIME2(), 'mssql')
INICIALES = [('TIENDAS HOME OFFICE', 'Jose Miguel Garcia - VENTAS RETAIL'),
             ('CANON PERIFERICOS Y DJI', 'Jorge Muralles - DIST. CANON')]


def _existe() -> bool:
    return sa.inspect(op.get_bind()).has_table(TABLA)


def upgrade():
    if _existe():
        return
    tabla = op.create_table(TABLA,
    sa.Column('id', sa.Integer(), nullable=False),
    sa.Column('departamento', sa.Unicode(length=150), nullable=False),
    sa.Column('gerente', sa.Unicode(length=200), nullable=False),
    sa.Column('origen', sa.Unicode(length=20), nullable=False),
    sa.Column('usuario', sa.Unicode(length=60), nullable=True),
    sa.Column('fecha', _FECHA, nullable=True),
    sa.PrimaryKeyConstraint('id', name='PK_CONTRASENAS_GERENTE_POR_DEPARTAMENTO'),
    sa.UniqueConstraint('departamento', name='UQ_CONTRASENAS_GERENTE_POR_DEPARTAMENTO_departamento')
    )
    op.bulk_insert(tabla, [dict(departamento=d, gerente=g, origen='manual', usuario='migracion') for d, g in INICIALES])


def downgrade():
    if not _existe():
        return
    filas = {r[0] for r in op.get_bind().execute(sa.text(f"SELECT departamento FROM {TABLA}"))}
    if filas <= {d for d, _ in INICIALES}:
        op.drop_table(TABLA)
