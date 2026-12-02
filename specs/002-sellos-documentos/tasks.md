# 002 · Tareas: sellos de aseguradora

Plan: [plan.md](plan.md). Va después de la spec 001, porque su migración se encadena a la de 001.
Una tarea a la vez, empezando por la prueba; se marca `[x]` cuando `python -m pytest` pasa.

- [ ] **T1 · Modelos y migración con datos iniciales** (RF-1, RF-2, RF-3, RF-13)
  - **Hecho cuando** hay pruebas que comprueban que:
    - `upgrade` y `downgrade` pasan en SQLite;
    - en `tests/test_migraciones.py`, CEIBA, RURAL y UNIVERSALES quedan con sus campos y columnas,
      y «Factura original» con `lleva_sello`;
    - una base sin esas aseguradoras migra sin error.

- [ ] **T2 · Dibujo del sello en PDF** (RF-10, RF-11)
  - `sellos.estampar()` y la tabla de anchos de Helvetica.
  - **Hecho cuando** hay pruebas que comprueban que:
    - el PDF que sale tiene en esa página el texto de los rótulos y de los valores (se extrae con
      pypdf);
    - «PÓLIZA» y «Peña» salen bien;
    - un valor largo no pasa del ancho de su casilla;
    - en una página girada 90°, el sello queda donde se ve;
    - el PDF de entrada no cambia.

- [ ] **T3 · Reglas del sello** (RF-9, RF-12; casos límite)
  - `reglas.sello_valido()` y `reglas.sellos_por_pagina()`.
  - **Hecho cuando** hay pruebas que comprueban que:
    - un JSON roto, `x` fuera de 0–1, una cantidad de valores distinta o valores de más de 60
      caracteres se rechazan;
    - una página con dos documentos con sello da un solo sello;
    - hay advertencia si un documento con sello tiene páginas pero ninguna sellada.

- [ ] **T4 · Armado del paquete con sellos** (RF-5, RF-10, RF-13)
  - `documentos.armar(sellos=…)`, `servicios.armar_paquete` y `Paquete.sellos`.
  - **Hecho cuando** hay pruebas que comprueban que:
    - la página sellada sale sellada en el PDF principal;
    - un documento «archivo aparte» con sello sale sellado en su propio PDF;
    - la factura adjunta sale sellada, tanto unida como separada;
    - el original de SAP y la factura subida conservan su `sha256`;
    - la evidencia queda en `Paquete.sellos`.

- [ ] **T5 · Configuración del sello y del checklist** (RF-1, RF-3)
  - La tarjeta «Sello» en la aseguradora y la columna «Lleva sello» en el checklist.
  - **Hecho cuando** hay pruebas que comprueban que:
    - se guardan los campos, uno por línea, con un máximo de 12 y 40 caracteres cada uno, y las
      columnas, 1 o 2;
    - vaciar los campos quita el sello;
    - sin sello no se muestra la columna;
    - quien opera recibe 403.

- [ ] **T6 · Visor: servidor** (RF-4, RF-5, RF-6, RF-12)
  - `visor()` pasa la definición del sello; `generar()` lee `sello_*` y `sello_factura`; la ruta
    `/factura/vista`.
  - **Hecho cuando** hay pruebas que comprueban que:
    - el visor trae `data-sello-aseguradora` solo si la aseguradora tiene sello;
    - generar con `sello_3` deja la página 3 sellada;
    - `/factura/vista` con un PDF devuelve un JPEG y con un archivo que no es PDF devuelve 422;
    - no queda nada guardado en disco.

- [ ] **T7 · Visor: `sellos.js` y `sellos.css`** (RF-4, RF-6, RF-7, RF-8, RF-9)
  - Botón, panel, sello que cambia al escribir, arrastre con mouse, dedo y teclado, quitar, marca
    en la miniatura.
  - **Hecho cuando** la prueba e2e (Playwright, en :5057) hace esto:
    1. abre la página 1;
    2. le asigna «Factura original»;
    3. pone el sello y escribe la placa;
    4. lo arrastra;
    5. genera el paquete;

    y el PDF descargado tiene la placa escrita en la página 1.

- [ ] **T8 · Borrador y detalle del paquete** (RF-13, RF-14)
  - `visor.js` guarda y restaura `sello_*`; `paquete.html` lista los sellos.
  - **Hecho cuando** la prueba e2e recarga la página y el sello sigue ahí, y una prueba
    comprueba que el detalle del paquete muestra la página y los datos del sello.

- [ ] **T9 · Prueba con las tres muestras reales**
  - En :5057 (base temporal), con los PDF de `SELLO_DE_ASEGURADORAS_` como anexo simulado, se
    sella con los datos de cada muestra.
  - **Hecho cuando** el usuario compara el PDF generado con el escaneo y aprueba el aspecto y la
    posición.

- [ ] **T10 · Documentación**
  - En `docs/PLAN_EXPEDIENTES_SEGUROS.md`: la sección «Sellos» (qué es, quién lo define, cómo se
    pone, qué queda registrado).
  - En `specs/README.md`: el estado de la spec.
  - Regenerar el grafo: `python -m graphify update .`.
  - **Hecho cuando** la guía y la spec coinciden con lo implementado.

## Validación

Se llena al terminar: cada RF con la prueba que lo cubre, y el diff contra la lista de archivos del
plan.
