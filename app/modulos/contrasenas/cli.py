"""Comandos del módulo: ``flask --app wsgi contrasenas <comando>``."""
from __future__ import annotations

from pathlib import Path

import click
from flask import current_app

from . import pase
from .views import bp


@bp.cli.group("pase-produccion")
def pase_produccion() -> None:
    """Limpieza del panel el día del pase a producción: revisar, respaldar y limpiar."""


def _tabla(titulo: str, conteo: dict) -> None:
    click.echo(titulo)
    for tabla, n in conteo.items():
        click.echo(f"  {tabla:<45} {n:>7,}")


@pase_produccion.command("revisar")
def revisar() -> None:
    """Muestra cuántos registros se borrarían y cuántos se conservan. No cambia nada."""
    r = pase.revisar()
    _tabla("Se borran (después de respaldar):", r["se_borran"])
    _tabla("Se conservan:", r["se_conservan"])


@pase_produccion.command("respaldar")
@click.option("--carpeta", type=click.Path(file_okay=False, path_type=Path), default=None,
              help="Dónde guardar el respaldo (por defecto instance/respaldos_pase).")
def respaldar(carpeta: Path | None) -> None:
    """Guarda una copia completa de lo que se va a borrar."""
    ruta = pase.respaldar(carpeta or Path(current_app.instance_path) / "respaldos_pase")
    click.echo(f"Respaldo guardado en: {ruta}")
    click.echo(f'Para limpiar: flask --app wsgi contrasenas pase-produccion limpiar --respaldo "{ruta}"')


@pase_produccion.command("limpiar")
@click.option("--respaldo", "ruta", required=True, type=click.Path(dir_okay=False, path_type=Path),
              help="Archivo que generó «respaldar».")
@click.option("--confirmar", default=None, help=f"La frase «{pase.FRASE_CONFIRMACION}» (si no, se pide).")
def limpiar(ruta: Path, confirmar: str | None) -> None:
    """Borra las solicitudes, el backlog de facturas, las anulaciones y los cambios de autorizador. Nunca los
    correos procesados ni la configuración de Tesorería."""
    _tabla("Se van a borrar:", pase.revisar()["se_borran"])
    if confirmar is None:
        confirmar = click.prompt(f"Escriba «{pase.FRASE_CONFIRMACION}» para borrar", default="", show_default=False)
    try:
        borrados = pase.limpiar(ruta, confirmar)
    except pase.PaseNoPermitido as exc:
        raise click.ClickException(f"No se borró nada. {exc}") from exc
    _tabla("Borrados:", borrados)
    click.echo("Listo. Los correos procesados y la configuración de Tesorería no se tocaron.")
