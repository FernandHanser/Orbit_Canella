# 002 · Plan: sellos de aseguradora en los documentos

Spec: [spec.md](spec.md). Estado: **plan en revisión** (02/12/2026).

## Resumen

- **Dónde se define el sello:** cada aseguradora define **un** sello (sus campos y si va en una o
  dos columnas). Cada documento del checklist tiene el interruptor «lleva sello».
- **Cómo se pone:** en el visor, un script aparte (`sellos.js`) dibuja el sello encima de la
  página ampliada. Se puede arrastrar y cambia mientras se escribe. Cada sello viaja en el
  formulario como un campo oculto por página.
- **Cómo se estampa:** al generar, el servidor dibuja el sello como texto y líneas del PDF, en la
  **copia** de la página. Lo hace con `pypdf`, que ya está instalado; no se agrega ninguna
  dependencia.

**Choque de nombres:** el visor ya llama «sello» (`pintarSello`, `#modal-pagina-sello`) a la
etiqueta transparente que muestra qué documento es la página. Para no confundir, en el código lo
nuevo se llama **`sello_aseguradora`** (Python) y **`selloAseg`** (JS). En pantalla se lee
«Sello».

## Datos

Una migración nueva sobre la de la spec 001:
`expedientes_seguros: sellos de aseguradora`.

| Tabla | Columna nueva | Tipo | Para qué |
|---|---|---|---|
| `EXPEDIENTES_SEGUROS_ASEGURADORAS` | `sello_campos` | Text, null | Lista JSON con los rótulos en orden. Vacía = sin sello |
| `EXPEDIENTES_SEGUROS_ASEGURADORAS` | `sello_columnas` | Integer, not null, default 1 | 1 o 2 columnas |
| `EXPEDIENTES_SEGUROS_DOCUMENTOS` | `lleva_sello` | Boolean, not null, default 0 | Interruptor por documento (RF-3) |
| `EXPEDIENTES_SEGUROS_PAQUETES` | `sellos` | Text, null | Evidencia en JSON: `[{pagina, documento, valores}]` (RF-13) |

**Datos iniciales de la migración** (RF-2): se buscan por `nombre`. Si una aseguradora no
existe, se omite sin error.

| Aseguradora | Campos | Columnas |
|---|---|---|
| `CEIBA` | Tipo / Veh., Modelo, Marca y Línea, No. Póliza, Reclamo, No. Agente, Placa, Unidad | 2 |
| `RURAL` | Marca y Línea, Placa, Reclamo, No. Póliza | 1 |
| `UNIVERSALES` | Nombre, Placa, Reclamo | 1 |

En las tres, «Factura original» queda con `lleva_sello = 1`. La reversa de la migración quita las
columnas.

## Cómo viaja el sello en el formulario

- **Por página del expediente:** un campo oculto `sello_<n>` con un JSON:
  `{"x": 0.08, "y": 0.34, "valores": ["Pick-Up", "2024", …]}`.
  - `x` e `y` son la esquina superior izquierda, como fracción de la página **tal como se ve**.
  - `valores` va en el mismo orden que los campos.
- **Para la factura adjunta:** el mismo formato, en el campo `sello_factura`.
- **Validación en el servidor** (`reglas.sello_valido`):
  - el JSON se puede leer;
  - `x` e `y` están entre 0 y 1;
  - hay tantos valores como campos;
  - cada valor tiene hasta 60 caracteres;
  - la página está elegida y tiene asignado un documento que lleva sello.

  Si algo falla, se ignora ese sello y se avisa, igual que con un id de documento ajeno.

## Cómo se ve el sello en el PDF

- **Rótulos:** en mayúsculas, Helvetica de 8 pt, en negro.
- **Valores:** en azul, como la tinta (`0 0.2 0.7 rg`), Helvetica de 11 pt. Si un valor no cabe,
  la letra se achica hasta 6 pt; si aun así no cabe, se corta con «…».
- **Recuadro:** un borde de 1 pt alrededor y una línea bajo cada valor, como el sello de hule.
- **Ancho:** 46 % de la página con una columna y 62 % con dos. El alto sale de la cantidad de
  filas. Las proporciones se tomaron de las muestras.
- **Páginas giradas:** la copia se normaliza con `transfer_rotation_to_content()` antes de
  estampar, así `x` e `y` corresponden a lo que se ve (caso límite de Universales).
- **Tildes y eñes:** se usa la codificación `WinAnsiEncoding`. Para medir el texto y achicarlo se
  usa una tabla de anchos de Helvetica (los AFM estándar) dentro del código, para no depender de
  fuentes del sistema.

## Archivos

| Archivo | Cambio | RF |
|---|---|---|
| `models.py` | Columnas `sello_campos`, `sello_columnas`, `lleva_sello` y `sellos`; propiedad `Aseguradora.sello` (lista de campos) | 1, 3, 13 |
| `migrations/versions/<rev>_expedientes_seguros_sellos.py` | Columnas y datos iniciales | 1, 2, 3 |
| `reglas.py` | `sello_valido()` y `sellos_por_pagina()` (si una página está en dos documentos con sello, queda un solo sello) | 9, 12; casos límite |
| `sellos.py` (nuevo) | Dibujo del sello en PDF, puro: `estampar(pdf, pagina, campos, columnas, sello) -> bytes`, con la tabla de anchos de Helvetica | 10, 11 |
| `documentos.py` | `armar()` acepta `sellos: {página: (campos, columnas, sello)}` y estampa la copia antes de agregarla | 10 |
| `servicios.py` | `Solicitud.sellos` y `sello_factura`; `_armar_combinado` pasa los sellos a cada anexo; la factura adjunta se sella antes de unirla o separarla; `Paquete.sellos` guarda la evidencia; `checklist()` agrega `lleva_sello` | 5, 10, 13 |
| `views.py` | `generar()` lee y valida `sello_*` y advierte si un documento con sello no tiene ninguna página sellada; `visor()` pasa el sello de la aseguradora; nueva ruta `POST /llamadas/<id>/factura/vista` que devuelve el JPEG de la página 1 de la factura subida, sin guardarla | 4, 5, 6, 12 |
| `aseguradoras.py` | El formulario de la aseguradora gana una tarjeta «Sello» (campos, uno por línea, y columnas); el checklist gana el interruptor «Lleva sello» | 1, 3 |
| `templates/.../aseguradora_form.html` | Tarjeta «Sello» con una vista previa | 1 |
| `templates/.../checklist.html` y `static/checklist.js` | Columna «Lleva sello», visible solo si la aseguradora tiene sello | 3 |
| `templates/.../visor.html` | Campos ocultos `sello_<n>` y `sello_factura`; botón «Poner sello» en el pie del modal; panel lateral con los campos; marca en la miniatura; la definición del sello en `data-sello-aseguradora` | 4–9 |
| `static/sellos.js` (nuevo) | Mostrar u ocultar «Poner sello» según los documentos de la página; dibujar el sello en HTML sobre `.pagina-hoja`; arrastrarlo con mouse, dedo o flechas del teclado; escribir los valores; quitar el sello; la vista de la factura adjunta | 4–9 |
| `static/sellos.css` (nuevo) | Aspecto del sello en pantalla, igual que en el PDF | 6, 11 |
| `static/visor.js` | Dos cambios mínimos: avisa con el evento `visor:pagina` cuando muestra una página o cambia sus documentos, y guarda y restaura `sello_*` en el borrador | 4, 14 |
| `templates/.../paquete.html` | Lista de las páginas selladas, con sus datos | 13 |
| `tests/test_expedientes_seguros.py` | Sección «Sellos» (ver tareas) | todos |
| `tests/e2e/` | Prueba de navegador: poner, mover y quitar un sello, y generar | 4–9 |
| `docs/PLAN_EXPEDIENTES_SEGUROS.md` | Sección «Sellos» | — |

**No se tocan:**
- `sap.py`: los datos se escriben a mano (RF-7).
- `envio.py`.
- El núcleo.
- `requirements-expedientes_seguros.txt`: no hay dependencias nuevas.

## Cómo se usa en el visor

1. Caja abre una página y le asigna un documento que lleva sello, por ejemplo «Factura original».
   En el pie aparece **«Poner sello»**.
2. Al pulsarlo:
   - el checklist del costado cambia por el panel **«Sello de La Ceiba»**, con un campo por cada
     dato y el foco en el primero;
   - el sello aparece sobre la página, en la zona de Descripción (`x = 0.08`, `y = 0.34`, como
     en las muestras);
   - lo que se escribe se ve en el sello al momento.
3. El sello se arrastra con el mouse o el dedo; con el foco en el sello, las flechas lo mueven un
   1 %. El panel tiene **«Listo»** (vuelve al checklist) y **«Quitar sello»**.
4. La miniatura de la página muestra el ícono `ti-stamp`.
5. **La factura adjunta:** al elegir el PDF, el botón «Poner sello en la factura» lo sube a
   `/factura/vista` y abre el mismo modal con esa imagen.

## Decisiones

| Decisión | Alternativa descartada y por qué |
|---|---|
| Dibujar el sello con operadores PDF a mano, sobre `pypdf` | `reportlab`: es una dependencia nueva (principio 1) para dibujar solo recuadros, líneas y texto. Una imagen PNG estampada: no es nítida (RF-11) y pesa más |
| El sello en dos columnas de `ASEGURADORAS` | Una tabla aparte: hoy es uno por aseguradora (1 a 1), y una tabla más solo agrega joins |
| La posición como fracción de la página que se ve | En puntos PDF: depende del tamaño y del giro de cada escaneo |
| Un `sellos.js` aparte que se comunica por un evento | Meterlo en `visor.js`: ya tiene 27 KB y mezclaría dos temas |
| Vista de la factura generada en el servidor (`/factura/vista`) | Incluir pdf.js en el navegador: es una dependencia grande, y el servidor ya genera imágenes con pypdfium2 |
| El sello se estampa en la copia al generar | Guardar un PDF ya sellado aparte: sería un archivo intermedio con datos personales y sin necesidad |
| La factura se sella solo en la página 1 (RF-5) | Elegir la página de la factura: las facturas FEL de Canella son de una página |

## Riesgos

- **Fuentes:** Helvetica estándar no tiene todos los caracteres, por ejemplo los emojis. Lo que no
  esté en WinAnsi se reemplaza por «?». Para placas, nombres y pólizas alcanza.
- **El borrador no restaura la factura** (el navegador no permite volver a llenar un archivo), así
  que tampoco su sello. Ya pasa hoy con la factura y el aviso de borrador lo dice.
- **Diferencias entre pantalla y PDF:** la posición en pantalla y en el PDF pueden diferir unos
  píxeles por el redondeo. Se valida con las tres muestras reales en T9.
