# Graph Report - AUTOMATE_CANELLA  (2026-11-28)

## Corpus Check
- 109 files · ~137,979 words
- Verdict: corpus is large enough that graph structure adds value.
- Unclassified: 13 file(s) not represented in the graph (top: (none) 4, .css 4, .ini 2)

## Summary
- 1888 nodes · 4247 edges · 116 communities (74 shown, 42 thin omitted)
- Extraction: 96% EXTRACTED · 4% INFERRED · 0% AMBIGUOUS · INFERRED: 181 edges (avg confidence: 0.92)
- Token cost: 0 input · 0 output

## Graph Freshness
- Built from commit: `8a27f35a`
- Run `git rev-parse HEAD` and compare to check if the graph is stale.
- Run `graphify update .` after code changes (no API cost).

## Community Hubs (Navigation)
- test_expedientes_seguros.py
- test_acceso.py
- aseguradoras.py
- sap.py
- expedientes_seguros/reglas.py
- test_logs_ejecuciones.py
- notificaciones.py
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
- ejecucion
- test_corte_caja.py
- envio.py
- Usuario
- ejecutar_tarea
- expedientes_seguros/views.py
- usuario_nuevo
- archivador.py
- app/__init__.py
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
- Notificacion
- plantillas/instalar_pruebas.ps1
- registro
- sesion.js
- correos.js
- BuzonFalso
- SmtpFalso
- test_notificaciones.py
- interaccion.js
- cccaddy.sh
- env.py
- corte_caja/servicios.py
- _tabla
- nombre_paquete
- menu.js
- checklist.js
- inicio.js
- parallax-acceso.js
- correo.py
- js/inicio.js
- typing
- stod
- cccaddy_remoto.ps1
- modo_envio
- get_logger
- test_inicio.py
- smtp.py
- _SmtpFalso
- e2e/test_corte_caja.py
- autorizacion.py
- PaginaLista
- e2e/test_corte_caja.py
- _input
- permisos.py

## God Nodes (most connected - your core abstractions)
1. `Usuario` - 61 edges
2. `crear_usuario()` - 60 edges
3. `create_app()` - 37 edges
4. `get_logger()` - 37 edges
5. `ejecutar_tarea()` - 29 edges
6. `registro()` - 28 edges
7. `Modulo` - 26 edges
8. `entrar()` - 26 edges
9. `ahora_utc()` - 23 edges
10. `datos_formulario()` - 22 edges

## Surprising Connections (you probably didn't know these)
- `test_cambiar_solo_el_nombre_no_avisa()` --uses--> `Notificacion`  [INFERRED]
  tests/test_notificaciones.py → app/core/models.py
- `test_modo_apagado_no_envia_nada_pero_deja_el_historial()` --uses--> `Notificacion`  [INFERRED]
  tests/test_notificaciones.py → app/core/models.py
- `test_los_scripts_se_sirven_como_javascript_aunque_windows_diga_otra_cosa()` --calls--> `create_app()`  [EXTRACTED]
  tests/test_acceso.py → app/__init__.py
- `test_carrera_resuelta_por_el_indice_se_reporta_como_en_curso()` --indirect_call--> `ejecuciones()`  [INFERRED]
  tests/test_logs_ejecuciones.py → app/core/admin.py
- `test_si_el_correo_falla_el_cambio_se_guarda_y_el_aviso_queda_pendiente()` --uses--> `Usuario`  [INFERRED]
  tests/test_notificaciones.py → app/core/models.py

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

## Communities (116 total, 42 thin omitted)

### Community 0 - "test_expedientes_seguros.py"
Cohesion: 0.05
Nodes (28): checklist_de(), guardar_modo_envio(), cajero(), datos_formulario(), EnviadorFalso, smtp(), smtp_falso(), test_busquedas_que_no_abren_el_visor() (+20 more)

### Community 1 - "test_acceso.py"
Cohesion: 0.04
Nodes (10): _cliente(), _con_nivel(), test_admin_asigna_y_retira_acceso(), test_admin_deshabilita_usuario_y_cierra_su_sesion(), test_catalogo_solo_superadmin(), test_el_administrador_del_hub_administra_sus_modulos_y_solo_esos(), test_el_ejemplo_muestra_solo_lectura_a_quien_supervisa(), test_los_scripts_se_sirven_como_javascript_aunque_windows_diga_otra_cosa() (+2 more)

### Community 2 - "aseguradoras.py"
Cohesion: 0.08
Nodes (28): solo_quien_administra(), aseguradora_editar(), aseguradora_eliminar(), aseguradora_nueva(), aseguradoras(), checklist(), _codigos(), _errores_checklist() (+20 more)

### Community 3 - "sap.py"
Cohesion: 0.09
Nodes (18): Anexo, Factura, _fecha(), Llamada, Pendiente, RepositorioSap, SapNoDisponible, SapSql (+10 more)

### Community 4 - "expedientes_seguros/reglas.py"
Cohesion: 0.06
Nodes (26): Adjunto, aplicar_plantilla(), correo_eml(), correo_invalido(), correo_saliente(), direcciones(), es_dpi(), es_factura() (+18 more)

### Community 5 - "test_logs_ejecuciones.py"
Cohesion: 0.11
Nodes (23): _ejecucion_con_error(), _ejecucion_en_curso(), _eventos(), _registrar(), test_accesos_denegados_quedan_registrados(), test_accesos_http_no_llenan_el_log_central(), test_campos_minimos_de_cada_registro(), test_cli_tareas_interrumpidas() (+15 more)

### Community 6 - "notificaciones.py"
Cohesion: 0.17
Nodes (10): _admins_con_correo(), Cambio, describir(), ejemplo(), _modulos_de(), _nombres_modulos(), preparar(), _render() (+2 more)

### Community 7 - "admin.py"
Cohesion: 0.13
Nodes (20): _aplicar_permisos(), _contexto_admin(), ejecucion_detalle(), ejecuciones(), logs(), modulo_estado(), modulos(), modulos_sincronizar() (+12 more)

### Community 8 - "expedientes_seguros/configuracion.py"
Cohesion: 0.15
Nodes (11): ceco_por_defecto(), ConfigSap, ConfiguracionIncompleta, _identificador(), retencion_dias(), sap(), servidor_anexos(), _valor() (+3 more)

### Community 9 - "Correo"
Cohesion: 0.19
Nodes (6): Buzon, Correo, Archivo, Clasificacion, html_rechazo(), _Procesador

### Community 10 - "02_esquema.sql"
Cohesion: 0.10
Nodes (34): alembic_version, CORTE_CAJA_ARCHIVOS, CORTE_CAJA_CORREOS, CORTE_CAJA_EMPRESAS, EXPEDIENTES_SEGUROS_ASEGURADORAS, EXPEDIENTES_SEGUROS_CODIGOS, EXPEDIENTES_SEGUROS_DOCUMENTOS, EXPEDIENTES_SEGUROS_PAQUETES (+26 more)

### Community 11 - "ServidorQA"
Cohesion: 0.18
Nodes (9): _informe_md(), main(), _nombre_archivo(), recorrer(), _ruta(), crear_app_qa(), main(), _olvidar_env_real() (+1 more)

### Community 12 - "core/cli.py"
Cohesion: 0.08
Nodes (25): instalar(), listar_usuarios(), logs_buscar(), modulos_listar(), modulos_sincronizar(), notificaciones_probar(), notificaciones_reintentar(), quitar_superadmin() (+17 more)

### Community 13 - "test_arquitectura.py"
Cohesion: 0.08
Nodes (29): _carpetas_de_modulos(), _id_declarado(), _imports(), _modifica_configuracion_comun(), _nombre(), _resolver(), _tablas(), test_cada_modulo_tiene_sus_pruebas() (+21 more)

### Community 14 - "desplegar"
Cohesion: 0.07
Nodes (29): concurrency, cancel-in-progress, group, name, needs, runs-on, steps, timeout-minutes (+21 more)

### Community 15 - "corte_caja/views.py"
Cohesion: 0.07
Nodes (36): _campo_nombre(), _limpiar_espacios(), caja_de(), CajaDirectorio, _coincide_nombre(), correos(), dia_inicial(), es_de_la_caja() (+28 more)

### Community 16 - "EjecucionEnCurso"
Cohesion: 0.09
Nodes (14): ContextoEjecucion, EjecucionEnCurso, _en_curso(), _iniciar(), _rechazar(), ResumenEjecucion, ultimas_ejecuciones(), Ejecucion (+6 more)

### Community 17 - "visor.js"
Cohesion: 0.19
Nodes (24): actualizarChecklist(), actualizarContador(), alternar(), asignar(), asignarPorAsignar(), avisarCompleto(), cancelarTodo(), cerrarYIr() (+16 more)

### Community 18 - "expedientes_seguros/servicios.py"
Cohesion: 0.09
Nodes (20): sha256(), Paquete, adjuntos_de(), _ahora(), armar_paquete(), bandeja(), buscar(), carpeta_paquete() (+12 more)

### Community 19 - "corte_caja/reglas.py"
Cohesion: 0.06
Nodes (39): carpeta_destino(), clasificar(), dominio(), Error, _error_de_fecha(), es_adjunto_ignorable(), es_mensaje_automatico(), es_sin_movimiento() (+31 more)

### Community 20 - "logs.py"
Cohesion: 0.13
Nodes (14): ContextoFilter, establecer_ejecucion(), establecer_usuario(), _hora_local(), JsonFormatter, _modulo_desde_registro(), restablecer_ejecucion(), restablecer_usuario() (+6 more)

### Community 21 - "ejecucion"
Cohesion: 0.17
Nodes (6): ejecucion(), mensaje_de_error(), _serializar(), test_ejecucion_fallida_revierte_los_cambios_de_la_tarea(), test_error_muestra_mensaje_sin_tipo_de_excepcion(), test_tarea_puede_terminar_sin_cambios()

### Community 22 - "test_corte_caja.py"
Cohesion: 0.18
Nodes (22): Adjunto, _cajas_ejemplo(), correo(), _fila(), procesar(), test_adjuntos_auxiliares_se_archivan_junto_al_corte(), test_cada_empresa_usa_su_plantilla_de_carpetas(), test_configuracion_incompleta_falla_con_mensaje_claro() (+14 more)

### Community 23 - "envio.py"
Cohesion: 0.09
Nodes (14): probar_correo(), ConfigCorreo, correo(), CorreoNoEnviado, Enviador, EnviadorSmtp, _explicar(), _temporal() (+6 more)

### Community 24 - "Usuario"
Cohesion: 0.10
Nodes (3): _avisar_resultado(), Usuario, test_iniciales_y_color_estable()

### Community 25 - "ejecutar_tarea"
Cohesion: 0.13
Nodes (12): ejecutar_tarea(), _exigir_habilitado(), ModuloDeshabilitado, _ejecucion_sin_cambios(), test_carrera_resuelta_por_el_indice_se_reporta_como_en_curso(), verificacion_que_llega_tarde(), test_cli_tareas_purgar(), test_lista_de_ejecuciones_oculta_sin_cambios_por_defecto() (+4 more)

### Community 26 - "expedientes_seguros/views.py"
Cohesion: 0.15
Nodes (18): aseguradora_de(), checklist(), correo_sugerido(), datos_plantilla(), buscar(), _cargar(), correo(), descargar() (+10 more)

### Community 27 - "usuario_nuevo"
Cohesion: 0.14
Nodes (10): _niveles_solicitados(), puede_asignar_rol(), puede_cambiar_estado(), puede_cambiar_rol(), puede_editar(), _registrar_cambios_permisos(), usuario_editar(), usuario_nuevo() (+2 more)

### Community 28 - "archivador.py"
Cohesion: 0.19
Nodes (7): Archivador, ArchivoGuardado, _candidatos(), sha256(), _sha256_archivo(), test_archivador_no_duplica_el_mismo_contenido(), test_archivador_no_sale_de_la_raiz()

### Community 29 - "app/__init__.py"
Cohesion: 0.14
Nodes (5): sincronizar_si_hay_esquema(), url_pagina(), create_app(), _instalar_plantillas(), _contexto()

### Community 32 - "hub.py"
Cohesion: 0.10
Nodes (15): guardar_orden(), ModuloDisponible, modulos_de_usuario(), Atencion, Cifras, cifras(), inicio(), _inicio_del_dia_utc() (+7 more)

### Community 33 - "tests/conftest.py"
Cohesion: 0.24
Nodes (8): admin(), app(), autorizado(), client(), entrar_como(), _entrar(), sin_permiso(), superadmin()

### Community 34 - "registro"
Cohesion: 0.18
Nodes (5): cargar_modulos(), DefinicionModulo, _descubrir(), RegistroModulos, test_definicion_de_modulo_validada()

### Community 35 - "test_sesion.py"
Cohesion: 0.16
Nodes (8): aislar_peticiones(), _mover(), test_api_con_sesion_vencida_responde_401(), test_consultar_estado_no_cuenta_como_actividad(), test_extender_renueva_la_inactividad(), test_formulario_con_sesion_vencida_lleva_al_login_y_no_a_un_400(), test_inactividad_cierra_con_motivo_y_vuelve_a_la_pagina(), test_la_actividad_renueva_y_la_jornada_no()

### Community 36 - "sesion.py"
Cohesion: 0.15
Nodes (6): instalar_cabeceras(), inactividad_s(), iniciar(), maxima_s(), restante(), verificar()

### Community 37 - "desplegar"
Cohesion: 0.07
Nodes (29): concurrency, cancel-in-progress, group, name, needs, runs-on, steps, timeout-minutes (+21 more)

### Community 38 - "pathlib"
Cohesion: 0.10
Nodes (11): test_con_bom_para_powershell_5(), test_el_puerto_interno_lo_pone_el_instalador(), test_el_workflow_despliega_solo_si_pasan_las_pruebas(), test_instala_todos_los_requirements(), test_powershell_sin_errores_de_sintaxis(), _valor(), test_database_url_es_obligatoria(), test_proveedor_simulado_solo_en_pruebas() (+3 more)

### Community 39 - "documentos.py"
Cohesion: 0.11
Nodes (14): armar(), concatenar(), contar_paginas(), imagen_pagina(), leer(), PdfInvalido, _armar_combinado(), anchos() (+6 more)

### Community 41 - "emblema-canella.js"
Cohesion: 0.15
Nodes (5): contenedor, iniciar(), animar(), pintar(), TINTE

### Community 42 - "test_admin_usuarios.py"
Cohesion: 0.32
Nodes (7): _abrir_edicion_del_operador(), _elegir_rol(), _opcion(), _rol_en_base(), test_confirmar_si_da_el_rol_de_administrador(), test_guardar_sin_tocar_el_rol_no_pide_confirmacion(), test_marcar_administrador_pide_confirmacion_y_cancelar_no_guarda_nada()

### Community 43 - "crear_usuario"
Cohesion: 0.07
Nodes (30): crear_usuario(), entrar(), test_admin_no_deshabilita_a_otro_admin(), test_bloqueo_por_intentos_incluso_sin_usuario_local(), test_bloqueo_vence(), test_contrasena_incorrecta(), test_csrf_activo_en_formularios_y_api(), test_deshabilitado_en_hub_no_entra() (+22 more)

### Community 44 - "instalar_pruebas.ps1"
Cohesion: 0.19
Nodes (5): Assert-Salida(), Find-Python(), Get-VersionPython(), Install-Servicio(), Write-Hecho()

### Community 45 - "entrar"
Cohesion: 0.24
Nodes (11): entrar(), test_aviso_de_sesion_por_vencer_y_extender(), test_deshabilitar_un_modulo_pide_confirmacion_y_cancelar_no_cambia_nada(), test_login_correcto_lleva_al_inicio_sin_errores_js(), test_login_incorrecto_avisa_en_espanol_y_no_entra(), test_ojo_muestra_y_oculta_la_contrasena(), test_operador_entra_a_un_modulo_asignado(), test_sin_modulo_asignado_ve_acceso_denegado() (+3 more)

### Community 46 - "test_migraciones.py"
Cohesion: 0.11
Nodes (10): configurar_logging(), incluir_en_migracion(), app_vacia(), _conservar_logging(), _diferencias(), _tablas(), test_downgrade_deshace_todo_y_se_puede_volver_a_aplicar(), test_ignora_tablas_de_modulos_no_cargados() (+2 more)

### Community 48 - "test_interfaz.py"
Cohesion: 0.09
Nodes (6): _ids_en_menu(), _ids_en_pantalla(), test_el_orden_de_las_tarjetas_se_guarda_y_lo_sigue_el_menu(), test_portada_saluda_con_fecha_y_cifras(), test_tarjeta_muestra_ultima_ejecucion_y_titulo_de_seccion(), test_un_modulo_asignado_despues_aparece_al_final()

### Community 49 - "historial.py"
Cohesion: 0.21
Nodes (12): a_utc(), convertir_procesados(), convertir_rechazados(), CorreoImportado, _empresa(), _fecha_corte(), _grupos(), _identificador() (+4 more)

### Community 50 - "config.py"
Cohesion: 0.08
Nodes (13): _bool(), Config, DevelopmentConfig, _env(), _lista(), ProductionConfig, TestingConfig, _datos_iniciales() (+5 more)

### Community 51 - "auth.py"
Cohesion: 0.06
Nodes (27): acceso(), _bloqueado(), cargar_usuario(), _ip(), _registrar_fallo(), salir(), sesion_estado(), sesion_extender() (+19 more)

### Community 52 - "buscar_logs"
Cohesion: 0.18
Nodes (5): ArchivoDiarioHandler, buscar_logs(), _leer_inverso(), _nivel_num(), test_cambiar_el_nivel_se_guarda_y_queda_en_el_log()

### Community 53 - "Notificacion"
Cohesion: 0.20
Nodes (11): Notificacion, despachar(), tarea(), enviar(), _enviar_ids(), _mensaje(), mensaje_de_prueba(), reintentar() (+3 more)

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

### Community 58 - "BuzonFalso"
Cohesion: 0.18
Nodes (3): BuzonFalso, entorno(), buzon()

### Community 60 - "test_notificaciones.py"
Cohesion: 0.23
Nodes (9): _cuerpo(), test_asignar_quitar_y_cambiar_nivel_van_en_un_solo_aviso(), test_cambiar_solo_el_nombre_no_avisa(), test_deshabilitar_y_volver_a_habilitar(), test_hacerlo_administrador_del_hub_avisa(), test_modo_apagado_no_envia_nada_pero_deja_el_historial(), test_primer_ingreso_da_la_bienvenida_y_avisa_a_los_administradores(), test_registrar_avisa_a_la_persona_con_copia_a_los_administradores() (+1 more)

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
Cohesion: 0.16
Nodes (9): Configuracion, ConfiguracionIncompleta, leer(), _valor(), Empresa, crear_archivador(), crear_buzon(), empresas_activas() (+1 more)

### Community 65 - "_tabla"
Cohesion: 0.40
Nodes (4): _filas(), _tabla(), test_filtrar_usuarios_por_modulo_y_nivel(), test_la_lista_muestra_el_nivel_de_cada_modulo()

### Community 66 - "nombre_paquete"
Cohesion: 0.18
Nodes (7): _limpio(), nombre_documento_separado(), nombre_factura(), nombre_paquete(), test_documento_del_checklist_en_archivo_aparte(), test_generar_paquete_registra_y_prepara_descargas(), test_nombre_del_paquete_sin_caracteres_invalidos()

### Community 80 - "js/inicio.js"
Cohesion: 0.31
Nodes (8): anunciar(), aviso, contenedor, guardar(), moverConAnimacion(), ordenarMenu(), sinMovimiento, soltar()

### Community 81 - "typing"
Cohesion: 0.13
Nodes (4): BuzonEws, BuzonNoDisponible, _usar_proxy(), send()

### Community 82 - "stod"
Cohesion: 0.18
Nodes (12): stod(), test_actualiza_datos_desde_stod(), test_admin_solo_registra_usuarios_aunque_fuerce_el_rol(), test_prerregistro_valida_contra_stod(), test_registrar_exige_nombre_y_apellido(), test_revalidacion_api_responde_401(), test_revalidacion_cierra_sesion_si_se_inactiva_en_stod(), test_revalidacion_con_stod_caido_mantiene_la_sesion() (+4 more)

### Community 84 - "modo_envio"
Cohesion: 0.29
Nodes (5): modo_envio(), ModoEnvio, _modo_envio(), test_el_administrador_cambia_el_modo_de_envio(), test_el_cajero_no_cambia_el_modo_de_envio()

### Community 86 - "get_logger"
Cohesion: 0.17
Nodes (9): mantenimiento_al_iniciar(), marcar_interrumpidas(), get_logger(), test_ejecuciones_colgadas_se_marcan_interrumpidas_al_iniciar(), test_logs_abre_sin_debug_y_todos_lo_incluye(), test_logs_distinguen_hub_y_modulos(), test_no_se_registran_contrasenas(), test_paginacion_de_logs() (+1 more)

### Community 97 - "test_inicio.py"
Cohesion: 0.57
Nodes (5): _orden(), _orden_menu(), test_arrastrar_una_tarjeta_la_reordena_y_se_guarda(), test_con_el_teclado_tambien_se_ordena(), test_el_menu_sigue_el_orden_aunque_el_html_venga_compacto()

### Community 98 - "smtp.py"
Cohesion: 0.15
Nodes (8): CorreoNoEnviado, EnviadorSimulado, EnviadorSmtp, _explicar(), instalar(), _temporal(), test_el_enviador_simulado_no_se_permite_fuera_de_pruebas(), test_enviador_smtp_explica_el_error_en_espanol()

### Community 100 - "e2e/test_corte_caja.py"
Cohesion: 0.12
Nodes (6): errores_js(), servidor(), servidor_aparte(), _crear(), ServidorQA, test_los_botones_del_encabezado_no_tapan_el_titulo()

### Community 101 - "autorizacion.py"
Cohesion: 0.12
Nodes (19): revalidar_sesion(), controlar_acceso(), instalar(), respuesta_denegada(), respuesta_modulo_no_disponible(), respuesta_no_autenticado(), solo_administradores(), envoltura() (+11 more)

### Community 105 - "e2e/test_corte_caja.py"
Cohesion: 0.47
Nodes (3): _caja(), _existe(), test_eliminar_una_tienda_pide_confirmacion_y_cancelar_no_borra()

### Community 107 - "_input"
Cohesion: 0.40
Nodes (4): _input(), test_acceso_foco_en_usuario_al_abrir(), test_acceso_permite_mostrar_la_contrasena(), test_tras_contrasena_incorrecta_el_foco_va_a_la_contrasena()

### Community 112 - "permisos.py"
Cohesion: 0.22
Nodes (6): nivel_actual(), puede_administrar(), puede_operar(), envoltura(), test_fuera_de_un_modulo_no_se_puede_operar_ni_administrar(), test_solo_quien_administra()

## Knowledge Gaps
- **42 thin communities (<3 nodes) omitted from report** — run `graphify query` to explore isolated nodes.

## Suggested Questions
_Questions this graph is uniquely positioned to answer:_

- **Why does `Usuario` connect `Usuario` to `hub.py`, `tests/conftest.py`, `test_acceso.py`, `test_expedientes_seguros.py`, `test_logs_ejecuciones.py`, `notificaciones.py`, `admin.py`, `test_admin_usuarios.py`, `crear_usuario`, `core/cli.py`, `ServidorQA`, `test_interfaz.py`, `auth.py`, `ejecucion`, `Notificacion`, `usuario_nuevo`, `test_notificaciones.py`, `extensions.py`?**
  _High betweenness centrality (0.067) - this node is a cross-community bridge._
- **Are the 19 inferred relationships involving `Usuario` (e.g. with `_aplicar_permisos()` and `_avisar_resultado()`) actually correct?**
  _`Usuario` has 19 INFERRED edges - model-reasoned connections that need verification._
- **Should `test_expedientes_seguros.py` be split into smaller, more focused modules?**
  _Cohesion score 0.04949874686716792 - nodes in this community are weakly interconnected._
- **Why does `crear_usuario()` connect `crear_usuario` to `test_expedientes_seguros.py`, `tests/conftest.py`, `test_acceso.py`, `_tabla`, `aseguradoras.py`, `sap.py`, `admin.py`, `test_interfaz.py`, `stod`, `modo_envio`, `test_corte_caja.py`, `registro`, `Usuario`, `test_notificaciones.py`?**
  _High betweenness centrality (0.030) - this node is a cross-community bridge._
- **Are the 2 inferred relationships involving `create_app()` (e.g. with `modulos_de_usuario()` and `incluir_en_migracion()`) actually correct?**
  _`create_app()` has 2 INFERRED edges - model-reasoned connections that need verification._
- **Should `test_acceso.py` be split into smaller, more focused modules?**
  _Cohesion score 0.044897959183673466 - nodes in this community are weakly interconnected._
- **Why does `get_logger()` connect `get_logger` to `aseguradoras.py`, `test_logs_ejecuciones.py`, `notificaciones.py`, `admin.py`, `core/cli.py`, `corte_caja/views.py`, `EjecucionEnCurso`, `expedientes_seguros/servicios.py`, `logs.py`, `ejecucion`, `ejecutar_tarea`, `expedientes_seguros/views.py`, `app/__init__.py`, `hub.py`, `registro`, `sesion.py`, `test_migraciones.py`, `auth.py`, `autorizacion.py`, `permisos.py`?**
  _High betweenness centrality (0.025) - this node is a cross-community bridge._