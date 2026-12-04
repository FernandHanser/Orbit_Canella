# 006 · Contraseñas: misma experiencia de navegación que el prototipo

Modo rápido (como las specs 004 y 005). Pedido del 03/12/2026: «las vistas previas de documentos como las teníamos
originalmente, que los filtros funcionen y la misma experiencia de navegar que en la plataforma original,
manteniendo el diseño de ORBIT». Fuente (solo lectura): `dashboard.html`, `contrasena.html`,
`_selector_hojas.html` y `_ventana_correo.html` del prototipo.

## Qué cambia (diseño de ORBIT: tarjetas, modales y botones de Tabler)

**Lista de solicitudes**
- RF-1 Toda la fila abre el detalle (también con Enter o Ctrl+clic en otra pestaña), con la pantalla de carga
  «Cargando el registro…» y el nombre del proveedor.
- RF-2 La fila de una contraseña GENERADA se distingue (fondo azul claro y borde izquierdo).
- RF-3 Columna Docs, como el prototipo: en una aceptada con carpeta, el **ojo** abre la ventana con los archivos
  del trámite (cada uno se abre en otra pestaña), la **impresora** imprime todo el paquete compaginado sin salir de
  la lista y **elegir páginas** abre el selector de hojas. En una rechazada, el ojo muestra qué mandó el correo y
  por qué se rechazó, con sus archivos y el enlace a la contraseña si la tiene.
- RF-4 Estado y gerente se aplican al elegirlos; «Hoy» conserva el estado elegido.
- RF-5 Con un gerente elegido: «Reporte del gerente» (uno por empresa y moneda) y «Imprimir paquete del gerente
  (N)», que abre el selector con el reporte y sus contraseñas.
- RF-6 Total bajo los filtros: «N correos (M contraseñas) de hoy/del rango», más los correos mixtos.
- RF-7 La lista se actualiza sola cada 3 segundos (tarjetas y tabla) mientras no haya una ventana abierta ni la
  pestaña esté oculta.

**Selector de hojas (ventana, igual al prototipo)**
- RF-8 Hojas agrupadas por documento o, compaginado (por defecto), por OC; clic en la hoja la marca o desmarca;
  «Seleccionar documento» por grupo; «Seleccionar todas» / «Quitar selección»; conteo y «Imprimir las
  seleccionadas», que abre el diálogo de impresión sin salir de la página.
- RF-9 «Ver en grande»: anterior/siguiente (también con las flechas), marcar desde ahí y el lápiz «Escribir»:
  clic donde va el texto, se corrige con clic y se borra con ×; las notas se imprimen con la hoja.

**Detalle**
- RF-10 Visor de documentos junto a los datos: el PDF del trámite dentro de la página y una lista para cambiar de
  documento.
- RF-11 «Ver contraseña» abre el PDF oficial en una ventana, con «Abrir en otra pestaña»; «Elegir páginas» e
  «Imprimir todo» como en la lista.

**Seguridad**
- RF-12 Solo los PDF y archivos del propio módulo se pueden mostrar dentro de sus páginas (mismo origen); el resto
  del hub sigue sin poder mostrarse en un marco.

Sin JavaScript (o si falla) se conservan las pantallas actuales: el enlace «Detalle», la pantalla Documentos e
impresión y Paquete del gerente.

## Tareas

- [x] T1 Rutas de datos: archivos y hojas en JSON (solicitud y paquete del gerente), reportes del gerente y
  cabeceras de marco en los PDF del módulo + pruebas.
- [x] T2 Lista: fila enlace, generada, columna Docs, filtros al cambiar, reportes y paquete, total y
  actualización automática.
- [x] T3 Selector de hojas y visor ampliado con lápiz.
- [x] T4 Detalle: visor de documentos, Ver contraseña, Elegir páginas e Imprimir todo.
- [x] T5 Verificación: pytest, filtros contra la base real (solo lectura) y navegador (escritorio y celular,
  claro y oscuro) en el servidor de QA.

## Validación (03/12/2026)

| RF | Cómo se verificó | Resultado |
|---|---|---|
| RF-1 | e2e: la fila abre el detalle; pytest: `data-fila-enlace` y pantalla de carga | ✅ |
| RF-2 | pytest `fila-generada`; captura | ✅ |
| RF-3 | e2e: ojo con archivos y ventana del rechazo; pytest: botones de la columna Docs | ✅ |
| RF-4 | e2e: estado y gerente filtran al elegirlos; pytest: «Hoy» conserva el estado | ✅ |
| RF-5 | pytest: reporte por empresa y moneda y paquete del gerente en el selector | ✅ |
| RF-6 | pytest: «N correos (M contraseñas)» | ✅ |
| RF-7 | pytest: la actualización no se anota en el log; se detiene a los 5 min sin actividad para que la sesión venza | ✅ |
| RF-8, RF-9 | e2e: marcar hojas, vista ampliada, flechas, Esc, lápiz e impresión con notas | ✅ |
| RF-10, RF-11 | e2e: el visor carga el PDF y cambia de documento; pytest: Ver contraseña, Elegir páginas, Imprimir todo | ✅ |
| RF-12 | pytest: los PDF del módulo admiten marco del mismo origen; las páginas siguen con `DENY` | ✅ |

- Filtros contra la base real (solo lectura, 3 rangos): estados y gerentes cuadran con un conteo directo en SQL;
  0 diferencias.
- Pruebas: 1188 y 28 de navegador. Capturas en escritorio, celular (sin desbordar) y tema oscuro.
- Cambio de criterio: quien supervisa ya veía «Imprimir» en Documentos e impresión (spec 004); la prueba de la
  fase 1 que lo prohibía en la lista y el detalle se ajustó (imprimir no cambia nada en STOD).
- El visor de PDF del navegador no existe en el Chromium de las pruebas: se verifica que el PDF cargue (200).
