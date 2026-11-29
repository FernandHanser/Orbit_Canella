# Graph Report - AUTOMATE_CANELLA  (2026-11-29)

## Corpus Check
- 109 files · ~141,381 words
- Verdict: corpus is large enough that graph structure adds value.
- Unclassified: 13 file(s) not represented in the graph (top: (none) 4, .css 4, .ini 2)

## Summary
- 1906 nodes · 4286 edges · 112 communities (69 shown, 43 thin omitted)
- Extraction: 96% EXTRACTED · 4% INFERRED · 0% AMBIGUOUS · INFERRED: 188 edges (avg confidence: 0.92)
- Token cost: 0 input · 0 output

## Graph Freshness
- Built from commit: `fe1cbfa9`
- Run `git rev-parse HEAD` and compare to check if the graph is stale.
- Run `graphify update .` after code changes (no API cost).

## Community Hubs (Navigation)
- test_expedientes_seguros.py
- test_acceso.py
- aseguradoras.py
- sap.py
- expedientes_seguros/reglas.py
- test_logs_ejecuciones.py
- Pendiente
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
- re
- test_corte_caja.py
- envio.py
- Usuario
- serve.py
- expedientes_seguros/views.py
- usuario_nuevo
- archivador.py
- app/__init__.py
- notificaciones.py
- hub.py
- tests/conftest.py
- registro
- test_sesion.py
- generar_esquema.py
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
- app_vacia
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
- _tabla
- menu.js
- checklist.js
- inicio.js
- parallax-acceso.js
- actualizar.ps1
- js/inicio.js
- typing
- stod
- cccaddy_remoto.ps1
- modo_envio
- plantillas/actualizar.ps1
- entrar
- test_inicio.py
- smtp.py
- _SmtpFalso
- e2e/conftest.py
- sesion.py
- PaginaLista
- _input

## God Nodes (most connected - your core abstractions)
1. `Usuario` - 62 edges
2. `crear_usuario()` - 60 edges
3. `create_app()` - 37 edges
4. `get_logger()` - 37 edges
5. `ejecutar_tarea()` - 29 edges
6. `registro()` - 28 edges
7. `Modulo` - 26 edges
8. `entrar()` - 26 edges
9. `Notificacion` - 24 edges
10. `ahora_utc()` - 23 edges

## Surprising Connections (you probably didn't know these)
- `main()` --uses--> `Config`  [INFERRED]
  scripts/sqlserver/generar_esquema.py → app/config.py
- `test_carrera_resuelta_por_el_indice_se_reporta_como_en_curso()` --indirect_call--> `ejecuciones()`  [INFERRED]
  tests/test_logs_ejecuciones.py → app/core/admin.py
- `test_si_el_correo_falla_el_cambio_se_guarda_y_el_aviso_queda_pendiente()` --uses--> `Usuario`  [INFERRED]
  tests/test_notificaciones.py → app/core/models.py
- `test_un_modulo_deshabilitado_no_responde_ni_a_quien_lo_tiene_asignado()` --uses--> `Modulo`  [INFERRED]
  tests/test_contrato_modulos.py → app/core/models.py
- `test_el_administrador_del_hub_administra_sus_modulos_y_solo_esos()` --calls--> `PermisoModulo`  [EXTRACTED]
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

## Communities (112 total, 43 thin omitted)

### Community 0 - "test_expedientes_seguros.py"
Cohesion: 0.06
Nodes (26): guardar_modo_envio(), anchos(), datos_formulario(), test_busquedas_que_no_abren_el_visor(), test_correo_eml_404_si_ya_no_hay_archivos(), test_documento_del_checklist_en_archivo_aparte(), test_editor_del_checklist_valida(), test_el_paquete_guarda_el_checklist_como_evidencia() (+18 more)

### Community 1 - "test_acceso.py"
Cohesion: 0.05
Nodes (5): _con_nivel(), test_alcanza_compara_niveles(), test_el_administrador_del_hub_administra_sus_modulos_y_solo_esos(), test_el_ejemplo_muestra_solo_lectura_a_quien_supervisa(), test_quien_supervisa_ve_pero_no_ejecuta()

### Community 2 - "aseguradoras.py"
Cohesion: 0.06
Nodes (31): _campo_nombre(), FormAcceso, _limpiar_espacios(), solo_quien_administra(), aseguradora_editar(), aseguradora_eliminar(), aseguradora_nueva(), aseguradoras() (+23 more)

### Community 3 - "sap.py"
Cohesion: 0.11
Nodes (17): es_dpi(), Anexo, Factura, _fecha(), Llamada, SapNoDisponible, SapSql, _texto() (+9 more)

### Community 4 - "expedientes_seguros/reglas.py"
Cohesion: 0.07
Nodes (27): Adjunto, correo_eml(), correo_invalido(), correo_saliente(), direcciones(), es_factura(), evaluar_checklist(), faltantes() (+19 more)

### Community 5 - "test_logs_ejecuciones.py"
Cohesion: 0.06
Nodes (45): ejecutar_tarea(), _exigir_habilitado(), mantenimiento_al_iniciar(), marcar_interrumpidas(), ModuloDeshabilitado, purgar_sin_cambios(), get_logger(), _ejecucion_con_error() (+37 more)

### Community 6 - "Pendiente"
Cohesion: 0.14
Nodes (7): Pendiente, RepositorioSap, bandeja(), FilaBandeja, test_bandeja_excluye_las_armadas_y_marca_la_antiguedad(), test_bandeja_muestra_todas_las_activas_sin_ventana_de_dias(), pendientes()

### Community 7 - "admin.py"
Cohesion: 0.12
Nodes (20): _aplicar_permisos(), aviso_correo(), aviso_detalle(), avisos(), _contexto_admin(), ejecucion_detalle(), ejecuciones(), logs() (+12 more)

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
Cohesion: 0.10
Nodes (14): _informe_md(), main(), _nombre_archivo(), recorrer(), _ruta(), errores_js(), servidor(), servidor_aparte() (+6 more)

### Community 12 - "core/cli.py"
Cohesion: 0.09
Nodes (24): instalar(), listar_usuarios(), logs_buscar(), modulos_listar(), modulos_sincronizar(), notificaciones_probar(), notificaciones_reintentar(), quitar_superadmin() (+16 more)

### Community 13 - "test_arquitectura.py"
Cohesion: 0.08
Nodes (29): _carpetas_de_modulos(), _id_declarado(), _imports(), _modifica_configuracion_comun(), _nombre(), _resolver(), _tablas(), test_cada_modulo_tiene_sus_pruebas() (+21 more)

### Community 14 - "desplegar"
Cohesion: 0.07
Nodes (29): concurrency, cancel-in-progress, group, name, needs, runs-on, steps, timeout-minutes (+21 more)

### Community 15 - "corte_caja/views.py"
Cohesion: 0.07
Nodes (34): caja_de(), CajaDirectorio, _coincide_nombre(), correos(), dia_inicial(), es_de_la_caja(), estado_de_la_caja(), estado_del_dia() (+26 more)

### Community 16 - "EjecucionEnCurso"
Cohesion: 0.09
Nodes (13): EjecucionEnCurso, _en_curso(), _iniciar(), _rechazar(), ResumenEjecucion, ultimas_ejecuciones(), Ejecucion, crear_ejecucion() (+5 more)

### Community 17 - "visor.js"
Cohesion: 0.19
Nodes (24): actualizarChecklist(), actualizarContador(), alternar(), asignar(), asignarPorAsignar(), avisarCompleto(), cancelarTodo(), cerrarYIr() (+16 more)

### Community 18 - "expedientes_seguros/servicios.py"
Cohesion: 0.09
Nodes (18): aplicar_plantilla(), _ahora(), aseguradora_de(), buscar(), carpeta_paquete(), checklist(), correo_sugerido(), crear_repositorio() (+10 more)

### Community 19 - "corte_caja/reglas.py"
Cohesion: 0.06
Nodes (37): carpeta_destino(), clasificar(), dominio(), Error, _error_de_fecha(), es_adjunto_ignorable(), es_mensaje_automatico(), es_sin_movimiento() (+29 more)

### Community 20 - "logs.py"
Cohesion: 0.09
Nodes (19): ejecucion(), mensaje_de_error(), _serializar(), configurar_logging(), ContextoFilter, establecer_ejecucion(), establecer_usuario(), _hora_local() (+11 more)

### Community 21 - "re"
Cohesion: 0.17
Nodes (6): test_con_bom_para_powershell_5(), test_el_puerto_interno_lo_pone_el_instalador(), test_el_workflow_despliega_solo_si_pasan_las_pruebas(), test_env_del_despliegue_no_lleva_secretos(), test_instala_todos_los_requirements(), _valor()

### Community 22 - "test_corte_caja.py"
Cohesion: 0.18
Nodes (22): Adjunto, _cajas_ejemplo(), correo(), _fila(), procesar(), test_adjuntos_auxiliares_se_archivan_junto_al_corte(), test_cada_empresa_usa_su_plantilla_de_carpetas(), test_configuracion_incompleta_falla_con_mensaje_claro() (+14 more)

### Community 23 - "envio.py"
Cohesion: 0.10
Nodes (14): probar_correo(), ConfigCorreo, correo(), CorreoNoEnviado, Enviador, EnviadorSmtp, _explicar(), _temporal() (+6 more)

### Community 24 - "Usuario"
Cohesion: 0.07
Nodes (9): puede_cambiar_estado(), puede_cambiar_rol(), puede_editar(), cargar_usuario(), Usuario, describir(), _modulos_de(), _nombres_modulos() (+1 more)

### Community 25 - "serve.py"
Cohesion: 0.25
Nodes (4): opciones_servidor(), test_con_proxy_confia_en_su_ip_real_y_https(), test_sin_variables_escucha_solo_en_el_equipo(), test_variables_vacias_usan_los_valores_por_defecto()

### Community 26 - "expedientes_seguros/views.py"
Cohesion: 0.13
Nodes (16): _ahora_utc(), Paquete, adjuntos_de(), checklist_de(), eml(), buscar(), correo(), descargar() (+8 more)

### Community 27 - "usuario_nuevo"
Cohesion: 0.13
Nodes (11): _avisar_resultado(), _niveles_solicitados(), puede_asignar_rol(), _registrar_cambios_permisos(), usuario_editar(), usuario_nuevo(), FormPrerregistro, FormUsuario (+3 more)

### Community 28 - "archivador.py"
Cohesion: 0.19
Nodes (7): Archivador, ArchivoGuardado, _candidatos(), sha256(), _sha256_archivo(), test_archivador_no_duplica_el_mismo_contenido(), test_archivador_no_sale_de_la_raiz()

### Community 29 - "app/__init__.py"
Cohesion: 0.09
Nodes (14): sincronizar_si_hay_esquema(), url_pagina(), nivel_actual(), puede_administrar(), puede_operar(), envoltura(), alcanza(), instalar_cabeceras() (+6 more)

### Community 31 - "notificaciones.py"
Cohesion: 0.10
Nodes (15): acceso(), _bloqueado(), _ip(), _registrar_fallo(), revalidar_sesion(), sincronizar_usuario(), controlar_acceso(), instalar() (+7 more)

### Community 32 - "hub.py"
Cohesion: 0.12
Nodes (13): guardar_orden(), ModuloDisponible, modulos_de_usuario(), Atencion, Cifras, cifras(), inicio(), _inicio_del_dia_utc() (+5 more)

### Community 33 - "tests/conftest.py"
Cohesion: 0.24
Nodes (8): admin(), app(), autorizado(), client(), entrar_como(), _entrar(), sin_permiso(), superadmin()

### Community 34 - "registro"
Cohesion: 0.13
Nodes (7): ContextoEjecucion, cargar_modulos(), DefinicionModulo, _descubrir(), RegistroModulos, tarea_demo(), test_definicion_de_modulo_validada()

### Community 35 - "test_sesion.py"
Cohesion: 0.14
Nodes (9): aislar_peticiones(), test_csrf_activo_en_formularios_y_api(), _mover(), test_api_con_sesion_vencida_responde_401(), test_consultar_estado_no_cuenta_como_actividad(), test_extender_renueva_la_inactividad(), test_formulario_con_sesion_vencida_lleva_al_login_y_no_a_un_400(), test_inactividad_cierra_con_motivo_y_vuelve_a_la_pagina() (+1 more)

### Community 37 - "desplegar"
Cohesion: 0.07
Nodes (29): concurrency, cancel-in-progress, group, name, needs, runs-on, steps, timeout-minutes (+21 more)

### Community 38 - "pathlib"
Cohesion: 0.13
Nodes (9): test_con_bom_para_powershell_5(), test_el_puerto_interno_lo_pone_el_instalador(), test_el_workflow_despliega_solo_si_pasan_las_pruebas(), test_instala_todos_los_requirements(), test_powershell_sin_errores_de_sintaxis(), _valor(), test_database_url_es_obligatoria(), test_proveedor_simulado_solo_en_pruebas() (+1 more)

### Community 39 - "documentos.py"
Cohesion: 0.09
Nodes (17): armar(), concatenar(), contar_paginas(), imagen_pagina(), leer(), PdfInvalido, sha256(), ruta_accesible() (+9 more)

### Community 41 - "emblema-canella.js"
Cohesion: 0.15
Nodes (5): contenedor, iniciar(), animar(), pintar(), TINTE

### Community 42 - "test_admin_usuarios.py"
Cohesion: 0.32
Nodes (7): _abrir_edicion_del_operador(), _elegir_rol(), _opcion(), _rol_en_base(), test_confirmar_si_da_el_rol_de_administrador(), test_guardar_sin_tocar_el_rol_no_pide_confirmacion(), test_marcar_administrador_pide_confirmacion_y_cancelar_no_guarda_nada()

### Community 43 - "crear_usuario"
Cohesion: 0.12
Nodes (16): crear_usuario(), test_admin_no_deshabilita_a_otro_admin(), test_inactivo_en_stod_no_entra(), test_prerregistro_de_inactivo_en_stod_avisa(), test_supervisa_forzado_en_un_modulo_que_no_lo_admite_se_ignora(), test_un_supervisa_que_ya_tenia_no_se_pierde_al_guardar(), test_cli_importa_el_historial_sin_duplicar(), test_directorio_de_tiendas() (+8 more)

### Community 44 - "instalar_pruebas.ps1"
Cohesion: 0.19
Nodes (5): Assert-Salida(), Find-Python(), Get-VersionPython(), Install-Servicio(), Write-Hecho()

### Community 45 - "entrar"
Cohesion: 0.38
Nodes (8): entrar(), test_aviso_de_sesion_por_vencer_y_extender(), test_deshabilitar_un_modulo_pide_confirmacion_y_cancelar_no_cambia_nada(), test_login_correcto_lleva_al_inicio_sin_errores_js(), test_login_incorrecto_avisa_en_espanol_y_no_entra(), test_ojo_muestra_y_oculta_la_contrasena(), test_operador_entra_a_un_modulo_asignado(), test_sin_modulo_asignado_ve_acceso_denegado()

### Community 46 - "test_migraciones.py"
Cohesion: 0.16
Nodes (7): incluir_en_migracion(), _diferencias(), _tablas(), test_downgrade_deshace_todo_y_se_puede_volver_a_aplicar(), test_ignora_tablas_de_modulos_no_cargados(), test_sigue_detectando_tablas_nuevas_de_los_modulos_cargados(), test_upgrade_desde_cero_deja_el_mismo_esquema_que_los_modelos()

### Community 48 - "test_interfaz.py"
Cohesion: 0.09
Nodes (8): saludo_y_fecha(), _ids_en_menu(), _ids_en_pantalla(), test_el_orden_de_las_tarjetas_se_guarda_y_lo_sigue_el_menu(), test_portada_saluda_con_fecha_y_cifras(), test_saludo_y_fecha_en_espanol(), test_tarjeta_muestra_ultima_ejecucion_y_titulo_de_seccion(), test_un_modulo_asignado_despues_aparece_al_final()

### Community 49 - "historial.py"
Cohesion: 0.17
Nodes (15): a_utc(), convertir_procesados(), convertir_rechazados(), CorreoImportado, _empresa(), _fecha_corte(), _grupos(), _identificador() (+7 more)

### Community 50 - "config.py"
Cohesion: 0.26
Nodes (7): _bool(), Config, DevelopmentConfig, _env(), _lista(), ProductionConfig, TestingConfig

### Community 51 - "auth.py"
Cohesion: 0.08
Nodes (14): Identidad, IdentidadNoDisponible, normalizar_usuario(), ProveedorIdentidad, registrar_proveedor(), _cadena_conexion(), conexion_stod(), instalar() (+6 more)

### Community 52 - "buscar_logs"
Cohesion: 0.20
Nodes (5): ArchivoDiarioHandler, buscar_logs(), _leer_inverso(), _nivel_num(), test_cambiar_el_nivel_se_guarda_y_queda_en_el_log()

### Community 54 - "plantillas/instalar_pruebas.ps1"
Cohesion: 0.19
Nodes (5): Assert-Salida(), Find-Python(), Get-VersionPython(), Install-Servicio(), Write-Hecho()

### Community 55 - "registro"
Cohesion: 0.23
Nodes (12): sincronizar_catalogo(), proveedor_identidad(), registro(), _sembrar(), _pedir(), _rutas_de_modulos(), test_hay_modulos_y_rutas_que_revisar(), test_ninguna_ruta_de_un_modulo_responde_sin_sesion() (+4 more)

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
Cohesion: 0.09
Nodes (28): aviso_reintentar(), Notificacion, _admins_con_correo(), Cambio, ejemplo(), enviar(), _mensaje(), mensaje_de_prueba() (+20 more)

### Community 61 - "interaccion.js"
Cohesion: 0.36
Nodes (5): confirmar(), mostrarCargando(), mostrarPantalla(), pedirConfirmacion(), spinner()

### Community 62 - "cccaddy.sh"
Cohesion: 0.36
Nodes (11): _cc_fit(), _cc_rule(), _ccc_cargar(), _ccc_draw(), _ccc_edad(), _ccc_log(), _ccc_login(), _ccc_ps() (+3 more)

### Community 63 - "env.py"
Cohesion: 0.25
Nodes (5): get_engine(), get_engine_url(), get_metadata(), run_migrations_offline(), run_migrations_online()

### Community 65 - "_tabla"
Cohesion: 0.40
Nodes (4): _filas(), _tabla(), test_filtrar_usuarios_por_modulo_y_nivel(), test_la_lista_muestra_el_nivel_de_cada_modulo()

### Community 80 - "js/inicio.js"
Cohesion: 0.31
Nodes (8): anunciar(), aviso, contenedor, guardar(), moverConAnimacion(), ordenarMenu(), sinMovimiento, soltar()

### Community 81 - "typing"
Cohesion: 0.08
Nodes (12): BuzonEws, BuzonNoDisponible, _usar_proxy(), send(), Configuracion, ConfiguracionIncompleta, leer(), _valor() (+4 more)

### Community 82 - "stod"
Cohesion: 0.18
Nodes (12): stod(), test_actualiza_datos_desde_stod(), test_admin_solo_registra_usuarios_aunque_fuerce_el_rol(), test_prerregistro_valida_contra_stod(), test_registrar_exige_nombre_y_apellido(), test_revalidacion_api_responde_401(), test_revalidacion_cierra_sesion_si_se_inactiva_en_stod(), test_revalidacion_con_stod_caido_mantiene_la_sesion() (+4 more)

### Community 84 - "modo_envio"
Cohesion: 0.29
Nodes (5): modo_envio(), ModoEnvio, _modo_envio(), test_el_administrador_cambia_el_modo_de_envio(), test_el_cajero_no_cambia_el_modo_de_envio()

### Community 86 - "entrar"
Cohesion: 0.11
Nodes (19): entrar(), _cliente(), test_admin_asigna_y_retira_acceso(), test_admin_deshabilita_usuario_y_cierra_su_sesion(), test_bloqueo_por_intentos_incluso_sin_usuario_local(), test_bloqueo_vence(), test_catalogo_solo_superadmin(), test_contrasena_incorrecta() (+11 more)

### Community 97 - "test_inicio.py"
Cohesion: 0.57
Nodes (5): _orden(), _orden_menu(), test_arrastrar_una_tarjeta_la_reordena_y_se_guarda(), test_con_el_teclado_tambien_se_ordena(), test_el_menu_sigue_el_orden_aunque_el_html_venga_compacto()

### Community 98 - "smtp.py"
Cohesion: 0.09
Nodes (13): CorreoNoEnviado, Enviador, registrar_enviador(), EnviadorSimulado, EnviadorSmtp, _explicar(), instalar(), _temporal() (+5 more)

### Community 100 - "e2e/conftest.py"
Cohesion: 0.19
Nodes (4): test_los_botones_del_encabezado_no_tapan_el_titulo(), _caja(), _existe(), test_eliminar_una_tienda_pide_confirmacion_y_cancelar_no_borra()

### Community 101 - "sesion.py"
Cohesion: 0.11
Nodes (20): salir(), sesion_estado(), sesion_extender(), respuesta_denegada(), solo_administradores(), envoltura(), es_peticion_api(), inactividad_s() (+12 more)

### Community 107 - "_input"
Cohesion: 0.40
Nodes (4): _input(), test_acceso_foco_en_usuario_al_abrir(), test_acceso_permite_mostrar_la_contrasena(), test_tras_contrasena_incorrecta_el_foco_va_a_la_contrasena()

## Knowledge Gaps
- **43 thin communities (<3 nodes) omitted from report** — run `graphify query` to explore isolated nodes.

## Suggested Questions
_Questions this graph is uniquely positioned to answer:_

- **Why does `Usuario` connect `Usuario` to `hub.py`, `tests/conftest.py`, `test_acceso.py`, `test_expedientes_seguros.py`, `test_logs_ejecuciones.py`, `admin.py`, `test_admin_usuarios.py`, `crear_usuario`, `core/cli.py`, `ServidorQA`, `test_interfaz.py`, `logs.py`, `registro`, `usuario_nuevo`, `test_notificaciones.py`, `notificaciones.py`?**
  _High betweenness centrality (0.064) - this node is a cross-community bridge._
- **Are the 20 inferred relationships involving `Usuario` (e.g. with `_aplicar_permisos()` and `_avisar_resultado()`) actually correct?**
  _`Usuario` has 20 INFERRED edges - model-reasoned connections that need verification._
- **Should `test_expedientes_seguros.py` be split into smaller, more focused modules?**
  _Cohesion score 0.05587808417997097 - nodes in this community are weakly interconnected._
- **Why does `crear_usuario()` connect `crear_usuario` to `test_expedientes_seguros.py`, `tests/conftest.py`, `test_acceso.py`, `test_sesion.py`, `_tabla`, `aseguradoras.py`, `sap.py`, `admin.py`, `test_interfaz.py`, `stod`, `modo_envio`, `entrar`, `registro`, `Usuario`, `test_corte_caja.py`, `test_notificaciones.py`?**
  _High betweenness centrality (0.033) - this node is a cross-community bridge._
- **Are the 2 inferred relationships involving `create_app()` (e.g. with `modulos_de_usuario()` and `incluir_en_migracion()`) actually correct?**
  _`create_app()` has 2 INFERRED edges - model-reasoned connections that need verification._
- **Should `test_acceso.py` be split into smaller, more focused modules?**
  _Cohesion score 0.046464646464646465 - nodes in this community are weakly interconnected._
- **Why does `get_logger()` connect `test_logs_ejecuciones.py` to `hub.py`, `registro`, `aseguradoras.py`, `sesion.py`, `admin.py`, `core/cli.py`, `corte_caja/views.py`, `EjecucionEnCurso`, `expedientes_seguros/servicios.py`, `auth.py`, `logs.py`, `entrar`, `expedientes_seguros/views.py`, `app/__init__.py`, `notificaciones.py`?**
  _High betweenness centrality (0.029) - this node is a cross-community bridge._