# 002 · Tareas: firma de quien envía

Plan: [plan.md](plan.md). Una tarea a la vez, empezando por la prueba. Se marca `[x]` cuando
`python -m pytest` pasa completo.

- [x] **T1 · Modelos y migración** (RF-1, RF-5)
  - Clases `Firma` y `ArchivoConfiguracion` en `models.py`.
  - Migración `b1f4e7a93c20` escrita a mano: `flask db migrate` se habría conectado a la base
    real del `.env`. La prueba que compara el `upgrade` con los modelos confirma que coinciden.
  - **Hecho cuando:** `upgrade` y `downgrade` pasan en SQLite, `tests/test_migraciones.py` y
    `tests/test_arquitectura.py` están en verde y la migración solo crea las dos tablas.

- [x] **T2 · Firma en texto y en HTML, como reglas puras** (RF-4, RF-8, RF-12)
  - `reglas.firma_texto()`, `reglas.firma_html()` y `reglas.cuerpo_html()`.
  - **Hecho cuando** hay pruebas que comprueban que:
    - sin móvil no aparece «Móvil»;
    - sin extensión no aparece «ext.»;
    - `<script>` y `&` en el nombre salen escapados;
    - los saltos de línea y la sangría del cuerpo se conservan;
    - sin logo no hay `<img>`.

- [x] **T3 · Correo con texto, HTML y logo** (RF-8)
  - `_mensaje()`, `correo_eml()` y `correo_saliente()` aceptan una firma opcional (texto, HTML y
    logo).
  - **Hecho cuando** hay pruebas que comprueban que:
    - el mensaje tiene una parte de texto y una HTML, y los PDF siguen como adjuntos;
    - el logo es una imagen relacionada cuyo `Content-ID` coincide con el `src="cid:…"`;
    - sin firma, el correo queda igual que hoy, con el mismo cuerpo y los mismos adjuntos.

- [x] **T4 · Servicios de la firma** (RF-6, RF-7, RF-9, RF-10)
  - `firma_de`, `guardar_firma`, `logo_firma` y `guardar_logo`.
  - `eml(paquete, usuario_id)` y `enviar(...)` toman la firma de **ese** usuario.
  - **Hecho cuando** hay pruebas que comprueban que:
    - si un usuario arma y otro envía, va la firma de quien envía;
    - el modo prueba también lleva la firma;
    - sin firma, el correo sale sin firma y sin error.

- [x] **T5 · Pantalla «Mi firma»** (RF-1, RF-2, RF-3)
  - `firmas.py`, `firma_form.html`, `_firma.html` y `firma.js`.
  - **Hecho cuando** hay pruebas que comprueban que:
    - en la primera visita el nombre y el correo vienen de la cuenta del hub;
    - al guardar y volver se ven los datos guardados;
    - un usuario no puede ver ni editar la firma de otro (no hay ruta con id);
    - sin el permiso del módulo responde 403.

- [x] **T6 · Pantalla «Logo de la firma»** (RF-5)
  - Solo para quien administra.
  - **Hecho cuando** hay pruebas que comprueban que:
    - un PNG válido se guarda;
    - un archivo de más de 1 MB, que no es imagen o que es un GIF se rechaza con un mensaje;
    - quien opera recibe 403.

- [x] **T7 · Vista previa y aviso en el visor y el paquete** (RF-9, RF-11)
  - **Hecho cuando** hay pruebas que comprueban que:
    - el visor y el detalle del paquete muestran la firma de quien mira;
    - sin firma aparece el aviso con el enlace a «Mi firma»;
    - el botón «Enviar» sigue habilitado aunque no haya firma.

- [ ] **T8 · Logo inicial y prueba en el navegador**
  - Recortar el logo de `FIRMA PARA CORREOS.png` y dejarlo en el scratchpad para subirlo.
  - Revisar en `python -m tests.e2e.servidor` (:5057) el flujo completo: «Mi firma», el logo, el
    visor, el paquete y el `.eml` descargado.
  - **Hecho cuando** el `.eml` abierto en Outlook muestra el cuerpo, la firma y el logo. Lo
    confirma el usuario.

- [x] **T9 · Documentación**
  - En `docs/PLAN_EXPEDIENTES_SEGUROS.md`: la sección «Firma del correo» y el estado del
    encabezado al día.
  - En `specs/README.md`: el estado de la spec.
  - Regenerar el grafo: `python -m graphify update .`.
  - **Hecho cuando** la guía explica quién llena la firma, quién sube el logo y qué pasa si no
    hay firma.

## Validación (02/12/2026)

Todas las pruebas están en `tests/test_expedientes_seguros.py`. La suite completa pasa.

| RF | Prueba |
|---|---|
| RF-1 | `test_mi_firma_se_guarda_y_es_solo_mia`, `test_guardar_firma_reemplaza_la_anterior` |
| RF-2 | `test_mi_firma_propone_nombre_y_correo_de_la_cuenta` |
| RF-3 | `test_mi_firma_propone_nombre_y_correo_de_la_cuenta` (marcas `data-firma` y `firma.js`); revisada en el navegador |
| RF-4 | `test_firma_en_texto_omite_los_datos_vacios`, `test_firma_html_escapa_y_enlaza` |
| RF-5 | `test_logo_de_la_firma_valida_y_guarda`, `test_logo_de_la_firma_solo_quien_administra` |
| RF-6 | `test_el_correo_lleva_la_firma_de_quien_envia_no_de_quien_armo` |
| RF-7 | `test_el_correo_lleva_la_firma_de_quien_envia_no_de_quien_armo` (el `.eml`) |
| RF-8 | `test_correo_con_firma_lleva_texto_html_logo_y_adjuntos`, `test_cuerpo_html_conserva_saltos_y_sangria` |
| RF-9 | `test_sin_firma_el_correo_sale_igual`, `test_visor_y_paquete_muestran_la_firma_de_quien_mira` |
| RF-10 | `test_en_modo_prueba_tambien_va_la_firma` |
| RF-11 | `test_visor_y_paquete_muestran_la_firma_de_quien_mira` |
| RF-12 | `test_correo_sin_firma_queda_como_antes` (firma sin logo) |
| Validación del formulario | `test_mi_firma_valida`, `test_mi_firma_requiere_el_modulo` |

**Diferencias con el plan:**

- **`ArchivoConfiguracion` en vez de `Archivo`:** `corte_caja` ya tiene una clase `Archivo` y el
  registro de SQLAlchemy es compartido.
- **Migración escrita a mano:** `flask db migrate` se habría conectado a la base real.
  `test_upgrade_desde_cero_deja_el_mismo_esquema_que_los_modelos` confirma que coincide con los
  modelos.
- **`vista_firma` y `logo_como_data_uri` en `servicios.py`:** el plan las ponía en `firmas.py`, pero
  `views.py` las necesita y `firmas.py` importa `views`.
- **`firma_html(editable=True)`:** la vista previa en vivo cambia los textos del mismo HTML que se
  envía, así el diseño no se repite en JS.
- **No estaba en el plan:** se corrigió el cuerpo con los saltos de línea duplicados, que ya pasaba
  en producción (`test_el_cuerpo_conserva_sus_saltos_de_linea_sin_duplicarlos`).
- **En el detalle del paquete,** la firma se muestra en la columna de «Correo». En la columna
  izquierda el logo quedaba aplastado.

**Pendiente de T8:** que el usuario abra en Outlook el `.eml` de la revisión y confirme que se ve
bien.
