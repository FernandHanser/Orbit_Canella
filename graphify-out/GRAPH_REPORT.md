# Graph Report - AUTOMATE_CANELLA  (2026-11-28)

## Corpus Check
- 105 files · ~130,167 words
- Verdict: corpus is large enough that graph structure adds value.
- Unclassified: 13 file(s) not represented in the graph (top: (none) 4, .css 4, .ini 2)

## Summary
- 1748 nodes · 3995 edges · 103 communities (66 shown, 37 thin omitted)
- Extraction: 93% EXTRACTED · 7% INFERRED · 0% AMBIGUOUS · INFERRED: 280 edges (avg confidence: 0.93)
- Token cost: 0 input · 0 output

## Graph Freshness
- Built from commit: `6e0bc3d8`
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
- corte_caja/cli.py
- core/cli.py
- test_arquitectura.py
- desplegar
- corte_caja/views.py
- ejecuciones.py
- visor.js
- expedientes_seguros/views.py
- app/__init__.py
- logs.py
- crear_usuario
- test_corte_caja.py
- envio.py
- Usuario
- stod
- cuadre.py
- usuario_nuevo
- stod.py
- Modulo
- extensions.py
- servidor.py
- hub.py
- tests/conftest.py
- registro
- test_sesion.py
- test_interfaz.py
- desplegar
- pathlib
- expedientes_seguros/servicios.py
- emblema-canella.js
- test_admin_usuarios.py
- extensions.py
- instalar_pruebas.ps1
- e2e/conftest.py
- test_migraciones.py
- entrar
- historial.py
- config.py
- get_logger
- buscar_logs
- archivador.py
- plantillas/instalar_pruebas.ps1
- registro
- sesion.js
- correos.js
- BuzonFalso
- SmtpFalso
- corte_caja/reglas.py
- interaccion.js
- cccaddy.sh
- env.py
- typing
- extensions.py
- seguridad.py
- menu.js
- checklist.js
- inicio.js
- parallax-acceso.js
- Caja
- js/inicio.js
- sesion.py
- test_inicio.py
- cccaddy_remoto.ps1
- _input
- modo_envio
- _cliente
- Buzon
- corte_caja/models.py

## God Nodes (most connected - your core abstractions)
1. `Usuario` - 81 edges
2. `crear_usuario()` - 51 edges
3. `Paquete` - 37 edges
4. `get_logger()` - 36 edges
5. `create_app()` - 34 edges
6. `Correo` - 30 edges
7. `Modulo` - 29 edges
8. `ejecutar_tarea()` - 29 edges
9. `registro()` - 27 edges
10. `Aseguradora` - 25 edges

## Surprising Connections (you probably didn't know these)
- `test_modulo_deshabilitado_no_disponible()` --uses--> `Modulo`  [INFERRED]
  tests/test_acceso.py → app/core/models.py
- `test_deshabilitar_modulo_pide_confirmacion_y_habilitar_no()` --uses--> `Modulo`  [INFERRED]
  tests/test_interfaz.py → app/core/models.py
- `test_autorizado_ejecuta_tarea_web()` --uses--> `Ejecucion`  [INFERRED]
  tests/test_acceso.py → app/core/models.py
- `test_cli_empresas()` --uses--> `Empresa`  [INFERRED]
  tests/test_corte_caja.py → app/modulos/corte_caja/models.py
- `test_cli_importa_el_directorio_del_prototipo()` --uses--> `Caja`  [INFERRED]
  tests/test_corte_caja.py → app/modulos/corte_caja/models.py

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

## Communities (103 total, 37 thin omitted)

### Community 0 - "test_expedientes_seguros.py"
Cohesion: 0.04
Nodes (44): retencion_dias(), Paquete, adjuntos_de(), checklist_de(), guardar_modo_envio(), purgar_antiguos(), paquete(), anchos() (+36 more)

### Community 1 - "test_acceso.py"
Cohesion: 0.06
Nodes (4): test_autorizado_ejecuta_tarea_web(), test_los_scripts_se_sirven_como_javascript_aunque_windows_diga_otra_cosa(), test_modulo_deshabilitado_no_disponible(), test_prerregistro_de_inactivo_en_stod_avisa()

### Community 2 - "aseguradoras.py"
Cohesion: 0.09
Nodes (27): solo_administradores(), aseguradora_editar(), aseguradora_eliminar(), aseguradora_nueva(), aseguradoras(), checklist(), _codigos(), _errores_checklist() (+19 more)

### Community 3 - "sap.py"
Cohesion: 0.08
Nodes (20): Anexo, Factura, _fecha(), Llamada, Pendiente, RepositorioSap, SapNoDisponible, SapSql (+12 more)

### Community 4 - "expedientes_seguros/reglas.py"
Cohesion: 0.05
Nodes (29): Adjunto, aplicar_plantilla(), correo_eml(), correo_invalido(), correo_saliente(), direcciones(), es_dpi(), es_factura() (+21 more)

### Community 5 - "test_logs_ejecuciones.py"
Cohesion: 0.08
Nodes (38): ejecutar_tarea(), mantenimiento_al_iniciar(), ahora_utc(), _ejecucion_con_error(), _ejecucion_en_curso(), _ejecucion_sin_cambios(), _eventos(), _registrar() (+30 more)

### Community 6 - "corte_caja/reglas.py"
Cohesion: 0.09
Nodes (22): clasificar(), Error, _error_de_fecha(), es_adjunto_ignorable(), extension(), extraer_fecha(), fecha_de_archivo(), _fecha_rescatada() (+14 more)

### Community 7 - "admin.py"
Cohesion: 0.20
Nodes (13): _contexto_admin(), ejecucion_detalle(), ejecuciones(), logs(), modulo_estado(), modulos(), modulos_sincronizar(), _nombres_modulos() (+5 more)

### Community 8 - "corte_caja/servicios.py"
Cohesion: 0.20
Nodes (8): Configuracion, ConfiguracionIncompleta, leer(), _valor(), crear_archivador(), crear_buzon(), empresas_activas(), procesar()

### Community 9 - "Correo"
Cohesion: 0.23
Nodes (5): Correo, Archivo, Clasificacion, html_rechazo(), _Procesador

### Community 10 - "02_esquema.sql"
Cohesion: 0.10
Nodes (34): alembic_version, CORTE_CAJA_ARCHIVOS, CORTE_CAJA_CORREOS, CORTE_CAJA_EMPRESAS, EXPEDIENTES_SEGUROS_ASEGURADORAS, EXPEDIENTES_SEGUROS_CODIGOS, EXPEDIENTES_SEGUROS_DOCUMENTOS, EXPEDIENTES_SEGUROS_PAQUETES (+26 more)

### Community 11 - "corte_caja/cli.py"
Cohesion: 0.17
Nodes (9): _buscar(), cajas_importar(), empresa_agregar(), empresa_modificar(), empresas(), historial_importar(), _plantilla_valida(), _registrar() (+1 more)

### Community 12 - "core/cli.py"
Cohesion: 0.13
Nodes (13): instalar(), listar_usuarios(), logs_buscar(), modulos_listar(), modulos_sincronizar(), quitar_superadmin(), superadmin(), tareas_ejecutar() (+5 more)

### Community 13 - "test_arquitectura.py"
Cohesion: 0.09
Nodes (29): _carpetas_de_modulos(), _id_declarado(), _imports(), _modifica_configuracion_comun(), _nombre(), _resolver(), _tablas(), test_cada_modulo_tiene_sus_pruebas() (+21 more)

### Community 14 - "desplegar"
Cohesion: 0.07
Nodes (29): concurrency, cancel-in-progress, group, name, needs, runs-on, steps, timeout-minutes (+21 more)

### Community 15 - "corte_caja/views.py"
Cohesion: 0.19
Nodes (14): Correo, _cajas(), _cuadre(), detalle(), _dia_local(), _fecha(), _filtro_texto_y_fechas(), inicio() (+6 more)

### Community 16 - "ejecuciones.py"
Cohesion: 0.08
Nodes (16): ContextoEjecucion, EjecucionEnCurso, _en_curso(), _iniciar(), mensaje_de_error(), _rechazar(), ResumenEjecucion, ultimas_ejecuciones() (+8 more)

### Community 17 - "visor.js"
Cohesion: 0.19
Nodes (24): actualizarChecklist(), actualizarContador(), alternar(), asignar(), asignarPorAsignar(), avisarCompleto(), cancelarTodo(), cerrarYIr() (+16 more)

### Community 18 - "expedientes_seguros/views.py"
Cohesion: 0.14
Nodes (13): PaginaLista, es_administrador(), ruta_anexo(), buscar(), correo(), descargar(), _disposicion(), _entero() (+5 more)

### Community 19 - "app/__init__.py"
Cohesion: 0.16
Nodes (16): revalidar_sesion(), controlar_acceso(), instalar(), respuesta_denegada(), respuesta_modulo_no_disponible(), respuesta_no_autenticado(), envoltura(), es_peticion_api() (+8 more)

### Community 20 - "logs.py"
Cohesion: 0.10
Nodes (17): ejecucion(), _serializar(), ContextoFilter, establecer_ejecucion(), establecer_usuario(), _hora_local(), JsonFormatter, _modulo_desde_registro() (+9 more)

### Community 21 - "crear_usuario"
Cohesion: 0.12
Nodes (15): entrar(), test_bloqueo_por_intentos_incluso_sin_usuario_local(), test_bloqueo_vence(), test_contrasena_incorrecta(), test_csrf_activo_en_formularios_y_api(), test_deshabilitado_en_hub_no_entra(), test_inactivo_en_stod_no_entra(), test_prerregistro_con_modulos() (+7 more)

### Community 22 - "test_corte_caja.py"
Cohesion: 0.19
Nodes (23): _cajas_ejemplo(), correo(), _fila(), procesar(), test_adjuntos_auxiliares_se_archivan_junto_al_corte(), test_cada_empresa_usa_su_plantilla_de_carpetas(), test_cli_empresas(), test_cli_importa_el_directorio_del_prototipo() (+15 more)

### Community 23 - "envio.py"
Cohesion: 0.06
Nodes (25): probar_correo(), ceco_por_defecto(), ConfigCorreo, ConfigSap, ConfiguracionIncompleta, correo(), _identificador(), sap() (+17 more)

### Community 24 - "Usuario"
Cohesion: 0.10
Nodes (5): Usuario, test_admin_no_cambia_roles_ni_se_deshabilita(), test_admin_no_deshabilita_a_otro_admin(), test_superadmin_no_se_modifica_por_la_web(), test_iniciales_y_color_estable()

### Community 25 - "stod"
Cohesion: 0.18
Nodes (12): stod(), test_actualiza_datos_desde_stod(), test_admin_solo_registra_usuarios_aunque_fuerce_el_rol(), test_prerregistro_valida_contra_stod(), test_registrar_exige_nombre_y_apellido(), test_revalidacion_api_responde_401(), test_revalidacion_cierra_sesion_si_se_inactiva_en_stod(), test_revalidacion_con_stod_caido_mantiene_la_sesion() (+4 more)

### Community 26 - "cuadre.py"
Cohesion: 0.20
Nodes (11): caja_de(), CajaDirectorio, _coincide_nombre(), correos(), dia_inicial(), es_de_la_caja(), estado_de_la_caja(), estado_del_dia() (+3 more)

### Community 27 - "usuario_nuevo"
Cohesion: 0.14
Nodes (10): _aplicar_permisos(), puede_asignar_rol(), puede_cambiar_estado(), puede_cambiar_rol(), puede_editar(), _registrar_cambios_permisos(), usuario_editar(), usuario_nuevo() (+2 more)

### Community 28 - "stod.py"
Cohesion: 0.06
Nodes (27): acceso(), _bloqueado(), cargar_usuario(), _ip(), _registrar_fallo(), salir(), sesion_estado(), sesion_extender() (+19 more)

### Community 29 - "Modulo"
Cohesion: 0.13
Nodes (6): sincronizar_si_hay_esquema(), configurar_logging(), url_pagina(), create_app(), _instalar_plantillas(), _contexto()

### Community 31 - "servidor.py"
Cohesion: 0.11
Nodes (15): sincronizar_catalogo(), _informe_md(), main(), _nombre_archivo(), recorrer(), _ruta(), servidor(), servidor_aparte() (+7 more)

### Community 32 - "hub.py"
Cohesion: 0.11
Nodes (14): guardar_orden(), ModuloDisponible, modulos_de_usuario(), Atencion, Cifras, cifras(), inicio(), _inicio_del_dia_utc() (+6 more)

### Community 33 - "tests/conftest.py"
Cohesion: 0.16
Nodes (14): admin(), app(), autorizado(), client(), crear_usuario(), entrar_como(), _entrar(), sin_permiso() (+6 more)

### Community 34 - "registro"
Cohesion: 0.18
Nodes (5): cargar_modulos(), DefinicionModulo, _descubrir(), RegistroModulos, test_definicion_de_modulo_validada()

### Community 35 - "test_sesion.py"
Cohesion: 0.16
Nodes (8): aislar_peticiones(), _mover(), test_api_con_sesion_vencida_responde_401(), test_consultar_estado_no_cuenta_como_actividad(), test_extender_renueva_la_inactividad(), test_formulario_con_sesion_vencida_lleva_al_login_y_no_a_un_400(), test_inactividad_cierra_con_motivo_y_vuelve_a_la_pagina(), test_la_actividad_renueva_y_la_jornada_no()

### Community 36 - "test_interfaz.py"
Cohesion: 0.09
Nodes (8): PermisoModulo, _ids_en_menu(), _ids_en_pantalla(), test_deshabilitar_modulo_pide_confirmacion_y_habilitar_no(), test_el_orden_de_las_tarjetas_se_guarda_y_lo_sigue_el_menu(), test_portada_saluda_con_fecha_y_cifras(), test_tarjeta_muestra_ultima_ejecucion_y_titulo_de_seccion(), test_un_modulo_asignado_despues_aparece_al_final()

### Community 37 - "desplegar"
Cohesion: 0.07
Nodes (29): concurrency, cancel-in-progress, group, name, needs, runs-on, steps, timeout-minutes (+21 more)

### Community 38 - "pathlib"
Cohesion: 0.09
Nodes (14): test_con_bom_para_powershell_5(), test_el_puerto_interno_lo_pone_el_instalador(), test_el_workflow_despliega_solo_si_pasan_las_pruebas(), test_instala_todos_los_requirements(), test_powershell_sin_errores_de_sintaxis(), _valor(), test_database_url_es_obligatoria(), test_proveedor_simulado_solo_en_pruebas() (+6 more)

### Community 39 - "expedientes_seguros/servicios.py"
Cohesion: 0.06
Nodes (32): armar(), concatenar(), contar_paginas(), imagen_pagina(), leer(), PdfInvalido, sha256(), nombre_paquete() (+24 more)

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
Cohesion: 0.16
Nodes (5): errores_js(), test_los_botones_del_encabezado_no_tapan_el_titulo(), _caja(), _existe(), test_eliminar_una_tienda_pide_confirmacion_y_cancelar_no_borra()

### Community 46 - "test_migraciones.py"
Cohesion: 0.13
Nodes (9): incluir_en_migracion(), app_vacia(), _conservar_logging(), _diferencias(), _tablas(), test_downgrade_deshace_todo_y_se_puede_volver_a_aplicar(), test_ignora_tablas_de_modulos_no_cargados(), test_sigue_detectando_tablas_nuevas_de_los_modulos_cargados() (+1 more)

### Community 48 - "entrar"
Cohesion: 0.38
Nodes (8): entrar(), test_aviso_de_sesion_por_vencer_y_extender(), test_deshabilitar_un_modulo_pide_confirmacion_y_cancelar_no_cambia_nada(), test_login_correcto_lleva_al_inicio_sin_errores_js(), test_login_incorrecto_avisa_en_espanol_y_no_entra(), test_ojo_muestra_y_oculta_la_contrasena(), test_operador_entra_a_un_modulo_asignado(), test_sin_modulo_asignado_ve_acceso_denegado()

### Community 49 - "historial.py"
Cohesion: 0.17
Nodes (15): a_utc(), convertir_procesados(), convertir_rechazados(), CorreoImportado, _empresa(), _fecha_corte(), _grupos(), _identificador() (+7 more)

### Community 50 - "config.py"
Cohesion: 0.13
Nodes (11): _bool(), Config, DevelopmentConfig, _env(), _lista(), ProductionConfig, TestingConfig, opciones_servidor() (+3 more)

### Community 51 - "get_logger"
Cohesion: 0.13
Nodes (8): _exigir_habilitado(), marcar_interrumpidas(), ModuloDeshabilitado, get_logger(), test_logs_abre_sin_debug_y_todos_lo_incluye(), test_no_se_registran_contrasenas(), test_paginacion_de_logs(), test_tarea_que_termina_despues_de_marcada_registra_su_resultado_real()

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
Cohesion: 0.35
Nodes (9): registro(), _pedir(), _rutas_de_modulos(), test_hay_modulos_y_rutas_que_revisar(), test_ninguna_ruta_de_un_modulo_responde_sin_sesion(), test_ninguna_ruta_de_un_modulo_responde_sin_tenerlo_asignado(), test_tener_modulos_asignados_no_abre_la_administracion(), test_un_modulo_deshabilitado_no_responde_ni_a_quien_lo_tiene_asignado() (+1 more)

### Community 56 - "sesion.js"
Cohesion: 0.44
Nodes (9): consultar(), entendido(), extender(), formato(), guardar(), mostrar(), ocultar(), salir() (+1 more)

### Community 57 - "correos.js"
Cohesion: 0.42
Nodes (7): agregar(), avisar(), destinatarios(), pintar(), separar(), sincronizar(), valor()

### Community 60 - "corte_caja/reglas.py"
Cohesion: 0.11
Nodes (15): carpeta_destino(), dominio(), es_mensaje_automatico(), es_sin_movimiento(), indica_sin_movimiento(), normalizar(), _rellenar(), remitente_permitido() (+7 more)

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
Cohesion: 0.13
Nodes (5): Adjunto, BuzonEws, BuzonNoDisponible, _usar_proxy(), send()

### Community 72 - "Caja"
Cohesion: 0.33
Nodes (8): caja_editar(), caja_eliminar(), caja_nueva(), cajas(), _datos(), FormCaja, _llenar(), Caja

### Community 80 - "js/inicio.js"
Cohesion: 0.31
Nodes (8): anunciar(), aviso, contenedor, guardar(), moverConAnimacion(), ordenarMenu(), sinMovimiento, soltar()

### Community 81 - "sesion.py"
Cohesion: 0.31
Nodes (5): inactividad_s(), iniciar(), maxima_s(), restante(), verificar()

### Community 82 - "test_inicio.py"
Cohesion: 0.57
Nodes (4): _orden(), _orden_menu(), test_arrastrar_una_tarjeta_la_reordena_y_se_guarda(), test_con_el_teclado_tambien_se_ordena()

### Community 84 - "_input"
Cohesion: 0.40
Nodes (4): _input(), test_acceso_foco_en_usuario_al_abrir(), test_acceso_permite_mostrar_la_contrasena(), test_tras_contrasena_incorrecta_el_foco_va_a_la_contrasena()

### Community 86 - "modo_envio"
Cohesion: 0.29
Nodes (5): modo_envio(), ModoEnvio, _modo_envio(), test_el_administrador_cambia_el_modo_de_envio(), test_el_cajero_no_cambia_el_modo_de_envio()

### Community 99 - "_cliente"
Cohesion: 0.40
Nodes (5): _cliente(), test_admin_asigna_y_retira_acceso(), test_admin_deshabilita_usuario_y_cierra_su_sesion(), test_catalogo_solo_superadmin(), test_superadmin_nombra_y_quita_administradores()

## Knowledge Gaps
- **37 thin communities (<3 nodes) omitted from report** — run `graphify query` to explore isolated nodes.

## Suggested Questions
_Questions this graph is uniquely positioned to answer:_

- **Why does `Usuario` connect `Usuario` to `test_expedientes_seguros.py`, `test_acceso.py`, `aseguradoras.py`, `sap.py`, `test_logs_ejecuciones.py`, `admin.py`, `core/cli.py`, `logs.py`, `crear_usuario`, `stod`, `usuario_nuevo`, `stod.py`, `extensions.py`, `servidor.py`, `hub.py`, `tests/conftest.py`, `test_interfaz.py`, `test_admin_usuarios.py`, `modo_envio`, `_cliente`?**
  _High betweenness centrality (0.062) - this node is a cross-community bridge._
- **Are the 46 inferred relationships involving `Usuario` (e.g. with `_aplicar_permisos()` and `puede_cambiar_estado()`) actually correct?**
  _`Usuario` has 46 INFERRED edges - model-reasoned connections that need verification._
- **Should `test_expedientes_seguros.py` be split into smaller, more focused modules?**
  _Cohesion score 0.04493670886075949 - nodes in this community are weakly interconnected._
- **Why does `get_logger()` connect `get_logger` to `hub.py`, `registro`, `aseguradoras.py`, `test_logs_ejecuciones.py`, `admin.py`, `Caja`, `expedientes_seguros/servicios.py`, `corte_caja/cli.py`, `core/cli.py`, `corte_caja/views.py`, `ejecuciones.py`, `sesion.py`, `expedientes_seguros/views.py`, `app/__init__.py`, `logs.py`, `stod.py`, `Modulo`, `extensions.py`?**
  _High betweenness centrality (0.032) - this node is a cross-community bridge._
- **Are the 31 inferred relationships involving `Paquete` (e.g. with `aseguradora_eliminar()` and `adjuntos_de()`) actually correct?**
  _`Paquete` has 31 INFERRED edges - model-reasoned connections that need verification._
- **Should `test_acceso.py` be split into smaller, more focused modules?**
  _Cohesion score 0.05555555555555555 - nodes in this community are weakly interconnected._
- **Why does `crear_usuario()` connect `tests/conftest.py` to `test_expedientes_seguros.py`, `test_acceso.py`, `aseguradoras.py`, `sap.py`, `test_interfaz.py`, `crear_usuario`, `test_corte_caja.py`, `registro`, `Usuario`, `stod`, `modo_envio`?**
  _High betweenness centrality (0.024) - this node is a cross-community bridge._