# Graph Report - AUTOMATE_CANELLA  (2026-11-28)

## Corpus Check
- 105 files · ~133,236 words
- Verdict: corpus is large enough that graph structure adds value.
- Unclassified: 13 file(s) not represented in the graph (top: (none) 4, .css 4, .ini 2)

## Summary
- 1793 nodes · 3978 edges · 112 communities (71 shown, 41 thin omitted)
- Extraction: 96% EXTRACTED · 4% INFERRED · 0% AMBIGUOUS · INFERRED: 140 edges (avg confidence: 0.91)
- Token cost: 0 input · 0 output

## Graph Freshness
- Built from commit: `ce5df425`
- Run `git rev-parse HEAD` and compare to check if the graph is stale.
- Run `graphify update .` after code changes (no API cost).

## Community Hubs (Navigation)
- test_expedientes_seguros.py
- test_acceso.py
- aseguradoras.py
- sap.py
- expedientes_seguros/reglas.py
- test_logs_ejecuciones.py
- extraer_fecha
- admin.py
- expedientes_seguros/configuracion.py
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
- corte_caja/reglas.py
- logs.py
- ejecuciones.py
- test_corte_caja.py
- envio.py
- Usuario
- corte_caja/cli.py
- expedientes_seguros/views.py
- usuario_nuevo
- stod.py
- Flask
- extensions.py
- hub.py
- tests/conftest.py
- registro
- test_sesion.py
- sesion.py
- desplegar
- pathlib
- documentos.py
- emblema-canella.js
- test_admin_usuarios.py
- crear_usuario
- instalar_pruebas.ps1
- entrar
- test_migraciones.py
- test_interfaz.py
- historial.py
- config.py
- auth.py
- buscar_logs
- Ejecucion
- plantillas/instalar_pruebas.ps1
- registro
- sesion.js
- correos.js
- BuzonFalso
- SmtpFalso
- test_el_puerto_interno_lo_pone_el_instalador
- interaccion.js
- cccaddy.sh
- env.py
- corte_caja/servicios.py
- _tabla
- Identidad
- menu.js
- checklist.js
- inicio.js
- parallax-acceso.js
- _cliente
- js/inicio.js
- BuzonEws
- stod
- cccaddy_remoto.ps1
- modo_envio
- get_logger
- test_inicio.py
- e2e/test_corte_caja.py
- autorizacion.py
- test_el_puerto_interno_lo_pone_el_instalador
- identidad.py
- _input
- permisos.py

## God Nodes (most connected - your core abstractions)
1. `crear_usuario()` - 55 edges
2. `Usuario` - 49 edges
3. `get_logger()` - 36 edges
4. `create_app()` - 34 edges
5. `ejecutar_tarea()` - 29 edges
6. `registro()` - 28 edges
7. `entrar()` - 24 edges
8. `datos_formulario()` - 22 edges
9. `Correo` - 21 edges
10. `armar_paquete()` - 21 edges

## Surprising Connections (you probably didn't know these)
- `test_los_scripts_se_sirven_como_javascript_aunque_windows_diga_otra_cosa()` --calls--> `create_app()`  [EXTRACTED]
  tests/test_acceso.py → app/__init__.py
- `test_carrera_resuelta_por_el_indice_se_reporta_como_en_curso()` --uses--> `EjecucionEnCurso`  [INFERRED]
  tests/test_logs_ejecuciones.py → app/core/ejecuciones.py
- `test_ejecucion_vigente_rechaza_la_nueva_sin_registrarla()` --uses--> `EjecucionEnCurso`  [INFERRED]
  tests/test_logs_ejecuciones.py → app/core/ejecuciones.py
- `main()` --uses--> `Config`  [INFERRED]
  scripts/sqlserver/generar_esquema.py → app/config.py
- `test_modulo_deshabilitado_no_ejecuta_tareas()` --uses--> `ModuloDeshabilitado`  [INFERRED]
  tests/test_logs_ejecuciones.py → app/core/ejecuciones.py

## Import Cycles
- 2-file cycle: `app/modulos/corte_caja/__init__.py -> app/modulos/corte_caja/directorio.py -> app/modulos/corte_caja/__init__.py`
- 2-file cycle: `app/modulos/corte_caja/__init__.py -> app/modulos/corte_caja/cli.py -> app/modulos/corte_caja/__init__.py`
- 2-file cycle: `app/modulos/expedientes_seguros/__init__.py -> app/modulos/expedientes_seguros/aseguradoras.py -> app/modulos/expedientes_seguros/__init__.py`
- 2-file cycle: `app/modulos/expedientes_seguros/__init__.py -> app/modulos/expedientes_seguros/cli.py -> app/modulos/expedientes_seguros/__init__.py`
- 3-file cycle: `app/modulos/corte_caja/__init__.py -> app/modulos/corte_caja/directorio.py -> app/modulos/corte_caja/views.py -> app/modulos/corte_caja/__init__.py`
- 3-file cycle: `app/modulos/corte_caja/__init__.py -> app/modulos/corte_caja/cli.py -> app/modulos/corte_caja/views.py -> app/modulos/corte_caja/__init__.py`
- 3-file cycle: `app/modulos/corte_caja/__init__.py -> app/modulos/corte_caja/cli.py -> app/modulos/corte_caja/historial.py -> app/modulos/corte_caja/__init__.py`
- 3-file cycle: `app/modulos/expedientes_seguros/__init__.py -> app/modulos/expedientes_seguros/aseguradoras.py -> app/modulos/expedientes_seguros/servicios.py -> app/modulos/expedientes_seguros/__init__.py`
- 3-file cycle: `app/modulos/expedientes_seguros/__init__.py -> app/modulos/expedientes_seguros/aseguradoras.py -> app/modulos/expedientes_seguros/views.py -> app/modulos/expedientes_seguros/__init__.py`
- 3-file cycle: `app/modulos/expedientes_seguros/__init__.py -> app/modulos/expedientes_seguros/cli.py -> app/modulos/expedientes_seguros/views.py -> app/modulos/expedientes_seguros/__init__.py`
- 4-file cycle: `app/modulos/expedientes_seguros/__init__.py -> app/modulos/expedientes_seguros/aseguradoras.py -> app/modulos/expedientes_seguros/views.py -> app/modulos/expedientes_seguros/servicios.py -> app/modulos/expedientes_seguros/__init__.py`
- 4-file cycle: `app/modulos/expedientes_seguros/__init__.py -> app/modulos/expedientes_seguros/cli.py -> app/modulos/expedientes_seguros/views.py -> app/modulos/expedientes_seguros/servicios.py -> app/modulos/expedientes_seguros/__init__.py`

## Communities (112 total, 41 thin omitted)

### Community 0 - "test_expedientes_seguros.py"
Cohesion: 0.05
Nodes (32): guardar_modo_envio(), cajero(), ceiba_con_checklist(), datos_formulario(), EnviadorFalso, smtp(), smtp_falso(), test_admin_crea_aseguradora_con_dos_codigos() (+24 more)

### Community 1 - "test_acceso.py"
Cohesion: 0.05
Nodes (4): _con_nivel(), test_el_ejemplo_muestra_solo_lectura_a_quien_supervisa(), test_los_scripts_se_sirven_como_javascript_aunque_windows_diga_otra_cosa(), test_quien_supervisa_ve_pero_no_ejecuta()

### Community 2 - "aseguradoras.py"
Cohesion: 0.06
Nodes (39): _campo_nombre(), _limpiar_espacios(), solo_quien_administra(), caja_editar(), caja_eliminar(), caja_nueva(), cajas(), _datos() (+31 more)

### Community 3 - "sap.py"
Cohesion: 0.07
Nodes (24): Anexo, Factura, _fecha(), Llamada, Pendiente, RepositorioSap, SapNoDisponible, SapSql (+16 more)

### Community 4 - "expedientes_seguros/reglas.py"
Cohesion: 0.06
Nodes (24): Adjunto, correo_eml(), correo_saliente(), direcciones(), es_dpi(), es_factura(), evaluar_checklist(), faltantes() (+16 more)

### Community 5 - "test_logs_ejecuciones.py"
Cohesion: 0.08
Nodes (37): ejecutar_tarea(), mantenimiento_al_iniciar(), _ejecucion_con_error(), _ejecucion_en_curso(), _ejecucion_sin_cambios(), _eventos(), _registrar(), test_accesos_denegados_quedan_registrados() (+29 more)

### Community 6 - "extraer_fecha"
Cohesion: 0.10
Nodes (16): carpeta_destino(), Error, _error_de_fecha(), extraer_fecha(), fecha_de_archivo(), _fecha_rescatada(), _rellenar(), _texto_fecha() (+8 more)

### Community 7 - "admin.py"
Cohesion: 0.20
Nodes (13): _contexto_admin(), ejecucion_detalle(), ejecuciones(), logs(), modulo_estado(), modulos(), modulos_sincronizar(), niveles_permitidos() (+5 more)

### Community 8 - "expedientes_seguros/configuracion.py"
Cohesion: 0.13
Nodes (13): ceco_por_defecto(), ConfigSap, ConfiguracionIncompleta, correo(), _identificador(), retencion_dias(), sap(), servidor_anexos() (+5 more)

### Community 9 - "Correo"
Cohesion: 0.21
Nodes (4): Buzon, Correo, html_rechazo(), _Procesador

### Community 10 - "02_esquema.sql"
Cohesion: 0.10
Nodes (34): alembic_version, CORTE_CAJA_ARCHIVOS, CORTE_CAJA_CORREOS, CORTE_CAJA_EMPRESAS, EXPEDIENTES_SEGUROS_ASEGURADORAS, EXPEDIENTES_SEGUROS_CODIGOS, EXPEDIENTES_SEGUROS_DOCUMENTOS, EXPEDIENTES_SEGUROS_PAQUETES (+26 more)

### Community 11 - "ServidorQA"
Cohesion: 0.10
Nodes (17): sincronizar_catalogo(), PermisoModulo, _informe_md(), main(), _nombre_archivo(), recorrer(), _ruta(), servidor() (+9 more)

### Community 12 - "core/cli.py"
Cohesion: 0.11
Nodes (13): instalar(), listar_usuarios(), logs_buscar(), modulos_listar(), modulos_sincronizar(), quitar_superadmin(), superadmin(), tareas_ejecutar() (+5 more)

### Community 13 - "test_arquitectura.py"
Cohesion: 0.09
Nodes (29): _carpetas_de_modulos(), _id_declarado(), _imports(), _modifica_configuracion_comun(), _nombre(), _resolver(), _tablas(), test_cada_modulo_tiene_sus_pruebas() (+21 more)

### Community 14 - "desplegar"
Cohesion: 0.07
Nodes (29): concurrency, cancel-in-progress, group, name, needs, runs-on, steps, timeout-minutes (+21 more)

### Community 15 - "corte_caja/views.py"
Cohesion: 0.09
Nodes (29): es_administrador(), caja_de(), CajaDirectorio, _coincide_nombre(), correos(), dia_inicial(), es_de_la_caja(), estado_de_la_caja() (+21 more)

### Community 16 - "EjecucionEnCurso"
Cohesion: 0.10
Nodes (10): ContextoEjecucion, EjecucionEnCurso, ResumenEjecucion, ultimas_ejecuciones(), crear_ejecucion(), estado(), tarea_demo(), ejecutar() (+2 more)

### Community 17 - "visor.js"
Cohesion: 0.19
Nodes (24): actualizarChecklist(), actualizarContador(), alternar(), asignar(), asignarPorAsignar(), avisarCompleto(), cancelarTodo(), cerrarYIr() (+16 more)

### Community 18 - "expedientes_seguros/servicios.py"
Cohesion: 0.10
Nodes (22): sha256(), Enviador, Paquete, mapa_paginas(), paginas_por_linea(), adjuntos_de(), _ahora(), _armar_combinado() (+14 more)

### Community 19 - "corte_caja/reglas.py"
Cohesion: 0.09
Nodes (22): Clasificacion, clasificar(), dominio(), es_adjunto_ignorable(), es_mensaje_automatico(), es_sin_movimiento(), extension(), indica_sin_movimiento() (+14 more)

### Community 20 - "logs.py"
Cohesion: 0.12
Nodes (13): buscar_logs(), ContextoFilter, _hora_local(), JsonFormatter, _leer_inverso(), _modulo_desde_registro(), _nivel_num(), sanear_datos() (+5 more)

### Community 21 - "ejecuciones.py"
Cohesion: 0.14
Nodes (14): ejecucion(), _en_curso(), _iniciar(), marcar_interrumpidas(), mensaje_de_error(), _rechazar(), _serializar(), establecer_ejecucion() (+6 more)

### Community 22 - "test_corte_caja.py"
Cohesion: 0.18
Nodes (22): Adjunto, _cajas_ejemplo(), correo(), _fila(), procesar(), test_adjuntos_auxiliares_se_archivan_junto_al_corte(), test_cada_empresa_usa_su_plantilla_de_carpetas(), test_configuracion_incompleta_falla_con_mensaje_claro() (+14 more)

### Community 23 - "envio.py"
Cohesion: 0.11
Nodes (9): probar_correo(), ConfigCorreo, CorreoNoEnviado, EnviadorSmtp, _explicar(), _temporal(), _config_correo(), test_smtp_reintenta_las_fallas_temporales_y_no_las_definitivas() (+1 more)

### Community 24 - "Usuario"
Cohesion: 0.09
Nodes (5): puede_cambiar_estado(), puede_cambiar_rol(), puede_editar(), Usuario, test_iniciales_y_color_estable()

### Community 25 - "corte_caja/cli.py"
Cohesion: 0.21
Nodes (8): _buscar(), cajas_importar(), empresa_agregar(), empresa_modificar(), empresas(), _plantilla_valida(), _registrar(), Empresa

### Community 26 - "expedientes_seguros/views.py"
Cohesion: 0.08
Nodes (23): PaginaLista, aplicar_plantilla(), aseguradora_de(), checklist(), correo_sugerido(), datos_plantilla(), plantilla(), ruta_anexo() (+15 more)

### Community 27 - "usuario_nuevo"
Cohesion: 0.19
Nodes (8): _aplicar_permisos(), _niveles_solicitados(), puede_asignar_rol(), _registrar_cambios_permisos(), usuario_editar(), usuario_nuevo(), FormPrerregistro, FormUsuario

### Community 28 - "stod.py"
Cohesion: 0.16
Nodes (7): IdentidadNoDisponible, _cadena_conexion(), conexion_stod(), instalar(), StodNoDisponible, verificar_hash_membership(), test_verificacion_hash_membership()

### Community 29 - "Flask"
Cohesion: 0.14
Nodes (4): url_pagina(), instalar_cabeceras(), _instalar_plantillas(), _contexto()

### Community 32 - "hub.py"
Cohesion: 0.13
Nodes (12): guardar_orden(), ModuloDisponible, modulos_de_usuario(), Atencion, Cifras, cifras(), inicio(), _inicio_del_dia_utc() (+4 more)

### Community 33 - "tests/conftest.py"
Cohesion: 0.19
Nodes (9): admin(), aislar_peticiones(), app(), autorizado(), client(), entrar_como(), _entrar(), sin_permiso() (+1 more)

### Community 34 - "registro"
Cohesion: 0.15
Nodes (5): cargar_modulos(), DefinicionModulo, _descubrir(), RegistroModulos, test_definicion_de_modulo_validada()

### Community 35 - "test_sesion.py"
Cohesion: 0.20
Nodes (7): _mover(), test_api_con_sesion_vencida_responde_401(), test_consultar_estado_no_cuenta_como_actividad(), test_extender_renueva_la_inactividad(), test_formulario_con_sesion_vencida_lleva_al_login_y_no_a_un_400(), test_inactividad_cierra_con_motivo_y_vuelve_a_la_pagina(), test_la_actividad_renueva_y_la_jornada_no()

### Community 36 - "sesion.py"
Cohesion: 0.31
Nodes (5): inactividad_s(), iniciar(), maxima_s(), restante(), verificar()

### Community 37 - "desplegar"
Cohesion: 0.07
Nodes (29): concurrency, cancel-in-progress, group, name, needs, runs-on, steps, timeout-minutes (+21 more)

### Community 38 - "pathlib"
Cohesion: 0.12
Nodes (8): test_con_bom_para_powershell_5(), test_instala_todos_los_requirements(), test_powershell_sin_errores_de_sintaxis(), test_database_url_es_obligatoria(), test_proveedor_simulado_solo_en_pruebas(), test_con_bom_para_powershell_5(), test_instala_todos_los_requirements(), test_powershell_sin_errores_de_sintaxis()

### Community 39 - "documentos.py"
Cohesion: 0.11
Nodes (14): armar(), concatenar(), contar_paginas(), imagen_pagina(), leer(), PdfInvalido, anchos(), pdf() (+6 more)

### Community 41 - "emblema-canella.js"
Cohesion: 0.15
Nodes (5): contenedor, iniciar(), animar(), pintar(), TINTE

### Community 42 - "test_admin_usuarios.py"
Cohesion: 0.32
Nodes (7): _abrir_edicion_del_operador(), _elegir_rol(), _opcion(), _rol_en_base(), test_confirmar_si_da_el_rol_de_administrador(), test_guardar_sin_tocar_el_rol_no_pide_confirmacion(), test_marcar_administrador_pide_confirmacion_y_cancelar_no_guarda_nada()

### Community 43 - "crear_usuario"
Cohesion: 0.10
Nodes (24): crear_usuario(), entrar(), test_admin_no_deshabilita_a_otro_admin(), test_bloqueo_por_intentos_incluso_sin_usuario_local(), test_bloqueo_vence(), test_contrasena_incorrecta(), test_csrf_activo_en_formularios_y_api(), test_deshabilitado_en_hub_no_entra() (+16 more)

### Community 44 - "instalar_pruebas.ps1"
Cohesion: 0.19
Nodes (5): Assert-Salida(), Find-Python(), Get-VersionPython(), Install-Servicio(), Write-Hecho()

### Community 45 - "entrar"
Cohesion: 0.39
Nodes (8): entrar(), test_aviso_de_sesion_por_vencer_y_extender(), test_deshabilitar_un_modulo_pide_confirmacion_y_cancelar_no_cambia_nada(), test_login_correcto_lleva_al_inicio_sin_errores_js(), test_login_incorrecto_avisa_en_espanol_y_no_entra(), test_ojo_muestra_y_oculta_la_contrasena(), test_operador_entra_a_un_modulo_asignado(), test_sin_modulo_asignado_ve_acceso_denegado()

### Community 46 - "test_migraciones.py"
Cohesion: 0.09
Nodes (12): sincronizar_si_hay_esquema(), configurar_logging(), incluir_en_migracion(), create_app(), app_vacia(), _conservar_logging(), _diferencias(), _tablas() (+4 more)

### Community 48 - "test_interfaz.py"
Cohesion: 0.09
Nodes (8): saludo_y_fecha(), _ids_en_menu(), _ids_en_pantalla(), test_el_orden_de_las_tarjetas_se_guarda_y_lo_sigue_el_menu(), test_portada_saluda_con_fecha_y_cifras(), test_saludo_y_fecha_en_espanol(), test_tarjeta_muestra_ultima_ejecucion_y_titulo_de_seccion(), test_un_modulo_asignado_despues_aparece_al_final()

### Community 49 - "historial.py"
Cohesion: 0.14
Nodes (16): historial_importar(), a_utc(), convertir_procesados(), convertir_rechazados(), CorreoImportado, _empresa(), _fecha_corte(), _grupos() (+8 more)

### Community 50 - "config.py"
Cohesion: 0.08
Nodes (18): _bool(), Config, DevelopmentConfig, _env(), _lista(), ProductionConfig, TestingConfig, Archivador (+10 more)

### Community 51 - "auth.py"
Cohesion: 0.14
Nodes (13): acceso(), _bloqueado(), cargar_usuario(), _ip(), _registrar_fallo(), salir(), sesion_estado(), sesion_extender() (+5 more)

### Community 54 - "plantillas/instalar_pruebas.ps1"
Cohesion: 0.19
Nodes (5): Assert-Salida(), Find-Python(), Get-VersionPython(), Install-Servicio(), Write-Hecho()

### Community 55 - "registro"
Cohesion: 0.26
Nodes (10): Modulo, registro(), _pedir(), _rutas_de_modulos(), test_hay_modulos_y_rutas_que_revisar(), test_ninguna_ruta_de_un_modulo_responde_sin_sesion(), test_ninguna_ruta_de_un_modulo_responde_sin_tenerlo_asignado(), test_tener_modulos_asignados_no_abre_la_administracion() (+2 more)

### Community 56 - "sesion.js"
Cohesion: 0.44
Nodes (9): consultar(), entendido(), extender(), formato(), guardar(), mostrar(), ocultar(), salir() (+1 more)

### Community 57 - "correos.js"
Cohesion: 0.42
Nodes (7): agregar(), avisar(), destinatarios(), pintar(), separar(), sincronizar(), valor()

### Community 60 - "test_el_puerto_interno_lo_pone_el_instalador"
Cohesion: 0.40
Nodes (3): test_el_puerto_interno_lo_pone_el_instalador(), test_el_workflow_despliega_solo_si_pasan_las_pruebas(), _valor()

### Community 61 - "interaccion.js"
Cohesion: 0.36
Nodes (5): confirmar(), mostrarCargando(), mostrarPantalla(), pedirConfirmacion(), spinner()

### Community 62 - "cccaddy.sh"
Cohesion: 0.36
Nodes (11): _cc_fit(), _cc_rule(), _ccc_cargar(), _ccc_draw(), _ccc_edad(), _ccc_log(), _ccc_login(), _ccc_ps() (+3 more)

### Community 63 - "env.py"
Cohesion: 0.25
Nodes (5): get_engine(), get_engine_url(), get_metadata(), run_migrations_offline(), run_migrations_online()

### Community 64 - "corte_caja/servicios.py"
Cohesion: 0.11
Nodes (11): BuzonNoDisponible, _usar_proxy(), send(), Configuracion, ConfiguracionIncompleta, leer(), _valor(), crear_archivador() (+3 more)

### Community 65 - "_tabla"
Cohesion: 0.40
Nodes (4): _filas(), _tabla(), test_filtrar_usuarios_por_modulo_y_nivel(), test_la_lista_muestra_el_nivel_de_cada_modulo()

### Community 66 - "Identidad"
Cohesion: 0.18
Nodes (5): Identidad, normalizar_usuario(), ProveedorSimulado, ProveedorStod, test_nombre_visible()

### Community 72 - "_cliente"
Cohesion: 0.40
Nodes (5): _cliente(), test_admin_asigna_y_retira_acceso(), test_admin_deshabilita_usuario_y_cierra_su_sesion(), test_catalogo_solo_superadmin(), test_superadmin_nombra_y_quita_administradores()

### Community 80 - "js/inicio.js"
Cohesion: 0.31
Nodes (8): anunciar(), aviso, contenedor, guardar(), moverConAnimacion(), ordenarMenu(), sinMovimiento, soltar()

### Community 82 - "stod"
Cohesion: 0.18
Nodes (12): stod(), test_actualiza_datos_desde_stod(), test_admin_solo_registra_usuarios_aunque_fuerce_el_rol(), test_prerregistro_valida_contra_stod(), test_registrar_exige_nombre_y_apellido(), test_revalidacion_api_responde_401(), test_revalidacion_cierra_sesion_si_se_inactiva_en_stod(), test_revalidacion_con_stod_caido_mantiene_la_sesion() (+4 more)

### Community 84 - "modo_envio"
Cohesion: 0.29
Nodes (5): modo_envio(), ModoEnvio, _modo_envio(), test_el_administrador_cambia_el_modo_de_envio(), test_el_cajero_no_cambia_el_modo_de_envio()

### Community 86 - "get_logger"
Cohesion: 0.20
Nodes (6): _exigir_habilitado(), ModuloDeshabilitado, get_logger(), test_logs_abre_sin_debug_y_todos_lo_incluye(), test_no_se_registran_contrasenas(), test_paginacion_de_logs()

### Community 97 - "test_inicio.py"
Cohesion: 0.57
Nodes (5): _orden(), _orden_menu(), test_arrastrar_una_tarjeta_la_reordena_y_se_guarda(), test_con_el_teclado_tambien_se_ordena(), test_el_menu_sigue_el_orden_aunque_el_html_venga_compacto()

### Community 100 - "e2e/test_corte_caja.py"
Cohesion: 0.15
Nodes (5): errores_js(), test_los_botones_del_encabezado_no_tapan_el_titulo(), _caja(), _existe(), test_eliminar_una_tienda_pide_confirmacion_y_cancelar_no_borra()

### Community 101 - "autorizacion.py"
Cohesion: 0.14
Nodes (17): revalidar_sesion(), controlar_acceso(), instalar(), respuesta_denegada(), respuesta_modulo_no_disponible(), respuesta_no_autenticado(), solo_administradores(), envoltura() (+9 more)

### Community 103 - "test_el_puerto_interno_lo_pone_el_instalador"
Cohesion: 0.40
Nodes (3): test_el_puerto_interno_lo_pone_el_instalador(), test_el_workflow_despliega_solo_si_pasan_las_pruebas(), _valor()

### Community 105 - "identidad.py"
Cohesion: 0.24
Nodes (3): proveedor_identidad(), ProveedorIdentidad, registrar_proveedor()

### Community 107 - "_input"
Cohesion: 0.40
Nodes (4): _input(), test_acceso_foco_en_usuario_al_abrir(), test_acceso_permite_mostrar_la_contrasena(), test_tras_contrasena_incorrecta_el_foco_va_a_la_contrasena()

### Community 112 - "permisos.py"
Cohesion: 0.13
Nodes (10): nivel_actual(), puede_administrar(), puede_operar(), envoltura(), alcanza(), Nivel, Rol, test_alcanza_compara_niveles() (+2 more)

## Knowledge Gaps
- **41 thin communities (<3 nodes) omitted from report** — run `graphify query` to explore isolated nodes.

## Suggested Questions
_Questions this graph is uniquely positioned to answer:_

- **Why does `Usuario` connect `Usuario` to `hub.py`, `tests/conftest.py`, `test_acceso.py`, `test_expedientes_seguros.py`, `test_logs_ejecuciones.py`, `admin.py`, `test_admin_usuarios.py`, `crear_usuario`, `core/cli.py`, `ServidorQA`, `permisos.py`, `test_interfaz.py`, `auth.py`, `ejecuciones.py`, `usuario_nuevo`?**
  _High betweenness centrality (0.062) - this node is a cross-community bridge._
- **Are the 5 inferred relationships involving `Usuario` (e.g. with `cargar_usuario()` and `listar_usuarios()`) actually correct?**
  _`Usuario` has 5 INFERRED edges - model-reasoned connections that need verification._
- **Should `test_expedientes_seguros.py` be split into smaller, more focused modules?**
  _Cohesion score 0.04547858276044421 - nodes in this community are weakly interconnected._
- **Why does `crear_usuario()` connect `crear_usuario` to `test_expedientes_seguros.py`, `tests/conftest.py`, `test_acceso.py`, `_tabla`, `aseguradoras.py`, `sap.py`, `ServidorQA`, `corte_caja/views.py`, `test_interfaz.py`, `stod`, `modo_envio`, `test_corte_caja.py`, `registro`, `Usuario`?**
  _High betweenness centrality (0.025) - this node is a cross-community bridge._
- **Are the 2 inferred relationships involving `create_app()` (e.g. with `modulos_de_usuario()` and `incluir_en_migracion()`) actually correct?**
  _`create_app()` has 2 INFERRED edges - model-reasoned connections that need verification._
- **Should `test_acceso.py` be split into smaller, more focused modules?**
  _Cohesion score 0.04756871035940803 - nodes in this community are weakly interconnected._
- **Why does `get_logger()` connect `get_logger` to `aseguradoras.py`, `test_logs_ejecuciones.py`, `admin.py`, `core/cli.py`, `corte_caja/views.py`, `EjecucionEnCurso`, `expedientes_seguros/servicios.py`, `logs.py`, `ejecuciones.py`, `corte_caja/cli.py`, `expedientes_seguros/views.py`, `stod.py`, `hub.py`, `registro`, `sesion.py`, `test_migraciones.py`, `auth.py`, `autorizacion.py`, `permisos.py`?**
  _High betweenness centrality (0.023) - this node is a cross-community bridge._