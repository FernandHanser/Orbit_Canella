"""contrasenas: número correlativo de aceptadas y de rechazadas

``numero_aceptada`` y ``numero_rechazada`` en CONTRASENAS_SOLICITUDES: cada estado lleva su propia lista desde el 1,
que el panel muestra a la izquierda de cada registro (Tesorería, 16/12/2026).

En AUTOMATE_CANELLA las dos columnas se agregaron a mano el 16/12/2026 a las 21:23, con respaldo previo
(AUTOMATE_CANELLA_20261216_2122.bak): aquí solo se agregan si faltan. Las solicitudes sin número se numeran por
orden de llegada, después del último que ya exista; un número dado no cambia. El índice único filtrado impide repetir
un número.

Al deshacerla se quitan solo los índices: las columnas y sus números quedan (el código anterior no las usa).

Revision ID: d1ccf4cf63f6
Revises: d8f1b3c5a702
Create Date: 2026-12-16 21:40:00

"""
from alembic import op
import sqlalchemy as sa


revision = 'd1ccf4cf63f6'
down_revision = 'd8f1b3c5a702'
branch_labels = None
depends_on = None

TABLA = 'CONTRASENAS_SOLICITUDES'
NUMERO_POR_ESTADO = {'Aceptada': 'numero_aceptada', 'Rechazada': 'numero_rechazada'}


def _indice(columna: str) -> str:
    return f'UQ_{TABLA}_{columna}'


def _numerar_las_que_faltan(conexion, estado: str, columna: str) -> None:
    ultimo = conexion.execute(sa.text(f'SELECT MAX({columna}) FROM {TABLA}')).scalar() or 0
    ids = conexion.execute(sa.text(f'SELECT id FROM {TABLA} WHERE status = :estado AND {columna} IS NULL '
                                   'ORDER BY date_received, id'), {'estado': estado}).scalars().all()
    if ids:
        conexion.execute(sa.text(f'UPDATE {TABLA} SET {columna} = :numero WHERE id = :id'),
                         [{'numero': ultimo + i, 'id': ident} for i, ident in enumerate(ids, 1)])


def upgrade():
    conexion = op.get_bind()
    inspector = sa.inspect(conexion)
    columnas = {c['name'] for c in inspector.get_columns(TABLA)}
    indices = {i['name'] for i in inspector.get_indexes(TABLA)}
    for estado, columna in NUMERO_POR_ESTADO.items():
        if columna not in columnas:
            op.add_column(TABLA, sa.Column(columna, sa.Integer(), nullable=True))
        _numerar_las_que_faltan(conexion, estado, columna)
        if _indice(columna) not in indices:
            condicion = sa.text(f'{columna} IS NOT NULL')
            op.create_index(_indice(columna), TABLA, [columna], unique=True,
                            mssql_where=condicion, sqlite_where=condicion)


def downgrade():
    indices = {i['name'] for i in sa.inspect(op.get_bind()).get_indexes(TABLA)}
    for columna in NUMERO_POR_ESTADO.values():
        if _indice(columna) in indices:
            op.drop_index(_indice(columna), table_name=TABLA)
