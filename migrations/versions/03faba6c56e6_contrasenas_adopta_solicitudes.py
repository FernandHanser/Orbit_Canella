"""contrasenas: adopta la tabla de solicitudes del prototipo (CONTRASENAS_SOLICITUDES)

El prototipo AUTOMATIZACION_CONTRASEÑAS ya creó la tabla en AUTOMATE_CANELLA y tiene su historial
de pruebas (1,436 solicitudes al 02/12/2026). Allí esta migración no hace nada: solo queda anotada.
En una base nueva (SQLite de pruebas, otro ambiente) crea la tabla igual a la del prototipo.

Al deshacerla, la tabla se borra solo si está vacía: nunca se pierden solicitudes
(specs/001-contrasenas-consulta/plan.md, decisión del 02/12/2026).

Revision ID: 03faba6c56e6
Revises: c2e8b5a41f07
Create Date: 2026-12-02 12:00:00

"""
from alembic import op
import sqlalchemy as sa
from sqlalchemy.dialects import mssql


revision = '03faba6c56e6'
down_revision = 'c2e8b5a41f07'
branch_labels = None
depends_on = None

TABLA = 'CONTRASENAS_SOLICITUDES'
_FECHA = sa.DateTime().with_variant(mssql.DATETIME2(), 'mssql')


def _existe() -> bool:
    return sa.inspect(op.get_bind()).has_table(TABLA)


def upgrade():
    if _existe():
        return
    op.create_table(TABLA,
    sa.Column('id', sa.Integer(), nullable=False),
    sa.Column('msg_id', sa.Unicode(length=255), nullable=False),
    sa.Column('sender', sa.Unicode(length=255), nullable=False),
    sa.Column('subject', sa.Unicode(length=500), nullable=False),
    sa.Column('date_received', _FECHA, nullable=False),
    sa.Column('status', sa.Unicode(length=50), nullable=False),
    sa.Column('missing_docs', sa.Unicode(length=1000), nullable=True),
    sa.Column('notificacion', sa.Unicode(length=255), nullable=True),
    sa.Column('contrasena_propuesta', sa.UnicodeText(), nullable=True),
    sa.Column('estado_contrasena', sa.Unicode(length=30), nullable=True),
    sa.Column('validacion', sa.UnicodeText(), nullable=True),
    sa.Column('correo_movido', sa.Unicode(length=60), nullable=True),
    sa.Column('extracted_empresa', sa.Unicode(length=150), nullable=True),
    sa.Column('extracted_nit', sa.Unicode(length=50), nullable=True),
    sa.Column('extracted_oc', sa.UnicodeText(), nullable=True),
    sa.Column('extracted_factura', sa.UnicodeText(), nullable=True),
    sa.Column('file_path', sa.Unicode(length=500), nullable=True),
    sa.Column('created_at', _FECHA, nullable=True),
    sa.PrimaryKeyConstraint('id', name='PK_CONTRASENAS_SOLICITUDES'),
    sa.UniqueConstraint('msg_id', name='UQ_CONTRASENAS_SOLICITUDES_msg_id')
    )


def downgrade():
    if not _existe():
        return
    if op.get_bind().execute(sa.select(sa.func.count()).select_from(sa.table(TABLA))).scalar():
        return
    op.drop_table(TABLA)
