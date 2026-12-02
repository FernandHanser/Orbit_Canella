# Graph Report - AUTOMATE_CANELLA  (2026-12-02)

## Corpus Check
- 124 files · ~176,057 words
- Verdict: corpus is large enough that graph structure adds value.
- Unclassified: 14 file(s) not represented in the graph (top: .css 5, (none) 4, .ini 2)

## Summary
- 2306 nodes · 5318 edges · 135 communities (82 shown, 53 thin omitted)
- Extraction: 95% EXTRACTED · 5% INFERRED · 0% AMBIGUOUS · INFERRED: 284 edges (avg confidence: 0.92)
- Token cost: 0 input · 0 output

## Graph Freshness
- Built from commit: `ccf17ecf`
- Run `git rev-parse HEAD` and compare to check if the graph is stale.
- Run `graphify update .` after code changes (no API cost).

## Community Hubs (Navigation)
- test_expedientes_seguros.py
- test_acceso.py
- aseguradoras.py
- test_expedientes_sellos.py
- expedientes_seguros/reglas.py
- test_logs_ejecuciones.py
- armar_paquete
- admin.py
- sellos.js
- Correo
- 02_esquema.sql
- recorrido.py
- core/cli.py
- test_arquitectura.py
- desplegar
- corte_caja/views.py
- logs.py
- visor.js
- expedientes_seguros/servicios.py
- corte_caja/reglas.py
- logs.py
- ejecuciones.py
- test_corte_caja.py
- Usuario
- pantalla
- Paquete
- corte_caja/servicios.py
- archivador.py
- app/__init__.py
- auth.py
- sesion.py
- hub.py
- contrasenas/reglas.py
- registro
- test_sesion.py
- usuario_nuevo
- desplegar
- pathlib
- sellos.py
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
- puede_administrar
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
- modo_envio
- _tabla
- notificaciones.py
- menu.js
- checklist.js
- inicio.js
- parallax-acceso.js
- actualizar.ps1
- contrasenas/stod.py
- js/inicio.js
- typing
- stod
- cccaddy_remoto.ps1
- firma.js
- plantillas/actualizar.ps1
- test_expedientes_sellos.py
- smtp.py
- _SmtpFalso
- e2e/conftest.py
- autorizacion.py
- armar_paquete
- firma.js
- tests/conftest.py
- autorizacion.py
- command
- expedientes_seguros/configuracion.py
- fixture
- parametrize
- modo_envio
- roles.py
- formularios.py
- json
- servidor.py
- ejemplo/__init__.py
- Ejecucion

## God Nodes (most connected - your core abstractions)
1. `crear_usuario()` - 71 edges
2. `Usuario` - 62 edges
3. `Paquete` - 47 edges
4. `get_logger()` - 38 edges
5. `create_app()` - 37 edges
6. `Aseguradora` - 36 edges
7. `ejecutar_tarea()` - 29 edges
8. `datos_formulario()` - 28 edges
9. `registro()` - 28 edges
10. `entrar()` - 26 edges

## Surprising Connections (you probably didn't know these)
- `test_el_visor_trae_el_sello_solo_si_la_aseguradora_lo_tiene()` --uses--> `Aseguradora`  [INFERRED]
  tests/test_expedientes_seguros.py → app/modulos/expedientes_seguros/models.py
- `visor()` --uses--> `Aseguradora`  [INFERRED]
  tests/e2e/test_expedientes_sellos.py → app/modulos/expedientes_seguros/models.py
- `ceiba_con_checklist()` --uses--> `Aseguradora`  [INFERRED]
  tests/test_expedientes_seguros.py → app/modulos/expedientes_seguros/models.py
- `ceiba_con_sello()` --uses--> `Aseguradora`  [INFERRED]
  tests/test_expedientes_seguros.py → app/modulos/expedientes_seguros/models.py
- `test_admin_crea_aseguradora_con_dos_codigos()` --uses--> `Aseguradora`  [INFERRED]
  tests/test_expedientes_seguros.py → app/modulos/expedientes_seguros/models.py

## Import Cycles
- 2-file cycle: `app/modulos/corte_caja/__init__.py -> app/modulos/corte_caja/directorio.py -> app/modulos/corte_caja/__init__.py`
- 2-file cycle: `app/modulos/corte_caja/__init__.py -> app/modulos/corte_caja/cli.py -> app/modulos/corte_caja/__init__.py`
- 2-file cycle: `app/modulos/expedientes_seguros/__init__.py -> app/modulos/expedientes_seguros/firmas.py -> app/modulos/expedientes_seguros/__init__.py`
- 2-file cycle: `app/modulos/expedientes_seguros/__init__.py -> app/modulos/expedientes_seguros/aseguradoras.py -> app/modulos/expedientes_seguros/__init__.py`
- 2-file cycle: `app/modulos/expedientes_seguros/__init__.py -> app/modulos/expedientes_seguros/cli.py -> app/modulos/expedientes_seguros/__init__.py`
- 3-file cycle: `app/modulos/corte_caja/__init__.py -> app/modulos/corte_caja/directorio.py -> app/modulos/corte_caja/views.py -> app/modulos/corte_caja/__init__.py`
- 3-file cycle: `app/modulos/corte_caja/__init__.py -> app/modulos/corte_caja/cli.py -> app/modulos/corte_caja/historial.py -> app/modulos/corte_caja/__init__.py`
- 3-file cycle: `app/modulos/corte_caja/__init__.py -> app/modulos/corte_caja/cli.py -> app/modulos/corte_caja/views.py -> app/modulos/corte_caja/__init__.py`
- 3-file cycle: `app/modulos/expedientes_seguros/__init__.py -> app/modulos/expedientes_seguros/firmas.py -> app/modulos/expedientes_seguros/servicios.py -> app/modulos/expedientes_seguros/__init__.py`
- 3-file cycle: `app/modulos/expedientes_seguros/__init__.py -> app/modulos/expedientes_seguros/firmas.py -> app/modulos/expedientes_seguros/views.py -> app/modulos/expedientes_seguros/__init__.py`
- 3-file cycle: `app/modulos/expedientes_seguros/__init__.py -> app/modulos/expedientes_seguros/aseguradoras.py -> app/modulos/expedientes_seguros/servicios.py -> app/modulos/expedientes_seguros/__init__.py`
- 3-file cycle: `app/modulos/expedientes_seguros/__init__.py -> app/modulos/expedientes_seguros/aseguradoras.py -> app/modulos/expedientes_seguros/views.py -> app/modulos/expedientes_seguros/__init__.py`
- 3-file cycle: `app/modulos/expedientes_seguros/__init__.py -> app/modulos/expedientes_seguros/cli.py -> app/modulos/expedientes_seguros/views.py -> app/modulos/expedientes_seguros/__init__.py`
- 4-file cycle: `app/modulos/expedientes_seguros/__init__.py -> app/modulos/expedientes_seguros/firmas.py -> app/modulos/expedientes_seguros/views.py -> app/modulos/expedientes_seguros/servicios.py -> app/modulos/expedientes_seguros/__init__.py`
- 4-file cycle: `app/modulos/expedientes_seguros/__init__.py -> app/modulos/expedientes_seguros/aseguradoras.py -> app/modulos/expedientes_seguros/views.py -> app/modulos/expedientes_seguros/servicios.py -> app/modulos/expedientes_seguros/__init__.py`
- 4-file cycle: `app/modulos/expedientes_seguros/__init__.py -> app/modulos/expedientes_seguros/cli.py -> app/modulos/expedientes_seguros/views.py -> app/modulos/expedientes_seguros/servicios.py -> app/modulos/expedientes_seguros/__init__.py`

## Communities (135 total, 53 thin omitted)

### Community 0 - "test_expedientes_seguros.py"
Cohesion: 0.05
Nodes (28): test_solo_quien_administra(), _aseguradora_formulario(), cajero(), ceiba_con_checklist(), ceiba_con_sello(), _datos_firma(), EnviadorFalso, jefe() (+20 more)

### Community 1 - "test_acceso.py"
Cohesion: 0.04
Nodes (10): _cliente(), _con_nivel(), test_admin_asigna_y_retira_acceso(), test_admin_deshabilita_usuario_y_cierra_su_sesion(), test_alcanza_compara_niveles(), test_catalogo_solo_superadmin(), test_el_administrador_del_hub_administra_sus_modulos_y_solo_esos(), test_el_ejemplo_muestra_solo_lectura_a_quien_supervisa() (+2 more)

### Community 2 - "aseguradoras.py"
Cohesion: 0.09
Nodes (26): solo_quien_administra(), aseguradora_editar(), aseguradora_eliminar(), aseguradora_nueva(), aseguradoras(), _campos_sello(), checklist(), _codigos() (+18 more)

### Community 3 - "test_expedientes_sellos.py"
Cohesion: 0.13
Nodes (14): Parametro, es_dpi(), Anexo, Factura, Llamada, bloques_de(), SapFalso, visor() (+6 more)

### Community 4 - "expedientes_seguros/reglas.py"
Cohesion: 0.04
Nodes (48): Adjunto, aplicar_plantilla(), correo_eml(), correo_invalido(), correo_saliente(), cuerpo_html(), DatosFirma, definicion_sello_valida() (+40 more)

### Community 5 - "test_logs_ejecuciones.py"
Cohesion: 0.08
Nodes (36): ejecutar_tarea(), _ejecucion_con_error(), _ejecucion_en_curso(), _ejecucion_sin_cambios(), _eventos(), _registrar(), test_accesos_denegados_quedan_registrados(), test_accesos_http_no_llenan_el_log_central() (+28 more)

### Community 6 - "armar_paquete"
Cohesion: 0.13
Nodes (16): leer(), sha256(), ruta_accesible(), separar_por_documento(), armar_paquete(), _evidencia_sellos(), imagen(), original() (+8 more)

### Community 7 - "admin.py"
Cohesion: 0.11
Nodes (23): _aplicar_permisos(), aviso_correo(), aviso_detalle(), aviso_reintentar(), avisos(), _contexto_admin(), ejecucion_detalle(), ejecuciones() (+15 more)

### Community 8 - "sellos.js"
Cohesion: 0.18
Nodes (18): campo(), crearEditor(), abrirPanel(), ajustarLetra(), crearElemento(), mover(), soltar(), limitar() (+10 more)

### Community 9 - "Correo"
Cohesion: 0.18
Nodes (6): Buzon, Correo, Archivo, Clasificacion, html_rechazo(), _Procesador

### Community 10 - "02_esquema.sql"
Cohesion: 0.10
Nodes (34): alembic_version, CORTE_CAJA_ARCHIVOS, CORTE_CAJA_CORREOS, CORTE_CAJA_EMPRESAS, EXPEDIENTES_SEGUROS_ASEGURADORAS, EXPEDIENTES_SEGUROS_CODIGOS, EXPEDIENTES_SEGUROS_DOCUMENTOS, EXPEDIENTES_SEGUROS_PAQUETES (+26 more)

### Community 11 - "recorrido.py"
Cohesion: 0.11
Nodes (8): errores_js(), servidor(), servidor_aparte(), _crear(), ServidorQA, _caja(), _existe(), test_eliminar_una_tienda_pide_confirmacion_y_cancelar_no_borra()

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
Nodes (35): caja_de(), CajaDirectorio, _coincide_nombre(), correos(), dia_inicial(), es_de_la_caja(), estado_de_la_caja(), estado_del_dia() (+27 more)

### Community 16 - "logs.py"
Cohesion: 0.09
Nodes (13): EjecucionEnCurso, _exigir_habilitado(), ModuloDeshabilitado, ultimas_ejecuciones(), get_logger(), crear_ejecucion(), estado(), ejecutar() (+5 more)

### Community 17 - "visor.js"
Cohesion: 0.19
Nodes (24): actualizarChecklist(), actualizarContador(), alternar(), asignar(), asignarPorAsignar(), avisarCompleto(), cancelarTodo(), cerrarYIr() (+16 more)

### Community 18 - "expedientes_seguros/servicios.py"
Cohesion: 0.07
Nodes (26): _formato_logo(), FormFirma, logo_firma(), mi_firma(), _propuesta(), ArchivoConfiguracion, Firma, _ahora() (+18 more)

### Community 19 - "corte_caja/reglas.py"
Cohesion: 0.07
Nodes (31): carpeta_destino(), clasificar(), Empresa, Error, _error_de_fecha(), es_adjunto_ignorable(), es_sin_movimiento(), extension() (+23 more)

### Community 20 - "logs.py"
Cohesion: 0.16
Nodes (10): ContextoFilter, _hora_local(), JsonFormatter, _modulo_desde_registro(), sanear_datos(), sanear_texto(), SinAccesosHttpFilter, TextoFormatter (+2 more)

### Community 21 - "ejecuciones.py"
Cohesion: 0.12
Nodes (14): ejecucion(), _en_curso(), _iniciar(), marcar_interrumpidas(), mensaje_de_error(), _rechazar(), _serializar(), TareaNoEncontrada (+6 more)

### Community 22 - "test_corte_caja.py"
Cohesion: 0.14
Nodes (27): Adjunto, _cajas_ejemplo(), correo(), _fila(), procesar(), test_adjuntos_auxiliares_se_archivan_junto_al_corte(), test_adjuntos_auxiliares_se_guardan_si_hay_uno_con_formato(), test_cada_empresa_usa_su_plantilla_de_carpetas() (+19 more)

### Community 24 - "Usuario"
Cohesion: 0.07
Nodes (11): _avisar_resultado(), _niveles_solicitados(), puede_asignar_rol(), puede_cambiar_estado(), puede_cambiar_rol(), puede_editar(), _registrar_cambios_permisos(), usuario_editar() (+3 more)

### Community 25 - "pantalla"
Cohesion: 0.14
Nodes (14): _entero(), pantalla(), Pantalla, contar_correos(), _correo(), correos_distintos(), ordenar(), clave() (+6 more)

### Community 26 - "Paquete"
Cohesion: 0.05
Nodes (58): CorreoNoEnviado, Paquete, adjuntos_de(), carpeta_paquete(), checklist_de(), directorio_trabajo(), eml(), enviar() (+50 more)

### Community 27 - "corte_caja/servicios.py"
Cohesion: 0.08
Nodes (34): Solicitud, contar_consultas(), _detallada(), _enlace_tarjeta(), _eventos(), _filas(), _guardar(), _pantalla() (+26 more)

### Community 28 - "archivador.py"
Cohesion: 0.19
Nodes (7): Archivador, ArchivoGuardado, _candidatos(), sha256(), _sha256_archivo(), test_archivador_no_duplica_el_mismo_contenido(), test_archivador_no_sale_de_la_raiz()

### Community 29 - "app/__init__.py"
Cohesion: 0.13
Nodes (7): sincronizar_si_hay_esquema(), mantenimiento_al_iniciar(), configurar_logging(), url_pagina(), create_app(), _instalar_plantillas(), test_los_scripts_se_sirven_como_javascript_aunque_windows_diga_otra_cosa()

### Community 30 - "auth.py"
Cohesion: 0.11
Nodes (17): acceso(), _bloqueado(), cargar_usuario(), _ip(), _registrar_fallo(), salir(), sesion_estado(), sesion_extender() (+9 more)

### Community 31 - "sesion.py"
Cohesion: 0.11
Nodes (21): estado(), estado_propuesta(), exigir_forma_de_pago(), insignia_contrasena(), json_cargar(), nivel(), tipo_emision_de(), _propuesta_json() (+13 more)

### Community 32 - "hub.py"
Cohesion: 0.11
Nodes (15): guardar_orden(), ModuloDisponible, modulos_de_usuario(), Atencion, Cifras, cifras(), inicio(), _inicio_del_dia_utc() (+7 more)

### Community 33 - "contrasenas/reglas.py"
Cohesion: 0.09
Nodes (15): a_hora_local(), _fecha(), fecha_legible(), hoy_guatemala(), limites_utc(), nivel_alerta(), numero_contrasena(), rango() (+7 more)

### Community 34 - "registro"
Cohesion: 0.17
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

### Community 39 - "sellos.py"
Cohesion: 0.07
Nodes (25): armar(), concatenar(), contar_paginas(), imagen_pagina(), PdfInvalido, ajustar(), ancho_texto(), _cadena() (+17 more)

### Community 41 - "emblema-canella.js"
Cohesion: 0.15
Nodes (5): contenedor, iniciar(), animar(), pintar(), TINTE

### Community 42 - "test_admin_usuarios.py"
Cohesion: 0.32
Nodes (7): _abrir_edicion_del_operador(), _elegir_rol(), _opcion(), _rol_en_base(), test_confirmar_si_da_el_rol_de_administrador(), test_guardar_sin_tocar_el_rol_no_pide_confirmacion(), test_marcar_administrador_pide_confirmacion_y_cancelar_no_guarda_nada()

### Community 43 - "crear_usuario"
Cohesion: 0.08
Nodes (29): crear_usuario(), entrar(), test_admin_no_deshabilita_a_otro_admin(), test_bloqueo_por_intentos_incluso_sin_usuario_local(), test_bloqueo_vence(), test_contrasena_incorrecta(), test_csrf_activo_en_formularios_y_api(), test_deshabilitado_en_hub_no_entra() (+21 more)

### Community 44 - "instalar_pruebas.ps1"
Cohesion: 0.19
Nodes (5): Assert-Salida(), Find-Python(), Get-VersionPython(), Install-Servicio(), Write-Hecho()

### Community 45 - "entrar"
Cohesion: 0.26
Nodes (9): entrar(), test_los_botones_del_encabezado_no_tapan_el_titulo(), test_aviso_de_sesion_por_vencer_y_extender(), test_deshabilitar_un_modulo_pide_confirmacion_y_cancelar_no_cambia_nada(), test_login_correcto_lleva_al_inicio_sin_errores_js(), test_login_incorrecto_avisa_en_espanol_y_no_entra(), test_ojo_muestra_y_oculta_la_contrasena(), test_operador_entra_a_un_modulo_asignado() (+1 more)

### Community 46 - "test_migraciones.py"
Cohesion: 0.10
Nodes (9): incluir_en_migracion(), app_vacia(), _conservar_logging(), _diferencias(), _tablas(), test_downgrade_deshace_todo_y_se_puede_volver_a_aplicar(), test_ignora_tablas_de_modulos_no_cargados(), test_sigue_detectando_tablas_nuevas_de_los_modulos_cargados() (+1 more)

### Community 48 - "test_interfaz.py"
Cohesion: 0.09
Nodes (6): _ids_en_menu(), _ids_en_pantalla(), test_el_orden_de_las_tarjetas_se_guarda_y_lo_sigue_el_menu(), test_portada_saluda_con_fecha_y_cifras(), test_tarjeta_muestra_ultima_ejecucion_y_titulo_de_seccion(), test_un_modulo_asignado_despues_aparece_al_final()

### Community 49 - "historial.py"
Cohesion: 0.21
Nodes (12): a_utc(), convertir_procesados(), convertir_rechazados(), CorreoImportado, _empresa(), _fecha_corte(), _grupos(), _identificador() (+4 more)

### Community 50 - "config.py"
Cohesion: 0.27
Nodes (7): _bool(), Config, DevelopmentConfig, _env(), _lista(), ProductionConfig, TestingConfig

### Community 51 - "integraciones/stod.py"
Cohesion: 0.09
Nodes (10): Identidad, _cadena_conexion(), conexion_stod(), instalar(), ProveedorSimulado, ProveedorStod, StodNoDisponible, verificar_hash_membership() (+2 more)

### Community 52 - "extensions.py"
Cohesion: 0.18
Nodes (5): ArchivoDiarioHandler, buscar_logs(), _leer_inverso(), _nivel_num(), test_cambiar_el_nivel_se_guarda_y_queda_en_el_log()

### Community 53 - "puede_administrar"
Cohesion: 0.32
Nodes (5): nivel_actual(), puede_administrar(), puede_operar(), envoltura(), test_fuera_de_un_modulo_no_se_puede_operar_ni_administrar()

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
Cohesion: 0.07
Nodes (34): Notificacion, _admins_con_correo(), Cambio, describir(), despachar(), tarea(), ejemplo(), enviar() (+26 more)

### Community 61 - "interaccion.js"
Cohesion: 0.36
Nodes (5): confirmar(), mostrarCargando(), mostrarPantalla(), pedirConfirmacion(), spinner()

### Community 62 - "cccaddy.sh"
Cohesion: 0.36
Nodes (11): _cc_fit(), _cc_rule(), _ccc_cargar(), _ccc_draw(), _ccc_edad(), _ccc_log(), _ccc_login(), _ccc_ps() (+3 more)

### Community 63 - "env.py"
Cohesion: 0.25
Nodes (5): get_engine(), get_engine_url(), get_metadata(), run_migrations_offline(), run_migrations_online()

### Community 64 - "modo_envio"
Cohesion: 0.29
Nodes (5): modo_envio(), ModoEnvio, _modo_envio(), test_el_administrador_cambia_el_modo_de_envio(), test_el_cajero_no_cambia_el_modo_de_envio()

### Community 65 - "_tabla"
Cohesion: 0.40
Nodes (4): _filas(), _tabla(), test_filtrar_usuarios_por_modulo_y_nivel(), test_la_lista_muestra_el_nivel_de_cada_modulo()

### Community 66 - "notificaciones.py"
Cohesion: 0.10
Nodes (20): gerente_del_detalle(), GerenteDetalle, Gerentes, _gerentes_con_aviso(), gerentes_de(), _SinStod, FuenteStod, StodNoDisponible (+12 more)

### Community 72 - "contrasenas/stod.py"
Cohesion: 0.16
Nodes (8): ConfiguracionIncompleta, ConfiguracionStod, leer(), _valor(), config_stod(), stod_vista(), tesoreria(), test_si_falta_configuracion_de_stod_dice_cual()

### Community 80 - "js/inicio.js"
Cohesion: 0.31
Nodes (8): anunciar(), aviso, contenedor, guardar(), moverConAnimacion(), ordenarMenu(), sinMovimiento, soltar()

### Community 81 - "typing"
Cohesion: 0.08
Nodes (12): BuzonEws, BuzonNoDisponible, _usar_proxy(), send(), Configuracion, ConfiguracionIncompleta, leer(), _valor() (+4 more)

### Community 82 - "stod"
Cohesion: 0.18
Nodes (12): stod(), test_actualiza_datos_desde_stod(), test_admin_solo_registra_usuarios_aunque_fuerce_el_rol(), test_prerregistro_valida_contra_stod(), test_registrar_exige_nombre_y_apellido(), test_revalidacion_api_responde_401(), test_revalidacion_cierra_sesion_si_se_inactiva_en_stod(), test_revalidacion_con_stod_caido_mantiene_la_sesion() (+4 more)

### Community 84 - "firma.js"
Cohesion: 0.67
Nodes (5): actualizar(), enlaceTelefono(), marca(), poner(), valor()

### Community 97 - "test_expedientes_sellos.py"
Cohesion: 0.36
Nodes (8): test_poner_escribir_mover_recargar_y_generar_con_sello(), test_sello_en_la_factura_adjunta(), _valor_sello(), _orden(), _orden_menu(), test_arrastrar_una_tarjeta_la_reordena_y_se_guarda(), test_con_el_teclado_tambien_se_ordena(), test_el_menu_sigue_el_orden_aunque_el_html_venga_compacto()

### Community 98 - "smtp.py"
Cohesion: 0.08
Nodes (14): CorreoNoEnviado, Enviador, enviador(), registrar_enviador(), EnviadorSimulado, EnviadorSmtp, _explicar(), instalar() (+6 more)

### Community 100 - "e2e/conftest.py"
Cohesion: 0.14
Nodes (8): StodPruebas, _ConexionFalsa, _CursorFalso, test_autorizadores_de_una_empresa(), test_gerente_vigente_por_lotes_de_500(), test_ids_vacios_o_invalidos_no_consultan_stod(), test_si_stod_no_responde_el_error_es_claro_y_sin_datos_tecnicos(), test_stod_rechaza_todo_lo_que_no_sea_una_consulta()

### Community 101 - "autorizacion.py"
Cohesion: 0.24
Nodes (12): respuesta_denegada(), solo_administradores(), envoltura(), es_peticion_api(), respuesta_cierre(), _instalar_errores(), _csrf(), _demasiado_grande() (+4 more)

### Community 107 - "firma.js"
Cohesion: 0.40
Nodes (4): _input(), test_acceso_foco_en_usuario_al_abrir(), test_acceso_permite_mostrar_la_contrasena(), test_tras_contrasena_incorrecta_el_foco_va_a_la_contrasena()

### Community 109 - "tests/conftest.py"
Cohesion: 0.19
Nodes (9): admin(), aislar_peticiones(), app(), autorizado(), client(), entrar_como(), _entrar(), sin_permiso() (+1 more)

### Community 112 - "autorizacion.py"
Cohesion: 0.10
Nodes (9): revalidar_sesion(), controlar_acceso(), instalar(), respuesta_modulo_no_disponible(), respuesta_no_autenticado(), Modulo, alcanza(), Nivel (+1 more)

### Community 113 - "command"
Cohesion: 0.16
Nodes (15): condiciones_manuales(), normal(), tipo_emision(), _propuesta_emision(), test_automatica_solo_con_todos_los_numeros_comprobados(), test_con_alertas_la_emision_es_manual(), test_emision_segun_condicion_de_pago_de_sap(), test_factura_de_entrega_anterior_no_se_exige() (+7 more)

### Community 116 - "expedientes_seguros/configuracion.py"
Cohesion: 0.04
Nodes (33): probar_correo(), ceco_por_defecto(), ConfigCorreo, ConfigSap, ConfiguracionIncompleta, correo(), _identificador(), retencion_dias() (+25 more)

### Community 121 - "modo_envio"
Cohesion: 0.23
Nodes (4): opciones_servidor(), test_con_proxy_confia_en_su_ip_real_y_https(), test_sin_variables_escucha_solo_en_el_equipo(), test_variables_vacias_usan_los_valores_por_defecto()

### Community 123 - "roles.py"
Cohesion: 0.40
Nodes (4): dominio(), es_mensaje_automatico(), remitente_permitido(), test_mensajes_automaticos_y_remitentes()

### Community 124 - "formularios.py"
Cohesion: 0.31
Nodes (5): _campo_nombre(), FormAcceso, FormPrerregistro, FormUsuario, _limpiar_espacios()

### Community 126 - "json"
Cohesion: 0.50
Nodes (4): _sembrar(), test_elegir_un_gerente_filtra_sin_pulsar_filtrar(), test_filtrar_abrir_un_detalle_y_volver_con_los_filtros(), test_pulsar_una_tarjeta_filtra_y_volver_a_pulsarla_quita_el_filtro()

### Community 127 - "servidor.py"
Cohesion: 0.19
Nodes (9): _informe_md(), main(), _nombre_archivo(), recorrer(), _ruta(), crear_app_qa(), main(), _olvidar_env_real() (+1 more)

### Community 129 - "Ejecucion"
Cohesion: 0.18
Nodes (3): ResumenEjecucion, Ejecucion, test_ejecuciones_la_fila_abre_el_detalle_y_muestra_el_error()

## Knowledge Gaps
- **53 thin communities (<3 nodes) omitted from report** — run `graphify query` to explore isolated nodes.

## Suggested Questions
_Questions this graph is uniquely positioned to answer:_

- **Why does `Usuario` connect `Usuario` to `hub.py`, `test_acceso.py`, `test_expedientes_seguros.py`, `test_logs_ejecuciones.py`, `admin.py`, `test_admin_usuarios.py`, `crear_usuario`, `core/cli.py`, `tests/conftest.py`, `autorizacion.py`, `test_interfaz.py`, `ejecuciones.py`, `test_notificaciones.py`, `auth.py`, `servidor.py`?**
  _High betweenness centrality (0.053) - this node is a cross-community bridge._
- **Are the 18 inferred relationships involving `Usuario` (e.g. with `_aplicar_permisos()` and `_avisar_resultado()`) actually correct?**
  _`Usuario` has 18 INFERRED edges - model-reasoned connections that need verification._
- **Should `test_expedientes_seguros.py` be split into smaller, more focused modules?**
  _Cohesion score 0.04891684136967156 - nodes in this community are weakly interconnected._
- **Why does `crear_usuario()` connect `crear_usuario` to `test_expedientes_seguros.py`, `test_acceso.py`, `aseguradoras.py`, `test_expedientes_sellos.py`, `admin.py`, `corte_caja/views.py`, `test_corte_caja.py`, `Usuario`, `Paquete`, `corte_caja/servicios.py`, `sesion.py`, `test_interfaz.py`, `evaluar_checklist`, `test_notificaciones.py`, `modo_envio`, `_tabla`, `contrasenas/stod.py`, `stod`, `tests/conftest.py`?**
  _High betweenness centrality (0.044) - this node is a cross-community bridge._
- **Are the 41 inferred relationships involving `Paquete` (e.g. with `aseguradora_eliminar()` and `adjuntos_de()`) actually correct?**
  _`Paquete` has 41 INFERRED edges - model-reasoned connections that need verification._
- **Should `test_acceso.py` be split into smaller, more focused modules?**
  _Cohesion score 0.044897959183673466 - nodes in this community are weakly interconnected._
- **Why does `get_logger()` connect `logs.py` to `hub.py`, `contrasenas/reglas.py`, `registro`, `aseguradoras.py`, `usuario_nuevo`, `autorizacion.py`, `test_logs_ejecuciones.py`, `admin.py`, `core/cli.py`, `corte_caja/views.py`, `autorizacion.py`, `expedientes_seguros/servicios.py`, `integraciones/stod.py`, `ejecuciones.py`, `Paquete`, `test_notificaciones.py`, `app/__init__.py`, `auth.py`?**
  _High betweenness centrality (0.017) - this node is a cross-community bridge._