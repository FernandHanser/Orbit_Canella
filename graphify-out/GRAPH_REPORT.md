# Graph Report - AUTOMATE_CANELLA  (2026-11-28)

## Corpus Check
- 105 files · ~132,580 words
- Verdict: corpus is large enough that graph structure adds value.
- Unclassified: 13 file(s) not represented in the graph (top: (none) 4, .css 4, .ini 2)

## Summary
- 1788 nodes · 3982 edges · 113 communities (69 shown, 44 thin omitted)
- Extraction: 96% EXTRACTED · 4% INFERRED · 0% AMBIGUOUS · INFERRED: 158 edges (avg confidence: 0.91)
- Token cost: 0 input · 0 output

## Graph Freshness
- Built from commit: `af64745d`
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
- autorizacion.py
- logs.py
- serve.py
- test_corte_caja.py
- envio.py
- Usuario
- corte_caja/cli.py
- expedientes_seguros/views.py
- Ejecucion
- stod.py
- Modulo
- recorrido.py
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
- entrar
- instalar_pruebas.ps1
- entrar
- test_migraciones.py
- test_interfaz.py
- historial.py
- config.py
- auth.py
- buscar_logs
- archivador.py
- plantillas/instalar_pruebas.ps1
- registro
- sesion.js
- correos.js
- BuzonFalso
- SmtpFalso
- puede_administrar
- interaccion.js
- cccaddy.sh
- env.py
- typing
- crear_usuario
- Identidad
- menu.js
- checklist.js
- inicio.js
- parallax-acceso.js
- Pendiente
- js/inicio.js
- sesion.py
- stod
- cccaddy_remoto.ps1
- modo_envio
- get_logger
- generar_esquema.py
- e2e/test_corte_caja.py
- es_peticion_api
- identidad.py
- aislar_peticiones
- _input

## God Nodes (most connected - your core abstractions)
1. `crear_usuario()` - 54 edges
2. `Usuario` - 51 edges
3. `get_logger()` - 36 edges
4. `create_app()` - 34 edges
5. `ejecutar_tarea()` - 29 edges
6. `registro()` - 28 edges
7. `entrar()` - 25 edges
8. `Modulo` - 23 edges
9. `datos_formulario()` - 22 edges
10. `Ejecucion` - 21 edges

## Surprising Connections (you probably didn't know these)
- `test_los_scripts_se_sirven_como_javascript_aunque_windows_diga_otra_cosa()` --calls--> `create_app()`  [EXTRACTED]
  tests/test_acceso.py → app/__init__.py
- `test_el_administrador_del_hub_administra_sus_modulos_y_solo_esos()` --calls--> `PermisoModulo`  [EXTRACTED]
  tests/test_acceso.py → app/core/models.py
- `test_alcanza_compara_niveles()` --calls--> `alcanza()`  [EXTRACTED]
  tests/test_acceso.py → app/core/roles.py
- `test_carrera_resuelta_por_el_indice_se_reporta_como_en_curso()` --uses--> `EjecucionEnCurso`  [INFERRED]
  tests/test_logs_ejecuciones.py → app/core/ejecuciones.py
- `test_ejecucion_vigente_rechaza_la_nueva_sin_registrarla()` --uses--> `EjecucionEnCurso`  [INFERRED]
  tests/test_logs_ejecuciones.py → app/core/ejecuciones.py

## Import Cycles
- 2-file cycle: `app/modulos/expedientes_seguros/__init__.py -> app/modulos/expedientes_seguros/aseguradoras.py -> app/modulos/expedientes_seguros/__init__.py`
- 2-file cycle: `app/modulos/expedientes_seguros/__init__.py -> app/modulos/expedientes_seguros/cli.py -> app/modulos/expedientes_seguros/__init__.py`
- 2-file cycle: `app/modulos/corte_caja/__init__.py -> app/modulos/corte_caja/cli.py -> app/modulos/corte_caja/__init__.py`
- 2-file cycle: `app/modulos/corte_caja/__init__.py -> app/modulos/corte_caja/directorio.py -> app/modulos/corte_caja/__init__.py`
- 3-file cycle: `app/modulos/expedientes_seguros/__init__.py -> app/modulos/expedientes_seguros/aseguradoras.py -> app/modulos/expedientes_seguros/servicios.py -> app/modulos/expedientes_seguros/__init__.py`
- 3-file cycle: `app/modulos/expedientes_seguros/__init__.py -> app/modulos/expedientes_seguros/aseguradoras.py -> app/modulos/expedientes_seguros/views.py -> app/modulos/expedientes_seguros/__init__.py`
- 3-file cycle: `app/modulos/expedientes_seguros/__init__.py -> app/modulos/expedientes_seguros/cli.py -> app/modulos/expedientes_seguros/views.py -> app/modulos/expedientes_seguros/__init__.py`
- 3-file cycle: `app/modulos/corte_caja/__init__.py -> app/modulos/corte_caja/cli.py -> app/modulos/corte_caja/historial.py -> app/modulos/corte_caja/__init__.py`
- 3-file cycle: `app/modulos/corte_caja/__init__.py -> app/modulos/corte_caja/cli.py -> app/modulos/corte_caja/views.py -> app/modulos/corte_caja/__init__.py`
- 3-file cycle: `app/modulos/corte_caja/__init__.py -> app/modulos/corte_caja/directorio.py -> app/modulos/corte_caja/views.py -> app/modulos/corte_caja/__init__.py`
- 4-file cycle: `app/modulos/expedientes_seguros/__init__.py -> app/modulos/expedientes_seguros/aseguradoras.py -> app/modulos/expedientes_seguros/views.py -> app/modulos/expedientes_seguros/servicios.py -> app/modulos/expedientes_seguros/__init__.py`
- 4-file cycle: `app/modulos/expedientes_seguros/__init__.py -> app/modulos/expedientes_seguros/cli.py -> app/modulos/expedientes_seguros/views.py -> app/modulos/expedientes_seguros/servicios.py -> app/modulos/expedientes_seguros/__init__.py`

## Communities (113 total, 44 thin omitted)

### Community 0 - "test_expedientes_seguros.py"
Cohesion: 0.05
Nodes (31): Factura, checklist_de(), guardar_modo_envio(), cajero(), datos_formulario(), entorno(), EnviadorFalso, smtp() (+23 more)

### Community 1 - "test_acceso.py"
Cohesion: 0.04
Nodes (8): _con_nivel(), test_alcanza_compara_niveles(), test_database_url_es_obligatoria(), test_el_administrador_del_hub_administra_sus_modulos_y_solo_esos(), test_el_ejemplo_muestra_solo_lectura_a_quien_supervisa(), test_los_scripts_se_sirven_como_javascript_aunque_windows_diga_otra_cosa(), test_proveedor_simulado_solo_en_pruebas(), test_quien_supervisa_ve_pero_no_ejecuta()

### Community 2 - "aseguradoras.py"
Cohesion: 0.09
Nodes (26): solo_quien_administra(), aseguradora_editar(), aseguradora_eliminar(), aseguradora_nueva(), aseguradoras(), checklist(), _codigos(), _errores_checklist() (+18 more)

### Community 3 - "sap.py"
Cohesion: 0.07
Nodes (18): ceco_por_defecto(), ConfigSap, ConfiguracionIncompleta, _identificador(), retencion_dias(), sap(), servidor_anexos(), _valor() (+10 more)

### Community 4 - "expedientes_seguros/reglas.py"
Cohesion: 0.05
Nodes (32): Adjunto, aplicar_plantilla(), correo_eml(), correo_invalido(), correo_saliente(), direcciones(), es_dpi(), es_factura() (+24 more)

### Community 5 - "test_logs_ejecuciones.py"
Cohesion: 0.08
Nodes (37): ejecutar_tarea(), mantenimiento_al_iniciar(), _ejecucion_con_error(), _ejecucion_en_curso(), _ejecucion_sin_cambios(), _eventos(), _registrar(), test_accesos_denegados_quedan_registrados() (+29 more)

### Community 6 - "corte_caja/reglas.py"
Cohesion: 0.06
Nodes (38): _fecha_corte(), carpeta_destino(), clasificar(), dominio(), Error, _error_de_fecha(), es_adjunto_ignorable(), es_mensaje_automatico() (+30 more)

### Community 7 - "admin.py"
Cohesion: 0.10
Nodes (25): _aplicar_permisos(), _contexto_admin(), ejecucion_detalle(), ejecuciones(), logs(), modulo_estado(), modulos(), modulos_sincronizar() (+17 more)

### Community 8 - "ejecuciones.py"
Cohesion: 0.11
Nodes (15): ContextoEjecucion, ejecucion(), _en_curso(), _iniciar(), marcar_interrumpidas(), mensaje_de_error(), _rechazar(), _serializar() (+7 more)

### Community 9 - "Correo"
Cohesion: 0.17
Nodes (6): Buzon, Correo, Archivo, Clasificacion, html_rechazo(), _Procesador

### Community 10 - "02_esquema.sql"
Cohesion: 0.10
Nodes (34): alembic_version, CORTE_CAJA_ARCHIVOS, CORTE_CAJA_CORREOS, CORTE_CAJA_EMPRESAS, EXPEDIENTES_SEGUROS_ASEGURADORAS, EXPEDIENTES_SEGUROS_CODIGOS, EXPEDIENTES_SEGUROS_DOCUMENTOS, EXPEDIENTES_SEGUROS_PAQUETES (+26 more)

### Community 11 - "ServidorQA"
Cohesion: 0.12
Nodes (9): errores_js(), servidor(), servidor_aparte(), _crear(), crear_app_qa(), main(), _olvidar_env_real(), ServidorQA (+1 more)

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
Cohesion: 0.06
Nodes (36): _campo_nombre(), _limpiar_espacios(), caja_de(), CajaDirectorio, _coincide_nombre(), correos(), dia_inicial(), es_de_la_caja() (+28 more)

### Community 16 - "EjecucionEnCurso"
Cohesion: 0.12
Nodes (8): EjecucionEnCurso, ResumenEjecucion, ultimas_ejecuciones(), crear_ejecucion(), estado(), ejecutar(), inicio(), test_tarea_puede_terminar_sin_cambios()

### Community 17 - "visor.js"
Cohesion: 0.19
Nodes (24): actualizarChecklist(), actualizarContador(), alternar(), asignar(), asignarPorAsignar(), avisarCompleto(), cancelarTodo(), cerrarYIr() (+16 more)

### Community 18 - "expedientes_seguros/servicios.py"
Cohesion: 0.09
Nodes (25): sha256(), Paquete, Anexo, Llamada, adjuntos_de(), _ahora(), armar_paquete(), aseguradora_de() (+17 more)

### Community 19 - "autorizacion.py"
Cohesion: 0.14
Nodes (7): controlar_acceso(), instalar(), respuesta_modulo_no_disponible(), respuesta_no_autenticado(), alcanza(), Nivel, Rol

### Community 20 - "logs.py"
Cohesion: 0.15
Nodes (11): configurar_logging(), ContextoFilter, _hora_local(), JsonFormatter, _modulo_desde_registro(), sanear_datos(), sanear_texto(), SinAccesosHttpFilter (+3 more)

### Community 21 - "serve.py"
Cohesion: 0.25
Nodes (4): opciones_servidor(), test_con_proxy_confia_en_su_ip_real_y_https(), test_sin_variables_escucha_solo_en_el_equipo(), test_variables_vacias_usan_los_valores_por_defecto()

### Community 22 - "test_corte_caja.py"
Cohesion: 0.18
Nodes (22): Adjunto, _cajas_ejemplo(), correo(), _fila(), procesar(), test_adjuntos_auxiliares_se_archivan_junto_al_corte(), test_cada_empresa_usa_su_plantilla_de_carpetas(), test_configuracion_incompleta_falla_con_mensaje_claro() (+14 more)

### Community 23 - "envio.py"
Cohesion: 0.09
Nodes (14): probar_correo(), ConfigCorreo, correo(), CorreoNoEnviado, Enviador, EnviadorSmtp, _explicar(), _temporal() (+6 more)

### Community 24 - "Usuario"
Cohesion: 0.09
Nodes (5): puede_cambiar_estado(), puede_cambiar_rol(), puede_editar(), Usuario, test_iniciales_y_color_estable()

### Community 25 - "corte_caja/cli.py"
Cohesion: 0.19
Nodes (9): _buscar(), cajas_importar(), empresa_agregar(), empresa_modificar(), empresas(), historial_importar(), _plantilla_valida(), _registrar() (+1 more)

### Community 26 - "expedientes_seguros/views.py"
Cohesion: 0.16
Nodes (16): checklist(), ruta_anexo(), buscar(), _cargar(), correo(), descargar(), _disposicion(), _entero() (+8 more)

### Community 28 - "stod.py"
Cohesion: 0.15
Nodes (7): _cadena_conexion(), conexion_stod(), instalar(), ProveedorStod, StodNoDisponible, verificar_hash_membership(), test_verificacion_hash_membership()

### Community 29 - "Modulo"
Cohesion: 0.14
Nodes (4): sincronizar_si_hay_esquema(), incluir_en_migracion(), instalar_cabeceras(), create_app()

### Community 31 - "recorrido.py"
Cohesion: 0.36
Nodes (5): _informe_md(), main(), _nombre_archivo(), recorrer(), _ruta()

### Community 32 - "hub.py"
Cohesion: 0.12
Nodes (14): guardar_orden(), ModuloDisponible, modulos_de_usuario(), Atencion, Cifras, cifras(), inicio(), _inicio_del_dia_utc() (+6 more)

### Community 33 - "tests/conftest.py"
Cohesion: 0.18
Nodes (9): admin(), app(), autorizado(), client(), contar_consultas(), entrar_como(), _entrar(), sin_permiso() (+1 more)

### Community 34 - "registro"
Cohesion: 0.18
Nodes (5): cargar_modulos(), DefinicionModulo, _descubrir(), RegistroModulos, test_definicion_de_modulo_validada()

### Community 35 - "test_sesion.py"
Cohesion: 0.20
Nodes (7): _mover(), test_api_con_sesion_vencida_responde_401(), test_consultar_estado_no_cuenta_como_actividad(), test_extender_renueva_la_inactividad(), test_formulario_con_sesion_vencida_lleva_al_login_y_no_a_un_400(), test_inactividad_cierra_con_motivo_y_vuelve_a_la_pagina(), test_la_actividad_renueva_y_la_jornada_no()

### Community 37 - "desplegar"
Cohesion: 0.07
Nodes (29): concurrency, cancel-in-progress, group, name, needs, runs-on, steps, timeout-minutes (+21 more)

### Community 38 - "pathlib"
Cohesion: 0.10
Nodes (12): test_con_bom_para_powershell_5(), test_el_puerto_interno_lo_pone_el_instalador(), test_el_workflow_despliega_solo_si_pasan_las_pruebas(), test_instala_todos_los_requirements(), test_powershell_sin_errores_de_sintaxis(), _valor(), test_con_bom_para_powershell_5(), test_el_puerto_interno_lo_pone_el_instalador() (+4 more)

### Community 39 - "documentos.py"
Cohesion: 0.12
Nodes (14): armar(), concatenar(), contar_paginas(), imagen_pagina(), leer(), PdfInvalido, _armar_combinado(), anchos() (+6 more)

### Community 41 - "emblema-canella.js"
Cohesion: 0.15
Nodes (5): contenedor, iniciar(), animar(), pintar(), TINTE

### Community 42 - "test_admin_usuarios.py"
Cohesion: 0.32
Nodes (7): _abrir_edicion_del_operador(), _elegir_rol(), _opcion(), _rol_en_base(), test_confirmar_si_da_el_rol_de_administrador(), test_guardar_sin_tocar_el_rol_no_pide_confirmacion(), test_marcar_administrador_pide_confirmacion_y_cancelar_no_guarda_nada()

### Community 43 - "entrar"
Cohesion: 0.11
Nodes (19): entrar(), _cliente(), test_admin_asigna_y_retira_acceso(), test_admin_deshabilita_usuario_y_cierra_su_sesion(), test_bloqueo_por_intentos_incluso_sin_usuario_local(), test_bloqueo_vence(), test_catalogo_solo_superadmin(), test_contrasena_incorrecta() (+11 more)

### Community 44 - "instalar_pruebas.ps1"
Cohesion: 0.19
Nodes (5): Assert-Salida(), Find-Python(), Get-VersionPython(), Install-Servicio(), Write-Hecho()

### Community 45 - "entrar"
Cohesion: 0.24
Nodes (13): entrar(), _orden(), _orden_menu(), test_arrastrar_una_tarjeta_la_reordena_y_se_guarda(), test_con_el_teclado_tambien_se_ordena(), test_el_menu_sigue_el_orden_aunque_el_html_venga_compacto(), test_aviso_de_sesion_por_vencer_y_extender(), test_deshabilitar_un_modulo_pide_confirmacion_y_cancelar_no_cambia_nada() (+5 more)

### Community 46 - "test_migraciones.py"
Cohesion: 0.11
Nodes (8): app_vacia(), _conservar_logging(), _diferencias(), _tablas(), test_downgrade_deshace_todo_y_se_puede_volver_a_aplicar(), test_ignora_tablas_de_modulos_no_cargados(), test_sigue_detectando_tablas_nuevas_de_los_modulos_cargados(), test_upgrade_desde_cero_deja_el_mismo_esquema_que_los_modelos()

### Community 48 - "test_interfaz.py"
Cohesion: 0.09
Nodes (8): PermisoModulo, _sembrar(), _ids_en_menu(), _ids_en_pantalla(), test_el_orden_de_las_tarjetas_se_guarda_y_lo_sigue_el_menu(), test_portada_saluda_con_fecha_y_cifras(), test_tarjeta_muestra_ultima_ejecucion_y_titulo_de_seccion(), test_un_modulo_asignado_despues_aparece_al_final()

### Community 49 - "historial.py"
Cohesion: 0.18
Nodes (14): a_utc(), convertir_procesados(), convertir_rechazados(), CorreoImportado, _empresa(), _grupos(), _identificador(), _nombres() (+6 more)

### Community 50 - "config.py"
Cohesion: 0.26
Nodes (7): _bool(), Config, DevelopmentConfig, _env(), _lista(), ProductionConfig, TestingConfig

### Community 51 - "auth.py"
Cohesion: 0.13
Nodes (15): acceso(), _bloqueado(), cargar_usuario(), _ip(), _registrar_fallo(), revalidar_sesion(), salir(), sesion_estado() (+7 more)

### Community 52 - "buscar_logs"
Cohesion: 0.18
Nodes (5): ArchivoDiarioHandler, buscar_logs(), _leer_inverso(), _nivel_num(), test_cambiar_el_nivel_se_guarda_y_queda_en_el_log()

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

### Community 60 - "puede_administrar"
Cohesion: 0.15
Nodes (9): url_pagina(), nivel_actual(), puede_administrar(), puede_operar(), envoltura(), _instalar_plantillas(), _contexto(), test_fuera_de_un_modulo_no_se_puede_operar_ni_administrar() (+1 more)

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

### Community 65 - "crear_usuario"
Cohesion: 0.12
Nodes (15): crear_usuario(), test_admin_no_deshabilita_a_otro_admin(), test_prerregistro_de_inactivo_en_stod_avisa(), test_supervisa_forzado_en_un_modulo_que_no_lo_admite_se_ignora(), test_un_supervisa_que_ya_tenia_no_se_pierde_al_guardar(), test_cli_importa_el_historial_sin_duplicar(), test_directorio_de_tiendas(), test_directorio_pagina_de_15_en_15_y_conserva_la_busqueda() (+7 more)

### Community 66 - "Identidad"
Cohesion: 0.27
Nodes (4): Identidad, normalizar_usuario(), ProveedorSimulado, test_nombre_visible()

### Community 72 - "Pendiente"
Cohesion: 0.20
Nodes (6): Pendiente, bandeja(), FilaBandeja, test_bandeja_excluye_las_armadas_y_marca_la_antiguedad(), test_bandeja_muestra_todas_las_activas_sin_ventana_de_dias(), pendientes()

### Community 80 - "js/inicio.js"
Cohesion: 0.31
Nodes (8): anunciar(), aviso, contenedor, guardar(), moverConAnimacion(), ordenarMenu(), sinMovimiento, soltar()

### Community 81 - "sesion.py"
Cohesion: 0.31
Nodes (5): inactividad_s(), iniciar(), maxima_s(), restante(), verificar()

### Community 82 - "stod"
Cohesion: 0.18
Nodes (12): stod(), test_actualiza_datos_desde_stod(), test_admin_solo_registra_usuarios_aunque_fuerce_el_rol(), test_prerregistro_valida_contra_stod(), test_registrar_exige_nombre_y_apellido(), test_revalidacion_api_responde_401(), test_revalidacion_cierra_sesion_si_se_inactiva_en_stod(), test_revalidacion_con_stod_caido_mantiene_la_sesion() (+4 more)

### Community 84 - "modo_envio"
Cohesion: 0.29
Nodes (5): modo_envio(), ModoEnvio, _modo_envio(), test_el_administrador_cambia_el_modo_de_envio(), test_el_cajero_no_cambia_el_modo_de_envio()

### Community 86 - "get_logger"
Cohesion: 0.18
Nodes (6): _exigir_habilitado(), ModuloDeshabilitado, get_logger(), test_logs_abre_sin_debug_y_todos_lo_incluye(), test_no_se_registran_contrasenas(), test_paginacion_de_logs()

### Community 100 - "e2e/test_corte_caja.py"
Cohesion: 0.20
Nodes (4): test_los_botones_del_encabezado_no_tapan_el_titulo(), _caja(), _existe(), test_eliminar_una_tienda_pide_confirmacion_y_cancelar_no_borra()

### Community 101 - "es_peticion_api"
Cohesion: 0.24
Nodes (12): respuesta_denegada(), solo_administradores(), envoltura(), es_peticion_api(), respuesta_cierre(), _instalar_errores(), _csrf(), _demasiado_grande() (+4 more)

### Community 107 - "_input"
Cohesion: 0.40
Nodes (4): _input(), test_acceso_foco_en_usuario_al_abrir(), test_acceso_permite_mostrar_la_contrasena(), test_tras_contrasena_incorrecta_el_foco_va_a_la_contrasena()

## Knowledge Gaps
- **44 thin communities (<3 nodes) omitted from report** — run `graphify query` to explore isolated nodes.

## Suggested Questions
_Questions this graph is uniquely positioned to answer:_

- **Why does `crear_usuario()` connect `crear_usuario` to `test_expedientes_seguros.py`, `tests/conftest.py`, `test_acceso.py`, `aseguradoras.py`, `aislar_peticiones`, `entrar`, `test_interfaz.py`, `stod`, `expedientes_seguros/servicios.py`, `modo_envio`, `test_corte_caja.py`, `registro`, `Usuario`?**
  _High betweenness centrality (0.036) - this node is a cross-community bridge._
- **Are the 13 inferred relationships involving `Usuario` (e.g. with `_aplicar_permisos()` and `puede_cambiar_estado()`) actually correct?**
  _`Usuario` has 13 INFERRED edges - model-reasoned connections that need verification._
- **Should `test_expedientes_seguros.py` be split into smaller, more focused modules?**
  _Cohesion score 0.04858757062146893 - nodes in this community are weakly interconnected._
- **Why does `Usuario` connect `Usuario` to `hub.py`, `tests/conftest.py`, `crear_usuario`, `test_acceso.py`, `test_expedientes_seguros.py`, `test_logs_ejecuciones.py`, `admin.py`, `ejecuciones.py`, `test_admin_usuarios.py`, `ServidorQA`, `core/cli.py`, `test_interfaz.py`, `autorizacion.py`, `auth.py`?**
  _High betweenness centrality (0.035) - this node is a cross-community bridge._
- **Are the 2 inferred relationships involving `create_app()` (e.g. with `modulos_de_usuario()` and `incluir_en_migracion()`) actually correct?**
  _`create_app()` has 2 INFERRED edges - model-reasoned connections that need verification._
- **Should `test_acceso.py` be split into smaller, more focused modules?**
  _Cohesion score 0.04421768707482993 - nodes in this community are weakly interconnected._
- **Why does `create_app()` connect `Modulo` to `test_acceso.py`, `test_logs_ejecuciones.py`, `ServidorQA`, `core/cli.py`, `autorizacion.py`, `logs.py`, `serve.py`, `stod.py`, `hub.py`, `tests/conftest.py`, `registro`, `test_sesion.py`, `test_migraciones.py`, `config.py`, `puede_administrar`, `get_logger`, `generar_esquema.py`, `es_peticion_api`, `aislar_peticiones`?**
  _High betweenness centrality (0.026) - this node is a cross-community bridge._