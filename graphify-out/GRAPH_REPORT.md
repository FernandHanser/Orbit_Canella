# Graph Report - AUTOMATE_CANELLA  (2026-11-28)

## Corpus Check
- 105 files · ~131,380 words
- Verdict: corpus is large enough that graph structure adds value.
- Unclassified: 13 file(s) not represented in the graph (top: (none) 4, .css 4, .ini 2)

## Summary
- 1773 nodes · 4049 edges · 105 communities (65 shown, 40 thin omitted)
- Extraction: 93% EXTRACTED · 7% INFERRED · 0% AMBIGUOUS · INFERRED: 277 edges (avg confidence: 0.93)
- Token cost: 0 input · 0 output

## Graph Freshness
- Built from commit: `0294a9e8`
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
- ModuloDeshabilitado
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
- seguridad.py
- menu.js
- checklist.js
- inicio.js
- parallax-acceso.js
- corte_caja/servicios.py
- js/inicio.js
- sesion.py
- test_inicio.py
- cccaddy_remoto.ps1
- expedientes_seguros/models.py
- get_logger
- generar_esquema.py
- formularios.py
- es_peticion_api
- _validar_correos

## God Nodes (most connected - your core abstractions)
1. `Usuario` - 82 edges
2. `crear_usuario()` - 51 edges
3. `Paquete` - 37 edges
4. `get_logger()` - 36 edges
5. `create_app()` - 34 edges
6. `Correo` - 30 edges
7. `ejecutar_tarea()` - 29 edges
8. `registro()` - 27 edges
9. `Modulo` - 25 edges
10. `Aseguradora` - 25 edges

## Surprising Connections (you probably didn't know these)
- `test_admin_no_cambia_roles_ni_se_deshabilita()` --uses--> `Usuario`  [INFERRED]
  tests/test_acceso.py → app/core/models.py
- `test_superadmin_no_se_modifica_por_la_web()` --uses--> `Usuario`  [INFERRED]
  tests/test_acceso.py → app/core/models.py
- `test_modulo_deshabilitado_no_disponible()` --uses--> `Modulo`  [INFERRED]
  tests/test_acceso.py → app/core/models.py
- `test_autorizado_ejecuta_tarea_web()` --uses--> `Ejecucion`  [INFERRED]
  tests/test_acceso.py → app/core/models.py
- `test_quien_opera_ejecuta()` --uses--> `Ejecucion`  [INFERRED]
  tests/test_acceso.py → app/core/models.py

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

## Communities (105 total, 40 thin omitted)

### Community 0 - "test_expedientes_seguros.py"
Cohesion: 0.05
Nodes (39): Paquete, adjuntos_de(), checklist_de(), eml(), guardar_modo_envio(), paquete(), anchos(), cajero() (+31 more)

### Community 1 - "test_acceso.py"
Cohesion: 0.04
Nodes (30): stod(), _cliente(), _con_nivel(), _input(), test_acceso_foco_en_usuario_al_abrir(), test_acceso_permite_mostrar_la_contrasena(), test_actualiza_datos_desde_stod(), test_admin_asigna_y_retira_acceso() (+22 more)

### Community 2 - "aseguradoras.py"
Cohesion: 0.14
Nodes (20): solo_administradores(), aseguradora_editar(), aseguradora_eliminar(), aseguradora_nueva(), aseguradoras(), checklist(), _codigos(), _errores_checklist() (+12 more)

### Community 3 - "sap.py"
Cohesion: 0.08
Nodes (22): ConfigSap, Anexo, Factura, _fecha(), Llamada, Pendiente, RepositorioSap, SapNoDisponible (+14 more)

### Community 4 - "expedientes_seguros/reglas.py"
Cohesion: 0.06
Nodes (22): aplicar_plantilla(), es_dpi(), es_factura(), evaluar_checklist(), faltantes(), _limpio(), mapa_paginas(), nombre_documento_separado() (+14 more)

### Community 5 - "test_logs_ejecuciones.py"
Cohesion: 0.08
Nodes (36): ejecutar_tarea(), test_tarjeta_muestra_ultima_ejecucion_y_titulo_de_seccion(), _ejecucion_con_error(), _ejecucion_en_curso(), _ejecucion_sin_cambios(), _eventos(), _registrar(), test_accesos_denegados_quedan_registrados() (+28 more)

### Community 6 - "corte_caja/reglas.py"
Cohesion: 0.06
Nodes (38): carpeta_destino(), clasificar(), dominio(), Error, _error_de_fecha(), es_adjunto_ignorable(), es_mensaje_automatico(), es_sin_movimiento() (+30 more)

### Community 7 - "admin.py"
Cohesion: 0.11
Nodes (23): _aplicar_permisos(), _contexto_admin(), ejecucion_detalle(), ejecuciones(), logs(), modulo_estado(), modulos(), modulos_sincronizar() (+15 more)

### Community 8 - "ejecuciones.py"
Cohesion: 0.14
Nodes (10): ContextoEjecucion, ejecucion(), mensaje_de_error(), _serializar(), establecer_ejecucion(), establecer_usuario(), restablecer_ejecucion(), restablecer_usuario() (+2 more)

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
Nodes (22): instalar(), listar_usuarios(), logs_buscar(), modulos_listar(), modulos_sincronizar(), quitar_superadmin(), superadmin(), tareas_ejecutar() (+14 more)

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
Nodes (8): EjecucionEnCurso, ResumenEjecucion, ultimas_ejecuciones(), crear_ejecucion(), estado(), ejecutar(), inicio(), test_tarea_puede_terminar_sin_cambios()

### Community 17 - "visor.js"
Cohesion: 0.19
Nodes (24): actualizarChecklist(), actualizarContador(), alternar(), asignar(), asignarPorAsignar(), avisarCompleto(), cancelarTodo(), cerrarYIr() (+16 more)

### Community 18 - "expedientes_seguros/servicios.py"
Cohesion: 0.10
Nodes (18): sha256(), _ahora(), armar_paquete(), buscar(), carpeta_paquete(), correo_sugerido(), crear_repositorio(), datos_plantilla() (+10 more)

### Community 19 - "autorizacion.py"
Cohesion: 0.16
Nodes (8): revalidar_sesion(), controlar_acceso(), instalar(), respuesta_modulo_no_disponible(), respuesta_no_autenticado(), alcanza(), Nivel, test_alcanza_compara_niveles()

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
Cohesion: 0.08
Nodes (19): probar_correo(), ConfigCorreo, correo(), CorreoNoEnviado, Enviador, EnviadorSmtp, _explicar(), _temporal() (+11 more)

### Community 24 - "Usuario"
Cohesion: 0.10
Nodes (3): Usuario, Rol, test_iniciales_y_color_estable()

### Community 26 - "expedientes_seguros/views.py"
Cohesion: 0.13
Nodes (19): modo_envio(), correo_invalido(), direcciones(), aseguradora_de(), checklist(), buscar(), _cargar(), correo() (+11 more)

### Community 27 - "Ejecucion"
Cohesion: 0.24
Nodes (5): _en_curso(), _iniciar(), _rechazar(), Ejecucion, test_ejecuciones_la_fila_abre_el_detalle_y_muestra_el_error()

### Community 28 - "stod.py"
Cohesion: 0.05
Nodes (29): acceso(), _bloqueado(), cargar_usuario(), _ip(), _registrar_fallo(), salir(), sesion_estado(), sesion_extender() (+21 more)

### Community 29 - "Modulo"
Cohesion: 0.15
Nodes (7): modulos_de_usuario(), sincronizar_si_hay_esquema(), url_pagina(), create_app(), _instalar_plantillas(), _contexto(), test_los_scripts_se_sirven_como_javascript_aunque_windows_diga_otra_cosa()

### Community 31 - "servidor.py"
Cohesion: 0.16
Nodes (12): PermisoModulo, _informe_md(), main(), _nombre_archivo(), recorrer(), _ruta(), crear_app_qa(), main() (+4 more)

### Community 32 - "hub.py"
Cohesion: 0.11
Nodes (13): guardar_orden(), ModuloDisponible, Atencion, Cifras, cifras(), inicio(), _inicio_del_dia_utc(), orden() (+5 more)

### Community 33 - "tests/conftest.py"
Cohesion: 0.15
Nodes (10): sincronizar_catalogo(), admin(), app(), autorizado(), client(), contar_consultas(), entrar_como(), _entrar() (+2 more)

### Community 34 - "registro"
Cohesion: 0.18
Nodes (5): cargar_modulos(), DefinicionModulo, _descubrir(), RegistroModulos, test_definicion_de_modulo_validada()

### Community 35 - "test_sesion.py"
Cohesion: 0.16
Nodes (8): aislar_peticiones(), _mover(), test_api_con_sesion_vencida_responde_401(), test_consultar_estado_no_cuenta_como_actividad(), test_extender_renueva_la_inactividad(), test_formulario_con_sesion_vencida_lleva_al_login_y_no_a_un_400(), test_inactividad_cierra_con_motivo_y_vuelve_a_la_pagina(), test_la_actividad_renueva_y_la_jornada_no()

### Community 37 - "desplegar"
Cohesion: 0.07
Nodes (29): concurrency, cancel-in-progress, group, name, needs, runs-on, steps, timeout-minutes (+21 more)

### Community 38 - "pathlib"
Cohesion: 0.10
Nodes (12): test_con_bom_para_powershell_5(), test_el_puerto_interno_lo_pone_el_instalador(), test_el_workflow_despliega_solo_si_pasan_las_pruebas(), test_instala_todos_los_requirements(), test_powershell_sin_errores_de_sintaxis(), _valor(), test_con_bom_para_powershell_5(), test_el_puerto_interno_lo_pone_el_instalador() (+4 more)

### Community 39 - "documentos.py"
Cohesion: 0.14
Nodes (9): armar(), concatenar(), contar_paginas(), imagen_pagina(), leer(), PdfInvalido, _armar_combinado(), test_armar_toma_las_paginas_en_orden_y_antepone_la_factura() (+1 more)

### Community 41 - "emblema-canella.js"
Cohesion: 0.15
Nodes (5): contenedor, iniciar(), animar(), pintar(), TINTE

### Community 42 - "test_admin_usuarios.py"
Cohesion: 0.32
Nodes (7): _abrir_edicion_del_operador(), _elegir_rol(), _opcion(), _rol_en_base(), test_confirmar_si_da_el_rol_de_administrador(), test_guardar_sin_tocar_el_rol_no_pide_confirmacion(), test_marcar_administrador_pide_confirmacion_y_cancelar_no_guarda_nada()

### Community 43 - "crear_usuario"
Cohesion: 0.10
Nodes (23): crear_usuario(), entrar(), test_admin_no_deshabilita_a_otro_admin(), test_bloqueo_por_intentos_incluso_sin_usuario_local(), test_contrasena_incorrecta(), test_csrf_activo_en_formularios_y_api(), test_deshabilitado_en_hub_no_entra(), test_inactivo_en_stod_no_entra() (+15 more)

### Community 44 - "instalar_pruebas.ps1"
Cohesion: 0.19
Nodes (5): Assert-Salida(), Find-Python(), Get-VersionPython(), Install-Servicio(), Write-Hecho()

### Community 45 - "e2e/conftest.py"
Cohesion: 0.16
Nodes (12): entrar(), test_los_botones_del_encabezado_no_tapan_el_titulo(), _caja(), _existe(), test_eliminar_una_tienda_pide_confirmacion_y_cancelar_no_borra(), test_aviso_de_sesion_por_vencer_y_extender(), test_deshabilitar_un_modulo_pide_confirmacion_y_cancelar_no_cambia_nada(), test_login_correcto_lleva_al_inicio_sin_errores_js() (+4 more)

### Community 46 - "test_migraciones.py"
Cohesion: 0.11
Nodes (9): incluir_en_migracion(), app_vacia(), _conservar_logging(), _diferencias(), _tablas(), test_downgrade_deshace_todo_y_se_puede_volver_a_aplicar(), test_ignora_tablas_de_modulos_no_cargados(), test_sigue_detectando_tablas_nuevas_de_los_modulos_cargados() (+1 more)

### Community 48 - "test_interfaz.py"
Cohesion: 0.10
Nodes (5): _ids_en_menu(), _ids_en_pantalla(), test_el_orden_de_las_tarjetas_se_guarda_y_lo_sigue_el_menu(), test_portada_saluda_con_fecha_y_cifras(), test_un_modulo_asignado_despues_aparece_al_final()

### Community 49 - "historial.py"
Cohesion: 0.18
Nodes (14): a_utc(), convertir_procesados(), convertir_rechazados(), CorreoImportado, _empresa(), _fecha_corte(), _grupos(), _identificador() (+6 more)

### Community 50 - "config.py"
Cohesion: 0.27
Nodes (7): _bool(), Config, DevelopmentConfig, _env(), _lista(), ProductionConfig, TestingConfig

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

### Community 60 - "permisos.py"
Cohesion: 0.16
Nodes (11): respuesta_denegada(), es_administrador(), nivel_actual(), puede_administrar(), puede_operar(), envoltura(), solo_quien_administra(), envoltura() (+3 more)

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
Cohesion: 0.14
Nodes (4): BuzonEws, BuzonNoDisponible, _usar_proxy(), send()

### Community 65 - "expedientes_seguros/configuracion.py"
Cohesion: 0.15
Nodes (10): ceco_por_defecto(), ConfiguracionIncompleta, _identificador(), retencion_dias(), sap(), servidor_anexos(), _valor(), test_campo_fel_invalido_se_rechaza() (+2 more)

### Community 72 - "corte_caja/servicios.py"
Cohesion: 0.18
Nodes (8): Configuracion, ConfiguracionIncompleta, leer(), _valor(), crear_archivador(), crear_buzon(), empresas_activas(), procesar()

### Community 80 - "js/inicio.js"
Cohesion: 0.31
Nodes (8): anunciar(), aviso, contenedor, guardar(), moverConAnimacion(), ordenarMenu(), sinMovimiento, soltar()

### Community 81 - "sesion.py"
Cohesion: 0.26
Nodes (6): inactividad_s(), iniciar(), maxima_s(), respuesta_cierre(), restante(), verificar()

### Community 82 - "test_inicio.py"
Cohesion: 0.57
Nodes (5): _orden(), _orden_menu(), test_arrastrar_una_tarjeta_la_reordena_y_se_guarda(), test_con_el_teclado_tambien_se_ordena(), test_el_menu_sigue_el_orden_aunque_el_html_venga_compacto()

### Community 84 - "expedientes_seguros/models.py"
Cohesion: 0.15
Nodes (7): _ahora_utc(), Parametro, modo_envio(), ModoEnvio, _modo_envio(), test_el_administrador_cambia_el_modo_de_envio(), test_el_cajero_no_cambia_el_modo_de_envio()

### Community 86 - "get_logger"
Cohesion: 0.18
Nodes (8): mantenimiento_al_iniciar(), marcar_interrumpidas(), get_logger(), test_logs_abre_sin_debug_y_todos_lo_incluye(), test_no_se_registran_contrasenas(), test_paginacion_de_logs(), test_purga_solo_sin_cambios_antiguas(), test_tarea_que_termina_despues_de_marcada_registra_su_resultado_real()

### Community 101 - "es_peticion_api"
Cohesion: 0.52
Nodes (7): es_peticion_api(), _instalar_errores(), _csrf(), _demasiado_grande(), _error(), _http(), _no_encontrado()

## Knowledge Gaps
- **40 thin communities (<3 nodes) omitted from report** — run `graphify query` to explore isolated nodes.

## Suggested Questions
_Questions this graph is uniquely positioned to answer:_

- **Why does `Usuario` connect `Usuario` to `hub.py`, `tests/conftest.py`, `test_acceso.py`, `test_expedientes_seguros.py`, `aseguradoras.py`, `test_logs_ejecuciones.py`, `admin.py`, `ejecuciones.py`, `test_admin_usuarios.py`, `crear_usuario`, `core/cli.py`, `test_interfaz.py`, `expedientes_seguros/servicios.py`, `expedientes_seguros/models.py`, `stod.py`, `Modulo`, `servidor.py`?**
  _High betweenness centrality (0.048) - this node is a cross-community bridge._
- **Are the 44 inferred relationships involving `Usuario` (e.g. with `_aplicar_permisos()` and `puede_cambiar_estado()`) actually correct?**
  _`Usuario` has 44 INFERRED edges - model-reasoned connections that need verification._
- **Should `test_expedientes_seguros.py` be split into smaller, more focused modules?**
  _Cohesion score 0.05311871227364185 - nodes in this community are weakly interconnected._
- **Why does `get_logger()` connect `get_logger` to `aseguradoras.py`, `test_logs_ejecuciones.py`, `admin.py`, `ejecuciones.py`, `core/cli.py`, `corte_caja/views.py`, `EjecucionEnCurso`, `expedientes_seguros/servicios.py`, `autorizacion.py`, `logs.py`, `expedientes_seguros/views.py`, `Ejecucion`, `stod.py`, `Modulo`, `hub.py`, `registro`, `ModuloDeshabilitado`, `permisos.py`, `sesion.py`, `es_peticion_api`?**
  _High betweenness centrality (0.033) - this node is a cross-community bridge._
- **Are the 31 inferred relationships involving `Paquete` (e.g. with `aseguradora_eliminar()` and `adjuntos_de()`) actually correct?**
  _`Paquete` has 31 INFERRED edges - model-reasoned connections that need verification._
- **Should `test_acceso.py` be split into smaller, more focused modules?**
  _Cohesion score 0.041025641025641026 - nodes in this community are weakly interconnected._
- **Why does `create_app()` connect `Modulo` to `tests/conftest.py`, `registro`, `seguridad.py`, `generar_esquema.py`, `es_peticion_api`, `test_acceso.py`, `test_sesion.py`, `crear_usuario`, `core/cli.py`, `test_migraciones.py`, `expedientes_seguros/servicios.py`, `autorizacion.py`, `logs.py`, `serve.py`, `get_logger`, `stod.py`, `servidor.py`?**
  _High betweenness centrality (0.026) - this node is a cross-community bridge._