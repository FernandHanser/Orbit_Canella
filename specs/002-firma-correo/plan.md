# 002 · Plan: firma de quien envía

Spec: [spec.md](spec.md). Estado: **plan en revisión** (02/12/2026).

## Resumen

- **La firma:** cada usuario guarda la suya en una tabla del módulo, con su `usuario_id`.
- **El logo:** es uno solo; se guarda en la base para que el equipo local y el servidor de
  pruebas, que usan la misma base, muestren el mismo.
- **El correo:** cambia de «solo texto» a dos versiones, texto y HTML. El logo va como imagen
  relacionada (`cid:`) dentro de la versión HTML.
- **Quién firma:** la firma se resuelve **al enviar o descargar**, con el usuario de ese momento.
  No se guarda en el paquete.

## Datos

Una migración nueva sobre `c2e8b5a41f07`: `expedientes_seguros: firma de usuario y logo`.

**`EXPEDIENTES_SEGUROS_FIRMAS`**, una fila por usuario:

| Columna | Tipo | Nota |
|---|---|---|
| `usuario_id` | Integer, PK | Entero sin `ForeignKey`: el módulo no nombra tablas `HUB_*` |
| `nombre` | String(150), not null | |
| `puesto` | String(150), not null | |
| `movil` | String(30), null | Opcional (RF-4) |
| `pbx` | String(30), not null | Propuesto: «2223-8000» |
| `extension` | String(10), null | Opcional |
| `correo` | String(255), not null | |
| `direccion` | String(300), not null | Propuesta: «10 avenida 26-70 zona 13, colonia Santa Fe» |
| `actualizado_en` | DateTime, not null | |

**`EXPEDIENTES_SEGUROS_ARCHIVOS`**, archivos pequeños de configuración. Hoy solo guarda
`clave = "logo_firma"`:

| Columna | Tipo |
|---|---|
| `clave` | String(50), PK |
| `tipo` | String(50): `image/png` o `image/jpeg` |
| `contenido` | LargeBinary, de hasta 1 MB |
| `actualizado_en` | DateTime |
| `actualizado_por` | Integer |

## Archivos

| Archivo | Cambio | RF |
|---|---|---|
| `app/modulos/expedientes_seguros/models.py` | Clases `Firma` y `ArchivoConfiguracion` (`Archivo` ya existe en `corte_caja` y el registro de SQLAlchemy es compartido) | 1, 5 |
| `migrations/versions/<rev>_expedientes_seguros_firma.py` | Crea las dos tablas | 1, 5 |
| `app/modulos/expedientes_seguros/reglas.py` | `firma_texto()` y `firma_html()`, puras y con escape de HTML; `cuerpo_html()` conserva los saltos y espacios; `_mensaje()` arma texto + HTML + logo relacionado | 4, 8, 12 |
| `app/modulos/expedientes_seguros/servicios.py` | `firma_de(usuario_id)`, `guardar_firma()`, `logo_firma()`, `guardar_logo()`; `eml()` y `enviar()` reciben el `usuario_id` de quien descarga o envía y le agregan su firma | 6, 7, 9, 10 |
| `app/modulos/expedientes_seguros/firmas.py` (nuevo) | Pantallas «Mi firma» (`/mi-firma`) y «Logo de la firma» (`/logo-firma`, `@solo_quien_administra`), con `FormFirma` | 1, 2, 3, 5 |
| `app/modulos/expedientes_seguros/__init__.py` | Importa `firmas` para registrar sus rutas, como hace con `aseguradoras` | — |
| `app/modulos/expedientes_seguros/views.py` | `correo()` y `enviar()` pasan `current_user.id`; `paquete()` y `visor()` entregan la vista previa de la firma y si falta | 6, 7, 9, 11 |
| `templates/expedientes_seguros/firma_form.html` (nuevo) | Formulario y vista previa en vivo | 1, 3 |
| `templates/expedientes_seguros/logo_form.html` (nuevo) | Subir o reemplazar el logo, con vista previa | 5 |
| `templates/expedientes_seguros/_firma.html` (nuevo) | Macro `vista_firma(firma, logo)`; se reusa en el formulario, el visor y el paquete | 3, 11 |
| `templates/expedientes_seguros/visor.html` | Debajo del cuerpo: la firma de quien mira o el aviso «No tienes firma: créala», con enlace | 9, 11 |
| `templates/expedientes_seguros/paquete.html` | Lo mismo junto a «Enviar correo» y «Abrir en Outlook» | 9, 11 |
| `templates/expedientes_seguros/inicio.html` | Enlace «Mi firma» en el encabezado; «Logo de la firma» en la configuración, solo para quien administra | 1, 5 |
| `static/firma.js` (nuevo) | Actualiza la vista previa al escribir; sin JS en línea | 3 |
| `static/correos.css` | Estilos de la vista previa de la firma | 3, 11 |
| `tests/test_expedientes_seguros.py` | Pruebas de la sección «Firma» (ver tareas) | todos |
| `docs/PLAN_EXPEDIENTES_SEGUROS.md` | Sección «Firma del correo»; además se corrige el estado del encabezado (05/10 → hoy, migraciones aplicadas) | — |

**No se tocan:**
- `envio.py`: el `EnviadorSmtp` manda cualquier `EmailMessage`, así que el formato nuevo le es
  indiferente.
- `configuracion.py`: la firma no va en `.env`.
- `aseguradoras.py` y `parametros_form.html`: la firma no es de la plantilla. Lo decidió el
  usuario el 02/12.
- El núcleo: no se toca nada.

## Cómo queda la firma HTML

Es una tabla con estilos en línea, porque Outlook ignora el CSS externo. Se ordena como la firma
actual, pero limpia:

```
Henry Tecú                            │  [logo Canella 80 años
FACTURACIÓN                           │   · Isuzu · Taller · DFSK]
Móvil  5555-5555        (si existe)   │
PBX  2223-8000 ext. 8007              │
cajamauto2@canella.com.gt  (mailto:)  │
10 avenida 26-70 zona 13, colonia Santa Fe
```

- Letra Segoe UI o Arial de 13 px, en gris oscuro; el nombre va en negrita a 15 px.
- La línea vertical que separa el texto del logo es un borde de celda, no una imagen.
- El teléfono es un enlace `tel:` y el correo un enlace `mailto:`.
- El logo se muestra a 260 px de ancho, con su `alt` de texto.

**De dónde sale el logo:** lo recorto de la firma actual, sin el espacio en blanco, y te entrego el
PNG para que lo subas desde «Logo de la firma». No se versiona: la imagen vive en la base.

## Decisiones

| Decisión | Alternativa descartada y por qué |
|---|---|
| El logo se guarda en la base (`ARCHIVOS`) | En disco, bajo `instance/`: cada equipo tendría su propio logo, aunque la base sea compartida |
| La firma se resuelve al enviar, no al generar el paquete | Guardarla en el paquete: si arma uno y envía otro, saldría la firma equivocada (RF-6) |
| HTML con tabla y estilos en línea | CSS en `<style>`: Outlook y Gmail lo recortan o lo ignoran |
| El logo va como imagen relacionada (`cid:`) | Como `data:` URI: Outlook lo bloquea. Como enlace al servidor del hub: fuera de la red no carga |
| Pantallas en un archivo nuevo, `firmas.py` | En `views.py` o `aseguradoras.py`: ya son largos y tienen otro tema |
| El cuerpo que escribe Caja se convierte a HTML escapando el texto y cambiando saltos por `<br>` | Permitir HTML en el cuerpo: abre la puerta a inyección y la plantilla actual es texto |
| La vista previa en pantalla usa el logo como `data:` | Una ruta aparte para la imagen: la CSP ya permite `img-src data:` y así no se suma otra ruta |

## Riesgos

- **El correo crece unos 30–60 KB por el logo.** Es poco al lado de los PDF adjuntos.
- **Una aplicación de correo que no muestra HTML** muestra la versión de texto, con la firma en
  texto (RF-8).
- **El `.eml` en Outlook:** el borrador tiene que abrirse con la firma visible. Se valida a mano el
  primer día, porque no se puede probar de forma automática.
