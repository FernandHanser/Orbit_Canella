"""Firma del correo: «Mi firma» (cada usuario la suya) y el logo, único, que sube quien administra.

La firma es de quien envía (spec 002): no hay ruta con el id de otro usuario, así nadie ve ni
cambia la firma de otra persona.
"""
from __future__ import annotations

import io

from flask import flash, redirect, render_template, request, url_for
from flask_login import current_user
from flask_wtf import FlaskForm
from wtforms import StringField
from wtforms.validators import DataRequired, Length, Optional, ValidationError

from app.core.permisos import solo_quien_administra

from . import reglas, servicios
from .views import bp

MAX_LOGO_BYTES = 1024 * 1024
FORMATOS_LOGO = {"PNG": "image/png", "JPEG": "image/jpeg"}


class FormFirma(FlaskForm):
    nombre = StringField("Nombre", validators=[DataRequired(message="Indica tu nombre."), Length(max=150)])
    puesto = StringField("Puesto", validators=[DataRequired(message="Indica tu puesto."), Length(max=150)])
    movil = StringField("Móvil", validators=[Optional(), Length(max=30)])
    pbx = StringField("PBX", validators=[DataRequired(message="Indica el PBX."), Length(max=30)])
    extension = StringField("Extensión", validators=[Optional(), Length(max=10)])
    correo = StringField("Correo", validators=[DataRequired(message="Indica tu correo."), Length(max=255)])
    direccion = StringField("Dirección", validators=[DataRequired(message="Indica la dirección."), Length(max=300)])

    def validate_correo(self, campo):
        if reglas.correo_invalido(campo.data) or len(reglas.direcciones(campo.data)) != 1:
            raise ValidationError(f"«{campo.data}» no es un correo válido.")


def _propuesta() -> dict[str, str]:
    return {
        "nombre": getattr(current_user, "nombre_completo", "") or "",
        "puesto": "", "movil": "", "pbx": servicios.PBX_PROPUESTO, "extension": "",
        "correo": current_user.email or "", "direccion": servicios.DIRECCION_PROPUESTA,
    }


@bp.route("/mi-firma", methods=["GET", "POST"])
def mi_firma():
    guardada = servicios.firma_de(current_user.id)
    form = FormFirma(data=guardada.__dict__ if guardada else _propuesta())
    if form.validate_on_submit():
        servicios.guardar_firma(current_user.id, reglas.DatosFirma(
            **{c: (getattr(form, c).data or "") for c in servicios.CAMPOS_FIRMA}))
        flash("Firma guardada. Irá en los correos que envíes o descargues.", "success")
        return redirect(url_for("expedientes_seguros.mi_firma"))
    previa = reglas.DatosFirma(**{c: (getattr(form, c).data or "") for c in servicios.CAMPOS_FIRMA})
    return render_template("expedientes_seguros/firma_form.html", form=form, nueva=guardada is None,
                           vista=reglas.firma_html(previa, servicios.logo_como_data_uri(), editable=True))


def _formato_logo(contenido: bytes) -> str | None:
    from PIL import Image, UnidentifiedImageError   # Pillow viene con requirements-expedientes_seguros.txt

    try:
        with Image.open(io.BytesIO(contenido)) as imagen:
            imagen.verify()
            return FORMATOS_LOGO.get(imagen.format)
    except (UnidentifiedImageError, OSError, SyntaxError):
        return None


@bp.route("/logo-firma", methods=["GET", "POST"])
@solo_quien_administra
def logo_firma():
    error = None
    if request.method == "POST":
        archivo = request.files.get("logo")
        contenido = archivo.read(MAX_LOGO_BYTES + 1) if archivo and archivo.filename else b""
        tipo = _formato_logo(contenido) if 0 < len(contenido) <= MAX_LOGO_BYTES else None
        if not contenido:
            error = "Elige la imagen del logo."
        elif len(contenido) > MAX_LOGO_BYTES:
            error = "La imagen supera 1 MB."
        elif tipo is None:
            error = "El archivo no es una imagen PNG o JPG."
        else:
            servicios.guardar_logo(contenido, tipo, current_user.id)
            flash("Logo actualizado: ya sale en la firma de todos.", "success")
            return redirect(url_for("expedientes_seguros.logo_firma"))
    return render_template("expedientes_seguros/logo_form.html", logo=servicios.logo_como_data_uri(), error=error), (422 if error else 200)
