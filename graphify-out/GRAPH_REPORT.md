# Graph Report - AUTOMATE_CANELLA  (2026-11-28)

## Corpus Check
- 105 files · ~130,309 words
- Verdict: corpus is large enough that graph structure adds value.
- Unclassified: 13 file(s) not represented in the graph (top: (none) 4, .css 4, .ini 2)

## Summary
- 1749 nodes · 3994 edges · 95 communities (58 shown, 37 thin omitted)
- Extraction: 93% EXTRACTED · 7% INFERRED · 0% AMBIGUOUS · INFERRED: 273 edges (avg confidence: 0.93)
- Token cost: 0 input · 0 output

## Graph Freshness
- Built from commit: `50377ffe`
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
- ejecuciones.py
- Correo
- 02_esquema.sql
- ServidorQA
- core/cli.py
- test_arquitectura.py
- desplegar
- corte_caja/views.py
- EjecucionEnCurso
- visor.js
- expedientes_seguros/servicios.py
- app/__init__.py
- logs.py
- serve.py
- test_corte_caja.py
- envio.py
- Usuario
- fixture
- ejemplo/__init__.py
- Ejecucion
- stod.py
- Modulo
- auth.py
- servidor.py
- hub.py
- tests/conftest.py
- registro
- test_sesion.py
- PaginaLista
- desplegar
- pathlib
- documentos.py
- emblema-canella.js
- test_admin_usuarios.py
- contar_consultas
- instalar_pruebas.ps1
- e2e/conftest.py
- test_migraciones.py
- entrar
- historial.py
- config.py
- ejecutar_tarea
- buscar_logs
- archivador.py
- plantillas/instalar_pruebas.ps1
- registro
- sesion.js
- correos.js
- BuzonFalso
- SmtpFalso
- interaccion.js
- cccaddy.sh
- env.py
- typing
- seguridad.py
- menu.js
- checklist.js
- inicio.js
- parallax-acceso.js
- js/inicio.js
- sesion.py
- test_inicio.py
- cccaddy_remoto.ps1

## God Nodes (most connected - your core abstractions)
1. `Usuario` - 80 edges
2. `crear_usuario()` - 51 edges
3. `Paquete` - 37 edges
4. `get_logger()` - 36 edges
5. `create_app()` - 34 edges
6. `Correo` - 30 edges
7. `ejecutar_tarea()` - 29 edges
8. `registro()` - 27 edges
9. `Aseguradora` - 25 edges
10. `Modulo` - 25 edges

## Surprising Connections (you probably didn't know these)
- `test_cli_empresas()` --uses--> `Empresa`  [INFERRED]
  tests/test_corte_caja.py → app/modulos/corte_caja/models.py
- `test_autorizado_ejecuta_tarea_web()` --uses--> `Ejecucion`  [INFERRED]
  tests/test_acceso.py → app/core/models.py
- `test_admin_no_cambia_roles_ni_se_deshabilita()` --uses--> `Usuario`  [INFERRED]
  tests/test_acceso.py → app/core/models.py
- `test_superadmin_no_se_modifica_por_la_web()` --uses--> `Usuario`  [INFERRED]
  tests/test_acceso.py → app/core/models.py
- `test_modulo_deshabilitado_no_disponible()` --uses--> `Modulo`  [INFERRED]
  tests/test_acceso.py → app/core/models.py

## Import Cycles
- 2-file cycle: `app/modulos/corte_caja/__init__.py -> app/modulos/corte_caja/cli.py -> app/modulos/corte_caja/__init__.py`
- 2-file cycle: `app/modulos/corte_caja/__init__.py -> app/modulos/corte_caja/directorio.py -> app/modulos/corte_caja/__init__.py`
- 2-file cycle: `app/modulos/expedientes_seguros/__init__.py -> app/modulos/expedientes_seguros/aseguradoras.py -> app/modulos/expedientes_seguros/__init__.py`
- 2-file cycle: `app/modulos/expedientes_seguros/__init__.py -> app/modulos/expedientes_seguros/cli.py -> app/modulos/expedientes_seguros/__init__.py`
- 3-file cycle: `app/modulos/corte_caja/__init__.py -> app/modulos/corte_caja/cli.py -> app/modulos/corte_caja/historial.py -> app/modulos/corte_caja/__init__.py`
- 3-file cycle: `app/modulos/corte_caja/__init__.py -> app/modulos/corte_caja/cli.py -> app/modulos/corte_caja/views.py -> app/modulos/corte_caja/__init__.py`
- 3-file cycle: `app/modulos/corte_caja/__init__.py -> app/modulos/corte_caja/directorio.py -> app/modulos/corte_caja/views.py -> app/modulos/corte_caja/__init__.py`
- 3-file cycle: `app/modulos/expedientes_seguros/__init__.py -> app/modulos/expedientes_seguros/aseguradoras.py -> app/modulos/expedientes_seguros/servicios.py -> app/modulos/expedientes_seguros/__init__.py`
- 3-file cycle: `app/modulos/expedientes_seguros/__init__.py -> app/modulos/expedientes_seguros/aseguradoras.py -> app/modulos/expedientes_seguros/views.py -> app/modulos/expedientes_seguros/__init__.py`
- 3-file cycle: `app/modulos/expedientes_seguros/__init__.py -> app/modulos/expedientes_seguros/cli.py -> app/modulos/expedientes_seguros/views.py -> app/modulos/expedientes_seguros/__init__.py`
- 4-file cycle: `app/modulos/expedientes_seguros/__init__.py -> app/modulos/expedientes_seguros/aseguradoras.py -> app/modulos/expedientes_seguros/views.py -> app/modulos/expedientes_seguros/servicios.py -> app/modulos/expedientes_seguros/__init__.py`
- 4-file cycle: `app/modulos/expedientes_seguros/__init__.py -> app/modulos/expedientes_seguros/cli.py -> app/modulos/expedientes_seguros/views.py -> app/modulos/expedientes_seguros/servicios.py -> app/modulos/expedientes_seguros/__init__.py`

## Communities (95 total, 37 thin omitted)

### Community 0 - "test_expedientes_seguros.py"
Cohesion: 0.06
Nodes (38): retencion_dias(), Paquete, adjuntos_de(), carpeta_paquete(), checklist_de(), directorio_trabajo(), eml(), purgar_antiguos() (+30 more)

### Community 1 - "test_acceso.py"
Cohesion: 0.04
Nodes (38): entrar(), stod(), _cliente(), _input(), test_acceso_foco_en_usuario_al_abrir(), test_acceso_permite_mostrar_la_contrasena(), test_actualiza_datos_desde_stod(), test_admin_asigna_y_retira_acceso() (+30 more)

### Community 2 - "aseguradoras.py"
Cohesion: 0.09
Nodes (28): solo_administradores(), aseguradora_editar(), aseguradora_eliminar(), aseguradora_nueva(), aseguradoras(), checklist(), _codigos(), _errores_checklist() (+20 more)

### Community 3 - "sap.py"
Cohesion: 0.05
Nodes (24): ConfigSap, Anexo, Factura, _fecha(), Llamada, Pendiente, RepositorioSap, SapNoDisponible (+16 more)

### Community 4 - "expedientes_seguros/reglas.py"
Cohesion: 0.05
Nodes (32): Adjunto, aplicar_plantilla(), correo_eml(), correo_invalido(), correo_saliente(), direcciones(), es_dpi(), es_factura() (+24 more)

### Community 5 - "test_logs_ejecuciones.py"
Cohesion: 0.10
Nodes (28): _ejecucion_con_error(), _ejecucion_en_curso(), _eventos(), _registrar(), test_accesos_denegados_quedan_registrados(), test_accesos_http_no_llenan_el_log_central(), test_campos_minimos_de_cada_registro(), test_cli_tareas_interrumpidas() (+20 more)

### Community 6 - "corte_caja/reglas.py"
Cohesion: 0.06
Nodes (40): carpeta_destino(), clasificar(), dominio(), Empresa, Error, _error_de_fecha(), es_adjunto_ignorable(), es_mensaje_automatico() (+32 more)

### Community 7 - "admin.py"
Cohesion: 0.09
Nodes (27): _aplicar_permisos(), _contexto_admin(), ejecucion_detalle(), ejecuciones(), logs(), modulo_estado(), modulos(), modulos_sincronizar() (+19 more)

### Community 8 - "ejecuciones.py"
Cohesion: 0.13
Nodes (13): ejecucion(), _en_curso(), _iniciar(), marcar_interrumpidas(), mensaje_de_error(), _rechazar(), _serializar(), establecer_ejecucion() (+5 more)

### Community 9 - "Correo"
Cohesion: 0.17
Nodes (6): Buzon, Correo, Archivo, Clasificacion, html_rechazo(), _Procesador

### Community 10 - "02_esquema.sql"
Cohesion: 0.10
Nodes (34): alembic_version, CORTE_CAJA_ARCHIVOS, CORTE_CAJA_CORREOS, CORTE_CAJA_EMPRESAS, EXPEDIENTES_SEGUROS_ASEGURADORAS, EXPEDIENTES_SEGUROS_CODIGOS, EXPEDIENTES_SEGUROS_DOCUMENTOS, EXPEDIENTES_SEGUROS_PAQUETES (+26 more)

### Community 11 - "ServidorQA"
Cohesion: 0.18
Nodes (5): errores_js(), servidor(), servidor_aparte(), _crear(), ServidorQA

### Community 12 - "core/cli.py"
Cohesion: 0.08
Nodes (22): instalar(), listar_usuarios(), logs_buscar(), modulos_listar(), modulos_sincronizar(), quitar_superadmin(), superadmin(), tareas_ejecutar() (+14 more)

### Community 13 - "test_arquitectura.py"
Cohesion: 0.09
Nodes (29): _carpetas_de_modulos(), _id_declarado(), _imports(), _modifica_configuracion_comun(), _nombre(), _resolver(), _tablas(), test_cada_modulo_tiene_sus_pruebas() (+21 more)

### Community 14 - "desplegar"
Cohesion: 0.07
Nodes (29): concurrency, cancel-in-progress, group, name, needs, runs-on, steps, timeout-minutes (+21 more)

### Community 15 - "corte_caja/views.py"
Cohesion: 0.07
Nodes (35): _campo_nombre(), _limpiar_espacios(), caja_de(), CajaDirectorio, _coincide_nombre(), correos(), dia_inicial(), es_de_la_caja() (+27 more)

### Community 16 - "EjecucionEnCurso"
Cohesion: 0.14
Nodes (7): EjecucionEnCurso, ResumenEjecucion, ultimas_ejecuciones(), estado(), ejecutar(), inicio(), test_tarea_puede_terminar_sin_cambios()

### Community 17 - "visor.js"
Cohesion: 0.19
Nodes (24): actualizarChecklist(), actualizarContador(), alternar(), asignar(), asignarPorAsignar(), avisarCompleto(), cancelarTodo(), cerrarYIr() (+16 more)

### Community 18 - "expedientes_seguros/servicios.py"
Cohesion: 0.06
Nodes (29): Enviador, _ahora(), aseguradora_de(), bandeja(), buscar(), correo_sugerido(), crear_enviador(), crear_repositorio() (+21 more)

### Community 19 - "app/__init__.py"
Cohesion: 0.15
Nodes (14): revalidar_sesion(), controlar_acceso(), instalar(), respuesta_denegada(), respuesta_modulo_no_disponible(), respuesta_no_autenticado(), es_peticion_api(), _instalar_errores() (+6 more)

### Community 20 - "logs.py"
Cohesion: 0.10
Nodes (14): ContextoFilter, get_logger(), _hora_local(), JsonFormatter, _modulo_desde_registro(), sanear_datos(), sanear_texto(), SinAccesosHttpFilter (+6 more)

### Community 21 - "serve.py"
Cohesion: 0.25
Nodes (4): opciones_servidor(), test_con_proxy_confia_en_su_ip_real_y_https(), test_sin_variables_escucha_solo_en_el_equipo(), test_variables_vacias_usan_los_valores_por_defecto()

### Community 22 - "test_corte_caja.py"
Cohesion: 0.16
Nodes (27): Adjunto, Correo, _cajas_ejemplo(), correo(), _fila(), procesar(), test_adjuntos_auxiliares_se_archivan_junto_al_corte(), test_cada_empresa_usa_su_plantilla_de_carpetas() (+19 more)

### Community 23 - "envio.py"
Cohesion: 0.08
Nodes (20): probar_correo(), ceco_por_defecto(), ConfigCorreo, ConfiguracionIncompleta, correo(), _identificador(), sap(), servidor_anexos() (+12 more)

### Community 25 - "fixture"
Cohesion: 0.18
Nodes (5): cajero(), EnviadorFalso, smtp(), smtp_falso(), test_modulo_sin_configurar_avisa_en_bandeja_y_en_visor()

### Community 28 - "stod.py"
Cohesion: 0.08
Nodes (15): Identidad, IdentidadNoDisponible, normalizar_usuario(), proveedor_identidad(), ProveedorIdentidad, registrar_proveedor(), _cadena_conexion(), conexion_stod() (+7 more)

### Community 29 - "Modulo"
Cohesion: 0.12
Nodes (7): sincronizar_si_hay_esquema(), mantenimiento_al_iniciar(), configurar_logging(), url_pagina(), create_app(), _instalar_plantillas(), _contexto()

### Community 30 - "auth.py"
Cohesion: 0.09
Nodes (15): acceso(), _bloqueado(), cargar_usuario(), _ip(), _registrar_fallo(), salir(), sesion_estado(), sesion_extender() (+7 more)

### Community 31 - "servidor.py"
Cohesion: 0.19
Nodes (9): _informe_md(), main(), _nombre_archivo(), recorrer(), _ruta(), crear_app_qa(), main(), _olvidar_env_real() (+1 more)

### Community 32 - "hub.py"
Cohesion: 0.11
Nodes (16): guardar_orden(), ModuloDisponible, modulos_de_usuario(), Atencion, Cifras, cifras(), inicio(), _inicio_del_dia_utc() (+8 more)

### Community 33 - "tests/conftest.py"
Cohesion: 0.09
Nodes (21): admin(), aislar_peticiones(), app(), autorizado(), client(), crear_usuario(), entrar_como(), _entrar() (+13 more)

### Community 34 - "registro"
Cohesion: 0.16
Nodes (5): cargar_modulos(), DefinicionModulo, _descubrir(), RegistroModulos, test_definicion_de_modulo_validada()

### Community 35 - "test_sesion.py"
Cohesion: 0.20
Nodes (7): _mover(), test_api_con_sesion_vencida_responde_401(), test_consultar_estado_no_cuenta_como_actividad(), test_extender_renueva_la_inactividad(), test_formulario_con_sesion_vencida_lleva_al_login_y_no_a_un_400(), test_inactividad_cierra_con_motivo_y_vuelve_a_la_pagina(), test_la_actividad_renueva_y_la_jornada_no()

### Community 37 - "desplegar"
Cohesion: 0.07
Nodes (29): concurrency, cancel-in-progress, group, name, needs, runs-on, steps, timeout-minutes (+21 more)

### Community 38 - "pathlib"
Cohesion: 0.10
Nodes (11): test_con_bom_para_powershell_5(), test_el_puerto_interno_lo_pone_el_instalador(), test_el_workflow_despliega_solo_si_pasan_las_pruebas(), test_instala_todos_los_requirements(), test_powershell_sin_errores_de_sintaxis(), _valor(), test_database_url_es_obligatoria(), test_proveedor_simulado_solo_en_pruebas() (+3 more)

### Community 39 - "documentos.py"
Cohesion: 0.09
Nodes (17): armar(), concatenar(), contar_paginas(), imagen_pagina(), leer(), PdfInvalido, sha256(), ruta_accesible() (+9 more)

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
Cohesion: 0.21
Nodes (4): test_los_botones_del_encabezado_no_tapan_el_titulo(), _caja(), _existe(), test_eliminar_una_tienda_pide_confirmacion_y_cancelar_no_borra()

### Community 46 - "test_migraciones.py"
Cohesion: 0.13
Nodes (9): incluir_en_migracion(), app_vacia(), _conservar_logging(), _diferencias(), _tablas(), test_downgrade_deshace_todo_y_se_puede_volver_a_aplicar(), test_ignora_tablas_de_modulos_no_cargados(), test_sigue_detectando_tablas_nuevas_de_los_modulos_cargados() (+1 more)

### Community 48 - "entrar"
Cohesion: 0.24
Nodes (11): entrar(), test_aviso_de_sesion_por_vencer_y_extender(), test_deshabilitar_un_modulo_pide_confirmacion_y_cancelar_no_cambia_nada(), test_login_correcto_lleva_al_inicio_sin_errores_js(), test_login_incorrecto_avisa_en_espanol_y_no_entra(), test_ojo_muestra_y_oculta_la_contrasena(), test_operador_entra_a_un_modulo_asignado(), test_sin_modulo_asignado_ve_acceso_denegado() (+3 more)

### Community 49 - "historial.py"
Cohesion: 0.21
Nodes (12): a_utc(), convertir_procesados(), convertir_rechazados(), CorreoImportado, _empresa(), _fecha_corte(), _grupos(), _identificador() (+4 more)

### Community 50 - "config.py"
Cohesion: 0.13
Nodes (9): _bool(), Config, DevelopmentConfig, _env(), _lista(), ProductionConfig, TestingConfig, _datos_iniciales() (+1 more)

### Community 51 - "ejecutar_tarea"
Cohesion: 0.13
Nodes (11): ejecutar_tarea(), _exigir_habilitado(), ModuloDeshabilitado, crear_ejecucion(), _ejecucion_sin_cambios(), test_carrera_resuelta_por_el_indice_se_reporta_como_en_curso(), verificacion_que_llega_tarde(), test_cli_tareas_purgar() (+3 more)

### Community 52 - "buscar_logs"
Cohesion: 0.20
Nodes (4): ArchivoDiarioHandler, buscar_logs(), _leer_inverso(), _nivel_num()

### Community 53 - "archivador.py"
Cohesion: 0.19
Nodes (7): Archivador, ArchivoGuardado, _candidatos(), sha256(), _sha256_archivo(), test_archivador_no_duplica_el_mismo_contenido(), test_archivador_no_sale_de_la_raiz()

### Community 54 - "plantillas/instalar_pruebas.ps1"
Cohesion: 0.19
Nodes (5): Assert-Salida(), Find-Python(), Get-VersionPython(), Install-Servicio(), Write-Hecho()

### Community 55 - "registro"
Cohesion: 0.33
Nodes (8): _pedir(), _rutas_de_modulos(), test_hay_modulos_y_rutas_que_revisar(), test_ninguna_ruta_de_un_modulo_responde_sin_sesion(), test_ninguna_ruta_de_un_modulo_responde_sin_tenerlo_asignado(), test_tener_modulos_asignados_no_abre_la_administracion(), test_un_modulo_deshabilitado_no_responde_ni_a_quien_lo_tiene_asignado(), _url()

### Community 56 - "sesion.js"
Cohesion: 0.44
Nodes (9): consultar(), entendido(), extender(), formato(), guardar(), mostrar(), ocultar(), salir() (+1 more)

### Community 57 - "correos.js"
Cohesion: 0.42
Nodes (7): agregar(), avisar(), destinatarios(), pintar(), separar(), sincronizar(), valor()

### Community 61 - "interaccion.js"
Cohesion: 0.36
Nodes (5): confirmar(), mostrarCargando(), mostrarPantalla(), pedirConfirmacion(), spinner()

### Community 62 - "cccaddy.sh"
Cohesion: 0.36
Nodes (11): _cc_fit(), _cc_rule(), _ccc_cargar(), _ccc_draw(), _ccc_edad(), _ccc_log(), _ccc_login(), _ccc_ps() (+3 more)

### Community 63 - "env.py"
Cohesion: 0.25
Nodes (5): get_engine(), get_engine_url(), get_metadata(), run_migrations_offline(), run_migrations_online()

### Community 64 - "typing"
Cohesion: 0.08
Nodes (12): BuzonEws, BuzonNoDisponible, _usar_proxy(), send(), Configuracion, ConfiguracionIncompleta, leer(), _valor() (+4 more)

### Community 80 - "js/inicio.js"
Cohesion: 0.31
Nodes (8): anunciar(), aviso, contenedor, guardar(), moverConAnimacion(), ordenarMenu(), sinMovimiento, soltar()

### Community 81 - "sesion.py"
Cohesion: 0.26
Nodes (6): inactividad_s(), iniciar(), maxima_s(), respuesta_cierre(), restante(), verificar()

### Community 82 - "test_inicio.py"
Cohesion: 0.57
Nodes (5): _orden(), _orden_menu(), test_arrastrar_una_tarjeta_la_reordena_y_se_guarda(), test_con_el_teclado_tambien_se_ordena(), test_el_menu_sigue_el_orden_aunque_el_html_venga_compacto()

## Knowledge Gaps
- **37 thin communities (<3 nodes) omitted from report** — run `graphify query` to explore isolated nodes.

## Suggested Questions
_Questions this graph is uniquely positioned to answer:_

- **Why does `Usuario` connect `Usuario` to `hub.py`, `tests/conftest.py`, `test_acceso.py`, `test_expedientes_seguros.py`, `aseguradoras.py`, `sap.py`, `test_logs_ejecuciones.py`, `admin.py`, `ejecuciones.py`, `test_admin_usuarios.py`, `core/cli.py`, `expedientes_seguros/servicios.py`, `auth.py`, `servidor.py`?**
  _High betweenness centrality (0.069) - this node is a cross-community bridge._
- **Are the 43 inferred relationships involving `Usuario` (e.g. with `_aplicar_permisos()` and `puede_cambiar_estado()`) actually correct?**
  _`Usuario` has 43 INFERRED edges - model-reasoned connections that need verification._
- **Should `test_expedientes_seguros.py` be split into smaller, more focused modules?**
  _Cohesion score 0.05583972719522592 - nodes in this community are weakly interconnected._
- **Why does `get_logger()` connect `logs.py` to `registro`, `aseguradoras.py`, `test_logs_ejecuciones.py`, `admin.py`, `ejecuciones.py`, `core/cli.py`, `corte_caja/views.py`, `EjecucionEnCurso`, `sesion.py`, `expedientes_seguros/servicios.py`, `app/__init__.py`, `ejecutar_tarea`, `stod.py`, `Modulo`, `auth.py`?**
  _High betweenness centrality (0.030) - this node is a cross-community bridge._
- **Are the 31 inferred relationships involving `Paquete` (e.g. with `aseguradora_eliminar()` and `adjuntos_de()`) actually correct?**
  _`Paquete` has 31 INFERRED edges - model-reasoned connections that need verification._
- **Should `test_acceso.py` be split into smaller, more focused modules?**
  _Cohesion score 0.0406885758998435 - nodes in this community are weakly interconnected._
- **Why does `crear_usuario()` connect `tests/conftest.py` to `test_expedientes_seguros.py`, `test_acceso.py`, `aseguradoras.py`, `sap.py`, `admin.py`, `expedientes_seguros/servicios.py`, `test_corte_caja.py`, `registro`, `Usuario`, `fixture`?**
  _High betweenness centrality (0.025) - this node is a cross-community bridge._