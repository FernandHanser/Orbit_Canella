# Graph Report - AUTOMATE_CANELLA  (2026-12-02)

## Corpus Check
- 119 files · ~158,895 words
- Verdict: corpus is large enough that graph structure adds value.
- Unclassified: 13 file(s) not represented in the graph (top: (none) 4, .css 4, .ini 2)

## Summary
- 2138 nodes · 4840 edges · 139 communities (85 shown, 54 thin omitted)
- Extraction: 96% EXTRACTED · 4% INFERRED · 0% AMBIGUOUS · INFERRED: 212 edges (avg confidence: 0.92)
- Token cost: 0 input · 0 output

## Graph Freshness
- Built from commit: `f91b21d7`
- Run `git rev-parse HEAD` and compare to check if the graph is stale.
- Run `graphify update .` after code changes (no API cost).

## Community Hubs (Navigation)
- test_expedientes_seguros.py
- test_acceso.py
- aseguradoras.py
- cuadre.py
- expedientes_seguros/reglas.py
- test_logs_ejecuciones.py
- sellos.py
- admin.py
- expedientes_seguros/configuracion.py
- Correo
- 02_esquema.sql
- recorrido.py
- core/cli.py
- test_arquitectura.py
- desplegar
- corte_caja/views.py
- ejecutar_tarea
- visor.js
- expedientes_seguros/servicios.py
- corte_caja/reglas.py
- logs.py
- ejecuciones.py
- test_corte_caja.py
- envio.py
- Usuario
- get_logger
- expedientes_seguros/views.py
- corte_caja/servicios.py
- archivador.py
- app/__init__.py
- auth.py
- sesion.py
- hub.py
- tests/conftest.py
- registro
- test_sesion.py
- usuario_nuevo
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
- integraciones/stod.py
- extensions.py
- EnviadorSmtp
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
- parametrize
- _tabla
- notificaciones.py
- menu.js
- checklist.js
- inicio.js
- parallax-acceso.js
- actualizar.ps1
- _leer_sellos
- js/inicio.js
- typing
- stod
- cccaddy_remoto.ps1
- Modulo
- plantillas/actualizar.ps1
- correo.py
- test_expedientes_sellos.py
- smtp.py
- _SmtpFalso
- e2e/conftest.py
- autorizacion.py
- armar_paquete
- e2e/test_corte_caja.py
- firma.js
- tests/conftest.py
- autorizacion.py
- command
- sap.py
- directorio.py
- fixture
- parametrize
- modo_envio
- registro
- roles.py
- extensions.py
- correo.py
- json
- pathlib
- ejemplo/__init__.py
- Ejecucion

## God Nodes (most connected - your core abstractions)
1. `crear_usuario()` - 65 edges
2. `Usuario` - 62 edges
3. `get_logger()` - 38 edges
4. `create_app()` - 37 edges
5. `ejecutar_tarea()` - 29 edges
6. `registro()` - 28 edges
7. `entrar()` - 26 edges
8. `Modulo` - 25 edges
9. `Notificacion` - 24 edges
10. `entrar()` - 23 edges

## Surprising Connections (you probably didn't know these)
- `test_el_modelo_lee_las_columnas_que_dejo_el_prototipo()` --uses--> `Solicitud`  [INFERRED]
  tests/test_contrasenas.py → app/modulos/contrasenas/models.py
- `test_cambiar_solo_el_nombre_no_avisa()` --uses--> `Notificacion`  [INFERRED]
  tests/test_notificaciones.py → app/core/models.py
- `test_la_pantalla_de_avisos_lista_filtra_y_muestra_el_detalle()` --uses--> `Notificacion`  [INFERRED]
  tests/test_notificaciones.py → app/core/models.py
- `test_modo_apagado_no_envia_nada_pero_deja_el_historial()` --uses--> `Notificacion`  [INFERRED]
  tests/test_notificaciones.py → app/core/models.py
- `test_reintentar_desde_la_pantalla()` --uses--> `Notificacion`  [INFERRED]
  tests/test_notificaciones.py → app/core/models.py

## Import Cycles
- 2-file cycle: `app/modulos/expedientes_seguros/__init__.py -> app/modulos/expedientes_seguros/cli.py -> app/modulos/expedientes_seguros/__init__.py`
- 2-file cycle: `app/modulos/expedientes_seguros/__init__.py -> app/modulos/expedientes_seguros/aseguradoras.py -> app/modulos/expedientes_seguros/__init__.py`
- 2-file cycle: `app/modulos/corte_caja/__init__.py -> app/modulos/corte_caja/cli.py -> app/modulos/corte_caja/__init__.py`
- 2-file cycle: `app/modulos/corte_caja/__init__.py -> app/modulos/corte_caja/directorio.py -> app/modulos/corte_caja/__init__.py`
- 3-file cycle: `app/modulos/expedientes_seguros/__init__.py -> app/modulos/expedientes_seguros/aseguradoras.py -> app/modulos/expedientes_seguros/servicios.py -> app/modulos/expedientes_seguros/__init__.py`
- 3-file cycle: `app/modulos/expedientes_seguros/__init__.py -> app/modulos/expedientes_seguros/cli.py -> app/modulos/expedientes_seguros/views.py -> app/modulos/expedientes_seguros/__init__.py`
- 3-file cycle: `app/modulos/expedientes_seguros/__init__.py -> app/modulos/expedientes_seguros/aseguradoras.py -> app/modulos/expedientes_seguros/views.py -> app/modulos/expedientes_seguros/__init__.py`
- 3-file cycle: `app/modulos/corte_caja/__init__.py -> app/modulos/corte_caja/cli.py -> app/modulos/corte_caja/historial.py -> app/modulos/corte_caja/__init__.py`
- 3-file cycle: `app/modulos/corte_caja/__init__.py -> app/modulos/corte_caja/cli.py -> app/modulos/corte_caja/views.py -> app/modulos/corte_caja/__init__.py`
- 3-file cycle: `app/modulos/corte_caja/__init__.py -> app/modulos/corte_caja/directorio.py -> app/modulos/corte_caja/views.py -> app/modulos/corte_caja/__init__.py`
- 4-file cycle: `app/modulos/expedientes_seguros/__init__.py -> app/modulos/expedientes_seguros/cli.py -> app/modulos/expedientes_seguros/views.py -> app/modulos/expedientes_seguros/servicios.py -> app/modulos/expedientes_seguros/__init__.py`
- 4-file cycle: `app/modulos/expedientes_seguros/__init__.py -> app/modulos/expedientes_seguros/aseguradoras.py -> app/modulos/expedientes_seguros/views.py -> app/modulos/expedientes_seguros/servicios.py -> app/modulos/expedientes_seguros/__init__.py`

## Communities (139 total, 54 thin omitted)

### Community 0 - "test_expedientes_seguros.py"
Cohesion: 0.05
Nodes (29): checklist_de(), purgar_antiguos(), anchos(), datos_formulario(), EnviadorFalso, smtp(), test_archivos_vencidos_se_borran_y_el_registro_queda(), test_busquedas_que_no_abren_el_visor() (+21 more)

### Community 1 - "test_acceso.py"
Cohesion: 0.04
Nodes (7): _con_nivel(), test_alcanza_compara_niveles(), test_cambiar_el_nivel_se_guarda_y_queda_en_el_log(), test_el_administrador_del_hub_administra_sus_modulos_y_solo_esos(), test_el_ejemplo_muestra_solo_lectura_a_quien_supervisa(), test_los_scripts_se_sirven_como_javascript_aunque_windows_diga_otra_cosa(), test_quien_supervisa_ve_pero_no_ejecuta()

### Community 2 - "aseguradoras.py"
Cohesion: 0.08
Nodes (25): solo_quien_administra(), aseguradora_editar(), aseguradora_eliminar(), aseguradora_nueva(), aseguradoras(), checklist(), _codigos(), _errores_checklist() (+17 more)

### Community 3 - "cuadre.py"
Cohesion: 0.20
Nodes (11): caja_de(), CajaDirectorio, _coincide_nombre(), correos(), dia_inicial(), es_de_la_caja(), estado_de_la_caja(), estado_del_dia() (+3 more)

### Community 4 - "expedientes_seguros/reglas.py"
Cohesion: 0.06
Nodes (27): modo_envio(), aplicar_plantilla(), correo_invalido(), direcciones(), es_dpi(), es_factura(), evaluar_checklist(), faltantes() (+19 more)

### Community 5 - "test_logs_ejecuciones.py"
Cohesion: 0.09
Nodes (32): mantenimiento_al_iniciar(), _ejecucion_con_error(), _ejecucion_en_curso(), _ejecucion_sin_cambios(), _eventos(), _registrar(), test_accesos_denegados_quedan_registrados(), test_accesos_http_no_llenan_el_log_central() (+24 more)

### Community 6 - "sellos.py"
Cohesion: 0.16
Nodes (9): describir(), despachar(), tarea(), _enviar_ids(), _mensaje(), mensaje_de_prueba(), _modulos_de(), _nombres_modulos() (+1 more)

### Community 7 - "admin.py"
Cohesion: 0.11
Nodes (18): aviso_correo(), aviso_detalle(), aviso_reintentar(), avisos(), _contexto_admin(), ejecucion_detalle(), ejecuciones(), logs() (+10 more)

### Community 8 - "expedientes_seguros/configuracion.py"
Cohesion: 0.17
Nodes (9): ceco_por_defecto(), ConfiguracionIncompleta, _identificador(), sap(), servidor_anexos(), _valor(), test_campo_fel_invalido_se_rechaza(), test_campos_fel_confirmados_por_defecto() (+1 more)

### Community 9 - "Correo"
Cohesion: 0.18
Nodes (5): Buzon, Correo, Clasificacion, html_rechazo(), _Procesador

### Community 10 - "02_esquema.sql"
Cohesion: 0.10
Nodes (34): alembic_version, CORTE_CAJA_ARCHIVOS, CORTE_CAJA_CORREOS, CORTE_CAJA_EMPRESAS, EXPEDIENTES_SEGUROS_ASEGURADORAS, EXPEDIENTES_SEGUROS_CODIGOS, EXPEDIENTES_SEGUROS_DOCUMENTOS, EXPEDIENTES_SEGUROS_PAQUETES (+26 more)

### Community 11 - "recorrido.py"
Cohesion: 0.11
Nodes (8): errores_js(), servidor(), servidor_aparte(), _crear(), crear_app_qa(), main(), _olvidar_env_real(), ServidorQA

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
Cohesion: 0.19
Nodes (14): Correo, _cajas(), _cuadre(), detalle(), _dia_local(), _fecha(), _filtro_texto_y_fechas(), inicio() (+6 more)

### Community 16 - "ejecutar_tarea"
Cohesion: 0.10
Nodes (13): EjecucionEnCurso, ejecutar_tarea(), ResumenEjecucion, TareaNoEncontrada, ultimas_ejecuciones(), crear_ejecucion(), estado(), ejecutar() (+5 more)

### Community 17 - "visor.js"
Cohesion: 0.19
Nodes (24): actualizarChecklist(), actualizarContador(), alternar(), asignar(), asignarPorAsignar(), avisarCompleto(), cancelarTodo(), cerrarYIr() (+16 more)

### Community 18 - "expedientes_seguros/servicios.py"
Cohesion: 0.09
Nodes (20): parametros(), Parametro, _ahora(), aseguradora_de(), buscar(), checklist(), correo_sugerido(), crear_repositorio() (+12 more)

### Community 19 - "corte_caja/reglas.py"
Cohesion: 0.06
Nodes (34): _fecha_corte(), carpeta_destino(), clasificar(), Error, _error_de_fecha(), es_adjunto_ignorable(), es_sin_movimiento(), extension() (+26 more)

### Community 20 - "logs.py"
Cohesion: 0.13
Nodes (11): ContextoFilter, _hora_local(), JsonFormatter, _modulo_desde_registro(), _nivel_num(), sanear_datos(), sanear_texto(), SinAccesosHttpFilter (+3 more)

### Community 21 - "ejecuciones.py"
Cohesion: 0.14
Nodes (14): ejecucion(), _en_curso(), _iniciar(), marcar_interrumpidas(), mensaje_de_error(), _rechazar(), _serializar(), establecer_ejecucion() (+6 more)

### Community 22 - "test_corte_caja.py"
Cohesion: 0.18
Nodes (22): Adjunto, _cajas_ejemplo(), correo(), _fila(), procesar(), test_adjuntos_auxiliares_se_archivan_junto_al_corte(), test_cada_empresa_usa_su_plantilla_de_carpetas(), test_configuracion_incompleta_falla_con_mensaje_claro() (+14 more)

### Community 23 - "envio.py"
Cohesion: 0.09
Nodes (20): probar_correo(), ConfigCorreo, correo(), CorreoNoEnviado, Enviador, EnviadorSmtp, _explicar(), _temporal() (+12 more)

### Community 24 - "Usuario"
Cohesion: 0.08
Nodes (7): puede_cambiar_estado(), puede_cambiar_rol(), puede_editar(), cargar_usuario(), Usuario, Rol, test_iniciales_y_color_estable()

### Community 25 - "get_logger"
Cohesion: 0.17
Nodes (6): _exigir_habilitado(), ModuloDeshabilitado, get_logger(), test_logs_abre_sin_debug_y_todos_lo_incluye(), test_no_se_registran_contrasenas(), test_paginacion_de_logs()

### Community 26 - "expedientes_seguros/views.py"
Cohesion: 0.13
Nodes (17): retencion_dias(), adjuntos_de(), carpeta_paquete(), directorio_trabajo(), eml(), ruta_anexo(), buscar(), correo() (+9 more)

### Community 27 - "corte_caja/servicios.py"
Cohesion: 0.07
Nodes (37): contar_consultas(), config_stod(), _detallada(), _enlace_tarjeta(), _eventos(), _filas(), _guardar(), _pantalla() (+29 more)

### Community 28 - "archivador.py"
Cohesion: 0.19
Nodes (7): Archivador, ArchivoGuardado, _candidatos(), sha256(), _sha256_archivo(), test_archivador_no_duplica_el_mismo_contenido(), test_archivador_no_sale_de_la_raiz()

### Community 29 - "app/__init__.py"
Cohesion: 0.15
Nodes (5): sincronizar_si_hay_esquema(), configurar_logging(), url_pagina(), create_app(), _instalar_plantillas()

### Community 30 - "auth.py"
Cohesion: 0.10
Nodes (15): acceso(), _bloqueado(), _ip(), _registrar_fallo(), revalidar_sesion(), salir(), sesion_estado(), sesion_extender() (+7 more)

### Community 31 - "sesion.py"
Cohesion: 0.10
Nodes (22): estado(), estado_propuesta(), exigir_forma_de_pago(), insignia_contrasena(), json_cargar(), nivel(), nivel_alerta(), numero_contrasena() (+14 more)

### Community 32 - "hub.py"
Cohesion: 0.11
Nodes (14): guardar_orden(), ModuloDisponible, modulos_de_usuario(), Atencion, Cifras, cifras(), inicio(), _inicio_del_dia_utc() (+6 more)

### Community 33 - "tests/conftest.py"
Cohesion: 0.08
Nodes (21): condiciones_manuales(), contar_correos(), _correo(), correos_distintos(), _fecha(), fecha_legible(), hoy_guatemala(), limites_utc() (+13 more)

### Community 34 - "registro"
Cohesion: 0.18
Nodes (5): cargar_modulos(), DefinicionModulo, _descubrir(), RegistroModulos, test_definicion_de_modulo_validada()

### Community 35 - "test_sesion.py"
Cohesion: 0.20
Nodes (7): _mover(), test_api_con_sesion_vencida_responde_401(), test_consultar_estado_no_cuenta_como_actividad(), test_extender_renueva_la_inactividad(), test_formulario_con_sesion_vencida_lleva_al_login_y_no_a_un_400(), test_inactividad_cierra_con_motivo_y_vuelve_a_la_pagina(), test_la_actividad_renueva_y_la_jornada_no()

### Community 36 - "usuario_nuevo"
Cohesion: 0.33
Nodes (5): inactividad_s(), iniciar(), maxima_s(), restante(), verificar()

### Community 37 - "desplegar"
Cohesion: 0.07
Nodes (29): concurrency, cancel-in-progress, group, name, needs, runs-on, steps, timeout-minutes (+21 more)

### Community 38 - "pathlib"
Cohesion: 0.09
Nodes (15): test_con_bom_para_powershell_5(), test_el_puerto_interno_lo_pone_el_instalador(), test_el_workflow_despliega_solo_si_pasan_las_pruebas(), test_instala_todos_los_requirements(), test_powershell_sin_errores_de_sintaxis(), _valor(), test_database_url_es_obligatoria(), test_proveedor_simulado_solo_en_pruebas() (+7 more)

### Community 39 - "documentos.py"
Cohesion: 0.09
Nodes (18): armar(), concatenar(), contar_paginas(), imagen_pagina(), leer(), PdfInvalido, sha256(), ruta_accesible() (+10 more)

### Community 41 - "emblema-canella.js"
Cohesion: 0.15
Nodes (5): contenedor, iniciar(), animar(), pintar(), TINTE

### Community 42 - "test_admin_usuarios.py"
Cohesion: 0.32
Nodes (7): _abrir_edicion_del_operador(), _elegir_rol(), _opcion(), _rol_en_base(), test_confirmar_si_da_el_rol_de_administrador(), test_guardar_sin_tocar_el_rol_no_pide_confirmacion(), test_marcar_administrador_pide_confirmacion_y_cancelar_no_guarda_nada()

### Community 43 - "crear_usuario"
Cohesion: 0.11
Nodes (16): crear_usuario(), test_admin_no_deshabilita_a_otro_admin(), test_csrf_activo_en_formularios_y_api(), test_prerregistro_de_inactivo_en_stod_avisa(), test_supervisa_forzado_en_un_modulo_que_no_lo_admite_se_ignora(), test_un_supervisa_que_ya_tenia_no_se_pierde_al_guardar(), test_sin_el_modulo_da_403(), test_cli_importa_el_historial_sin_duplicar() (+8 more)

### Community 44 - "instalar_pruebas.ps1"
Cohesion: 0.19
Nodes (5): Assert-Salida(), Find-Python(), Get-VersionPython(), Install-Servicio(), Write-Hecho()

### Community 45 - "entrar"
Cohesion: 0.26
Nodes (9): entrar(), test_los_botones_del_encabezado_no_tapan_el_titulo(), test_aviso_de_sesion_por_vencer_y_extender(), test_deshabilitar_un_modulo_pide_confirmacion_y_cancelar_no_cambia_nada(), test_login_correcto_lleva_al_inicio_sin_errores_js(), test_login_incorrecto_avisa_en_espanol_y_no_entra(), test_ojo_muestra_y_oculta_la_contrasena(), test_operador_entra_a_un_modulo_asignado() (+1 more)

### Community 46 - "test_migraciones.py"
Cohesion: 0.12
Nodes (9): incluir_en_migracion(), app_vacia(), _conservar_logging(), _diferencias(), _tablas(), test_downgrade_deshace_todo_y_se_puede_volver_a_aplicar(), test_ignora_tablas_de_modulos_no_cargados(), test_sigue_detectando_tablas_nuevas_de_los_modulos_cargados() (+1 more)

### Community 48 - "test_interfaz.py"
Cohesion: 0.09
Nodes (6): _ids_en_menu(), _ids_en_pantalla(), test_el_orden_de_las_tarjetas_se_guarda_y_lo_sigue_el_menu(), test_portada_saluda_con_fecha_y_cifras(), test_tarjeta_muestra_ultima_ejecucion_y_titulo_de_seccion(), test_un_modulo_asignado_despues_aparece_al_final()

### Community 49 - "historial.py"
Cohesion: 0.16
Nodes (15): a_utc(), convertir_procesados(), convertir_rechazados(), CorreoImportado, _empresa(), _grupos(), _identificador(), _nombres() (+7 more)

### Community 50 - "config.py"
Cohesion: 0.26
Nodes (7): _bool(), Config, DevelopmentConfig, _env(), _lista(), ProductionConfig, TestingConfig

### Community 51 - "integraciones/stod.py"
Cohesion: 0.09
Nodes (13): Identidad, normalizar_usuario(), ProveedorIdentidad, registrar_proveedor(), _cadena_conexion(), conexion_stod(), instalar(), ProveedorSimulado (+5 more)

### Community 53 - "EnviadorSmtp"
Cohesion: 0.18
Nodes (12): Notificacion, _admins_con_correo(), Cambio, enviar(), preparar(), reintentar(), test_consola_reintentar_y_probar(), test_en_segundo_plano_el_aviso_sale_sin_hacer_esperar() (+4 more)

### Community 54 - "plantillas/instalar_pruebas.ps1"
Cohesion: 0.19
Nodes (5): Assert-Salida(), Find-Python(), Get-VersionPython(), Install-Servicio(), Write-Hecho()

### Community 55 - "evaluar_checklist"
Cohesion: 0.33
Nodes (8): _pedir(), _rutas_de_modulos(), test_hay_modulos_y_rutas_que_revisar(), test_ninguna_ruta_de_un_modulo_responde_sin_sesion(), test_ninguna_ruta_de_un_modulo_responde_sin_tenerlo_asignado(), test_tener_modulos_asignados_no_abre_la_administracion(), test_un_modulo_deshabilitado_no_responde_ni_a_quien_lo_tiene_asignado(), _url()

### Community 56 - "sesion.js"
Cohesion: 0.44
Nodes (9): consultar(), entendido(), extender(), formato(), guardar(), mostrar(), ocultar(), salir() (+1 more)

### Community 57 - "correos.js"
Cohesion: 0.42
Nodes (7): agregar(), avisar(), destinatarios(), pintar(), separar(), sincronizar(), valor()

### Community 60 - "test_notificaciones.py"
Cohesion: 0.14
Nodes (12): buzon(), _cuerpo(), test_asignar_quitar_y_cambiar_nivel_van_en_un_solo_aviso(), test_cambiar_solo_el_nombre_no_avisa(), test_deshabilitar_y_volver_a_habilitar(), test_hacerlo_administrador_del_hub_avisa(), test_la_pantalla_de_avisos_lista_filtra_y_muestra_el_detalle(), test_modo_apagado_no_envia_nada_pero_deja_el_historial() (+4 more)

### Community 61 - "interaccion.js"
Cohesion: 0.36
Nodes (5): confirmar(), mostrarCargando(), mostrarPantalla(), pedirConfirmacion(), spinner()

### Community 62 - "cccaddy.sh"
Cohesion: 0.36
Nodes (11): _cc_fit(), _cc_rule(), _ccc_cargar(), _ccc_draw(), _ccc_edad(), _ccc_log(), _ccc_login(), _ccc_ps() (+3 more)

### Community 63 - "env.py"
Cohesion: 0.25
Nodes (5): get_engine(), get_engine_url(), get_metadata(), run_migrations_offline(), run_migrations_online()

### Community 64 - "parametrize"
Cohesion: 0.15
Nodes (9): Configuracion, ConfiguracionIncompleta, leer(), _valor(), _ahora_utc(), Archivo, crear_archivador(), crear_buzon() (+1 more)

### Community 65 - "_tabla"
Cohesion: 0.40
Nodes (4): _filas(), _tabla(), test_filtrar_usuarios_por_modulo_y_nivel(), test_la_lista_muestra_el_nivel_de_cada_modulo()

### Community 66 - "notificaciones.py"
Cohesion: 0.15
Nodes (14): gerentes_de(), _SinStod, StodNoDisponible, _generada(), _solicitud(), StodSimulado, test_generada_anulada_en_stod_no_tiene_gerente(), test_generada_toma_el_gerente_vigente_en_stod() (+6 more)

### Community 72 - "_leer_sellos"
Cohesion: 0.09
Nodes (19): salud(), ConfiguracionIncompleta, ConfiguracionStod, leer(), _valor(), _entero(), gerente_del_detalle(), GerenteDetalle (+11 more)

### Community 80 - "js/inicio.js"
Cohesion: 0.31
Nodes (8): anunciar(), aviso, contenedor, guardar(), moverConAnimacion(), ordenarMenu(), sinMovimiento, soltar()

### Community 81 - "typing"
Cohesion: 0.14
Nodes (4): BuzonEws, BuzonNoDisponible, _usar_proxy(), send()

### Community 82 - "stod"
Cohesion: 0.18
Nodes (12): stod(), test_actualiza_datos_desde_stod(), test_admin_solo_registra_usuarios_aunque_fuerce_el_rol(), test_prerregistro_valida_contra_stod(), test_registrar_exige_nombre_y_apellido(), test_revalidacion_api_responde_401(), test_revalidacion_cierra_sesion_si_se_inactiva_en_stod(), test_revalidacion_con_stod_caido_mantiene_la_sesion() (+4 more)

### Community 84 - "Modulo"
Cohesion: 0.15
Nodes (9): _avisar_resultado(), _niveles_solicitados(), puede_asignar_rol(), _registrar_cambios_permisos(), usuario_editar(), usuario_nuevo(), FormPrerregistro, FormUsuario (+1 more)

### Community 86 - "correo.py"
Cohesion: 0.11
Nodes (19): entrar(), _cliente(), test_admin_asigna_y_retira_acceso(), test_admin_deshabilita_usuario_y_cierra_su_sesion(), test_bloqueo_por_intentos_incluso_sin_usuario_local(), test_bloqueo_vence(), test_catalogo_solo_superadmin(), test_contrasena_incorrecta() (+11 more)

### Community 97 - "test_expedientes_sellos.py"
Cohesion: 0.57
Nodes (5): _orden(), _orden_menu(), test_arrastrar_una_tarjeta_la_reordena_y_se_guarda(), test_con_el_teclado_tambien_se_ordena(), test_el_menu_sigue_el_orden_aunque_el_html_venga_compacto()

### Community 98 - "smtp.py"
Cohesion: 0.14
Nodes (8): CorreoNoEnviado, EnviadorSimulado, EnviadorSmtp, _explicar(), instalar(), _temporal(), test_el_enviador_simulado_no_se_permite_fuera_de_pruebas(), test_enviador_smtp_explica_el_error_en_espanol()

### Community 100 - "e2e/conftest.py"
Cohesion: 0.13
Nodes (8): StodPruebas, _ConexionFalsa, _CursorFalso, test_autorizadores_de_una_empresa(), test_gerente_vigente_por_lotes_de_500(), test_ids_vacios_o_invalidos_no_consultan_stod(), test_si_stod_no_responde_el_error_es_claro_y_sin_datos_tecnicos(), test_stod_rechaza_todo_lo_que_no_sea_una_consulta()

### Community 101 - "autorizacion.py"
Cohesion: 0.24
Nodes (12): respuesta_denegada(), solo_administradores(), envoltura(), es_peticion_api(), respuesta_cierre(), _instalar_errores(), _csrf(), _demasiado_grande() (+4 more)

### Community 105 - "e2e/test_corte_caja.py"
Cohesion: 0.47
Nodes (3): _caja(), _existe(), test_eliminar_una_tienda_pide_confirmacion_y_cancelar_no_borra()

### Community 107 - "firma.js"
Cohesion: 0.40
Nodes (4): _input(), test_acceso_foco_en_usuario_al_abrir(), test_acceso_permite_mostrar_la_contrasena(), test_tras_contrasena_incorrecta_el_foco_va_a_la_contrasena()

### Community 109 - "tests/conftest.py"
Cohesion: 0.19
Nodes (9): admin(), aislar_peticiones(), app(), autorizado(), client(), entrar_como(), _entrar(), sin_permiso() (+1 more)

### Community 112 - "autorizacion.py"
Cohesion: 0.12
Nodes (12): controlar_acceso(), instalar(), respuesta_modulo_no_disponible(), respuesta_no_autenticado(), nivel_actual(), puede_administrar(), puede_operar(), envoltura() (+4 more)

### Community 113 - "command"
Cohesion: 0.20
Nodes (14): tipo_emision(), _propuesta_emision(), test_automatica_solo_con_todos_los_numeros_comprobados(), test_con_alertas_la_emision_es_manual(), test_con_el_modulo_entra_con_cualquier_nivel(), test_emision_segun_condicion_de_pago_de_sap(), test_factura_de_entrega_anterior_no_se_exige(), test_gerente_que_no_salio_del_panel_queda_manual() (+6 more)

### Community 116 - "sap.py"
Cohesion: 0.07
Nodes (23): ConfigSap, Anexo, Factura, _fecha(), Llamada, Pendiente, RepositorioSap, SapNoDisponible (+15 more)

### Community 117 - "directorio.py"
Cohesion: 0.27
Nodes (9): caja_editar(), caja_eliminar(), caja_nueva(), cajas(), _datos(), FormCaja, _llenar(), Caja (+1 more)

### Community 121 - "modo_envio"
Cohesion: 0.25
Nodes (4): opciones_servidor(), test_con_proxy_confia_en_su_ip_real_y_https(), test_sin_variables_escucha_solo_en_el_equipo(), test_variables_vacias_usan_los_valores_por_defecto()

### Community 122 - "registro"
Cohesion: 0.23
Nodes (8): _aplicar_permisos(), modulos(), niveles_permitidos(), sincronizar_catalogo(), PermisoModulo, registro(), _sembrar(), UsuarioQA

### Community 123 - "roles.py"
Cohesion: 0.40
Nodes (4): dominio(), es_mensaje_automatico(), remitente_permitido(), test_mensajes_automaticos_y_remitentes()

### Community 125 - "correo.py"
Cohesion: 0.27
Nodes (3): Enviador, enviador(), registrar_enviador()

### Community 126 - "json"
Cohesion: 0.40
Nodes (5): Solicitud, _sembrar(), test_elegir_un_gerente_filtra_sin_pulsar_filtrar(), test_filtrar_abrir_un_detalle_y_volver_con_los_filtros(), test_pulsar_una_tarjeta_filtra_y_volver_a_pulsarla_quita_el_filtro()

### Community 127 - "pathlib"
Cohesion: 0.31
Nodes (5): _informe_md(), main(), _nombre_archivo(), recorrer(), _ruta()

## Knowledge Gaps
- **54 thin communities (<3 nodes) omitted from report** — run `graphify query` to explore isolated nodes.

## Suggested Questions
_Questions this graph is uniquely positioned to answer:_

- **Why does `Usuario` connect `Usuario` to `hub.py`, `test_acceso.py`, `test_expedientes_seguros.py`, `test_logs_ejecuciones.py`, `sellos.py`, `admin.py`, `test_admin_usuarios.py`, `crear_usuario`, `core/cli.py`, `tests/conftest.py`, `test_interfaz.py`, `Modulo`, `EnviadorSmtp`, `ejecuciones.py`, `registro`, `test_notificaciones.py`, `auth.py`?**
  _High betweenness centrality (0.049) - this node is a cross-community bridge._
- **Are the 18 inferred relationships involving `Usuario` (e.g. with `_aplicar_permisos()` and `_avisar_resultado()`) actually correct?**
  _`Usuario` has 18 INFERRED edges - model-reasoned connections that need verification._
- **Should `test_expedientes_seguros.py` be split into smaller, more focused modules?**
  _Cohesion score 0.04850964348334307 - nodes in this community are weakly interconnected._
- **Why does `crear_usuario()` connect `crear_usuario` to `test_expedientes_seguros.py`, `test_acceso.py`, `_tabla`, `aseguradoras.py`, `tests/conftest.py`, `test_interfaz.py`, `command`, `stod`, `expedientes_seguros/servicios.py`, `sap.py`, `directorio.py`, `correo.py`, `evaluar_checklist`, `Usuario`, `test_corte_caja.py`, `registro`, `corte_caja/servicios.py`, `test_notificaciones.py`?**
  _High betweenness centrality (0.036) - this node is a cross-community bridge._
- **Are the 2 inferred relationships involving `create_app()` (e.g. with `modulos_de_usuario()` and `incluir_en_migracion()`) actually correct?**
  _`create_app()` has 2 INFERRED edges - model-reasoned connections that need verification._
- **Should `test_acceso.py` be split into smaller, more focused modules?**
  _Cohesion score 0.04440333024976873 - nodes in this community are weakly interconnected._
- **Why does `get_logger()` connect `get_logger` to `aseguradoras.py`, `test_logs_ejecuciones.py`, `sellos.py`, `admin.py`, `core/cli.py`, `corte_caja/views.py`, `ejecutar_tarea`, `expedientes_seguros/servicios.py`, `logs.py`, `ejecuciones.py`, `expedientes_seguros/views.py`, `app/__init__.py`, `auth.py`, `hub.py`, `registro`, `usuario_nuevo`, `integraciones/stod.py`, `_leer_sellos`, `autorizacion.py`, `autorizacion.py`, `directorio.py`?**
  _High betweenness centrality (0.018) - this node is a cross-community bridge._