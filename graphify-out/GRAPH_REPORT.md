# Graph Report - AUTOMATE_CANELLA  (2026-12-02)

## Corpus Check
- 111 files · ~150,793 words
- Verdict: corpus is large enough that graph structure adds value.
- Unclassified: 13 file(s) not represented in the graph (top: (none) 4, .css 4, .ini 2)

## Summary
- 1972 nodes · 4483 edges · 121 communities (72 shown, 49 thin omitted)
- Extraction: 95% EXTRACTED · 5% INFERRED · 0% AMBIGUOUS · INFERRED: 220 edges (avg confidence: 0.92)
- Token cost: 0 input · 0 output

## Graph Freshness
- Built from commit: `d3eff3cf`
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
- recorrido.py
- core/cli.py
- test_arquitectura.py
- desplegar
- corte_caja/views.py
- ejecuciones.py
- visor.js
- expedientes_seguros/servicios.py
- corte_caja/reglas.py
- configurar_logging
- re
- test_corte_caja.py
- envio.py
- Usuario
- serve.py
- expedientes_seguros/views.py
- despachar
- archivador.py
- create_app
- app/__init__.py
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
- Paquete
- app_vacia
- plantillas/instalar_pruebas.ps1
- evaluar_checklist
- sesion.js
- correos.js
- BuzonFalso
- SmtpFalso
- test_notificaciones.py
- interaccion.js
- cccaddy.sh
- env.py
- _tabla
- preparar
- menu.js
- checklist.js
- inicio.js
- parallax-acceso.js
- actualizar.ps1
- Llamada
- js/inicio.js
- typing
- stod
- cccaddy_remoto.ps1
- plantillas/actualizar.ps1
- correo.py
- test_inicio.py
- smtp.py
- _SmtpFalso
- e2e/conftest.py
- autorizacion.py
- puede_administrar
- bandeja
- firma.js
- e2e/test_corte_caja.py
- mensaje_de_prueba
- corte_caja/models.py
- SapFalso

## God Nodes (most connected - your core abstractions)
1. `crear_usuario()` - 65 edges
2. `Usuario` - 62 edges
3. `Paquete` - 41 edges
4. `create_app()` - 37 edges
5. `get_logger()` - 37 edges
6. `ejecutar_tarea()` - 29 edges
7. `registro()` - 28 edges
8. `datos_formulario()` - 27 edges
9. `Modulo` - 26 edges
10. `entrar()` - 26 edges

## Surprising Connections (you probably didn't know these)
- `test_documento_del_checklist_en_archivo_aparte()` --uses--> `Documento`  [INFERRED]
  tests/test_expedientes_seguros.py → app/modulos/expedientes_seguros/models.py
- `test_si_falla_un_archivo_aparte_no_queda_nada_a_medias()` --uses--> `Documento`  [INFERRED]
  tests/test_expedientes_seguros.py → app/modulos/expedientes_seguros/models.py
- `entorno()` --uses--> `Parametro`  [INFERRED]
  tests/test_expedientes_seguros.py → app/modulos/expedientes_seguros/models.py
- `test_si_falla_un_archivo_aparte_no_queda_nada_a_medias()` --uses--> `Paquete`  [INFERRED]
  tests/test_expedientes_seguros.py → app/modulos/expedientes_seguros/models.py
- `verificacion_que_llega_tarde()` --calls--> `original()`  [INFERRED]
  tests/test_logs_ejecuciones.py → app/modulos/expedientes_seguros/servicios.py

## Import Cycles
- 2-file cycle: `app/modulos/corte_caja/__init__.py -> app/modulos/corte_caja/cli.py -> app/modulos/corte_caja/__init__.py`
- 2-file cycle: `app/modulos/corte_caja/__init__.py -> app/modulos/corte_caja/directorio.py -> app/modulos/corte_caja/__init__.py`
- 2-file cycle: `app/modulos/expedientes_seguros/__init__.py -> app/modulos/expedientes_seguros/firmas.py -> app/modulos/expedientes_seguros/__init__.py`
- 2-file cycle: `app/modulos/expedientes_seguros/__init__.py -> app/modulos/expedientes_seguros/aseguradoras.py -> app/modulos/expedientes_seguros/__init__.py`
- 2-file cycle: `app/modulos/expedientes_seguros/__init__.py -> app/modulos/expedientes_seguros/cli.py -> app/modulos/expedientes_seguros/__init__.py`
- 3-file cycle: `app/modulos/corte_caja/__init__.py -> app/modulos/corte_caja/cli.py -> app/modulos/corte_caja/historial.py -> app/modulos/corte_caja/__init__.py`
- 3-file cycle: `app/modulos/corte_caja/__init__.py -> app/modulos/corte_caja/cli.py -> app/modulos/corte_caja/views.py -> app/modulos/corte_caja/__init__.py`
- 3-file cycle: `app/modulos/corte_caja/__init__.py -> app/modulos/corte_caja/directorio.py -> app/modulos/corte_caja/views.py -> app/modulos/corte_caja/__init__.py`
- 3-file cycle: `app/modulos/expedientes_seguros/__init__.py -> app/modulos/expedientes_seguros/firmas.py -> app/modulos/expedientes_seguros/servicios.py -> app/modulos/expedientes_seguros/__init__.py`
- 3-file cycle: `app/modulos/expedientes_seguros/__init__.py -> app/modulos/expedientes_seguros/firmas.py -> app/modulos/expedientes_seguros/views.py -> app/modulos/expedientes_seguros/__init__.py`
- 3-file cycle: `app/modulos/expedientes_seguros/__init__.py -> app/modulos/expedientes_seguros/aseguradoras.py -> app/modulos/expedientes_seguros/servicios.py -> app/modulos/expedientes_seguros/__init__.py`
- 3-file cycle: `app/modulos/expedientes_seguros/__init__.py -> app/modulos/expedientes_seguros/aseguradoras.py -> app/modulos/expedientes_seguros/views.py -> app/modulos/expedientes_seguros/__init__.py`
- 3-file cycle: `app/modulos/expedientes_seguros/__init__.py -> app/modulos/expedientes_seguros/cli.py -> app/modulos/expedientes_seguros/views.py -> app/modulos/expedientes_seguros/__init__.py`
- 4-file cycle: `app/modulos/expedientes_seguros/__init__.py -> app/modulos/expedientes_seguros/firmas.py -> app/modulos/expedientes_seguros/views.py -> app/modulos/expedientes_seguros/servicios.py -> app/modulos/expedientes_seguros/__init__.py`
- 4-file cycle: `app/modulos/expedientes_seguros/__init__.py -> app/modulos/expedientes_seguros/aseguradoras.py -> app/modulos/expedientes_seguros/views.py -> app/modulos/expedientes_seguros/servicios.py -> app/modulos/expedientes_seguros/__init__.py`
- 4-file cycle: `app/modulos/expedientes_seguros/__init__.py -> app/modulos/expedientes_seguros/cli.py -> app/modulos/expedientes_seguros/views.py -> app/modulos/expedientes_seguros/servicios.py -> app/modulos/expedientes_seguros/__init__.py`

## Communities (121 total, 49 thin omitted)

### Community 0 - "test_expedientes_seguros.py"
Cohesion: 0.05
Nodes (28): Aseguradora, CodigoAseguradora, Documento, contar_consultas(), cajero(), ceiba_con_checklist(), _datos_firma(), EnviadorFalso (+20 more)

### Community 1 - "test_acceso.py"
Cohesion: 0.04
Nodes (15): _cliente(), _con_nivel(), _input(), test_acceso_foco_en_usuario_al_abrir(), test_acceso_permite_mostrar_la_contrasena(), test_admin_asigna_y_retira_acceso(), test_admin_deshabilita_usuario_y_cierra_su_sesion(), test_alcanza_compara_niveles() (+7 more)

### Community 2 - "aseguradoras.py"
Cohesion: 0.06
Nodes (34): _campo_nombre(), _limpiar_espacios(), solo_quien_administra(), caja_editar(), caja_eliminar(), caja_nueva(), cajas(), _datos() (+26 more)

### Community 3 - "sap.py"
Cohesion: 0.23
Nodes (4): _fecha(), SapNoDisponible, SapSql, _texto()

### Community 4 - "expedientes_seguros/reglas.py"
Cohesion: 0.07
Nodes (28): Adjunto, aplicar_plantilla(), correo_eml(), correo_saliente(), cuerpo_html(), DatosFirma, _enlace_telefono(), es_dpi() (+20 more)

### Community 5 - "test_logs_ejecuciones.py"
Cohesion: 0.06
Nodes (45): ejecutar_tarea(), mantenimiento_al_iniciar(), marcar_interrumpidas(), ModuloDeshabilitado, PaginaLista, _ejecucion_con_error(), _ejecucion_en_curso(), _ejecucion_sin_cambios() (+37 more)

### Community 6 - "Pendiente"
Cohesion: 0.22
Nodes (3): Pendiente, RepositorioSap, pendientes()

### Community 7 - "admin.py"
Cohesion: 0.06
Nodes (36): _aplicar_permisos(), _avisar_resultado(), aviso_correo(), aviso_detalle(), aviso_reintentar(), avisos(), _contexto_admin(), ejecucion_detalle() (+28 more)

### Community 8 - "expedientes_seguros/configuracion.py"
Cohesion: 0.13
Nodes (13): ceco_por_defecto(), ConfigSap, ConfiguracionIncompleta, correo(), _identificador(), retencion_dias(), sap(), servidor_anexos() (+5 more)

### Community 9 - "Correo"
Cohesion: 0.19
Nodes (6): Buzon, Correo, Archivo, Clasificacion, html_rechazo(), _Procesador

### Community 10 - "02_esquema.sql"
Cohesion: 0.10
Nodes (34): alembic_version, CORTE_CAJA_ARCHIVOS, CORTE_CAJA_CORREOS, CORTE_CAJA_EMPRESAS, EXPEDIENTES_SEGUROS_ASEGURADORAS, EXPEDIENTES_SEGUROS_CODIGOS, EXPEDIENTES_SEGUROS_DOCUMENTOS, EXPEDIENTES_SEGUROS_PAQUETES (+26 more)

### Community 11 - "recorrido.py"
Cohesion: 0.19
Nodes (8): _informe_md(), main(), _nombre_archivo(), recorrer(), _ruta(), crear_app_qa(), main(), _olvidar_env_real()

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
Cohesion: 0.09
Nodes (27): pagina_actual(), caja_de(), CajaDirectorio, _coincide_nombre(), correos(), dia_inicial(), es_de_la_caja(), estado_de_la_caja() (+19 more)

### Community 16 - "ejecuciones.py"
Cohesion: 0.06
Nodes (25): ContextoEjecucion, ejecucion(), EjecucionEnCurso, _en_curso(), _exigir_habilitado(), _iniciar(), mensaje_de_error(), _rechazar() (+17 more)

### Community 17 - "visor.js"
Cohesion: 0.19
Nodes (24): actualizarChecklist(), actualizarContador(), alternar(), asignar(), asignarPorAsignar(), avisarCompleto(), cancelarTodo(), cerrarYIr() (+16 more)

### Community 18 - "expedientes_seguros/servicios.py"
Cohesion: 0.06
Nodes (30): _ahora_utc(), ArchivoConfiguracion, Firma, Parametro, _ahora(), aseguradora_de(), buscar(), carpeta_paquete() (+22 more)

### Community 19 - "corte_caja/reglas.py"
Cohesion: 0.06
Nodes (40): carpeta_destino(), clasificar(), dominio(), Empresa, Error, _error_de_fecha(), es_adjunto_ignorable(), es_mensaje_automatico() (+32 more)

### Community 20 - "configurar_logging"
Cohesion: 0.10
Nodes (12): ArchivoDiarioHandler, configurar_logging(), ContextoFilter, _hora_local(), JsonFormatter, _modulo_desde_registro(), sanear_datos(), sanear_texto() (+4 more)

### Community 21 - "re"
Cohesion: 0.15
Nodes (6): test_con_bom_para_powershell_5(), test_el_puerto_interno_lo_pone_el_instalador(), test_el_workflow_despliega_solo_si_pasan_las_pruebas(), test_env_del_despliegue_no_lleva_secretos(), test_instala_todos_los_requirements(), _valor()

### Community 22 - "test_corte_caja.py"
Cohesion: 0.18
Nodes (22): Adjunto, _cajas_ejemplo(), correo(), _fila(), procesar(), test_adjuntos_auxiliares_se_archivan_junto_al_corte(), test_cada_empresa_usa_su_plantilla_de_carpetas(), test_configuracion_incompleta_falla_con_mensaje_claro() (+14 more)

### Community 23 - "envio.py"
Cohesion: 0.11
Nodes (10): probar_correo(), ConfigCorreo, CorreoNoEnviado, Enviador, EnviadorSmtp, _explicar(), _temporal(), _config_correo() (+2 more)

### Community 24 - "Usuario"
Cohesion: 0.08
Nodes (8): cargar_usuario(), Usuario, describir(), _modulos_de(), _nombres_modulos(), Rol, test_iniciales_y_color_estable(), test_ejecucion_fallida_revierte_los_cambios_de_la_tarea()

### Community 25 - "serve.py"
Cohesion: 0.25
Nodes (4): opciones_servidor(), test_con_proxy_confia_en_su_ip_real_y_https(), test_sin_variables_escucha_solo_en_el_equipo(), test_variables_vacias_usan_los_valores_por_defecto()

### Community 26 - "expedientes_seguros/views.py"
Cohesion: 0.15
Nodes (16): checklist(), vista_firma(), buscar(), _cargar(), correo(), descargar(), _disposicion(), _entero() (+8 more)

### Community 27 - "despachar"
Cohesion: 0.40
Nodes (4): despachar(), tarea(), _enviar_ids(), test_en_segundo_plano_el_aviso_sale_sin_hacer_esperar()

### Community 28 - "archivador.py"
Cohesion: 0.19
Nodes (7): Archivador, ArchivoGuardado, _candidatos(), sha256(), _sha256_archivo(), test_archivador_no_duplica_el_mismo_contenido(), test_archivador_no_sale_de_la_raiz()

### Community 29 - "create_app"
Cohesion: 0.12
Nodes (8): url_pagina(), instalar_cabeceras(), create_app(), _instalar_plantillas(), _contexto(), test_database_url_es_obligatoria(), test_los_scripts_se_sirven_como_javascript_aunque_windows_diga_otra_cosa(), test_proveedor_simulado_solo_en_pruebas()

### Community 31 - "app/__init__.py"
Cohesion: 0.09
Nodes (18): acceso(), _bloqueado(), _ip(), _registrar_fallo(), salir(), sesion_estado(), sesion_extender(), FormAcceso (+10 more)

### Community 32 - "hub.py"
Cohesion: 0.09
Nodes (15): guardar_orden(), ModuloDisponible, modulos_de_usuario(), sincronizar_si_hay_esquema(), Atencion, Cifras, cifras(), inicio() (+7 more)

### Community 33 - "tests/conftest.py"
Cohesion: 0.24
Nodes (8): admin(), app(), autorizado(), client(), entrar_como(), _entrar(), sin_permiso(), superadmin()

### Community 34 - "registro"
Cohesion: 0.13
Nodes (14): cargar_modulos(), DefinicionModulo, _descubrir(), registro(), RegistroModulos, _pedir(), _rutas_de_modulos(), test_hay_modulos_y_rutas_que_revisar() (+6 more)

### Community 35 - "test_sesion.py"
Cohesion: 0.16
Nodes (8): aislar_peticiones(), _mover(), test_api_con_sesion_vencida_responde_401(), test_consultar_estado_no_cuenta_como_actividad(), test_extender_renueva_la_inactividad(), test_formulario_con_sesion_vencida_lleva_al_login_y_no_a_un_400(), test_inactividad_cierra_con_motivo_y_vuelve_a_la_pagina(), test_la_actividad_renueva_y_la_jornada_no()

### Community 37 - "desplegar"
Cohesion: 0.07
Nodes (29): concurrency, cancel-in-progress, group, name, needs, runs-on, steps, timeout-minutes (+21 more)

### Community 38 - "pathlib"
Cohesion: 0.15
Nodes (7): test_con_bom_para_powershell_5(), test_el_puerto_interno_lo_pone_el_instalador(), test_el_workflow_despliega_solo_si_pasan_las_pruebas(), test_instala_todos_los_requirements(), test_powershell_sin_errores_de_sintaxis(), _valor(), test_powershell_sin_errores_de_sintaxis()

### Community 39 - "documentos.py"
Cohesion: 0.07
Nodes (22): armar(), concatenar(), contar_paginas(), imagen_pagina(), leer(), PdfInvalido, sha256(), mapa_paginas() (+14 more)

### Community 41 - "emblema-canella.js"
Cohesion: 0.15
Nodes (5): contenedor, iniciar(), animar(), pintar(), TINTE

### Community 42 - "test_admin_usuarios.py"
Cohesion: 0.32
Nodes (7): _abrir_edicion_del_operador(), _elegir_rol(), _opcion(), _rol_en_base(), test_confirmar_si_da_el_rol_de_administrador(), test_guardar_sin_tocar_el_rol_no_pide_confirmacion(), test_marcar_administrador_pide_confirmacion_y_cancelar_no_guarda_nada()

### Community 43 - "crear_usuario"
Cohesion: 0.08
Nodes (29): crear_usuario(), entrar(), test_admin_no_deshabilita_a_otro_admin(), test_bloqueo_por_intentos_incluso_sin_usuario_local(), test_contrasena_incorrecta(), test_csrf_activo_en_formularios_y_api(), test_deshabilitado_en_hub_no_entra(), test_inactivo_en_stod_no_entra() (+21 more)

### Community 44 - "instalar_pruebas.ps1"
Cohesion: 0.19
Nodes (5): Assert-Salida(), Find-Python(), Get-VersionPython(), Install-Servicio(), Write-Hecho()

### Community 45 - "entrar"
Cohesion: 0.39
Nodes (8): entrar(), test_aviso_de_sesion_por_vencer_y_extender(), test_deshabilitar_un_modulo_pide_confirmacion_y_cancelar_no_cambia_nada(), test_login_correcto_lleva_al_inicio_sin_errores_js(), test_login_incorrecto_avisa_en_espanol_y_no_entra(), test_ojo_muestra_y_oculta_la_contrasena(), test_operador_entra_a_un_modulo_asignado(), test_sin_modulo_asignado_ve_acceso_denegado()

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
Cohesion: 0.26
Nodes (7): _bool(), Config, DevelopmentConfig, _env(), _lista(), ProductionConfig, TestingConfig

### Community 51 - "auth.py"
Cohesion: 0.07
Nodes (15): sincronizar_usuario(), Identidad, IdentidadNoDisponible, normalizar_usuario(), ProveedorIdentidad, registrar_proveedor(), _cadena_conexion(), conexion_stod() (+7 more)

### Community 52 - "Paquete"
Cohesion: 0.09
Nodes (32): Paquete, adjuntos_de(), checklist_de(), guardar_modo_envio(), purgar_antiguos(), anchos(), datos_formulario(), _guardar_firma() (+24 more)

### Community 54 - "plantillas/instalar_pruebas.ps1"
Cohesion: 0.19
Nodes (5): Assert-Salida(), Find-Python(), Get-VersionPython(), Install-Servicio(), Write-Hecho()

### Community 55 - "evaluar_checklist"
Cohesion: 0.17
Nodes (7): es_factura(), evaluar_checklist(), faltantes(), paginas_elegidas(), rangos(), test_rangos_y_paginas_elegidas(), test_reglas_del_checklist()

### Community 56 - "sesion.js"
Cohesion: 0.44
Nodes (9): consultar(), entendido(), extender(), formato(), guardar(), mostrar(), ocultar(), salir() (+1 more)

### Community 57 - "correos.js"
Cohesion: 0.42
Nodes (7): agregar(), avisar(), destinatarios(), pintar(), separar(), sincronizar(), valor()

### Community 60 - "test_notificaciones.py"
Cohesion: 0.15
Nodes (14): Notificacion, buzon(), _cuerpo(), test_asignar_quitar_y_cambiar_nivel_van_en_un_solo_aviso(), test_cambiar_solo_el_nombre_no_avisa(), test_deshabilitar_y_volver_a_habilitar(), test_hacerlo_administrador_del_hub_avisa(), test_la_pantalla_de_avisos_lista_filtra_y_muestra_el_detalle() (+6 more)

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

### Community 66 - "preparar"
Cohesion: 0.26
Nodes (8): Cambio, enviar(), preparar(), reintentar(), test_consola_reintentar_y_probar(), test_tras_varios_intentos_queda_fallida(), test_un_permiso_nuevo_no_avisa_si_no_cambio_nada(), test_una_direccion_invalida_de_stod_queda_registrada_y_no_rompe_nada()

### Community 72 - "Llamada"
Cohesion: 0.38
Nodes (9): Anexo, Factura, Llamada, bloques_de(), entorno(), test_solo_facturas_de_otro_cliente_avisa(), test_varias_facturas_se_elige_la_de_la_aseguradora(), test_expedientes_spinners_y_confirmaciones() (+1 more)

### Community 80 - "js/inicio.js"
Cohesion: 0.31
Nodes (8): anunciar(), aviso, contenedor, guardar(), moverConAnimacion(), ordenarMenu(), sinMovimiento, soltar()

### Community 81 - "typing"
Cohesion: 0.08
Nodes (12): BuzonEws, BuzonNoDisponible, _usar_proxy(), send(), Configuracion, ConfiguracionIncompleta, leer(), _valor() (+4 more)

### Community 82 - "stod"
Cohesion: 0.18
Nodes (12): stod(), test_actualiza_datos_desde_stod(), test_admin_solo_registra_usuarios_aunque_fuerce_el_rol(), test_prerregistro_valida_contra_stod(), test_registrar_exige_nombre_y_apellido(), test_revalidacion_api_responde_401(), test_revalidacion_cierra_sesion_si_se_inactiva_en_stod(), test_revalidacion_con_stod_caido_mantiene_la_sesion() (+4 more)

### Community 97 - "test_inicio.py"
Cohesion: 0.57
Nodes (5): _orden(), _orden_menu(), test_arrastrar_una_tarjeta_la_reordena_y_se_guarda(), test_con_el_teclado_tambien_se_ordena(), test_el_menu_sigue_el_orden_aunque_el_html_venga_compacto()

### Community 98 - "smtp.py"
Cohesion: 0.16
Nodes (8): CorreoNoEnviado, EnviadorSimulado, EnviadorSmtp, _explicar(), instalar(), _temporal(), test_el_enviador_simulado_no_se_permite_fuera_de_pruebas(), test_enviador_smtp_explica_el_error_en_espanol()

### Community 100 - "e2e/conftest.py"
Cohesion: 0.12
Nodes (6): errores_js(), servidor(), servidor_aparte(), _crear(), ServidorQA, test_los_botones_del_encabezado_no_tapan_el_titulo()

### Community 101 - "autorizacion.py"
Cohesion: 0.10
Nodes (19): revalidar_sesion(), controlar_acceso(), instalar(), respuesta_denegada(), respuesta_modulo_no_disponible(), respuesta_no_autenticado(), solo_administradores(), envoltura() (+11 more)

### Community 103 - "puede_administrar"
Cohesion: 0.31
Nodes (6): nivel_actual(), puede_administrar(), puede_operar(), envoltura(), test_fuera_de_un_modulo_no_se_puede_operar_ni_administrar(), test_solo_quien_administra()

### Community 105 - "bandeja"
Cohesion: 0.29
Nodes (4): bandeja(), FilaBandeja, test_bandeja_excluye_las_armadas_y_marca_la_antiguedad(), test_bandeja_muestra_todas_las_activas_sin_ventana_de_dias()

### Community 107 - "firma.js"
Cohesion: 0.67
Nodes (5): actualizar(), enlaceTelefono(), marca(), poner(), valor()

### Community 110 - "e2e/test_corte_caja.py"
Cohesion: 0.47
Nodes (3): _caja(), _existe(), test_eliminar_una_tienda_pide_confirmacion_y_cancelar_no_borra()

### Community 111 - "mensaje_de_prueba"
Cohesion: 0.50
Nodes (3): _mensaje(), mensaje_de_prueba(), _render()

## Knowledge Gaps
- **49 thin communities (<3 nodes) omitted from report** — run `graphify query` to explore isolated nodes.

## Suggested Questions
_Questions this graph is uniquely positioned to answer:_

- **Why does `Usuario` connect `Usuario` to `hub.py`, `tests/conftest.py`, `preparar`, `test_acceso.py`, `test_expedientes_seguros.py`, `test_logs_ejecuciones.py`, `admin.py`, `test_admin_usuarios.py`, `crear_usuario`, `core/cli.py`, `test_interfaz.py`, `auth.py`, `despachar`, `test_notificaciones.py`, `app/__init__.py`?**
  _High betweenness centrality (0.064) - this node is a cross-community bridge._
- **Are the 20 inferred relationships involving `Usuario` (e.g. with `_aplicar_permisos()` and `_avisar_resultado()`) actually correct?**
  _`Usuario` has 20 INFERRED edges - model-reasoned connections that need verification._
- **Should `test_expedientes_seguros.py` be split into smaller, more focused modules?**
  _Cohesion score 0.05026300409117475 - nodes in this community are weakly interconnected._
- **Why does `crear_usuario()` connect `crear_usuario` to `test_expedientes_seguros.py`, `tests/conftest.py`, `test_acceso.py`, `_tabla`, `registro`, `aseguradoras.py`, `admin.py`, `Llamada`, `test_interfaz.py`, `stod`, `expedientes_seguros/servicios.py`, `Paquete`, `test_corte_caja.py`, `Usuario`, `test_notificaciones.py`?**
  _High betweenness centrality (0.033) - this node is a cross-community bridge._
- **Are the 35 inferred relationships involving `Paquete` (e.g. with `adjuntos_de()` and `bandeja()`) actually correct?**
  _`Paquete` has 35 INFERRED edges - model-reasoned connections that need verification._
- **Should `test_acceso.py` be split into smaller, more focused modules?**
  _Cohesion score 0.04155844155844156 - nodes in this community are weakly interconnected._
- **Why does `get_logger()` connect `ejecuciones.py` to `hub.py`, `registro`, `aseguradoras.py`, `autorizacion.py`, `test_logs_ejecuciones.py`, `admin.py`, `crear_usuario`, `core/cli.py`, `corte_caja/views.py`, `expedientes_seguros/servicios.py`, `auth.py`, `expedientes_seguros/views.py`, `create_app`, `app/__init__.py`?**
  _High betweenness centrality (0.022) - this node is a cross-community bridge._