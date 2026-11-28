# Graph Report - AUTOMATE_CANELLA  (2026-11-28)

## Corpus Check
- 105 files · ~132,216 words
- Verdict: corpus is large enough that graph structure adds value.
- Unclassified: 13 file(s) not represented in the graph (top: (none) 4, .css 4, .ini 2)

## Summary
- 1783 nodes · 4067 edges · 106 communities (68 shown, 38 thin omitted)
- Extraction: 93% EXTRACTED · 7% INFERRED · 0% AMBIGUOUS · INFERRED: 276 edges (avg confidence: 0.93)
- Token cost: 0 input · 0 output

## Graph Freshness
- Built from commit: `d8e36485`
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
- test_modulo_sin_configurar_avisa_en_bandeja_y_en_visor
- expedientes_seguros/views.py
- Ejecucion
- stod.py
- Modulo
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
- crear_usuario
- instalar_pruebas.ps1
- e2e/conftest.py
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
- permisos.py
- interaccion.js
- cccaddy.sh
- env.py
- typing
- expedientes_seguros/configuracion.py
- usuario_nuevo
- menu.js
- checklist.js
- inicio.js
- parallax-acceso.js
- corte_caja/servicios.py
- js/inicio.js
- sesion.py
- stod
- cccaddy_remoto.ps1
- expedientes_seguros/models.py
- get_logger
- generar_esquema.py
- _aplicar_permisos
- es_peticion_api

## God Nodes (most connected - your core abstractions)
1. `Usuario` - 85 edges
2. `crear_usuario()` - 51 edges
3. `Paquete` - 37 edges
4. `get_logger()` - 36 edges
5. `create_app()` - 34 edges
6. `Correo` - 30 edges
7. `ejecutar_tarea()` - 29 edges
8. `registro()` - 28 edges
9. `Modulo` - 25 edges
10. `Aseguradora` - 25 edges

## Surprising Connections (you probably didn't know these)
- `test_modulo_deshabilitado_no_disponible()` --uses--> `Modulo`  [INFERRED]
  tests/test_acceso.py → app/core/models.py
- `test_autorizado_ejecuta_tarea_web()` --uses--> `Ejecucion`  [INFERRED]
  tests/test_acceso.py → app/core/models.py
- `test_quien_opera_ejecuta()` --uses--> `Ejecucion`  [INFERRED]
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

## Communities (106 total, 38 thin omitted)

### Community 0 - "test_expedientes_seguros.py"
Cohesion: 0.06
Nodes (36): Paquete, adjuntos_de(), checklist_de(), eml(), guardar_modo_envio(), paquete(), anchos(), cajero() (+28 more)

### Community 1 - "test_acceso.py"
Cohesion: 0.04
Nodes (18): _cliente(), _con_nivel(), _input(), test_acceso_foco_en_usuario_al_abrir(), test_acceso_permite_mostrar_la_contrasena(), test_admin_asigna_y_retira_acceso(), test_admin_deshabilita_usuario_y_cierra_su_sesion(), test_alcanza_compara_niveles() (+10 more)

### Community 2 - "aseguradoras.py"
Cohesion: 0.08
Nodes (27): _campo_nombre(), _limpiar_espacios(), solo_administradores(), aseguradora_editar(), aseguradora_eliminar(), aseguradora_nueva(), aseguradoras(), checklist() (+19 more)

### Community 3 - "sap.py"
Cohesion: 0.08
Nodes (22): ConfigSap, Anexo, Factura, _fecha(), Llamada, Pendiente, RepositorioSap, SapNoDisponible (+14 more)

### Community 4 - "expedientes_seguros/reglas.py"
Cohesion: 0.06
Nodes (24): Adjunto, correo_eml(), correo_invalido(), correo_saliente(), direcciones(), es_dpi(), _limpio(), mapa_paginas() (+16 more)

### Community 5 - "test_logs_ejecuciones.py"
Cohesion: 0.08
Nodes (35): ejecutar_tarea(), _ejecucion_con_error(), _ejecucion_en_curso(), _ejecucion_sin_cambios(), _eventos(), _registrar(), test_accesos_denegados_quedan_registrados(), test_accesos_http_no_llenan_el_log_central() (+27 more)

### Community 6 - "corte_caja/reglas.py"
Cohesion: 0.06
Nodes (40): carpeta_destino(), clasificar(), dominio(), Empresa, Error, _error_de_fecha(), es_adjunto_ignorable(), es_mensaje_automatico() (+32 more)

### Community 7 - "admin.py"
Cohesion: 0.21
Nodes (13): ejecucion_detalle(), ejecuciones(), logs(), modulo_estado(), modulos(), modulos_sincronizar(), _nombres_modulos(), _recordar_lista() (+5 more)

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
Nodes (21): instalar(), listar_usuarios(), logs_buscar(), modulos_listar(), modulos_sincronizar(), quitar_superadmin(), superadmin(), tareas_ejecutar() (+13 more)

### Community 13 - "test_arquitectura.py"
Cohesion: 0.09
Nodes (29): _carpetas_de_modulos(), _id_declarado(), _imports(), _modifica_configuracion_comun(), _nombre(), _resolver(), _tablas(), test_cada_modulo_tiene_sus_pruebas() (+21 more)

### Community 14 - "desplegar"
Cohesion: 0.07
Nodes (29): concurrency, cancel-in-progress, group, name, needs, runs-on, steps, timeout-minutes (+21 more)

### Community 15 - "corte_caja/views.py"
Cohesion: 0.08
Nodes (33): caja_de(), CajaDirectorio, _coincide_nombre(), correos(), dia_inicial(), es_de_la_caja(), estado_de_la_caja(), estado_del_dia() (+25 more)

### Community 16 - "EjecucionEnCurso"
Cohesion: 0.12
Nodes (9): ContextoEjecucion, EjecucionEnCurso, ultimas_ejecuciones(), crear_ejecucion(), estado(), tarea_demo(), ejecutar(), inicio() (+1 more)

### Community 17 - "visor.js"
Cohesion: 0.19
Nodes (24): actualizarChecklist(), actualizarContador(), alternar(), asignar(), asignarPorAsignar(), avisarCompleto(), cancelarTodo(), cerrarYIr() (+16 more)

### Community 18 - "expedientes_seguros/servicios.py"
Cohesion: 0.09
Nodes (18): sha256(), aplicar_plantilla(), _ahora(), armar_paquete(), buscar(), carpeta_paquete(), correo_sugerido(), crear_repositorio() (+10 more)

### Community 19 - "autorizacion.py"
Cohesion: 0.15
Nodes (8): revalidar_sesion(), controlar_acceso(), instalar(), respuesta_modulo_no_disponible(), respuesta_no_autenticado(), alcanza(), Nivel, Rol

### Community 20 - "logs.py"
Cohesion: 0.15
Nodes (11): configurar_logging(), ContextoFilter, _hora_local(), JsonFormatter, _modulo_desde_registro(), sanear_datos(), sanear_texto(), SinAccesosHttpFilter (+3 more)

### Community 21 - "serve.py"
Cohesion: 0.25
Nodes (4): opciones_servidor(), test_con_proxy_confia_en_su_ip_real_y_https(), test_sin_variables_escucha_solo_en_el_equipo(), test_variables_vacias_usan_los_valores_por_defecto()

### Community 22 - "test_corte_caja.py"
Cohesion: 0.16
Nodes (27): Adjunto, Correo, _cajas_ejemplo(), correo(), _fila(), procesar(), test_adjuntos_auxiliares_se_archivan_junto_al_corte(), test_cada_empresa_usa_su_plantilla_de_carpetas() (+19 more)

### Community 23 - "envio.py"
Cohesion: 0.09
Nodes (14): probar_correo(), ConfigCorreo, correo(), CorreoNoEnviado, Enviador, EnviadorSmtp, _explicar(), _temporal() (+6 more)

### Community 24 - "Usuario"
Cohesion: 0.10
Nodes (5): Usuario, test_admin_no_cambia_roles_ni_se_deshabilita(), test_superadmin_no_se_modifica_por_la_web(), test_supervisa_forzado_en_un_modulo_que_no_lo_admite_se_ignora(), test_iniciales_y_color_estable()

### Community 26 - "expedientes_seguros/views.py"
Cohesion: 0.12
Nodes (19): es_factura(), evaluar_checklist(), faltantes(), aseguradora_de(), checklist(), buscar(), _cargar(), correo() (+11 more)

### Community 27 - "Ejecucion"
Cohesion: 0.18
Nodes (3): ResumenEjecucion, Ejecucion, test_ejecuciones_la_fila_abre_el_detalle_y_muestra_el_error()

### Community 28 - "stod.py"
Cohesion: 0.08
Nodes (13): Identidad, normalizar_usuario(), ProveedorIdentidad, registrar_proveedor(), _cadena_conexion(), conexion_stod(), instalar(), ProveedorSimulado (+5 more)

### Community 29 - "Modulo"
Cohesion: 0.11
Nodes (6): url_pagina(), instalar_cabeceras(), create_app(), _instalar_plantillas(), _contexto(), test_los_scripts_se_sirven_como_javascript_aunque_windows_diga_otra_cosa()

### Community 31 - "servidor.py"
Cohesion: 0.16
Nodes (12): PermisoModulo, _informe_md(), main(), _nombre_archivo(), recorrer(), _ruta(), crear_app_qa(), main() (+4 more)

### Community 32 - "hub.py"
Cohesion: 0.11
Nodes (15): guardar_orden(), ModuloDisponible, modulos_de_usuario(), sincronizar_si_hay_esquema(), Atencion, Cifras, cifras(), inicio() (+7 more)

### Community 33 - "tests/conftest.py"
Cohesion: 0.19
Nodes (9): admin(), aislar_peticiones(), app(), autorizado(), client(), entrar_como(), _entrar(), sin_permiso() (+1 more)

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
Cohesion: 0.13
Nodes (9): armar(), concatenar(), contar_paginas(), imagen_pagina(), leer(), PdfInvalido, _armar_combinado(), test_imagen_de_pagina_es_jpeg() (+1 more)

### Community 41 - "emblema-canella.js"
Cohesion: 0.15
Nodes (5): contenedor, iniciar(), animar(), pintar(), TINTE

### Community 42 - "test_admin_usuarios.py"
Cohesion: 0.21
Nodes (12): _abrir_edicion_del_operador(), _elegir_rol(), _opcion(), _rol_en_base(), test_confirmar_si_da_el_rol_de_administrador(), test_guardar_sin_tocar_el_rol_no_pide_confirmacion(), test_marcar_administrador_pide_confirmacion_y_cancelar_no_guarda_nada(), _orden() (+4 more)

### Community 43 - "crear_usuario"
Cohesion: 0.08
Nodes (27): crear_usuario(), entrar(), test_admin_no_deshabilita_a_otro_admin(), test_bloqueo_por_intentos_incluso_sin_usuario_local(), test_contrasena_incorrecta(), test_csrf_activo_en_formularios_y_api(), test_deshabilitado_en_hub_no_entra(), test_inactivo_en_stod_no_entra() (+19 more)

### Community 44 - "instalar_pruebas.ps1"
Cohesion: 0.19
Nodes (5): Assert-Salida(), Find-Python(), Get-VersionPython(), Install-Servicio(), Write-Hecho()

### Community 45 - "e2e/conftest.py"
Cohesion: 0.16
Nodes (12): entrar(), test_los_botones_del_encabezado_no_tapan_el_titulo(), _caja(), _existe(), test_eliminar_una_tienda_pide_confirmacion_y_cancelar_no_borra(), test_aviso_de_sesion_por_vencer_y_extender(), test_deshabilitar_un_modulo_pide_confirmacion_y_cancelar_no_cambia_nada(), test_login_correcto_lleva_al_inicio_sin_errores_js() (+4 more)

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

### Community 51 - "auth.py"
Cohesion: 0.13
Nodes (15): acceso(), _bloqueado(), cargar_usuario(), _ip(), _registrar_fallo(), salir(), sesion_estado(), sesion_extender() (+7 more)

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

### Community 60 - "permisos.py"
Cohesion: 0.18
Nodes (10): respuesta_denegada(), nivel_actual(), puede_administrar(), puede_operar(), envoltura(), solo_quien_administra(), envoltura(), _prohibido() (+2 more)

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
Nodes (4): BuzonEws, BuzonNoDisponible, _usar_proxy(), send()

### Community 65 - "expedientes_seguros/configuracion.py"
Cohesion: 0.15
Nodes (10): ceco_por_defecto(), ConfiguracionIncompleta, _identificador(), retencion_dias(), sap(), servidor_anexos(), _valor(), test_campo_fel_invalido_se_rechaza() (+2 more)

### Community 66 - "usuario_nuevo"
Cohesion: 0.14
Nodes (10): _niveles_solicitados(), puede_asignar_rol(), puede_cambiar_estado(), puede_cambiar_rol(), puede_editar(), _registrar_cambios_permisos(), usuario_editar(), usuario_nuevo() (+2 more)

### Community 72 - "corte_caja/servicios.py"
Cohesion: 0.18
Nodes (8): Configuracion, ConfiguracionIncompleta, leer(), _valor(), crear_archivador(), crear_buzon(), empresas_activas(), procesar()

### Community 80 - "js/inicio.js"
Cohesion: 0.31
Nodes (8): anunciar(), aviso, contenedor, guardar(), moverConAnimacion(), ordenarMenu(), sinMovimiento, soltar()

### Community 81 - "sesion.py"
Cohesion: 0.31
Nodes (5): inactividad_s(), iniciar(), maxima_s(), restante(), verificar()

### Community 82 - "stod"
Cohesion: 0.18
Nodes (12): stod(), test_actualiza_datos_desde_stod(), test_admin_solo_registra_usuarios_aunque_fuerce_el_rol(), test_prerregistro_valida_contra_stod(), test_registrar_exige_nombre_y_apellido(), test_revalidacion_api_responde_401(), test_revalidacion_cierra_sesion_si_se_inactiva_en_stod(), test_revalidacion_con_stod_caido_mantiene_la_sesion() (+4 more)

### Community 84 - "expedientes_seguros/models.py"
Cohesion: 0.15
Nodes (7): _ahora_utc(), Parametro, modo_envio(), ModoEnvio, _modo_envio(), test_el_administrador_cambia_el_modo_de_envio(), test_el_cajero_no_cambia_el_modo_de_envio()

### Community 86 - "get_logger"
Cohesion: 0.14
Nodes (9): _exigir_habilitado(), mantenimiento_al_iniciar(), ModuloDeshabilitado, purgar_sin_cambios(), get_logger(), test_logs_abre_sin_debug_y_todos_lo_incluye(), test_no_se_registran_contrasenas(), test_paginacion_de_logs() (+1 more)

### Community 100 - "_aplicar_permisos"
Cohesion: 0.22
Nodes (5): _aplicar_permisos(), _contexto_admin(), niveles_permitidos(), url_volver(), es_url_segura()

### Community 101 - "es_peticion_api"
Cohesion: 0.39
Nodes (8): es_peticion_api(), respuesta_cierre(), _instalar_errores(), _csrf(), _demasiado_grande(), _error(), _http(), _no_encontrado()

## Knowledge Gaps
- **38 thin communities (<3 nodes) omitted from report** — run `graphify query` to explore isolated nodes.

## Suggested Questions
_Questions this graph is uniquely positioned to answer:_

- **Why does `Usuario` connect `Usuario` to `test_expedientes_seguros.py`, `test_acceso.py`, `aseguradoras.py`, `test_logs_ejecuciones.py`, `admin.py`, `ejecuciones.py`, `core/cli.py`, `autorizacion.py`, `servidor.py`, `hub.py`, `tests/conftest.py`, `test_admin_usuarios.py`, `crear_usuario`, `test_interfaz.py`, `auth.py`, `buscar_logs`, `usuario_nuevo`, `stod`, `expedientes_seguros/models.py`, `_aplicar_permisos`?**
  _High betweenness centrality (0.085) - this node is a cross-community bridge._
- **Are the 47 inferred relationships involving `Usuario` (e.g. with `_aplicar_permisos()` and `puede_cambiar_estado()`) actually correct?**
  _`Usuario` has 47 INFERRED edges - model-reasoned connections that need verification._
- **Should `test_expedientes_seguros.py` be split into smaller, more focused modules?**
  _Cohesion score 0.05698778833107191 - nodes in this community are weakly interconnected._
- **Why does `crear_usuario()` connect `crear_usuario` to `test_expedientes_seguros.py`, `tests/conftest.py`, `test_acceso.py`, `aseguradoras.py`, `sap.py`, `test_interfaz.py`, `stod`, `expedientes_seguros/models.py`, `test_corte_caja.py`, `registro`, `Usuario`, `servidor.py`?**
  _High betweenness centrality (0.035) - this node is a cross-community bridge._
- **Are the 31 inferred relationships involving `Paquete` (e.g. with `aseguradora_eliminar()` and `adjuntos_de()`) actually correct?**
  _`Paquete` has 31 INFERRED edges - model-reasoned connections that need verification._
- **Should `test_acceso.py` be split into smaller, more focused modules?**
  _Cohesion score 0.04377104377104377 - nodes in this community are weakly interconnected._
- **Why does `get_logger()` connect `get_logger` to `aseguradoras.py`, `test_logs_ejecuciones.py`, `admin.py`, `ejecuciones.py`, `core/cli.py`, `corte_caja/views.py`, `EjecucionEnCurso`, `expedientes_seguros/servicios.py`, `autorizacion.py`, `logs.py`, `expedientes_seguros/views.py`, `stod.py`, `Modulo`, `hub.py`, `registro`, `auth.py`, `permisos.py`, `sesion.py`, `es_peticion_api`?**
  _High betweenness centrality (0.028) - this node is a cross-community bridge._