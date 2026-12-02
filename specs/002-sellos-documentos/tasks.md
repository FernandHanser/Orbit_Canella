# 002 · Tareas: sellos de aseguradora

Plan: [plan.md](plan.md). Va después de la spec 001, porque su migración se encadena a la de 001.
Una tarea a la vez, empezando por la prueba; se marca `[x]` cuando `python -m pytest` pasa.

- [x] **T1 · Modelos y migración con datos iniciales** (RF-1, RF-2, RF-3, RF-13)
  - **Hecho cuando** hay pruebas que comprueban que:
    - `upgrade` y `downgrade` pasan en SQLite;
    - en `tests/test_migraciones.py`, CEIBA, RURAL y UNIVERSALES quedan con sus campos y columnas,
      y «Factura original» con `lleva_sello`;
    - una base sin esas aseguradoras migra sin error.

- [x] **T2 · Dibujo del sello en PDF** (RF-10, RF-11)
  - `sellos.estampar()` y la tabla de anchos de Helvetica.
  - **Hecho cuando** hay pruebas que comprueban que:
    - el PDF que sale tiene en esa página el texto de los rótulos y de los valores (se extrae con
      pypdf);
    - «PÓLIZA» y «Peña» salen bien;
    - un valor largo no pasa del ancho de su casilla;
    - en una página girada 90°, el sello queda donde se ve;
    - el PDF de entrada no cambia.

- [x] **T3 · Reglas del sello** (RF-9, RF-12; casos límite)
  - `reglas.sello_valido()` y `reglas.sellos_por_pagina()`.
  - **Hecho cuando** hay pruebas que comprueban que:
    - un JSON roto, `x` fuera de 0–1, una cantidad de valores distinta o valores de más de 60
      caracteres se rechazan;
    - una página con dos documentos con sello da un solo sello;
    - hay advertencia si un documento con sello tiene páginas pero ninguna sellada.

- [x] **T4 · Armado del paquete con sellos** (RF-5, RF-10, RF-13)
  - `documentos.armar(sellos=…)`, `servicios.armar_paquete` y `Paquete.sellos`.
  - **Hecho cuando** hay pruebas que comprueban que:
    - la página sellada sale sellada en el PDF principal;
    - un documento «archivo aparte» con sello sale sellado en su propio PDF;
    - la factura adjunta sale sellada, tanto unida como separada;
    - el original de SAP y la factura subida conservan su `sha256`;
    - la evidencia queda en `Paquete.sellos`.

- [x] **T5 · Configuración del sello y del checklist** (RF-1, RF-3)
  - La tarjeta «Sello» en la aseguradora y la columna «Lleva sello» en el checklist.
  - **Hecho cuando** hay pruebas que comprueban que:
    - se guardan los campos, uno por línea, con un máximo de 12 y 40 caracteres cada uno, y las
      columnas, 1 o 2;
    - vaciar los campos quita el sello;
    - sin sello no se muestra la columna;
    - quien opera recibe 403.

- [x] **T6 · Visor: servidor** (RF-4, RF-5, RF-6, RF-12)
  - `visor()` pasa la definición del sello; `generar()` lee `sello_*` y `sello_factura`; la ruta
    `/factura/vista`.
  - **Hecho cuando** hay pruebas que comprueban que:
    - el visor trae `data-sello-aseguradora` solo si la aseguradora tiene sello;
    - generar con `sello_3` deja la página 3 sellada;
    - `/factura/vista` con un PDF devuelve un JPEG y con un archivo que no es PDF devuelve 422;
    - no queda nada guardado en disco.

- [x] **T7 · Visor: `sellos.js` y `sellos.css`** (RF-4, RF-6, RF-7, RF-8, RF-9)
  - Botón, panel, sello que cambia al escribir, arrastre con mouse, dedo y teclado, quitar, marca
    en la miniatura.
  - **Hecho cuando** la prueba e2e (Playwright, en :5057) hace esto:
    1. abre la página 1;
    2. le asigna «Factura original»;
    3. pone el sello y escribe la placa;
    4. lo arrastra;
    5. genera el paquete;

    y el PDF descargado tiene la placa escrita en la página 1.

- [x] **T8 · Borrador y detalle del paquete** (RF-13, RF-14)
  - `visor.js` guarda y restaura `sello_*`; `paquete.html` lista los sellos.
  - **Hecho cuando** la prueba e2e recarga la página y el sello sigue ahí, y una prueba
    comprueba que el detalle del paquete muestra la página y los datos del sello.

- [ ] **T9 · Prueba con las tres muestras reales**
  - En :5057 (base temporal), con los PDF de `SELLO_DE_ASEGURADORAS_` como anexo simulado, se
    sella con los datos de cada muestra.
  - **Hecho cuando** el usuario compara el PDF generado con el escaneo y aprueba el aspecto y la
    posición.

- [x] **T10 · Documentación**
  - En `docs/PLAN_EXPEDIENTES_SEGUROS.md`: la sección «Sellos» (qué es, quién lo define, cómo se
    pone, qué queda registrado).
  - En `specs/README.md`: el estado de la spec.
  - Regenerar el grafo: `python -m graphify update .`.
  - **Hecho cuando** la guía y la spec coinciden con lo implementado.

## Validación (02/12/2026)

Las pruebas están en `tests/test_expedientes_seguros.py` (sección «sellos»),
`tests/test_migraciones.py` y `tests/e2e/test_expedientes_sellos.py`. La suite completa y las dos
pruebas de navegador pasan.

| RF | Prueba |
|---|---|
| RF-1 | `test_admin_define_el_sello_de_la_aseguradora`, `test_el_sello_valida_sus_campos` |
| RF-2 | `test_expedientes_quedan_con_los_sellos_de_ceiba_rural_y_universales` |
| RF-3 | `test_lleva_sello_en_el_checklist_solo_si_la_aseguradora_tiene_sello`, `test_quien_opera_no_configura_el_sello` |
| RF-4 | `test_el_visor_trae_el_sello_solo_si_la_aseguradora_lo_tiene`; e2e `test_poner_escribir_mover_recargar_y_generar_con_sello` (el botón aparece al asignar «Factura original») |
| RF-5 | `test_vista_de_la_factura_adjunta`, `test_la_factura_adjunta_sale_sellada_unida_o_separada`; e2e `test_sello_en_la_factura_adjunta` |
| RF-6, RF-7 | e2e: el panel reemplaza al checklist y el sello muestra la placa al escribirla |
| RF-8 | e2e: arrastre con el mouse y flecha del teclado (la flecha mueve el sello, no cambia de página) |
| RF-9 | e2e: marca «Sello» en la miniatura, «Editar sello», «Quitar sello» |
| RF-10 | `test_la_pagina_sellada_sale_sellada_y_el_original_no_cambia`, `test_el_documento_aparte_sale_sellado_en_su_propio_pdf`, `test_generar_con_sello_deja_la_pagina_sellada` |
| RF-11 | `test_el_sello_deja_rotulos_y_valores_en_la_pagina` (texto extraíble, no imagen), `test_el_sello_escribe_tildes_y_enes` |
| RF-12 | `test_advierte_el_documento_con_sello_que_no_quedo_sellado`, `test_sello_ignorado_o_documento_sin_sellar_se_avisa_sin_impedir` |
| RF-13 | `test_la_pagina_sellada_sale_sellada_y_el_original_no_cambia` (evidencia), `test_el_detalle_del_paquete_muestra_los_sellos` |
| RF-14 | e2e: tras recargar, el sello sigue en el campo y en la miniatura |
| Casos límite | `test_solo_se_sellan_paginas_elegidas_con_documento_que_lleva_sello` (una hoja, un sello), `test_en_una_pagina_girada_el_sello_queda_derecho_como_se_ve`, `test_un_valor_largo_se_achica_y_no_se_sale_de_su_casilla`, `test_vale_el_sello_con_que_se_abrio_el_visor`, `test_sello_valido_acepta_lo_bien_formado_y_rechaza_lo_demas` |

**Diferencias con el plan:**

- **`sello_definicion` en el formulario:** el visor manda el sello con que se abrió y el servidor
  lo valida (`reglas.definicion_sello_valida`). Así se cumple el caso límite «vale el sello que se
  cargó al abrir el visor»; el plan no decía cómo.
- **El sello escala con el ancho de la página, también en el PDF** (`sellos.escala`). El plan fijaba
  los tamaños en puntos. Con eso, en una hoja apaisada u oficio, el PDF no coincidía con lo que se
  ve en pantalla.
- **`_sello.html` (nuevo):** el sello y el panel de campos son macros. La vista previa de la
  aseguradora y el visor usan el mismo HTML.
- **La imagen de la factura llega como `data:`:** la CSP del hub no admite imágenes `blob:`.
- **`visor.js` tiene cinco cambios mínimos y no dos:**
  - el evento `visor:pagina`;
  - el evento `visor:cancelar`, para que Cancelar quite también los sellos;
  - los avisos de sellos en «¿Generar con pendientes?»;
  - escucha `sello:cambio`;
  - borrador de `[data-sello-campo]`.
- **Detalles de pantalla:**
  - **Íconos:** se usa `ti-rubber-stamp`, porque `ti-stamp` no existe en Tabler Icons 3.48.
  - **Rótulos:** de 8 pt.
  - **Borde:** de 1 pt, como dice el plan.

**Pendiente de T9:** el usuario compara los PDF sellados con las muestras y aprueba el aspecto.
