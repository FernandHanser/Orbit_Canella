# Graph Report - AUTOMATE_CANELLA  (2026-12-02)

## Corpus Check
- 114 files · ~158,532 words
- Verdict: corpus is large enough that graph structure adds value.
- Unclassified: 14 file(s) not represented in the graph (top: .css 5, (none) 4, .ini 2)

## Summary
- 2074 nodes · 4764 edges · 131 communities (81 shown, 50 thin omitted)
- Extraction: 95% EXTRACTED · 5% INFERRED · 0% AMBIGUOUS · INFERRED: 260 edges (avg confidence: 0.92)
- Token cost: 0 input · 0 output

## Graph Freshness
- Built from commit: `cedf0cb7`
- Run `git rev-parse HEAD` and compare to check if the graph is stale.
- Run `graphify update .` after code changes (no API cost).

## Community Hubs (Navigation)
- test_expedientes_seguros.py
- test_acceso.py
- aseguradoras.py
- sap.py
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
- ejecuciones.py
- visor.js
- expedientes_seguros/servicios.py
- corte_caja/reglas.py
- logs.py
- sellos.js
- test_corte_caja.py
- envio.py
- Usuario
- auth.py
- expedientes_seguros/views.py
- corte_caja/servicios.py
- archivador.py
- app/__init__.py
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
- Identidad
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
- plantillas/actualizar.ps1
- correo.py
- test_expedientes_sellos.py
- smtp.py
- _SmtpFalso
- e2e/conftest.py
- autorizacion.py
- armar_paquete
- registro
- firma.js
- e2e/test_corte_caja.py
- correo_saliente
- identidad.py
- ArchivoDiarioHandler
- IdentidadNoDisponible
- fixture
- modo_envio
- correo_invalido
- roles.py
- mapa_paginas
- _input
- aplicar_plantilla
- es_dpi
- ruta_accesible
- test_modulo_sin_configurar_avisa_en_bandeja_y_en_visor

## God Nodes (most connected - your core abstractions)
1. `crear_usuario()` - 66 edges
2. `Usuario` - 62 edges
3. `Paquete` - 47 edges
4. `create_app()` - 37 edges
5. `get_logger()` - 37 edges
6. `Aseguradora` - 36 edges
7. `ejecutar_tarea()` - 29 edges
8. `datos_formulario()` - 28 edges
9. `registro()` - 28 edges
10. `Modulo` - 26 edges

## Surprising Connections (you probably didn't know these)
- `test_el_visor_trae_el_sello_solo_si_la_aseguradora_lo_tiene()` --uses--> `Aseguradora`  [INFERRED]
  tests/test_expedientes_seguros.py → app/modulos/expedientes_seguros/models.py
- `visor()` --uses--> `Aseguradora`  [INFERRED]
  tests/e2e/test_expedientes_sellos.py → app/modulos/expedientes_seguros/models.py
- `test_admin_crea_aseguradora_con_dos_codigos()` --uses--> `Aseguradora`  [INFERRED]
  tests/test_expedientes_seguros.py → app/modulos/expedientes_seguros/models.py
- `test_admin_define_el_sello_de_la_aseguradora()` --uses--> `Aseguradora`  [INFERRED]
  tests/test_expedientes_seguros.py → app/modulos/expedientes_seguros/models.py
- `test_editor_del_checklist()` --uses--> `Aseguradora`  [INFERRED]
  tests/test_expedientes_seguros.py → app/modulos/expedientes_seguros/models.py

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

## Communities (131 total, 50 thin omitted)

### Community 0 - "test_expedientes_seguros.py"
Cohesion: 0.05
Nodes (59): sha256(), Paquete, adjuntos_de(), checklist_de(), guardar_modo_envio(), purgar_antiguos(), anchos(), _aseguradora_formulario() (+51 more)

### Community 1 - "test_acceso.py"
Cohesion: 0.04
Nodes (10): _cliente(), _con_nivel(), test_admin_asigna_y_retira_acceso(), test_admin_deshabilita_usuario_y_cierra_su_sesion(), test_cambiar_el_nivel_se_guarda_y_queda_en_el_log(), test_catalogo_solo_superadmin(), test_el_administrador_del_hub_administra_sus_modulos_y_solo_esos(), test_el_ejemplo_muestra_solo_lectura_a_quien_supervisa() (+2 more)

### Community 2 - "aseguradoras.py"
Cohesion: 0.08
Nodes (29): aseguradora_editar(), aseguradora_eliminar(), aseguradora_nueva(), aseguradoras(), _campos_sello(), checklist(), _codigos(), _errores_checklist() (+21 more)

### Community 3 - "sap.py"
Cohesion: 0.09
Nodes (20): ConfigSap, Anexo, Factura, _fecha(), Llamada, Pendiente, RepositorioSap, SapNoDisponible (+12 more)

### Community 4 - "expedientes_seguros/reglas.py"
Cohesion: 0.16
Nodes (12): cuerpo_html(), DatosFirma, _enlace_telefono(), firma_html(), fila(), marca(), firma_texto(), separar_por_documento() (+4 more)

### Community 5 - "test_logs_ejecuciones.py"
Cohesion: 0.07
Nodes (39): ejecutar_tarea(), mantenimiento_al_iniciar(), Ejecucion, _ejecucion_con_error(), _ejecucion_en_curso(), _ejecucion_sin_cambios(), _eventos(), _registrar() (+31 more)

### Community 6 - "sellos.py"
Cohesion: 0.14
Nodes (14): ajustar(), ancho_texto(), _cadena(), escala(), estampar(), estampar_hoja(), medidas(), operadores() (+6 more)

### Community 7 - "admin.py"
Cohesion: 0.12
Nodes (21): aviso_correo(), aviso_detalle(), aviso_reintentar(), avisos(), _contexto_admin(), ejecucion_detalle(), ejecuciones(), logs() (+13 more)

### Community 8 - "expedientes_seguros/configuracion.py"
Cohesion: 0.15
Nodes (10): ceco_por_defecto(), ConfiguracionIncompleta, _identificador(), retencion_dias(), sap(), servidor_anexos(), _valor(), test_campo_fel_invalido_se_rechaza() (+2 more)

### Community 9 - "Correo"
Cohesion: 0.19
Nodes (6): Buzon, Correo, Archivo, Clasificacion, html_rechazo(), _Procesador

### Community 10 - "02_esquema.sql"
Cohesion: 0.10
Nodes (34): alembic_version, CORTE_CAJA_ARCHIVOS, CORTE_CAJA_CORREOS, CORTE_CAJA_EMPRESAS, EXPEDIENTES_SEGUROS_ASEGURADORAS, EXPEDIENTES_SEGUROS_CODIGOS, EXPEDIENTES_SEGUROS_DOCUMENTOS, EXPEDIENTES_SEGUROS_PAQUETES (+26 more)

### Community 11 - "recorrido.py"
Cohesion: 0.17
Nodes (10): _informe_md(), main(), _nombre_archivo(), recorrer(), _ruta(), crear_app_qa(), main(), _olvidar_env_real() (+2 more)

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
Cohesion: 0.06
Nodes (44): es_administrador(), nivel_actual(), puede_administrar(), puede_operar(), solo_quien_administra(), envoltura(), alcanza(), caja_de() (+36 more)

### Community 16 - "ejecuciones.py"
Cohesion: 0.07
Nodes (20): ContextoEjecucion, EjecucionEnCurso, _en_curso(), _exigir_habilitado(), _iniciar(), marcar_interrumpidas(), ModuloDeshabilitado, _rechazar() (+12 more)

### Community 17 - "visor.js"
Cohesion: 0.19
Nodes (24): actualizarChecklist(), actualizarContador(), alternar(), asignar(), asignarPorAsignar(), avisarCompleto(), cancelarTodo(), cerrarYIr() (+16 more)

### Community 18 - "expedientes_seguros/servicios.py"
Cohesion: 0.06
Nodes (30): CorreoNoEnviado, _formato_logo(), logo_firma(), mi_firma(), _propuesta(), ArchivoConfiguracion, Firma, _ahora() (+22 more)

### Community 19 - "corte_caja/reglas.py"
Cohesion: 0.06
Nodes (37): carpeta_destino(), clasificar(), dominio(), Error, _error_de_fecha(), es_adjunto_ignorable(), es_mensaje_automatico(), es_sin_movimiento() (+29 more)

### Community 20 - "logs.py"
Cohesion: 0.08
Nodes (21): ejecucion(), mensaje_de_error(), _serializar(), configurar_logging(), ContextoFilter, establecer_ejecucion(), establecer_usuario(), _hora_local() (+13 more)

### Community 21 - "sellos.js"
Cohesion: 0.18
Nodes (18): campo(), crearEditor(), abrirPanel(), ajustarLetra(), crearElemento(), mover(), soltar(), limitar() (+10 more)

### Community 22 - "test_corte_caja.py"
Cohesion: 0.18
Nodes (22): Adjunto, _cajas_ejemplo(), correo(), _fila(), procesar(), test_adjuntos_auxiliares_se_archivan_junto_al_corte(), test_cada_empresa_usa_su_plantilla_de_carpetas(), test_configuracion_incompleta_falla_con_mensaje_claro() (+14 more)

### Community 23 - "envio.py"
Cohesion: 0.19
Nodes (3): Enviador, _explicar(), _temporal()

### Community 24 - "Usuario"
Cohesion: 0.09
Nodes (5): puede_cambiar_estado(), puede_cambiar_rol(), puede_editar(), Usuario, test_iniciales_y_color_estable()

### Community 25 - "auth.py"
Cohesion: 0.18
Nodes (10): acceso(), _bloqueado(), cargar_usuario(), _ip(), _registrar_fallo(), sincronizar_usuario(), FormAcceso, ahora_utc() (+2 more)

### Community 26 - "expedientes_seguros/views.py"
Cohesion: 0.09
Nodes (22): PaginaLista, aseguradora_de(), checklist(), definicion_sello(), vista_firma(), buscar(), _cargar(), correo() (+14 more)

### Community 27 - "corte_caja/servicios.py"
Cohesion: 0.18
Nodes (8): Configuracion, ConfiguracionIncompleta, leer(), _valor(), crear_archivador(), crear_buzon(), empresas_activas(), procesar()

### Community 28 - "archivador.py"
Cohesion: 0.15
Nodes (9): verificar_hash_membership(), Archivador, ArchivoGuardado, _candidatos(), sha256(), _sha256_archivo(), test_verificacion_hash_membership(), test_archivador_no_duplica_el_mismo_contenido() (+1 more)

### Community 29 - "app/__init__.py"
Cohesion: 0.09
Nodes (9): modulos_de_usuario(), sincronizar_si_hay_esquema(), url_pagina(), instalar_cabeceras(), create_app(), _instalar_plantillas(), _contexto(), instalar() (+1 more)

### Community 31 - "sesion.py"
Cohesion: 0.17
Nodes (8): salir(), sesion_estado(), sesion_extender(), inactividad_s(), iniciar(), maxima_s(), restante(), verificar()

### Community 32 - "hub.py"
Cohesion: 0.11
Nodes (13): guardar_orden(), ModuloDisponible, Atencion, Cifras, cifras(), inicio(), _inicio_del_dia_utc(), orden() (+5 more)

### Community 33 - "tests/conftest.py"
Cohesion: 0.16
Nodes (10): sincronizar_catalogo(), admin(), app(), autorizado(), client(), contar_consultas(), entrar_como(), _entrar() (+2 more)

### Community 34 - "registro"
Cohesion: 0.18
Nodes (5): cargar_modulos(), DefinicionModulo, _descubrir(), RegistroModulos, test_definicion_de_modulo_validada()

### Community 35 - "test_sesion.py"
Cohesion: 0.16
Nodes (8): aislar_peticiones(), _mover(), test_api_con_sesion_vencida_responde_401(), test_consultar_estado_no_cuenta_como_actividad(), test_extender_renueva_la_inactividad(), test_formulario_con_sesion_vencida_lleva_al_login_y_no_a_un_400(), test_inactividad_cierra_con_motivo_y_vuelve_a_la_pagina(), test_la_actividad_renueva_y_la_jornada_no()

### Community 36 - "usuario_nuevo"
Cohesion: 0.15
Nodes (9): _aplicar_permisos(), _avisar_resultado(), _niveles_solicitados(), puede_asignar_rol(), _registrar_cambios_permisos(), usuario_editar(), usuario_nuevo(), FormPrerregistro (+1 more)

### Community 37 - "desplegar"
Cohesion: 0.07
Nodes (29): concurrency, cancel-in-progress, group, name, needs, runs-on, steps, timeout-minutes (+21 more)

### Community 38 - "pathlib"
Cohesion: 0.09
Nodes (12): test_con_bom_para_powershell_5(), test_el_puerto_interno_lo_pone_el_instalador(), test_el_workflow_despliega_solo_si_pasan_las_pruebas(), test_instala_todos_los_requirements(), test_powershell_sin_errores_de_sintaxis(), _valor(), test_database_url_es_obligatoria(), test_proveedor_simulado_solo_en_pruebas() (+4 more)

### Community 39 - "documentos.py"
Cohesion: 0.10
Nodes (16): armar(), concatenar(), contar_paginas(), imagen_pagina(), leer(), PdfInvalido, _armar_combinado(), imagen() (+8 more)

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
Cohesion: 0.24
Nodes (11): entrar(), test_aviso_de_sesion_por_vencer_y_extender(), test_deshabilitar_un_modulo_pide_confirmacion_y_cancelar_no_cambia_nada(), test_login_correcto_lleva_al_inicio_sin_errores_js(), test_login_incorrecto_avisa_en_espanol_y_no_entra(), test_ojo_muestra_y_oculta_la_contrasena(), test_operador_entra_a_un_modulo_asignado(), test_sin_modulo_asignado_ve_acceso_denegado() (+3 more)

### Community 46 - "test_migraciones.py"
Cohesion: 0.12
Nodes (9): incluir_en_migracion(), app_vacia(), _conservar_logging(), _diferencias(), _tablas(), test_downgrade_deshace_todo_y_se_puede_volver_a_aplicar(), test_ignora_tablas_de_modulos_no_cargados(), test_sigue_detectando_tablas_nuevas_de_los_modulos_cargados() (+1 more)

### Community 48 - "test_interfaz.py"
Cohesion: 0.09
Nodes (6): _ids_en_menu(), _ids_en_pantalla(), test_el_orden_de_las_tarjetas_se_guarda_y_lo_sigue_el_menu(), test_portada_saluda_con_fecha_y_cifras(), test_tarjeta_muestra_ultima_ejecucion_y_titulo_de_seccion(), test_un_modulo_asignado_despues_aparece_al_final()

### Community 49 - "historial.py"
Cohesion: 0.14
Nodes (16): historial_importar(), a_utc(), convertir_procesados(), convertir_rechazados(), CorreoImportado, _empresa(), _fecha_corte(), _grupos() (+8 more)

### Community 50 - "config.py"
Cohesion: 0.08
Nodes (13): _bool(), Config, DevelopmentConfig, _env(), _lista(), ProductionConfig, TestingConfig, _datos_iniciales() (+5 more)

### Community 51 - "Identidad"
Cohesion: 0.18
Nodes (5): Identidad, normalizar_usuario(), ProveedorSimulado, ProveedorStod, test_nombre_visible()

### Community 53 - "EnviadorSmtp"
Cohesion: 0.18
Nodes (9): probar_correo(), ConfigCorreo, correo(), EnviadorSmtp, crear_enviador(), _config_correo(), test_configuracion_del_correo(), test_smtp_reintenta_las_fallas_temporales_y_no_las_definitivas() (+1 more)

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

### Community 58 - "BuzonFalso"
Cohesion: 0.18
Nodes (3): BuzonFalso, entorno(), buzon()

### Community 60 - "test_notificaciones.py"
Cohesion: 0.14
Nodes (16): Notificacion, reintentar(), _cuerpo(), test_asignar_quitar_y_cambiar_nivel_van_en_un_solo_aviso(), test_cambiar_solo_el_nombre_no_avisa(), test_deshabilitar_y_volver_a_habilitar(), test_en_segundo_plano_el_aviso_sale_sin_hacer_esperar(), test_hacerlo_administrador_del_hub_avisa() (+8 more)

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

### Community 66 - "notificaciones.py"
Cohesion: 0.11
Nodes (17): _admins_con_correo(), Cambio, describir(), despachar(), tarea(), ejemplo(), enviar(), _enviar_ids() (+9 more)

### Community 72 - "_leer_sellos"
Cohesion: 0.15
Nodes (9): definicion_sello_valida(), documentos_sin_sello(), _ids(), sello_valido(), sellos_por_pagina(), _leer_sellos(), test_advierte_el_documento_con_sello_que_no_quedo_sellado(), test_sello_valido_acepta_lo_bien_formado_y_rechaza_lo_demas() (+1 more)

### Community 80 - "js/inicio.js"
Cohesion: 0.31
Nodes (8): anunciar(), aviso, contenedor, guardar(), moverConAnimacion(), ordenarMenu(), sinMovimiento, soltar()

### Community 81 - "typing"
Cohesion: 0.14
Nodes (4): BuzonEws, BuzonNoDisponible, _usar_proxy(), send()

### Community 82 - "stod"
Cohesion: 0.18
Nodes (12): stod(), test_actualiza_datos_desde_stod(), test_admin_solo_registra_usuarios_aunque_fuerce_el_rol(), test_prerregistro_valida_contra_stod(), test_registrar_exige_nombre_y_apellido(), test_revalidacion_api_responde_401(), test_revalidacion_cierra_sesion_si_se_inactiva_en_stod(), test_revalidacion_con_stod_caido_mantiene_la_sesion() (+4 more)

### Community 97 - "test_expedientes_sellos.py"
Cohesion: 0.19
Nodes (9): SapFalso, test_poner_escribir_mover_recargar_y_generar_con_sello(), test_sello_en_la_factura_adjunta(), _valor_sello(), _orden(), _orden_menu(), test_arrastrar_una_tarjeta_la_reordena_y_se_guarda(), test_con_el_teclado_tambien_se_ordena() (+1 more)

### Community 98 - "smtp.py"
Cohesion: 0.16
Nodes (8): CorreoNoEnviado, EnviadorSimulado, EnviadorSmtp, _explicar(), instalar(), _temporal(), test_el_enviador_simulado_no_se_permite_fuera_de_pruebas(), test_enviador_smtp_explica_el_error_en_espanol()

### Community 100 - "e2e/conftest.py"
Cohesion: 0.12
Nodes (6): errores_js(), servidor(), servidor_aparte(), _crear(), ServidorQA, test_los_botones_del_encabezado_no_tapan_el_titulo()

### Community 101 - "autorizacion.py"
Cohesion: 0.14
Nodes (17): revalidar_sesion(), controlar_acceso(), instalar(), respuesta_denegada(), respuesta_modulo_no_disponible(), respuesta_no_autenticado(), solo_administradores(), envoltura() (+9 more)

### Community 103 - "armar_paquete"
Cohesion: 0.19
Nodes (8): _limpio(), nombre_documento_separado(), nombre_factura(), nombre_paquete(), armar_paquete(), _evidencia_sellos(), Solicitud, test_nombre_del_paquete_sin_caracteres_invalidos()

### Community 105 - "registro"
Cohesion: 0.35
Nodes (9): registro(), _pedir(), _rutas_de_modulos(), test_hay_modulos_y_rutas_que_revisar(), test_ninguna_ruta_de_un_modulo_responde_sin_sesion(), test_ninguna_ruta_de_un_modulo_responde_sin_tenerlo_asignado(), test_tener_modulos_asignados_no_abre_la_administracion(), test_un_modulo_deshabilitado_no_responde_ni_a_quien_lo_tiene_asignado() (+1 more)

### Community 107 - "firma.js"
Cohesion: 0.67
Nodes (5): actualizar(), enlaceTelefono(), marca(), poner(), valor()

### Community 110 - "e2e/test_corte_caja.py"
Cohesion: 0.47
Nodes (3): _caja(), _existe(), test_eliminar_una_tienda_pide_confirmacion_y_cancelar_no_borra()

### Community 111 - "correo_saliente"
Cohesion: 0.32
Nodes (8): Adjunto, correo_eml(), correo_saliente(), FirmaCorreo, _mensaje(), test_correo_con_firma_lleva_texto_html_logo_y_adjuntos(), test_correo_sin_firma_queda_como_antes(), test_eml_es_borrador_con_adjuntos()

### Community 112 - "identidad.py"
Cohesion: 0.24
Nodes (3): proveedor_identidad(), ProveedorIdentidad, registrar_proveedor()

### Community 118 - "IdentidadNoDisponible"
Cohesion: 0.29
Nodes (4): IdentidadNoDisponible, _cadena_conexion(), conexion_stod(), StodNoDisponible

### Community 119 - "fixture"
Cohesion: 0.22
Nodes (6): cajero(), EnviadorFalso, jefe(), smtp(), smtp_falso(), test_enviador_smtp_usa_tls_autentica_y_reintenta_fallas_temporales()

### Community 121 - "modo_envio"
Cohesion: 0.29
Nodes (5): modo_envio(), ModoEnvio, _modo_envio(), test_el_administrador_cambia_el_modo_de_envio(), test_el_cajero_no_cambia_el_modo_de_envio()

### Community 122 - "correo_invalido"
Cohesion: 0.33
Nodes (4): FormFirma, correo_invalido(), direcciones(), test_direcciones_y_validacion()

### Community 124 - "mapa_paginas"
Cohesion: 0.40
Nodes (3): mapa_paginas(), paginas_por_linea(), test_mapa_de_paginas_combina_varios_anexos_en_un_solo_consecutivo()

### Community 125 - "_input"
Cohesion: 0.40
Nodes (4): _input(), test_acceso_foco_en_usuario_al_abrir(), test_acceso_permite_mostrar_la_contrasena(), test_tras_contrasena_incorrecta_el_foco_va_a_la_contrasena()

## Knowledge Gaps
- **50 thin communities (<3 nodes) omitted from report** — run `graphify query` to explore isolated nodes.

## Suggested Questions
_Questions this graph is uniquely positioned to answer:_

- **Why does `Usuario` connect `Usuario` to `hub.py`, `tests/conftest.py`, `notificaciones.py`, `test_acceso.py`, `usuario_nuevo`, `test_expedientes_seguros.py`, `test_logs_ejecuciones.py`, `admin.py`, `test_admin_usuarios.py`, `crear_usuario`, `core/cli.py`, `recorrido.py`, `test_interfaz.py`, `logs.py`, `auth.py`, `roles.py`, `test_notificaciones.py`, `app/__init__.py`?**
  _High betweenness centrality (0.057) - this node is a cross-community bridge._
- **Are the 20 inferred relationships involving `Usuario` (e.g. with `_aplicar_permisos()` and `_avisar_resultado()`) actually correct?**
  _`Usuario` has 20 INFERRED edges - model-reasoned connections that need verification._
- **Should `test_expedientes_seguros.py` be split into smaller, more focused modules?**
  _Cohesion score 0.0466916354556804 - nodes in this community are weakly interconnected._
- **Why does `crear_usuario()` connect `crear_usuario` to `test_expedientes_seguros.py`, `tests/conftest.py`, `test_acceso.py`, `_tabla`, `aseguradoras.py`, `sap.py`, `admin.py`, `registro`, `test_interfaz.py`, `stod`, `expedientes_seguros/servicios.py`, `test_corte_caja.py`, `fixture`, `Usuario`, `modo_envio`, `test_notificaciones.py`?**
  _High betweenness centrality (0.027) - this node is a cross-community bridge._
- **Are the 41 inferred relationships involving `Paquete` (e.g. with `aseguradora_eliminar()` and `adjuntos_de()`) actually correct?**
  _`Paquete` has 41 INFERRED edges - model-reasoned connections that need verification._
- **Should `test_acceso.py` be split into smaller, more focused modules?**
  _Cohesion score 0.044897959183673466 - nodes in this community are weakly interconnected._
- **Why does `get_logger()` connect `ejecuciones.py` to `hub.py`, `notificaciones.py`, `registro`, `aseguradoras.py`, `autorizacion.py`, `test_logs_ejecuciones.py`, `admin.py`, `core/cli.py`, `test_migraciones.py`, `corte_caja/views.py`, `expedientes_seguros/servicios.py`, `logs.py`, `auth.py`, `expedientes_seguros/views.py`, `app/__init__.py`, `sesion.py`?**
  _High betweenness centrality (0.021) - this node is a cross-community bridge._