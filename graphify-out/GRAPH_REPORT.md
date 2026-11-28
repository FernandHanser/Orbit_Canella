# Graph Report - AUTOMATE_CANELLA  (2026-11-28)

## Corpus Check
- 92 files · ~111,507 words
- Verdict: corpus is large enough that graph structure adds value.
- Unclassified: 13 file(s) not represented in the graph (top: (none) 4, .css 4, .ini 2)

## Summary
- 1532 nodes · 3560 edges · 71 communities (52 shown, 19 thin omitted)
- Extraction: 92% EXTRACTED · 8% INFERRED · 0% AMBIGUOUS · INFERRED: 276 edges (avg confidence: 0.93)
- Token cost: 0 input · 0 output

## Graph Freshness
- Built from commit: `9b40845e`
- Run `git rev-parse HEAD` and compare to check if the graph is stale.
- Run `graphify update .` after code changes (no API cost).

## Community Hubs (Navigation)
- test_expedientes_seguros.py
- test_acceso.py
- aseguradoras.py
- sap.py
- expedientes_seguros/reglas.py
- test_logs_ejecuciones.py
- corte_caja/reglas.py
- admin.py
- corte_caja/servicios.py
- Correo
- 02_esquema.sql
- _armar_combinado
- core/cli.py
- test_arquitectura.py
- desplegar
- expedientes_seguros/servicios.py
- ejecuciones.py
- visor.js
- expedientes_seguros/views.py
- auth.py
- logs.py
- crear_usuario
- test_corte_caja.py
- envio.py
- Usuario
- stod
- ejecucion
- expedientes_seguros/configuracion.py
- stod.py
- app/__init__.py
- original
- servidor.py
- Modulo
- tests/conftest.py
- registro
- test_sesion.py
- test_interfaz.py
- modo_envio
- re
- documentos.py
- emblema-canella.js
- test_admin_usuarios.py
- instalar_pruebas.ps1
- e2e/conftest.py
- test_migraciones.py
- entrar
- corte_caja/views.py
- get_logger
- sesion.js
- correos.js
- BuzonFalso
- SmtpFalso
- iniciar
- interaccion.js
- typing
- menu.js
- checklist.js
- inicio.js
- parallax-acceso.js
- test_modulo_sin_configurar_avisa_en_bandeja_y_en_visor

## God Nodes (most connected - your core abstractions)
1. `Usuario` - 85 edges
2. `crear_usuario()` - 48 edges
3. `Paquete` - 37 edges
4. `get_logger()` - 36 edges
5. `create_app()` - 33 edges
6. `ejecutar_tarea()` - 31 edges
7. `Modulo` - 28 edges
8. `registro()` - 27 edges
9. `Aseguradora` - 25 edges
10. `Empresa` - 25 edges

## Surprising Connections (you probably didn't know these)
- `test_admin_no_cambia_roles_ni_se_deshabilita()` --uses--> `Usuario`  [INFERRED]
  tests/test_acceso.py → app/core/models.py
- `test_superadmin_no_se_modifica_por_la_web()` --uses--> `Usuario`  [INFERRED]
  tests/test_acceso.py → app/core/models.py
- `test_autorizado_ejecuta_tarea_web()` --uses--> `Ejecucion`  [INFERRED]
  tests/test_acceso.py → app/core/models.py
- `test_modulo_deshabilitado_no_disponible()` --uses--> `Modulo`  [INFERRED]
  tests/test_acceso.py → app/core/models.py
- `test_deshabilitar_modulo_pide_confirmacion_y_habilitar_no()` --uses--> `Modulo`  [INFERRED]
  tests/test_interfaz.py → app/core/models.py

## Import Cycles
- 2-file cycle: `app/modulos/expedientes_seguros/__init__.py -> app/modulos/expedientes_seguros/aseguradoras.py -> app/modulos/expedientes_seguros/__init__.py`
- 2-file cycle: `app/modulos/expedientes_seguros/__init__.py -> app/modulos/expedientes_seguros/cli.py -> app/modulos/expedientes_seguros/__init__.py`
- 2-file cycle: `app/modulos/corte_caja/__init__.py -> app/modulos/corte_caja/empresas.py -> app/modulos/corte_caja/__init__.py`
- 3-file cycle: `app/modulos/expedientes_seguros/__init__.py -> app/modulos/expedientes_seguros/aseguradoras.py -> app/modulos/expedientes_seguros/servicios.py -> app/modulos/expedientes_seguros/__init__.py`
- 3-file cycle: `app/modulos/expedientes_seguros/__init__.py -> app/modulos/expedientes_seguros/aseguradoras.py -> app/modulos/expedientes_seguros/views.py -> app/modulos/expedientes_seguros/__init__.py`
- 3-file cycle: `app/modulos/expedientes_seguros/__init__.py -> app/modulos/expedientes_seguros/cli.py -> app/modulos/expedientes_seguros/views.py -> app/modulos/expedientes_seguros/__init__.py`
- 3-file cycle: `app/modulos/corte_caja/__init__.py -> app/modulos/corte_caja/empresas.py -> app/modulos/corte_caja/views.py -> app/modulos/corte_caja/__init__.py`
- 3-file cycle: `app/modulos/corte_caja/__init__.py -> app/modulos/corte_caja/cli.py -> app/modulos/corte_caja/views.py -> app/modulos/corte_caja/__init__.py`
- 4-file cycle: `app/modulos/expedientes_seguros/__init__.py -> app/modulos/expedientes_seguros/aseguradoras.py -> app/modulos/expedientes_seguros/views.py -> app/modulos/expedientes_seguros/servicios.py -> app/modulos/expedientes_seguros/__init__.py`
- 4-file cycle: `app/modulos/expedientes_seguros/__init__.py -> app/modulos/expedientes_seguros/cli.py -> app/modulos/expedientes_seguros/views.py -> app/modulos/expedientes_seguros/servicios.py -> app/modulos/expedientes_seguros/__init__.py`

## Communities (71 total, 19 thin omitted)

### Community 0 - "test_expedientes_seguros.py"
Cohesion: 0.05
Nodes (39): Paquete, adjuntos_de(), carpeta_paquete(), checklist_de(), directorio_trabajo(), eml(), guardar_modo_envio(), purgar_antiguos() (+31 more)

### Community 1 - "test_acceso.py"
Cohesion: 0.05
Nodes (13): _cliente(), _input(), test_acceso_foco_en_usuario_al_abrir(), test_acceso_permite_mostrar_la_contrasena(), test_admin_asigna_y_retira_acceso(), test_admin_deshabilita_usuario_y_cierra_su_sesion(), test_admin_no_cambia_roles_ni_se_deshabilita(), test_autorizado_ejecuta_tarea_web() (+5 more)

### Community 2 - "aseguradoras.py"
Cohesion: 0.08
Nodes (27): solo_administradores(), aseguradora_editar(), aseguradora_eliminar(), aseguradora_nueva(), aseguradoras(), checklist(), _codigos(), _errores_checklist() (+19 more)

### Community 3 - "sap.py"
Cohesion: 0.11
Nodes (17): ConfigSap, Anexo, Factura, _fecha(), Llamada, SapNoDisponible, SapSql, _texto() (+9 more)

### Community 4 - "expedientes_seguros/reglas.py"
Cohesion: 0.06
Nodes (28): Adjunto, aplicar_plantilla(), correo_eml(), correo_invalido(), correo_saliente(), direcciones(), es_dpi(), es_factura() (+20 more)

### Community 5 - "test_logs_ejecuciones.py"
Cohesion: 0.07
Nodes (37): ejecutar_tarea(), Ejecucion, test_tarjeta_muestra_ultima_ejecucion_y_titulo_de_seccion(), _ejecucion_con_error(), _ejecucion_en_curso(), _ejecucion_sin_cambios(), _eventos(), _registrar() (+29 more)

### Community 6 - "corte_caja/reglas.py"
Cohesion: 0.08
Nodes (24): carpeta_destino(), clasificar(), dominio(), Error, es_adjunto_ignorable(), es_mensaje_automatico(), extension(), extraer_fecha() (+16 more)

### Community 7 - "admin.py"
Cohesion: 0.07
Nodes (21): _contexto_admin(), ejecucion_detalle(), ejecuciones(), logs(), modulo_estado(), modulos(), modulos_sincronizar(), _nombres_modulos() (+13 more)

### Community 8 - "corte_caja/servicios.py"
Cohesion: 0.17
Nodes (6): _ahora_utc(), Empresa, crear_archivador(), crear_buzon(), empresas_activas(), procesar()

### Community 9 - "Correo"
Cohesion: 0.17
Nodes (6): Buzon, Correo, Archivo, Clasificacion, html_rechazo(), _Procesador

### Community 10 - "02_esquema.sql"
Cohesion: 0.10
Nodes (34): alembic_version, CORTE_CAJA_ARCHIVOS, CORTE_CAJA_CORREOS, CORTE_CAJA_EMPRESAS, EXPEDIENTES_SEGUROS_ASEGURADORAS, EXPEDIENTES_SEGUROS_CODIGOS, EXPEDIENTES_SEGUROS_DOCUMENTOS, EXPEDIENTES_SEGUROS_PAQUETES (+26 more)

### Community 11 - "_armar_combinado"
Cohesion: 0.12
Nodes (10): armar(), concatenar(), imagen_pagina(), mapa_paginas(), paginas_por_linea(), _armar_combinado(), test_armar_toma_las_paginas_en_orden_y_antepone_la_factura(), test_concatenar_junta_todas_las_paginas_de_cada_pieza_en_orden() (+2 more)

### Community 12 - "core/cli.py"
Cohesion: 0.05
Nodes (28): instalar(), listar_usuarios(), logs_buscar(), modulos_listar(), modulos_sincronizar(), quitar_superadmin(), superadmin(), tareas_ejecutar() (+20 more)

### Community 13 - "test_arquitectura.py"
Cohesion: 0.12
Nodes (21): _carpetas_de_modulos(), _id_declarado(), _imports(), _modifica_configuracion_comun(), _nombre(), _resolver(), _tablas(), test_cada_modulo_tiene_sus_pruebas() (+13 more)

### Community 14 - "desplegar"
Cohesion: 0.07
Nodes (29): concurrency, cancel-in-progress, group, name, needs, runs-on, steps, timeout-minutes (+21 more)

### Community 15 - "expedientes_seguros/servicios.py"
Cohesion: 0.07
Nodes (19): Pendiente, RepositorioSap, _ahora(), aseguradora_de(), bandeja(), buscar(), checklist(), correo_sugerido() (+11 more)

### Community 16 - "ejecuciones.py"
Cohesion: 0.10
Nodes (13): ContextoEjecucion, EjecucionEnCurso, _en_curso(), _iniciar(), marcar_interrumpidas(), _rechazar(), ResumenEjecucion, ultimas_ejecuciones() (+5 more)

### Community 17 - "visor.js"
Cohesion: 0.19
Nodes (24): actualizarChecklist(), actualizarContador(), alternar(), asignar(), asignarPorAsignar(), avisarCompleto(), cancelarTodo(), cerrarYIr() (+16 more)

### Community 18 - "expedientes_seguros/views.py"
Cohesion: 0.27
Nodes (8): imagen(), buscar(), _entero(), enviar(), imagen_pagina(), inicio(), _inicio_de_hoy_utc(), paquetes()

### Community 19 - "auth.py"
Cohesion: 0.06
Nodes (35): acceso(), _bloqueado(), cargar_usuario(), _ip(), _registrar_fallo(), revalidar_sesion(), salir(), sesion_estado() (+27 more)

### Community 20 - "logs.py"
Cohesion: 0.13
Nodes (14): ContextoFilter, establecer_ejecucion(), establecer_usuario(), _hora_local(), JsonFormatter, _modulo_desde_registro(), restablecer_ejecucion(), restablecer_usuario() (+6 more)

### Community 21 - "crear_usuario"
Cohesion: 0.09
Nodes (25): crear_usuario(), entrar(), test_admin_no_deshabilita_a_otro_admin(), test_bloqueo_por_intentos_incluso_sin_usuario_local(), test_contrasena_incorrecta(), test_csrf_activo_en_formularios_y_api(), test_deshabilitado_en_hub_no_entra(), test_inactivo_en_stod_no_entra() (+17 more)

### Community 22 - "test_corte_caja.py"
Cohesion: 0.21
Nodes (20): Adjunto, Correo, correo(), procesar(), test_boton_revisar_buzon(), test_boton_revisar_con_spinner_y_confirmacion_solo_en_modo_real(), test_configuracion_incompleta_falla_con_mensaje_claro(), test_correo_invalido_se_rechaza_solo_al_remitente_y_escapado() (+12 more)

### Community 23 - "envio.py"
Cohesion: 0.09
Nodes (14): probar_correo(), ConfigCorreo, correo(), CorreoNoEnviado, Enviador, EnviadorSmtp, _explicar(), _temporal() (+6 more)

### Community 24 - "Usuario"
Cohesion: 0.08
Nodes (13): _aplicar_permisos(), puede_cambiar_estado(), puede_cambiar_rol(), puede_editar(), _registrar_cambios_permisos(), usuario_editar(), usuario_nuevo(), proveedor_identidad() (+5 more)

### Community 25 - "stod"
Cohesion: 0.18
Nodes (12): stod(), test_actualiza_datos_desde_stod(), test_admin_solo_registra_usuarios_aunque_fuerce_el_rol(), test_prerregistro_valida_contra_stod(), test_registrar_exige_nombre_y_apellido(), test_revalidacion_api_responde_401(), test_revalidacion_cierra_sesion_si_se_inactiva_en_stod(), test_revalidacion_con_stod_caido_mantiene_la_sesion() (+4 more)

### Community 26 - "ejecucion"
Cohesion: 0.15
Nodes (7): ejecucion(), mensaje_de_error(), _serializar(), test_ejecucion_fallida_revierte_los_cambios_de_la_tarea(), test_error_muestra_mensaje_sin_tipo_de_excepcion(), test_tarea_puede_terminar_sin_cambios(), test_tarea_que_termina_despues_de_marcada_registra_su_resultado_real()

### Community 27 - "expedientes_seguros/configuracion.py"
Cohesion: 0.15
Nodes (10): ceco_por_defecto(), ConfiguracionIncompleta, _identificador(), retencion_dias(), sap(), servidor_anexos(), _valor(), test_campo_fel_invalido_se_rechaza() (+2 more)

### Community 28 - "stod.py"
Cohesion: 0.08
Nodes (14): Identidad, IdentidadNoDisponible, normalizar_usuario(), ProveedorIdentidad, registrar_proveedor(), _cadena_conexion(), conexion_stod(), instalar() (+6 more)

### Community 29 - "app/__init__.py"
Cohesion: 0.10
Nodes (9): mantenimiento_al_iniciar(), configurar_logging(), url_pagina(), instalar_cabeceras(), create_app(), _instalar_plantillas(), _contexto(), test_database_url_es_obligatoria() (+1 more)

### Community 30 - "original"
Cohesion: 0.25
Nodes (5): leer(), ruta_accesible(), original(), test_leer_archivo_inexistente_da_file_not_found(), test_ruta_accesible_cambia_el_servidor_de_la_ruta_unc()

### Community 31 - "servidor.py"
Cohesion: 0.17
Nodes (9): _informe_md(), main(), _nombre_archivo(), recorrer(), _ruta(), crear_app_qa(), main(), _olvidar_env_real() (+1 more)

### Community 32 - "Modulo"
Cohesion: 0.11
Nodes (11): ModuloDisponible, modulos_de_usuario(), sincronizar_catalogo(), sincronizar_si_hay_esquema(), Atencion, inicio(), requiere_atencion(), salud() (+3 more)

### Community 33 - "tests/conftest.py"
Cohesion: 0.19
Nodes (9): admin(), aislar_peticiones(), app(), autorizado(), client(), entrar_como(), _entrar(), sin_permiso() (+1 more)

### Community 34 - "registro"
Cohesion: 0.13
Nodes (14): cargar_modulos(), DefinicionModulo, _descubrir(), registro(), RegistroModulos, _pedir(), _rutas_de_modulos(), test_hay_modulos_y_rutas_que_revisar() (+6 more)

### Community 35 - "test_sesion.py"
Cohesion: 0.20
Nodes (7): _mover(), test_api_con_sesion_vencida_responde_401(), test_consultar_estado_no_cuenta_como_actividad(), test_extender_renueva_la_inactividad(), test_formulario_con_sesion_vencida_lleva_al_login_y_no_a_un_400(), test_inactividad_cierra_con_motivo_y_vuelve_a_la_pagina(), test_la_actividad_renueva_y_la_jornada_no()

### Community 37 - "modo_envio"
Cohesion: 0.29
Nodes (5): modo_envio(), ModoEnvio, _modo_envio(), test_el_administrador_cambia_el_modo_de_envio(), test_el_cajero_no_cambia_el_modo_de_envio()

### Community 38 - "re"
Cohesion: 0.18
Nodes (6): test_con_bom_para_powershell_5(), test_el_puerto_interno_lo_pone_el_instalador(), test_el_workflow_despliega_solo_si_pasan_las_pruebas(), test_instala_todos_los_requirements(), test_powershell_sin_errores_de_sintaxis(), _valor()

### Community 39 - "documentos.py"
Cohesion: 0.13
Nodes (10): Archivador, ArchivoGuardado, _candidatos(), sha256(), _sha256_archivo(), contar_paginas(), PdfInvalido, sha256() (+2 more)

### Community 41 - "emblema-canella.js"
Cohesion: 0.15
Nodes (5): contenedor, iniciar(), animar(), pintar(), TINTE

### Community 42 - "test_admin_usuarios.py"
Cohesion: 0.32
Nodes (7): _abrir_edicion_del_operador(), _elegir_rol(), _opcion(), _rol_en_base(), test_confirmar_si_da_el_rol_de_administrador(), test_guardar_sin_tocar_el_rol_no_pide_confirmacion(), test_marcar_administrador_pide_confirmacion_y_cancelar_no_guarda_nada()

### Community 44 - "instalar_pruebas.ps1"
Cohesion: 0.19
Nodes (5): Assert-Salida(), Find-Python(), Get-VersionPython(), Install-Servicio(), Write-Hecho()

### Community 45 - "e2e/conftest.py"
Cohesion: 0.15
Nodes (5): errores_js(), servidor(), servidor_aparte(), _crear(), ServidorQA

### Community 46 - "test_migraciones.py"
Cohesion: 0.08
Nodes (14): incluir_en_migracion(), get_engine(), get_engine_url(), get_metadata(), run_migrations_offline(), run_migrations_online(), app_vacia(), _conservar_logging() (+6 more)

### Community 48 - "entrar"
Cohesion: 0.26
Nodes (9): entrar(), test_los_botones_del_encabezado_no_tapan_el_titulo(), test_aviso_de_sesion_por_vencer_y_extender(), test_deshabilitar_un_modulo_pide_confirmacion_y_cancelar_no_cambia_nada(), test_login_correcto_lleva_al_inicio_sin_errores_js(), test_login_incorrecto_avisa_en_espanol_y_no_entra(), test_ojo_muestra_y_oculta_la_contrasena(), test_operador_entra_a_un_modulo_asignado() (+1 more)

### Community 50 - "corte_caja/views.py"
Cohesion: 0.05
Nodes (23): _bool(), Config, DevelopmentConfig, _env(), _lista(), ProductionConfig, TestingConfig, Configuracion (+15 more)

### Community 51 - "get_logger"
Cohesion: 0.17
Nodes (7): _exigir_habilitado(), ModuloDeshabilitado, get_logger(), test_logs_abre_sin_debug_y_todos_lo_incluye(), test_logs_distinguen_hub_y_modulos(), test_no_se_registran_contrasenas(), test_paginacion_de_logs()

### Community 56 - "sesion.js"
Cohesion: 0.44
Nodes (9): consultar(), entendido(), extender(), formato(), guardar(), mostrar(), ocultar(), salir() (+1 more)

### Community 57 - "correos.js"
Cohesion: 0.42
Nodes (7): agregar(), avisar(), destinatarios(), pintar(), separar(), sincronizar(), valor()

### Community 60 - "iniciar"
Cohesion: 0.32
Nodes (5): contenedor, iniciar(), animar(), nuevoTweenGiro(), pintar()

### Community 61 - "interaccion.js"
Cohesion: 0.36
Nodes (5): confirmar(), mostrarCargando(), mostrarPantalla(), pedirConfirmacion(), spinner()

### Community 64 - "typing"
Cohesion: 0.13
Nodes (4): BuzonEws, BuzonNoDisponible, _usar_proxy(), send()

## Knowledge Gaps
- **19 thin communities (<3 nodes) omitted from report** — run `graphify query` to explore isolated nodes.

## Suggested Questions
_Questions this graph is uniquely positioned to answer:_

- **Why does `Usuario` connect `Usuario` to `Modulo`, `tests/conftest.py`, `test_acceso.py`, `test_expedientes_seguros.py`, `aseguradoras.py`, `modo_envio`, `test_interfaz.py`, `admin.py`, `sap.py`, `test_logs_ejecuciones.py`, `test_admin_usuarios.py`, `core/cli.py`, `auth.py`, `crear_usuario`, `test_corte_caja.py`, `stod`, `ejecucion`, `servidor.py`?**
  _High betweenness centrality (0.101) - this node is a cross-community bridge._
- **Are the 49 inferred relationships involving `Usuario` (e.g. with `_aplicar_permisos()` and `puede_cambiar_estado()`) actually correct?**
  _`Usuario` has 49 INFERRED edges - model-reasoned connections that need verification._
- **Should `test_expedientes_seguros.py` be split into smaller, more focused modules?**
  _Cohesion score 0.0525879917184265 - nodes in this community are weakly interconnected._
- **Why does `crear_usuario()` connect `crear_usuario` to `test_expedientes_seguros.py`, `tests/conftest.py`, `registro`, `test_acceso.py`, `aseguradoras.py`, `modo_envio`, `test_interfaz.py`, `sap.py`, `test_corte_caja.py`, `Usuario`, `stod`?**
  _High betweenness centrality (0.034) - this node is a cross-community bridge._
- **Are the 31 inferred relationships involving `Paquete` (e.g. with `aseguradora_eliminar()` and `adjuntos_de()`) actually correct?**
  _`Paquete` has 31 INFERRED edges - model-reasoned connections that need verification._
- **Should `test_acceso.py` be split into smaller, more focused modules?**
  _Cohesion score 0.050241545893719805 - nodes in this community are weakly interconnected._
- **Why does `get_logger()` connect `get_logger` to `Modulo`, `registro`, `aseguradoras.py`, `test_logs_ejecuciones.py`, `admin.py`, `core/cli.py`, `test_migraciones.py`, `expedientes_seguros/servicios.py`, `ejecuciones.py`, `corte_caja/views.py`, `auth.py`, `logs.py`, `expedientes_seguros/views.py`, `ejecucion`, `stod.py`, `app/__init__.py`?**
  _High betweenness centrality (0.029) - this node is a cross-community bridge._