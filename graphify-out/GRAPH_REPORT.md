# Graph Report - Orbit_Canella  (2026-12-02)

## Corpus Check
- 122 files · ~160,323 words
- Verdict: corpus is large enough that graph structure adds value.
- Unclassified: 9 file(s) not represented in the graph (top: (none) 4, .ini 2, .example 1)

## Summary
- 2120 nodes · 4799 edges · 128 communities (82 shown, 46 thin omitted)
- Extraction: 96% EXTRACTED · 4% INFERRED · 0% AMBIGUOUS · INFERRED: 208 edges (avg confidence: 0.92)
- Token cost: 0 input · 0 output

## Graph Freshness
- Built from commit: `5862c172`
- Run `git rev-parse HEAD` and compare to check if the graph is stale.
- Run `graphify update .` after code changes (no API cost).

## Community Hubs (Navigation)
- test_expedientes_seguros.py
- test_acceso.py
- aseguradoras.py
- SapNoDisponible
- expedientes_seguros/reglas.py
- test_logs_ejecuciones.py
- notificaciones.py
- admin.py
- expedientes_seguros/configuracion.py
- corte_caja/servicios.py
- 02_esquema.sql
- recorrido.py
- core/cli.py
- test_arquitectura.py
- desplegar
- corte_caja/views.py
- ejecuciones.py
- visor.js
- expedientes_seguros/servicios.py
- corte_caja/reglas.py
- logs.py
- ejecucion
- tests/test_corte_caja.py
- typing
- Usuario
- ejecutar_tarea
- expedientes_seguros/views.py
- tests/test_contrasenas.py
- archivador.py
- app/__init__.py
- auth.py
- insignia_contrasena
- extensions.py
- contrasenas/reglas.py
- registro.py
- test_sesion.py
- sesion.py
- desplegar
- pytest
- pathlib
- emblema-canella.js
- test_admin_usuarios.py
- crear_usuario
- scripts/instalar_pruebas.ps1
- entrar
- test_migraciones.py
- test_interfaz.py
- historial.py
- config.py
- Identidad
- ArchivoDiarioHandler
- preparar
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
- corte_caja/__init__.py
- _tabla
- StodSimulado
- menu.js
- checklist.js
- static/inicio.js
- parallax-acceso.js
- scripts/actualizar.ps1
- consulta.py
- js/inicio.js
- BuzonNoDisponible
- stod
- cccaddy_remoto.ps1
- modo_envio
- plantillas/actualizar.ps1
- entrar
- test_inicio.py
- smtp.py
- _SmtpFalso
- StodPruebas
- autorizacion.py
- PaginaLista
- e2e/conftest.py
- _input
- integraciones/stod.py
- puede_administrar
- tipo_emision
- Pendiente
- re
- identidad.py
- generar_esquema.py
- Flask
- test_servidor.py
- logging
- es_mensaje_automatico
- bloques_de
- test_modulo_sin_configurar_avisa_en_bandeja_y_en_visor
- buzon

## God Nodes (most connected - your core abstractions)
1. `crear_usuario()` - 65 edges
2. `Usuario` - 62 edges
3. `get_logger()` - 38 edges
4. `create_app()` - 37 edges
5. `ejecutar_tarea()` - 29 edges
6. `registro()` - 28 edges
7. `Modulo` - 26 edges
8. `entrar()` - 26 edges
9. `Notificacion` - 24 edges
10. `ahora_utc()` - 23 edges

## Surprising Connections (you probably didn't know these)
- `test_los_scripts_se_sirven_como_javascript_aunque_windows_diga_otra_cosa()` --calls--> `create_app()`  [EXTRACTED]
  tests/test_acceso.py → app/__init__.py
- `main()` --uses--> `Config`  [INFERRED]
  scripts/sqlserver/generar_esquema.py → app/config.py
- `test_carrera_resuelta_por_el_indice_se_reporta_como_en_curso()` --indirect_call--> `ejecuciones()`  [INFERRED]
  tests/test_logs_ejecuciones.py → app/core/admin.py
- `test_si_el_correo_falla_el_cambio_se_guarda_y_el_aviso_queda_pendiente()` --uses--> `Usuario`  [INFERRED]
  tests/test_notificaciones.py → app/core/models.py
- `test_un_modulo_deshabilitado_no_responde_ni_a_quien_lo_tiene_asignado()` --uses--> `Modulo`  [INFERRED]
  tests/test_contrato_modulos.py → app/core/models.py

## Import Cycles
- 2-file cycle: `app/modulos/expedientes_seguros/__init__.py -> app/modulos/expedientes_seguros/aseguradoras.py -> app/modulos/expedientes_seguros/__init__.py`
- 2-file cycle: `app/modulos/expedientes_seguros/__init__.py -> app/modulos/expedientes_seguros/cli.py -> app/modulos/expedientes_seguros/__init__.py`
- 2-file cycle: `app/modulos/corte_caja/__init__.py -> app/modulos/corte_caja/cli.py -> app/modulos/corte_caja/__init__.py`
- 2-file cycle: `app/modulos/corte_caja/__init__.py -> app/modulos/corte_caja/directorio.py -> app/modulos/corte_caja/__init__.py`
- 3-file cycle: `app/modulos/corte_caja/__init__.py -> app/modulos/corte_caja/cli.py -> app/modulos/corte_caja/historial.py -> app/modulos/corte_caja/__init__.py`
- 3-file cycle: `app/modulos/corte_caja/__init__.py -> app/modulos/corte_caja/cli.py -> app/modulos/corte_caja/views.py -> app/modulos/corte_caja/__init__.py`
- 3-file cycle: `app/modulos/corte_caja/__init__.py -> app/modulos/corte_caja/directorio.py -> app/modulos/corte_caja/views.py -> app/modulos/corte_caja/__init__.py`
- 3-file cycle: `app/modulos/expedientes_seguros/__init__.py -> app/modulos/expedientes_seguros/aseguradoras.py -> app/modulos/expedientes_seguros/servicios.py -> app/modulos/expedientes_seguros/__init__.py`
- 3-file cycle: `app/modulos/expedientes_seguros/__init__.py -> app/modulos/expedientes_seguros/aseguradoras.py -> app/modulos/expedientes_seguros/views.py -> app/modulos/expedientes_seguros/__init__.py`
- 3-file cycle: `app/modulos/expedientes_seguros/__init__.py -> app/modulos/expedientes_seguros/cli.py -> app/modulos/expedientes_seguros/views.py -> app/modulos/expedientes_seguros/__init__.py`
- 4-file cycle: `app/modulos/expedientes_seguros/__init__.py -> app/modulos/expedientes_seguros/aseguradoras.py -> app/modulos/expedientes_seguros/views.py -> app/modulos/expedientes_seguros/servicios.py -> app/modulos/expedientes_seguros/__init__.py`
- 4-file cycle: `app/modulos/expedientes_seguros/__init__.py -> app/modulos/expedientes_seguros/cli.py -> app/modulos/expedientes_seguros/views.py -> app/modulos/expedientes_seguros/servicios.py -> app/modulos/expedientes_seguros/__init__.py`

## Communities (128 total, 46 thin omitted)

### Community 0 - "test_expedientes_seguros.py"
Cohesion: 0.05
Nodes (44): Anexo, Factura, Llamada, _texto(), guardar_modo_envio(), anchos(), cajero(), ceiba_con_checklist() (+36 more)

### Community 1 - "test_acceso.py"
Cohesion: 0.05
Nodes (5): _con_nivel(), test_el_administrador_del_hub_administra_sus_modulos_y_solo_esos(), test_el_ejemplo_muestra_solo_lectura_a_quien_supervisa(), test_los_scripts_se_sirven_como_javascript_aunque_windows_diga_otra_cosa(), test_quien_supervisa_ve_pero_no_ejecuta()

### Community 2 - "aseguradoras.py"
Cohesion: 0.08
Nodes (27): _campo_nombre(), _limpiar_espacios(), solo_quien_administra(), aseguradora_editar(), aseguradora_eliminar(), aseguradora_nueva(), aseguradoras(), checklist() (+19 more)

### Community 3 - "SapNoDisponible"
Cohesion: 0.18
Nodes (4): _fecha(), SapNoDisponible, SapSql, SapFalso

### Community 4 - "expedientes_seguros/reglas.py"
Cohesion: 0.06
Nodes (25): Adjunto, aplicar_plantilla(), correo_eml(), correo_invalido(), correo_saliente(), direcciones(), es_factura(), evaluar_checklist() (+17 more)

### Community 5 - "test_logs_ejecuciones.py"
Cohesion: 0.10
Nodes (28): _ejecucion_con_error(), _ejecucion_en_curso(), _eventos(), _registrar(), test_accesos_denegados_quedan_registrados(), test_accesos_http_no_llenan_el_log_central(), test_campos_minimos_de_cada_registro(), test_cli_tareas_interrumpidas() (+20 more)

### Community 6 - "notificaciones.py"
Cohesion: 0.16
Nodes (10): describir(), despachar(), tarea(), ejemplo(), _enviar_ids(), _mensaje(), mensaje_de_prueba(), _modulos_de() (+2 more)

### Community 7 - "admin.py"
Cohesion: 0.08
Nodes (33): _aplicar_permisos(), _avisar_resultado(), aviso_correo(), aviso_detalle(), avisos(), _contexto_admin(), ejecucion_detalle(), ejecuciones() (+25 more)

### Community 8 - "expedientes_seguros/configuracion.py"
Cohesion: 0.15
Nodes (11): ceco_por_defecto(), ConfigSap, ConfiguracionIncompleta, _identificador(), retencion_dias(), sap(), servidor_anexos(), _valor() (+3 more)

### Community 9 - "corte_caja/servicios.py"
Cohesion: 0.12
Nodes (5): Buzon, BuzonEws, Correo, html_rechazo(), _Procesador

### Community 10 - "02_esquema.sql"
Cohesion: 0.10
Nodes (34): alembic_version, CORTE_CAJA_ARCHIVOS, CORTE_CAJA_CORREOS, CORTE_CAJA_EMPRESAS, EXPEDIENTES_SEGUROS_ASEGURADORAS, EXPEDIENTES_SEGUROS_CODIGOS, EXPEDIENTES_SEGUROS_DOCUMENTOS, EXPEDIENTES_SEGUROS_PAQUETES (+26 more)

### Community 11 - "recorrido.py"
Cohesion: 0.11
Nodes (13): _informe_md(), main(), _nombre_archivo(), recorrer(), _ruta(), errores_js(), servidor(), servidor_aparte() (+5 more)

### Community 12 - "core/cli.py"
Cohesion: 0.08
Nodes (23): instalar(), listar_usuarios(), logs_buscar(), modulos_listar(), modulos_sincronizar(), notificaciones_probar(), notificaciones_reintentar(), quitar_superadmin() (+15 more)

### Community 13 - "test_arquitectura.py"
Cohesion: 0.08
Nodes (29): _carpetas_de_modulos(), _id_declarado(), _imports(), _modifica_configuracion_comun(), _nombre(), _resolver(), _tablas(), test_cada_modulo_tiene_sus_pruebas() (+21 more)

### Community 14 - "desplegar"
Cohesion: 0.07
Nodes (29): concurrency, cancel-in-progress, group, name, needs, runs-on, steps, timeout-minutes (+21 more)

### Community 15 - "corte_caja/views.py"
Cohesion: 0.07
Nodes (36): caja_de(), CajaDirectorio, _coincide_nombre(), correos(), dia_inicial(), es_de_la_caja(), estado_de_la_caja(), estado_del_dia() (+28 more)

### Community 16 - "ejecuciones.py"
Cohesion: 0.08
Nodes (16): ContextoEjecucion, EjecucionEnCurso, _en_curso(), _exigir_habilitado(), _iniciar(), marcar_interrumpidas(), _rechazar(), ResumenEjecucion (+8 more)

### Community 17 - "visor.js"
Cohesion: 0.19
Nodes (24): actualizarChecklist(), actualizarContador(), alternar(), asignar(), asignarPorAsignar(), avisarCompleto(), cancelarTodo(), cerrarYIr() (+16 more)

### Community 18 - "expedientes_seguros/servicios.py"
Cohesion: 0.10
Nodes (21): correo(), Paquete, adjuntos_de(), _ahora(), armar_paquete(), aseguradora_de(), carpeta_paquete(), checklist() (+13 more)

### Community 19 - "corte_caja/reglas.py"
Cohesion: 0.07
Nodes (32): carpeta_destino(), Clasificacion, clasificar(), Empresa, Error, _error_de_fecha(), es_adjunto_ignorable(), es_sin_movimiento() (+24 more)

### Community 20 - "logs.py"
Cohesion: 0.12
Nodes (15): configurar_logging(), ContextoFilter, establecer_ejecucion(), establecer_usuario(), _hora_local(), JsonFormatter, _modulo_desde_registro(), restablecer_ejecucion() (+7 more)

### Community 21 - "ejecucion"
Cohesion: 0.20
Nodes (6): ejecucion(), mensaje_de_error(), test_ejecucion_fallida_revierte_los_cambios_de_la_tarea(), test_error_muestra_mensaje_sin_tipo_de_excepcion(), test_tarea_puede_terminar_sin_cambios(), test_tarea_que_termina_despues_de_marcada_registra_su_resultado_real()

### Community 22 - "tests/test_corte_caja.py"
Cohesion: 0.14
Nodes (27): Adjunto, _cajas_ejemplo(), correo(), _fila(), procesar(), test_adjuntos_auxiliares_se_archivan_junto_al_corte(), test_adjuntos_auxiliares_se_guardan_si_hay_uno_con_formato(), test_cada_empresa_usa_su_plantilla_de_carpetas() (+19 more)

### Community 23 - "typing"
Cohesion: 0.09
Nodes (10): probar_correo(), ConfigCorreo, CorreoNoEnviado, Enviador, EnviadorSmtp, _explicar(), _temporal(), _config_correo() (+2 more)

### Community 24 - "Usuario"
Cohesion: 0.09
Nodes (5): puede_cambiar_estado(), puede_editar(), Usuario, _sembrar(), test_iniciales_y_color_estable()

### Community 25 - "ejecutar_tarea"
Cohesion: 0.12
Nodes (12): ejecutar_tarea(), ModuloDeshabilitado, TareaNoEncontrada, _ejecucion_sin_cambios(), test_carrera_resuelta_por_el_indice_se_reporta_como_en_curso(), verificacion_que_llega_tarde(), test_cli_tareas_purgar(), test_lista_de_ejecuciones_oculta_sin_cambios_por_defecto() (+4 more)

### Community 26 - "expedientes_seguros/views.py"
Cohesion: 0.16
Nodes (15): buscar(), crear_repositorio(), ruta_anexo(), buscar(), _cargar(), correo(), descargar(), _disposicion() (+7 more)

### Community 27 - "tests/test_contrasenas.py"
Cohesion: 0.08
Nodes (32): Solicitud, contar_consultas(), config_stod(), _detallada(), _eventos(), _filas(), _guardar(), _pantalla() (+24 more)

### Community 28 - "archivador.py"
Cohesion: 0.19
Nodes (7): Archivador, ArchivoGuardado, _candidatos(), sha256(), _sha256_archivo(), test_archivador_no_duplica_el_mismo_contenido(), test_archivador_no_sale_de_la_raiz()

### Community 29 - "app/__init__.py"
Cohesion: 0.08
Nodes (11): sincronizar_catalogo(), sincronizar_si_hay_esquema(), mantenimiento_al_iniciar(), url_pagina(), create_app(), _instalar_plantillas(), aislar_peticiones(), app() (+3 more)

### Community 30 - "auth.py"
Cohesion: 0.16
Nodes (10): acceso(), _bloqueado(), cargar_usuario(), _ip(), _registrar_fallo(), sincronizar_usuario(), FormAcceso, ahora_utc() (+2 more)

### Community 31 - "insignia_contrasena"
Cohesion: 0.09
Nodes (24): estado(), estado_propuesta(), exigir_forma_de_pago(), insignia_contrasena(), json_cargar(), nivel(), nivel_alerta(), numero_contrasena() (+16 more)

### Community 32 - "extensions.py"
Cohesion: 0.07
Nodes (15): guardar_orden(), ModuloDisponible, modulos_de_usuario(), Atencion, Cifras, cifras(), inicio(), _inicio_del_dia_utc() (+7 more)

### Community 33 - "contrasenas/reglas.py"
Cohesion: 0.09
Nodes (19): a_hora_local(), condiciones_manuales(), contar_correos(), _correo(), correos_distintos(), _fecha(), fecha_legible(), hoy_guatemala() (+11 more)

### Community 34 - "registro.py"
Cohesion: 0.18
Nodes (5): cargar_modulos(), DefinicionModulo, _descubrir(), RegistroModulos, test_definicion_de_modulo_validada()

### Community 35 - "test_sesion.py"
Cohesion: 0.24
Nodes (6): _mover(), test_api_con_sesion_vencida_responde_401(), test_consultar_estado_no_cuenta_como_actividad(), test_extender_renueva_la_inactividad(), test_inactividad_cierra_con_motivo_y_vuelve_a_la_pagina(), test_la_actividad_renueva_y_la_jornada_no()

### Community 36 - "sesion.py"
Cohesion: 0.18
Nodes (8): salir(), sesion_estado(), sesion_extender(), inactividad_s(), iniciar(), maxima_s(), restante(), verificar()

### Community 37 - "desplegar"
Cohesion: 0.07
Nodes (29): concurrency, cancel-in-progress, group, name, needs, runs-on, steps, timeout-minutes (+21 more)

### Community 38 - "pytest"
Cohesion: 0.12
Nodes (10): test_con_bom_para_powershell_5(), test_el_puerto_interno_lo_pone_el_instalador(), test_el_workflow_despliega_solo_si_pasan_las_pruebas(), test_instala_todos_los_requirements(), test_powershell_sin_errores_de_sintaxis(), _valor(), test_database_url_es_obligatoria(), test_proveedor_simulado_solo_en_pruebas() (+2 more)

### Community 39 - "pathlib"
Cohesion: 0.08
Nodes (17): armar(), concatenar(), contar_paginas(), imagen_pagina(), leer(), PdfInvalido, sha256(), mapa_paginas() (+9 more)

### Community 41 - "emblema-canella.js"
Cohesion: 0.15
Nodes (5): contenedor, iniciar(), animar(), pintar(), TINTE

### Community 42 - "test_admin_usuarios.py"
Cohesion: 0.32
Nodes (7): _abrir_edicion_del_operador(), _elegir_rol(), _opcion(), _rol_en_base(), test_confirmar_si_da_el_rol_de_administrador(), test_guardar_sin_tocar_el_rol_no_pide_confirmacion(), test_marcar_administrador_pide_confirmacion_y_cancelar_no_guarda_nada()

### Community 43 - "crear_usuario"
Cohesion: 0.09
Nodes (23): admin(), autorizado(), client(), crear_usuario(), entrar_como(), _entrar(), sin_permiso(), superadmin() (+15 more)

### Community 44 - "scripts/instalar_pruebas.ps1"
Cohesion: 0.19
Nodes (5): Assert-Salida(), Find-Python(), Get-VersionPython(), Install-Servicio(), Write-Hecho()

### Community 45 - "entrar"
Cohesion: 0.26
Nodes (9): entrar(), test_los_botones_del_encabezado_no_tapan_el_titulo(), test_aviso_de_sesion_por_vencer_y_extender(), test_deshabilitar_un_modulo_pide_confirmacion_y_cancelar_no_cambia_nada(), test_login_correcto_lleva_al_inicio_sin_errores_js(), test_login_incorrecto_avisa_en_espanol_y_no_entra(), test_ojo_muestra_y_oculta_la_contrasena(), test_operador_entra_a_un_modulo_asignado() (+1 more)

### Community 46 - "test_migraciones.py"
Cohesion: 0.16
Nodes (7): incluir_en_migracion(), _diferencias(), _tablas(), test_downgrade_deshace_todo_y_se_puede_volver_a_aplicar(), test_ignora_tablas_de_modulos_no_cargados(), test_sigue_detectando_tablas_nuevas_de_los_modulos_cargados(), test_upgrade_desde_cero_deja_el_mismo_esquema_que_los_modelos()

### Community 48 - "test_interfaz.py"
Cohesion: 0.09
Nodes (8): saludo_y_fecha(), _ids_en_menu(), _ids_en_pantalla(), test_el_orden_de_las_tarjetas_se_guarda_y_lo_sigue_el_menu(), test_portada_saluda_con_fecha_y_cifras(), test_saludo_y_fecha_en_espanol(), test_tarjeta_muestra_ultima_ejecucion_y_titulo_de_seccion(), test_un_modulo_asignado_despues_aparece_al_final()

### Community 49 - "historial.py"
Cohesion: 0.21
Nodes (12): a_utc(), convertir_procesados(), convertir_rechazados(), CorreoImportado, _empresa(), _fecha_corte(), _grupos(), _identificador() (+4 more)

### Community 50 - "config.py"
Cohesion: 0.27
Nodes (7): _bool(), Config, DevelopmentConfig, _env(), _lista(), ProductionConfig, TestingConfig

### Community 51 - "Identidad"
Cohesion: 0.18
Nodes (5): Identidad, normalizar_usuario(), ProveedorSimulado, ProveedorStod, test_nombre_visible()

### Community 53 - "preparar"
Cohesion: 0.19
Nodes (10): aviso_reintentar(), _admins_con_correo(), Cambio, enviar(), preparar(), reintentar(), test_consola_reintentar_y_probar(), test_tras_varios_intentos_queda_fallida() (+2 more)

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

### Community 60 - "test_notificaciones.py"
Cohesion: 0.16
Nodes (14): Notificacion, _cuerpo(), test_asignar_quitar_y_cambiar_nivel_van_en_un_solo_aviso(), test_cambiar_solo_el_nombre_no_avisa(), test_deshabilitar_y_volver_a_habilitar(), test_en_segundo_plano_el_aviso_sale_sin_hacer_esperar(), test_hacerlo_administrador_del_hub_avisa(), test_la_pantalla_de_avisos_lista_filtra_y_muestra_el_detalle() (+6 more)

### Community 61 - "interaccion.js"
Cohesion: 0.36
Nodes (5): confirmar(), mostrarCargando(), mostrarPantalla(), pedirConfirmacion(), spinner()

### Community 62 - "cccaddy.sh"
Cohesion: 0.36
Nodes (11): _cc_fit(), _cc_rule(), _ccc_cargar(), _ccc_draw(), _ccc_edad(), _ccc_log(), _ccc_login(), _ccc_ps() (+3 more)

### Community 63 - "env.py"
Cohesion: 0.25
Nodes (5): get_engine(), get_engine_url(), get_metadata(), run_migrations_offline(), run_migrations_online()

### Community 64 - "corte_caja/__init__.py"
Cohesion: 0.18
Nodes (8): Configuracion, ConfiguracionIncompleta, leer(), _valor(), crear_archivador(), crear_buzon(), empresas_activas(), procesar()

### Community 65 - "_tabla"
Cohesion: 0.40
Nodes (4): _filas(), _tabla(), test_filtrar_usuarios_por_modulo_y_nivel(), test_la_lista_muestra_el_nivel_de_cada_modulo()

### Community 66 - "StodSimulado"
Cohesion: 0.12
Nodes (17): Gerentes, gerentes_de(), _SinStod, FuenteStod, StodNoDisponible, _generada(), _solicitud(), StodSimulado (+9 more)

### Community 72 - "consulta.py"
Cohesion: 0.12
Nodes (12): ConfiguracionIncompleta, ConfiguracionStod, leer(), _valor(), _entero(), pantalla(), Pantalla, fuente_stod() (+4 more)

### Community 80 - "js/inicio.js"
Cohesion: 0.31
Nodes (8): anunciar(), aviso, contenedor, guardar(), moverConAnimacion(), ordenarMenu(), sinMovimiento, soltar()

### Community 81 - "BuzonNoDisponible"
Cohesion: 0.29
Nodes (3): BuzonNoDisponible, _usar_proxy(), send()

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
Cohesion: 0.11
Nodes (11): CorreoNoEnviado, Enviador, enviador(), registrar_enviador(), EnviadorSimulado, EnviadorSmtp, _explicar(), instalar() (+3 more)

### Community 100 - "StodPruebas"
Cohesion: 0.12
Nodes (9): _serializar(), StodPruebas, _ConexionFalsa, _CursorFalso, test_autorizadores_de_una_empresa(), test_gerente_vigente_por_lotes_de_500(), test_ids_vacios_o_invalidos_no_consultan_stod(), test_si_stod_no_responde_el_error_es_claro_y_sin_datos_tecnicos() (+1 more)

### Community 101 - "autorizacion.py"
Cohesion: 0.16
Nodes (17): revalidar_sesion(), controlar_acceso(), instalar(), respuesta_denegada(), respuesta_modulo_no_disponible(), respuesta_no_autenticado(), solo_administradores(), envoltura() (+9 more)

### Community 105 - "e2e/conftest.py"
Cohesion: 0.17
Nodes (5): _sembrar(), test_filtrar_abrir_un_detalle_y_volver_con_los_filtros(), _caja(), _existe(), test_eliminar_una_tienda_pide_confirmacion_y_cancelar_no_borra()

### Community 107 - "_input"
Cohesion: 0.40
Nodes (4): _input(), test_acceso_foco_en_usuario_al_abrir(), test_acceso_permite_mostrar_la_contrasena(), test_tras_contrasena_incorrecta_el_foco_va_a_la_contrasena()

### Community 109 - "integraciones/stod.py"
Cohesion: 0.18
Nodes (7): IdentidadNoDisponible, _cadena_conexion(), conexion_stod(), instalar(), StodNoDisponible, verificar_hash_membership(), test_verificacion_hash_membership()

### Community 112 - "puede_administrar"
Cohesion: 0.21
Nodes (8): nivel_actual(), puede_administrar(), puede_operar(), envoltura(), alcanza(), test_alcanza_compara_niveles(), test_fuera_de_un_modulo_no_se_puede_operar_ni_administrar(), test_solo_quien_administra()

### Community 113 - "tipo_emision"
Cohesion: 0.20
Nodes (14): tipo_emision(), _propuesta_emision(), test_automatica_solo_con_todos_los_numeros_comprobados(), test_con_alertas_la_emision_es_manual(), test_con_el_modulo_entra_con_cualquier_nivel(), test_emision_segun_condicion_de_pago_de_sap(), test_factura_de_entrega_anterior_no_se_exige(), test_gerente_que_no_salio_del_panel_queda_manual() (+6 more)

### Community 116 - "Pendiente"
Cohesion: 0.14
Nodes (7): Pendiente, RepositorioSap, bandeja(), FilaBandeja, test_bandeja_excluye_las_armadas_y_marca_la_antiguedad(), test_bandeja_muestra_todas_las_activas_sin_ventana_de_dias(), pendientes()

### Community 117 - "re"
Cohesion: 0.21
Nodes (5): test_el_puerto_interno_lo_pone_el_instalador(), test_el_workflow_despliega_solo_si_pasan_las_pruebas(), test_env_del_despliegue_no_lleva_secretos(), test_instala_todos_los_requirements(), _valor()

### Community 121 - "test_servidor.py"
Cohesion: 0.36
Nodes (4): opciones_servidor(), test_con_proxy_confia_en_su_ip_real_y_https(), test_sin_variables_escucha_solo_en_el_equipo(), test_variables_vacias_usan_los_valores_por_defecto()

### Community 123 - "es_mensaje_automatico"
Cohesion: 0.40
Nodes (4): dominio(), es_mensaje_automatico(), remitente_permitido(), test_mensajes_automaticos_y_remitentes()

### Community 124 - "bloques_de"
Cohesion: 0.40
Nodes (3): es_dpi(), bloques_de(), test_es_dpi_por_el_nombre_del_anexo()

## Knowledge Gaps
- **46 thin communities (<3 nodes) omitted from report** — run `graphify query` to explore isolated nodes.

## Suggested Questions
_Questions this graph is uniquely positioned to answer:_

- **Why does `Usuario` connect `Usuario` to `extensions.py`, `test_acceso.py`, `test_expedientes_seguros.py`, `test_logs_ejecuciones.py`, `notificaciones.py`, `admin.py`, `test_admin_usuarios.py`, `crear_usuario`, `core/cli.py`, `test_interfaz.py`, `preparar`, `ejecucion`, `test_notificaciones.py`, `app/__init__.py`, `auth.py`?**
  _High betweenness centrality (0.065) - this node is a cross-community bridge._
- **Are the 18 inferred relationships involving `Usuario` (e.g. with `_aplicar_permisos()` and `_avisar_resultado()`) actually correct?**
  _`Usuario` has 18 INFERRED edges - model-reasoned connections that need verification._
- **Should `test_expedientes_seguros.py` be split into smaller, more focused modules?**
  _Cohesion score 0.04647983595352016 - nodes in this community are weakly interconnected._
- **Why does `crear_usuario()` connect `crear_usuario` to `test_expedientes_seguros.py`, `test_acceso.py`, `_tabla`, `aseguradoras.py`, `admin.py`, `corte_caja/views.py`, `test_interfaz.py`, `tipo_emision`, `stod`, `modo_envio`, `entrar`, `registro`, `Usuario`, `tests/test_corte_caja.py`, `tests/test_contrasenas.py`, `test_notificaciones.py`, `app/__init__.py`?**
  _High betweenness centrality (0.047) - this node is a cross-community bridge._
- **Are the 2 inferred relationships involving `create_app()` (e.g. with `modulos_de_usuario()` and `incluir_en_migracion()`) actually correct?**
  _`create_app()` has 2 INFERRED edges - model-reasoned connections that need verification._
- **Should `test_acceso.py` be split into smaller, more focused modules?**
  _Cohesion score 0.046464646464646465 - nodes in this community are weakly interconnected._
- **Why does `ejecutar_tarea()` connect `ejecutar_tarea` to `StodPruebas`, `test_logs_ejecuciones.py`, `core/cli.py`, `ejecuciones.py`, `test_interfaz.py`, `ejecucion`, `tests/test_corte_caja.py`, `registro`?**
  _High betweenness centrality (0.020) - this node is a cross-community bridge._