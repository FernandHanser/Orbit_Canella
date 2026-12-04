# Graph Report - Orbit_Canella  (2026-12-04)

## Corpus Check
- 167 files · ~266,872 words
- Verdict: corpus is large enough that graph structure adds value.
- Unclassified: 9 file(s) not represented in the graph (top: (none) 4, .ini 2, .example 1)

## Summary
- 3797 nodes · 9056 edges · 189 communities (125 shown, 64 thin omitted)
- Extraction: 95% EXTRACTED · 5% INFERRED · 0% AMBIGUOUS · INFERRED: 430 edges (avg confidence: 0.92)
- Token cost: 0 input · 0 output

## Graph Freshness
- Built from commit: `a8f2d790`
- Run `git rev-parse HEAD` and compare to check if the graph is stale.
- Run `graphify update .` after code changes (no API cost).

## Community Hubs (Navigation)
- EnviadorFalso
- test_acceso.py
- aseguradoras.py
- sap.py
- expedientes_seguros/reglas.py
- test_logs_ejecuciones.py
- armar
- ejecuciones.py
- expedientes_seguros/configuracion.py
- corte_caja/servicios.py
- 02_esquema.sql
- EjecucionEnCurso
- core/cli.py
- test_arquitectura.py
- desplegar
- corte_caja/views.py
- test_emision_automatica.py
- visor.js
- expedientes_seguros/servicios.py
- corte_caja/reglas.py
- test_tarea_buzon.py
- Solicitud
- tests/test_corte_caja.py
- admin.py
- _guardar
- expedientes_seguros/views.py
- tests/test_contrasenas.py
- archivador.py
- armar_paquete
- auth.py
- emitir_si_corresponde
- extensions.py
- contrasenas/reglas.py
- registro.py
- app/__init__.py
- robot/correo.py
- desplegar
- pytest
- armar_paquete
- emblema-canella.js
- test_admin_usuarios.py
- config.py
- scripts/instalar_pruebas.ps1
- entrar
- test_migraciones.py
- test_interfaz.py
- historial.py
- re
- Identidad
- buscar_logs
- expedientes_seguros/views.py
- plantillas/instalar_pruebas.ps1
- registro
- sesion.js
- _conciliar_por_oc
- BuzonFalso
- SmtpFalso
- test_notificaciones.py
- interaccion.js
- cccaddy.sh
- env.py
- contrasenas/views.py
- vista_previa_pdf
- consulta.py
- menu.js
- checklist.js
- static/inicio.js
- parallax-acceso.js
- scripts/actualizar.ps1
- cuadre.py
- js/inicio.js
- BuzonEws
- Usuario
- cccaddy_remoto.ps1
- modo_envio
- plantillas/actualizar.ps1
- SapFalso
- smtp.py
- _SmtpFalso
- StodPruebas
- crear_usuario
- directorio.py
- ConsultasRobot
- _numero_verificado_fel
- ventanas.js
- test_seguridad_robot.py
- extensions.py
- tipo_emision
- expedientes_seguros/configuracion.py
- extensions.py
- FacturaAcumulada
- _evaluar_registros
- test_servidor.py
- test_proceso_correo.py
- _ConexionEscritura
- entrar
- _completar_con_sap
- entrar
- Lista de solicitudes del rango con sus filtros. Las tarjetas y las opciones de…
- StodNoDisponible
- os
- _propuesta
- TestNoResponderEnCiclo
- contrasenas.js
- contrasenas/views.py
- parametrize
- acciones.py
- parametrize
- Autorizador
- enviar_contrasena_al_proveedor
- _documentos_fel
- EscrituraBloqueada
- parametrize
- contrasenas/configuracion.py
- fixture
- avisos.py
- ocr.py
- gerentes_de_persona
- _pendiente
- StodSimulado
- _leer_serie_dte
- tests/test_contrasenas_pestanas.py
- pytest
- test_ocr_lectura.py
- tests/conftest.py
- extract_metadata_from_documents
- contrasenas/__init__.py
- e2e/test_contrasenas_pestanas.py
- TestMontos
- TestOcsYaConContrasena
- GenerarReporteDiario.cs
- mensaje_contrasena
- _separar_por_proveedor
- _nit_proveedor_de_oc
- _verificar_nit_emisor
- _agrupar_por_realizador
- _nit_emisor_de_la_hoja
- corte_caja/configuracion.py
- destinatarios_contrasena
- BuzonOwa
- _total_en_letras
- stod
- Buzon
- PaginaLista
- _LectorOcr
- _ocs_que_nombran_factura
- e2e/test_corte_caja.py
- _crystal_real
- _tabla
- _CursorFalso
- _ConexionFalsa
- test_si_stod_no_responde_el_error_es_claro_y_sin_datos_tecnicos

## God Nodes (most connected - your core abstractions)
1. `Solicitud` - 80 edges
2. `crear_usuario()` - 74 edges
3. `Usuario` - 62 edges
4. `armar()` - 53 edges
5. `get_logger()` - 52 edges
6. `Paquete` - 47 edges
7. `entrar()` - 44 edges
8. `Autorizador` - 42 edges
9. `create_app()` - 37 edges
10. `solo_quien_administra()` - 37 edges

## Surprising Connections (you probably didn't know these)
- `test_documentos_genera_la_contrasena_oficial_que_falta()` --uses--> `Solicitud`  [INFERRED]
  tests/test_contrasenas.py → app/modulos/contrasenas/models.py
- `test_el_modelo_lee_las_columnas_que_dejo_el_prototipo()` --uses--> `Solicitud`  [INFERRED]
  tests/test_contrasenas.py → app/modulos/contrasenas/models.py
- `test_agregar_valida_el_gerente_contra_stod_y_guarda_su_nombre_exacto()` --uses--> `Autorizador`  [INFERRED]
  tests/test_contrasenas.py → app/modulos/contrasenas/models.py
- `test_una_persona_puede_tener_varios_gerentes()` --uses--> `Autorizador`  [INFERRED]
  tests/test_contrasenas.py → app/modulos/contrasenas/models.py
- `test_si_stod_rechaza_el_cambio_no_se_registra_nada()` --uses--> `CambioAutorizador`  [INFERRED]
  tests/test_contrasenas.py → app/modulos/contrasenas/models.py

## Import Cycles
- 2-file cycle: `app/modulos/contrasenas/__init__.py -> app/modulos/contrasenas/acciones.py -> app/modulos/contrasenas/__init__.py`
- 2-file cycle: `app/modulos/contrasenas/__init__.py -> app/modulos/contrasenas/models.py -> app/modulos/contrasenas/__init__.py`
- 2-file cycle: `app/modulos/contrasenas/__init__.py -> app/modulos/contrasenas/paquete_gerente.py -> app/modulos/contrasenas/__init__.py`
- 2-file cycle: `app/modulos/contrasenas/__init__.py -> app/modulos/contrasenas/tareas.py -> app/modulos/contrasenas/__init__.py`
- 2-file cycle: `app/modulos/contrasenas/__init__.py -> app/modulos/contrasenas/autorizadores.py -> app/modulos/contrasenas/__init__.py`
- 2-file cycle: `app/modulos/contrasenas/__init__.py -> app/modulos/contrasenas/validacion.py -> app/modulos/contrasenas/__init__.py`
- 2-file cycle: `app/modulos/corte_caja/__init__.py -> app/modulos/corte_caja/cli.py -> app/modulos/corte_caja/__init__.py`
- 2-file cycle: `app/modulos/corte_caja/__init__.py -> app/modulos/corte_caja/directorio.py -> app/modulos/corte_caja/__init__.py`
- 2-file cycle: `app/modulos/expedientes_seguros/__init__.py -> app/modulos/expedientes_seguros/cli.py -> app/modulos/expedientes_seguros/__init__.py`
- 2-file cycle: `app/modulos/expedientes_seguros/__init__.py -> app/modulos/expedientes_seguros/aseguradoras.py -> app/modulos/expedientes_seguros/__init__.py`
- 2-file cycle: `app/modulos/expedientes_seguros/__init__.py -> app/modulos/expedientes_seguros/firmas.py -> app/modulos/expedientes_seguros/__init__.py`
- 3-file cycle: `app/modulos/contrasenas/__init__.py -> app/modulos/contrasenas/paquete_gerente.py -> app/modulos/contrasenas/consulta.py -> app/modulos/contrasenas/__init__.py`
- 3-file cycle: `app/modulos/contrasenas/__init__.py -> app/modulos/contrasenas/paquete_gerente.py -> app/modulos/contrasenas/documentos.py -> app/modulos/contrasenas/__init__.py`
- 3-file cycle: `app/modulos/contrasenas/__init__.py -> app/modulos/contrasenas/paquete_gerente.py -> app/modulos/contrasenas/models.py -> app/modulos/contrasenas/__init__.py`
- 3-file cycle: `app/modulos/contrasenas/__init__.py -> app/modulos/contrasenas/paquete_gerente.py -> app/modulos/contrasenas/views.py -> app/modulos/contrasenas/__init__.py`
- 3-file cycle: `app/modulos/contrasenas/__init__.py -> app/modulos/contrasenas/validacion.py -> app/modulos/contrasenas/documentos.py -> app/modulos/contrasenas/__init__.py`
- 3-file cycle: `app/modulos/contrasenas/__init__.py -> app/modulos/contrasenas/tareas.py -> app/modulos/contrasenas/robot/emision.py -> app/modulos/contrasenas/__init__.py`
- 3-file cycle: `app/modulos/contrasenas/__init__.py -> app/modulos/contrasenas/tareas.py -> app/modulos/contrasenas/robot/correo.py -> app/modulos/contrasenas/__init__.py`
- 3-file cycle: `app/modulos/contrasenas/__init__.py -> app/modulos/contrasenas/tareas.py -> app/modulos/contrasenas/views.py -> app/modulos/contrasenas/__init__.py`
- 3-file cycle: `app/modulos/contrasenas/__init__.py -> app/modulos/contrasenas/validacion.py -> app/modulos/contrasenas/consulta.py -> app/modulos/contrasenas/__init__.py`

## Communities (189 total, 64 thin omitted)

### Community 0 - "EnviadorFalso"
Cohesion: 0.40
Nodes (3): EnviadorFalso, smtp(), test_enviador_smtp_usa_tls_autentica_y_reintenta_fallas_temporales()

### Community 1 - "test_acceso.py"
Cohesion: 0.04
Nodes (14): _cliente(), _con_nivel(), _input(), test_acceso_foco_en_usuario_al_abrir(), test_acceso_permite_mostrar_la_contrasena(), test_admin_asigna_y_retira_acceso(), test_admin_deshabilita_usuario_y_cierra_su_sesion(), test_alcanza_compara_niveles() (+6 more)

### Community 2 - "aseguradoras.py"
Cohesion: 0.07
Nodes (37): nivel_actual(), puede_administrar(), solo_quien_administra(), envoltura(), aseguradora_editar(), aseguradora_eliminar(), aseguradora_nueva(), aseguradoras() (+29 more)

### Community 3 - "sap.py"
Cohesion: 0.08
Nodes (22): es_dpi(), Anexo, Factura, _fecha(), Llamada, Pendiente, RepositorioSap, SapNoDisponible (+14 more)

### Community 4 - "expedientes_seguros/reglas.py"
Cohesion: 0.04
Nodes (45): FormFirma, Adjunto, aplicar_plantilla(), correo_eml(), correo_invalido(), correo_saliente(), cuerpo_html(), DatosFirma (+37 more)

### Community 5 - "test_logs_ejecuciones.py"
Cohesion: 0.07
Nodes (39): ejecutar_tarea(), mantenimiento_al_iniciar(), Ejecucion, _ejecucion_con_error(), _ejecucion_en_curso(), _ejecucion_sin_cambios(), _eventos(), _registrar() (+31 more)

### Community 6 - "armar"
Cohesion: 0.07
Nodes (12): aplicar_correcciones(), _alertas_de_emparejamiento(), armar(), factura(), TestArmarPropuesta, TestAutorizador, TestCorrecciones, TestNumeroImposible (+4 more)

### Community 7 - "ejecuciones.py"
Cohesion: 0.09
Nodes (20): ejecucion(), _en_curso(), _exigir_habilitado(), _iniciar(), marcar_interrumpidas(), mensaje_de_error(), ModuloDeshabilitado, purgar_sin_cambios() (+12 more)

### Community 8 - "expedientes_seguros/configuracion.py"
Cohesion: 0.12
Nodes (25): agregar(), avisar(), destinatarios(), pintar(), separar(), sincronizar(), valor(), campo() (+17 more)

### Community 9 - "corte_caja/servicios.py"
Cohesion: 0.18
Nodes (5): Buzon, Correo, Clasificacion, html_rechazo(), _Procesador

### Community 10 - "02_esquema.sql"
Cohesion: 0.10
Nodes (34): alembic_version, CORTE_CAJA_ARCHIVOS, CORTE_CAJA_CORREOS, CORTE_CAJA_EMPRESAS, EXPEDIENTES_SEGUROS_ASEGURADORAS, EXPEDIENTES_SEGUROS_CODIGOS, EXPEDIENTES_SEGUROS_DOCUMENTOS, EXPEDIENTES_SEGUROS_PAQUETES (+26 more)

### Community 11 - "EjecucionEnCurso"
Cohesion: 0.12
Nodes (8): EjecucionEnCurso, ResumenEjecucion, ultimas_ejecuciones(), crear_ejecucion(), estado(), ejecutar(), inicio(), test_tarea_puede_terminar_sin_cambios()

### Community 12 - "core/cli.py"
Cohesion: 0.07
Nodes (25): instalar(), listar_usuarios(), logs_buscar(), modulos_listar(), modulos_sincronizar(), notificaciones_probar(), notificaciones_reintentar(), quitar_superadmin() (+17 more)

### Community 13 - "test_arquitectura.py"
Cohesion: 0.08
Nodes (29): _carpetas_de_modulos(), _id_declarado(), _imports(), _modifica_configuracion_comun(), _nombre(), _resolver(), _tablas(), test_cada_modulo_tiene_sus_pruebas() (+21 more)

### Community 14 - "desplegar"
Cohesion: 0.07
Nodes (29): concurrency, cancel-in-progress, group, name, needs, runs-on, steps, timeout-minutes (+21 more)

### Community 15 - "corte_caja/views.py"
Cohesion: 0.14
Nodes (16): _ahora_utc(), Archivo, Correo, _cajas(), detalle(), _dia_local(), _fecha(), _filtro_texto_y_fechas() (+8 more)

### Community 16 - "test_emision_automatica.py"
Cohesion: 0.06
Nodes (31): revisar_forma_de_pago_pendiente(), bd(), ConexionBloqueada, sin_conexiones_externas(), bloqueada(), stod_falso(), StodFalso, _emitir() (+23 more)

### Community 17 - "visor.js"
Cohesion: 0.19
Nodes (24): actualizarChecklist(), actualizarContador(), alternar(), asignar(), asignarPorAsignar(), avisarCompleto(), cancelarTodo(), cerrarYIr() (+16 more)

### Community 18 - "expedientes_seguros/servicios.py"
Cohesion: 0.06
Nodes (30): _formato_logo(), logo_firma(), mi_firma(), _propuesta(), ArchivoConfiguracion, Firma, _ahora(), aseguradora_de() (+22 more)

### Community 19 - "corte_caja/reglas.py"
Cohesion: 0.06
Nodes (39): carpeta_destino(), clasificar(), dominio(), Error, _error_de_fecha(), es_adjunto_ignorable(), es_mensaje_automatico(), es_sin_movimiento() (+31 more)

### Community 20 - "test_tarea_buzon.py"
Cohesion: 0.14
Nodes (21): CorreoProcesado, _adjunto(), BuzonConCarpetas, BuzonFalso, _correr(), _generada(), _mensaje(), _metadata() (+13 more)

### Community 21 - "Solicitud"
Cohesion: 0.15
Nodes (21): propuesta_vigente(), ProveedorTercero, Solicitud, json_cargar(), _aceptar(), _ahora(), _correcciones_del_formulario(), _corregir() (+13 more)

### Community 22 - "tests/test_corte_caja.py"
Cohesion: 0.17
Nodes (22): Adjunto, correo(), procesar(), test_adjuntos_auxiliares_se_archivan_junto_al_corte(), test_cada_empresa_usa_su_plantilla_de_carpetas(), test_cli_importa_el_historial_sin_duplicar(), test_configuracion_incompleta_falla_con_mensaje_claro(), test_correo_invalido_se_rechaza_solo_al_remitente_y_escapado() (+14 more)

### Community 24 - "admin.py"
Cohesion: 0.07
Nodes (32): _aplicar_permisos(), _avisar_resultado(), aviso_correo(), aviso_detalle(), aviso_reintentar(), avisos(), _contexto_admin(), ejecucion_detalle() (+24 more)

### Community 25 - "_guardar"
Cohesion: 0.13
Nodes (17): contar_consultas(), _guardar(), _pantalla(), test_control_de_correos_en_pantalla(), test_filtro_por_estado(), test_filtro_por_gerente_y_combinado_con_estado(), test_la_lista_muestra_conteos_nota_de_mixtos_y_numero_de_contrasena(), test_la_lista_ofrece_el_filtro_de_gerente_con_sus_numeros() (+9 more)

### Community 26 - "expedientes_seguros/views.py"
Cohesion: 0.05
Nodes (51): Paquete, checklist_de(), guardar_modo_envio(), purgar_antiguos(), sellos_de(), paquete(), anchos(), _aseguradora_formulario() (+43 more)

### Community 27 - "tests/test_contrasenas.py"
Cohesion: 0.04
Nodes (45): _detallada(), _enlace_tarjeta(), _eventos(), _filas(), _opciones(), _pdf_como_crystal(), _s(), test_abrir_una_solicitud_queda_en_el_log() (+37 more)

### Community 28 - "archivador.py"
Cohesion: 0.19
Nodes (7): Archivador, ArchivoGuardado, _candidatos(), sha256(), _sha256_archivo(), test_archivador_no_duplica_el_mismo_contenido(), test_archivador_no_sale_de_la_raiz()

### Community 29 - "armar_paquete"
Cohesion: 0.11
Nodes (20): sha256(), ruta_accesible(), separar_por_documento(), adjuntos_de(), armar_paquete(), carpeta_paquete(), directorio_trabajo(), _evidencia_sellos() (+12 more)

### Community 30 - "auth.py"
Cohesion: 0.11
Nodes (13): acceso(), _bloqueado(), cargar_usuario(), _ip(), _registrar_fallo(), salir(), sesion_estado(), sesion_extender() (+5 more)

### Community 31 - "emitir_si_corresponde"
Cohesion: 0.09
Nodes (21): leer(), estado(), estado_propuesta(), exigir_forma_de_pago(), nivel(), nivel_alerta(), tipo_emision_de(), emitidas_hoy() (+13 more)

### Community 32 - "extensions.py"
Cohesion: 0.12
Nodes (15): guardar_orden(), ModuloDisponible, modulos_de_usuario(), Atencion, Cifras, cifras(), inicio(), _inicio_del_dia_utc() (+7 more)

### Community 33 - "contrasenas/reglas.py"
Cohesion: 0.06
Nodes (31): autorizadores(), a_hora_local(), condiciones_manuales(), contar_correos(), control_mes(), _correo(), correos_distintos(), empleados_nuevos() (+23 more)

### Community 34 - "registro.py"
Cohesion: 0.11
Nodes (7): ContextoEjecucion, cargar_modulos(), DefinicionModulo, _descubrir(), RegistroModulos, tarea_demo(), test_definicion_de_modulo_validada()

### Community 35 - "app/__init__.py"
Cohesion: 0.08
Nodes (13): sincronizar_si_hay_esquema(), url_pagina(), instalar_cabeceras(), create_app(), _instalar_plantillas(), test_los_scripts_se_sirven_como_javascript_aunque_windows_diga_otra_cosa(), _mover(), test_api_con_sesion_vencida_responde_401() (+5 more)

### Community 36 - "robot/correo.py"
Cohesion: 0.08
Nodes (22): _ahora_local(), _ahora_utc(), es_imagen(), _extraer_paginas(), _fecha_recibido(), _guardar_hojas_oc(), _hash_archivo(), _ignorar_sin_pdf() (+14 more)

### Community 37 - "desplegar"
Cohesion: 0.07
Nodes (29): concurrency, cancel-in-progress, group, name, needs, runs-on, steps, timeout-minutes (+21 more)

### Community 38 - "pytest"
Cohesion: 0.10
Nodes (10): test_con_bom_para_powershell_5(), test_instala_todos_los_requirements(), test_powershell_sin_errores_de_sintaxis(), test_con_bom_para_powershell_5(), test_el_puerto_interno_lo_pone_el_instalador(), test_el_workflow_despliega_solo_si_pasan_las_pruebas(), test_env_del_despliegue_no_lleva_secretos(), test_instala_todos_los_requirements() (+2 more)

### Community 39 - "armar_paquete"
Cohesion: 0.07
Nodes (28): armar_pdf(), _escribir_notas(), armar(), concatenar(), contar_paginas(), imagen_pagina(), leer(), PdfInvalido (+20 more)

### Community 41 - "emblema-canella.js"
Cohesion: 0.15
Nodes (5): contenedor, iniciar(), animar(), pintar(), TINTE

### Community 42 - "test_admin_usuarios.py"
Cohesion: 0.32
Nodes (7): _abrir_edicion_del_operador(), _elegir_rol(), _opcion(), _rol_en_base(), test_confirmar_si_da_el_rol_de_administrador(), test_guardar_sin_tocar_el_rol_no_pide_confirmacion(), test_marcar_administrador_pide_confirmacion_y_cancelar_no_guarda_nada()

### Community 43 - "config.py"
Cohesion: 0.27
Nodes (7): _bool(), Config, DevelopmentConfig, _env(), _lista(), ProductionConfig, TestingConfig

### Community 44 - "scripts/instalar_pruebas.ps1"
Cohesion: 0.19
Nodes (5): Assert-Salida(), Find-Python(), Get-VersionPython(), Install-Servicio(), Write-Hecho()

### Community 45 - "entrar"
Cohesion: 0.33
Nodes (7): test_aviso_de_sesion_por_vencer_y_extender(), test_deshabilitar_un_modulo_pide_confirmacion_y_cancelar_no_cambia_nada(), test_login_correcto_lleva_al_inicio_sin_errores_js(), test_login_incorrecto_avisa_en_espanol_y_no_entra(), test_ojo_muestra_y_oculta_la_contrasena(), test_operador_entra_a_un_modulo_asignado(), test_sin_modulo_asignado_ve_acceso_denegado()

### Community 46 - "test_migraciones.py"
Cohesion: 0.07
Nodes (11): incluir_en_migracion(), _datos_iniciales(), main(), app_vacia(), _conservar_logging(), _diferencias(), _tablas(), test_downgrade_deshace_todo_y_se_puede_volver_a_aplicar() (+3 more)

### Community 48 - "test_interfaz.py"
Cohesion: 0.09
Nodes (6): _ids_en_menu(), _ids_en_pantalla(), test_el_orden_de_las_tarjetas_se_guarda_y_lo_sigue_el_menu(), test_portada_saluda_con_fecha_y_cifras(), test_tarjeta_muestra_ultima_ejecucion_y_titulo_de_seccion(), test_un_modulo_asignado_despues_aparece_al_final()

### Community 49 - "historial.py"
Cohesion: 0.21
Nodes (12): a_utc(), convertir_procesados(), convertir_rechazados(), CorreoImportado, _empresa(), _fecha_corte(), _grupos(), _identificador() (+4 more)

### Community 50 - "re"
Cohesion: 0.06
Nodes (25): _datos_del_proveedor(), _marcar_fuera_de_cartera(), recalcular_propuesta(), armar_contrasena_propuesta(), dias_de_condicion(), _es_factura_fel(), _estado(), _fecha_segun_sap() (+17 more)

### Community 51 - "Identidad"
Cohesion: 0.09
Nodes (15): Identidad, IdentidadNoDisponible, normalizar_usuario(), proveedor_identidad(), ProveedorIdentidad, registrar_proveedor(), _cadena_conexion(), conexion_stod() (+7 more)

### Community 52 - "buscar_logs"
Cohesion: 0.08
Nodes (15): ArchivoDiarioHandler, buscar_logs(), configurar_logging(), ContextoFilter, _hora_local(), JsonFormatter, _leer_inverso(), _modulo_desde_registro() (+7 more)

### Community 53 - "expedientes_seguros/views.py"
Cohesion: 0.08
Nodes (24): definicion_sello_valida(), sello_valido(), bandeja(), buscar(), crear_repositorio(), FilaBandeja, ruta_anexo(), buscar() (+16 more)

### Community 54 - "plantillas/instalar_pruebas.ps1"
Cohesion: 0.19
Nodes (5): Assert-Salida(), Find-Python(), Get-VersionPython(), Install-Servicio(), Write-Hecho()

### Community 55 - "registro"
Cohesion: 0.19
Nodes (12): sincronizar_catalogo(), registro(), _sembrar(), UsuarioQA, _pedir(), _rutas_de_modulos(), test_hay_modulos_y_rutas_que_revisar(), test_ninguna_ruta_de_un_modulo_responde_sin_sesion() (+4 more)

### Community 56 - "sesion.js"
Cohesion: 0.44
Nodes (9): consultar(), entendido(), extender(), formato(), guardar(), mostrar(), ocultar(), salir() (+1 more)

### Community 57 - "_conciliar_por_oc"
Cohesion: 0.10
Nodes (9): ResultadoConciliacion, _conciliar_por_oc(), resultado_fuera_de_cartera(), resultado_gestion_propia(), _monto_cero(), _resultado_oc_en_cero(), TestConciliarPorOc, TestGestionPropia (+1 more)

### Community 60 - "test_notificaciones.py"
Cohesion: 0.08
Nodes (27): Notificacion, _admins_con_correo(), Cambio, describir(), despachar(), tarea(), ejemplo(), enviar() (+19 more)

### Community 61 - "interaccion.js"
Cohesion: 0.36
Nodes (5): confirmar(), mostrarCargando(), mostrarPantalla(), pedirConfirmacion(), spinner()

### Community 62 - "cccaddy.sh"
Cohesion: 0.36
Nodes (11): _cc_fit(), _cc_rule(), _ccc_cargar(), _ccc_draw(), _ccc_edad(), _ccc_log(), _ccc_login(), _ccc_ps() (+3 more)

### Community 63 - "env.py"
Cohesion: 0.25
Nodes (5): get_engine(), get_engine_url(), get_metadata(), run_migrations_offline(), run_migrations_online()

### Community 64 - "contrasenas/views.py"
Cohesion: 0.16
Nodes (19): hoy_guatemala(), archivo_solicitud(), archivos_json(), _compaginar(), contrasena_oficial(), control_correos(), _documentos_de(), documentos_solicitud() (+11 more)

### Community 65 - "vista_previa_pdf"
Cohesion: 0.33
Nodes (3): _latin(), vista_previa_pdf(), monto()

### Community 66 - "consulta.py"
Cohesion: 0.06
Nodes (22): puede_operar(), control(), datos_del_detalle(), _entero(), gerente_a_pendientes(), gerente_del_detalle(), GerenteDetalle, Gerentes (+14 more)

### Community 72 - "cuadre.py"
Cohesion: 0.20
Nodes (12): caja_de(), CajaDirectorio, _coincide_nombre(), correos(), dia_inicial(), es_de_la_caja(), estado_de_la_caja(), estado_del_dia() (+4 more)

### Community 80 - "js/inicio.js"
Cohesion: 0.31
Nodes (8): anunciar(), aviso, contenedor, guardar(), moverConAnimacion(), ordenarMenu(), sinMovimiento, soltar()

### Community 81 - "BuzonEws"
Cohesion: 0.14
Nodes (4): BuzonEws, BuzonNoDisponible, _usar_proxy(), send()

### Community 84 - "modo_envio"
Cohesion: 0.67
Nodes (5): actualizar(), enlaceTelefono(), marca(), poner(), valor()

### Community 98 - "smtp.py"
Cohesion: 0.11
Nodes (10): CorreoNoEnviado, Enviador, registrar_enviador(), EnviadorSimulado, EnviadorSmtp, _explicar(), instalar(), _temporal() (+2 more)

### Community 100 - "StodPruebas"
Cohesion: 0.15
Nodes (3): StodPruebas, test_autorizadores_de_una_empresa(), test_facturas_en_contrasenas_vigentes_y_anticipos_son_solo_consultas()

### Community 101 - "crear_usuario"
Cohesion: 0.12
Nodes (19): crear_usuario(), test_admin_no_deshabilita_a_otro_admin(), test_prerregistro_de_inactivo_en_stod_avisa(), test_supervisa_forzado_en_un_modulo_que_no_lo_admite_se_ignora(), test_un_supervisa_que_ya_tenia_no_se_pierde_al_guardar(), test_sin_el_modulo_da_403(), test_admin_actualiza_correo_por_defecto(), test_admin_crea_aseguradora_con_dos_codigos() (+11 more)

### Community 103 - "directorio.py"
Cohesion: 0.19
Nodes (13): caja_editar(), caja_eliminar(), caja_nueva(), cajas(), _datos(), FormCaja, _llenar(), Caja (+5 more)

### Community 110 - "ventanas.js"
Cohesion: 0.15
Nodes (25): abrirSelector(), abrirVentana(), actualizarConteo(), ajustarNotas(), botonesHoja(), cargarArchivos(), cargarHojas(), claveVisor() (+17 more)

### Community 111 - "test_seguridad_robot.py"
Cohesion: 0.08
Nodes (21): aviso_documentos_incompletos(), aviso_duplicados(), aviso_proveedor(), _avisos_del_registro(), _rechazar_si_ya_pagada(), test_la_firma_de_los_avisos_sale_del_env(), _registro_aceptado(), _StodConAnticipos (+13 more)

### Community 112 - "extensions.py"
Cohesion: 0.08
Nodes (25): revalidar_sesion(), controlar_acceso(), instalar(), respuesta_denegada(), respuesta_modulo_no_disponible(), respuesta_no_autenticado(), solo_administradores(), envoltura() (+17 more)

### Community 113 - "tipo_emision"
Cohesion: 0.13
Nodes (13): tipo_emision(), TestEmisionAutomatica, TestTipoEmision, _propuesta_emision(), test_automatica_solo_con_todos_los_numeros_comprobados(), test_con_alertas_la_emision_es_manual(), test_factura_de_entrega_anterior_no_se_exige(), test_gerente_que_no_salio_del_panel_queda_manual() (+5 more)

### Community 116 - "expedientes_seguros/configuracion.py"
Cohesion: 0.07
Nodes (23): ceco_por_defecto(), ConfigCorreo, ConfigSap, ConfiguracionIncompleta, correo(), _identificador(), retencion_dias(), sap() (+15 more)

### Community 117 - "extensions.py"
Cohesion: 0.15
Nodes (5): _campo_nombre(), _limpiar_espacios(), FormTercero, tercero_quitar(), terceros()

### Community 119 - "FacturaAcumulada"
Cohesion: 0.17
Nodes (19): FacturaAcumulada, _ahora(), ConciliadorLogico, DatosFacturaExtraidos, _fmt(), _conciliar_una_oc(), backlog(), conciliar() (+11 more)

### Community 120 - "_evaluar_registros"
Cohesion: 0.11
Nodes (6): _anotar_ya_con_contrasena(), _evaluar_registros(), _ocs_con_contrasena(), _proveedor_segun_sap(), TestProveedorSegunSap, TestRegistroCompleto

### Community 121 - "test_servidor.py"
Cohesion: 0.23
Nodes (4): opciones_servidor(), test_con_proxy_confia_en_su_ip_real_y_https(), test_sin_variables_escucha_solo_en_el_equipo(), test_variables_vacias_usan_los_valores_por_defecto()

### Community 122 - "test_proceso_correo.py"
Cohesion: 0.21
Nodes (5): _armar_registro(), _armar_registro_grupo(), _facturas_por_el_total(), resultado(), TestArmarRegistro

### Community 124 - "entrar"
Cohesion: 0.12
Nodes (16): entrar(), test_bloqueo_por_intentos_incluso_sin_usuario_local(), test_bloqueo_vence(), test_contrasena_incorrecta(), test_csrf_activo_en_formularios_y_api(), test_deshabilitado_en_hub_no_entra(), test_inactivo_en_stod_no_entra(), test_prerregistro_con_modulos() (+8 more)

### Community 125 - "_completar_con_sap"
Cohesion: 0.29
Nodes (6): _completar_con_sap(), _historial(), _mapear(), _md(), _stod(), TestFueraDeCartera

### Community 126 - "entrar"
Cohesion: 0.15
Nodes (18): clase_de_hoja(), numero_oc(), oc_de_hoja(), test_el_puerto_interno_lo_pone_el_instalador(), test_el_workflow_despliega_solo_si_pasan_las_pruebas(), _valor(), _sembrar(), test_el_detalle_muestra_el_documento_y_la_fila_abre_con_espera() (+10 more)

### Community 127 - "Lista de solicitudes del rango con sus filtros. Las tarjetas y las opciones de…"
Cohesion: 0.09
Nodes (14): _informe_md(), main(), _nombre_archivo(), recorrer(), _ruta(), errores_js(), servidor(), servidor_aparte() (+6 more)

### Community 128 - "StodNoDisponible"
Cohesion: 0.18
Nodes (3): _SinStod, StodNoDisponible, test_sin_stod_las_correcciones_de_fecha_y_facturas_se_aplican_igual()

### Community 129 - "os"
Cohesion: 0.14
Nodes (7): _ancho(), CrystalStod, _ejecutar_programa(), formato_vigente(), GeneradorPdf, subtotal_en_hojas_intermedias(), test_el_formato_que_cambio_en_stod_se_copia_y_el_anterior_se_respalda()

### Community 130 - "_propuesta"
Cohesion: 0.08
Nodes (17): parametros_stod(), _ConexionGrabacion, _grabador(), _propuesta(), StodGerentes, StodValidacion, test_correcciones_cambian_gerente_fecha_y_facturas_sin_tocar_montos(), test_correcciones_invalidas_dan_error() (+9 more)

### Community 131 - "TestNoResponderEnCiclo"
Cohesion: 0.15
Nodes (6): _avisar_proveedor(), _envia_correos(), _facturas_ya_avisadas(), _avisos(), TestNoResponderEnCiclo, Buzon

### Community 133 - "contrasenas/views.py"
Cohesion: 0.06
Nodes (28): CrystalNoDisponible, archivos(), carpeta_de(), CarpetaNoDisponible, es_imagen(), _hojas_guardadas(), miniatura(), notas_elegidas() (+20 more)

### Community 134 - "parametrize"
Cohesion: 0.11
Nodes (6): _escrito_en(), _numero_de_autorizacion(), numero_oc(), _tiene_autorizacion_fel(), TestNumeroPegado, TestNumerosDeOcYFactura

### Community 139 - "acciones.py"
Cohesion: 0.12
Nodes (15): anular_contrasena(), _bloqueo(), _buscar(), cambiar_autorizador(), _id_stod(), _quien(), _solicitud_de(), asignar_gerente() (+7 more)

### Community 140 - "parametrize"
Cohesion: 0.10
Nodes (23): insignia_contrasena(), _con_nivel(), _propuesta_json(), test_agregar_y_quitar_un_proveedor_de_terceros(), test_anular_se_bloquea_como_el_prototipo(), test_autorizadores_es_solo_para_quien_administra(), test_cambiar_autorizador_se_bloquea_como_el_prototipo(), test_cambiar_y_anular_son_solo_para_quien_administra() (+15 more)

### Community 141 - "Autorizador"
Cohesion: 0.27
Nodes (9): autorizador_agregar(), autorizador_editar(), autorizador_quitar(), _despues_de_guardar(), _gerente(), gerente_cambiar(), gerente_quitar(), _volver() (+1 more)

### Community 142 - "enviar_contrasena_al_proveedor"
Cohesion: 0.17
Nodes (4): enviar_contrasena_al_proveedor(), pdf(), StodCorreos, TestEnvio

### Community 143 - "_documentos_fel"
Cohesion: 0.24
Nodes (3): _documentos_fel(), TestAutorizacionPartida, TestDocumentosFel

### Community 144 - "EscrituraBloqueada"
Cohesion: 0.11
Nodes (10): ConfiguracionStod, _deshacer(), EscrituraBloqueada, GrabadorStodPruebas, _linea_comparable(), TestGrabadoEnStod, GrabadorFalso, GrabadorValidacion (+2 more)

### Community 145 - "parametrize"
Cohesion: 0.09
Nodes (6): area_gestion_propia(), area_gestion_propia_en_texto(), mencion_otra_empresa(), TestCompletarConSap, TestDatosDelProveedor, TestOtraEmpresaDelGrupo

### Community 146 - "contrasenas/configuracion.py"
Cohesion: 0.24
Nodes (10): ConfiguracionCrystal, ConfiguracionIncompleta, ConfiguracionRobot, leer_avisos(), leer_crystal(), leer_robot(), _lista(), _si() (+2 more)

### Community 147 - "fixture"
Cohesion: 0.12
Nodes (12): administra(), con_crystal(), CrystalFalso, _fila_vigente(), gerente_con_dos(), opera(), _pdf(), sin_stod_real() (+4 more)

### Community 148 - "avisos.py"
Cohesion: 0.16
Nodes (6): ConfiguracionAvisos, enviar_aviso(), enviar_smtp(), mensaje_contrasena(), _nombre_archivo(), TestMensaje

### Community 149 - "ocr.py"
Cohesion: 0.18
Nodes (11): _cajas(), _carpeta_cache(), convert_from_path(), _extract_pages_from_pdf(), _get_poppler_path(), _guardar_cache(), _huella_cache(), _lector_fel() (+3 more)

### Community 150 - "gerentes_de_persona"
Cohesion: 0.16
Nodes (6): elegir_gerente(), gerente_de_persona(), gerentes_de_persona(), _normal_nombre(), TestGerenteDePersona, TestPersonaConVariosGerentes

### Community 151 - "_pendiente"
Cohesion: 0.19
Nodes (20): _accion(), _acumulada(), _pendiente(), _recargar(), test_aceptar_con_grabacion_genera_el_pdf_oficial_en_la_carpeta(), test_aceptar_dos_veces_solo_valida_una(), test_aceptar_en_simulacion_deja_validada_con_los_parametros_y_el_usuario(), test_aceptar_sin_gerente_pide_elegirlo() (+12 more)

### Community 152 - "StodSimulado"
Cohesion: 0.13
Nodes (22): gerentes_de(), _fila_reporte(), _generada(), _solicitud(), StodReporte, StodSimulado, test_el_cambio_de_gerente_se_ve_con_su_nombre(), test_el_detalle_muestra_el_mismo_gerente_que_la_lista() (+14 more)

### Community 153 - "_leer_serie_dte"
Cohesion: 0.14
Nodes (6): _corregir_serie(), _es_serie_fel(), _leer_serie_dte(), _numero_segun_autorizacion(), _serie_dte(), TestSerieYMoneda

### Community 154 - "tests/test_contrasenas_pestanas.py"
Cohesion: 0.12
Nodes (17): stod(), _contrasena_stod(), _sin_error(), test_cada_nivel_ve_y_abre_solo_sus_pestanas(), test_cada_parametro_suelto_con_valor_invalido(), test_cada_pestana_abre_y_se_marca_como_activa(), test_documentos_y_paquetes_con_datos_raros(), test_fechas_y_monedas_fuera_de_rango() (+9 more)

### Community 155 - "pytest"
Cohesion: 0.11
Nodes (17): Conexion, Cursor, _empresas(), stod_con(), conectar(), test_condiciones_del_proveedor_y_sin_respuesta_de_stod(), caido(), responder() (+9 more)

### Community 156 - "test_ocr_lectura.py"
Cohesion: 0.15
Nodes (5): _classify_page(), _necesita_relectura(), TestCacheOcr, TestClasificarPagina, TestSegundaLecturaFel

### Community 157 - "tests/conftest.py"
Cohesion: 0.19
Nodes (9): admin(), aislar_peticiones(), app(), autorizado(), client(), entrar_como(), _entrar(), sin_permiso() (+1 more)

### Community 158 - "extract_metadata_from_documents"
Cohesion: 0.13
Nodes (6): ReglaProveedor, _es_numero_de_nit(), extract_metadata_from_documents(), buscar_autorizador(), realizada_por(), _moneda_factura()

### Community 159 - "contrasenas/__init__.py"
Cohesion: 0.20
Nodes (7): configurar(), _ahora(), _guardar_eml(), _emitir(), fuente_buzon(), revisar_buzon(), revisar_forma_pago()

### Community 160 - "e2e/test_contrasenas_pestanas.py"
Cohesion: 0.17
Nodes (23): entrar(), _gerente(), _pestanas(), _sembrar_noviembre(), test_anular_exige_motivo_y_confirma(), test_autorizadores_asignar_desde_stod_y_quitar(), test_autorizadores_buscar_gerente_y_desplegar_sus_personas(), test_autorizadores_cambiar_el_gerente_de_una_persona_desde_la_lista() (+15 more)

### Community 162 - "TestMontos"
Cohesion: 0.21
Nodes (4): _a_numero(), _total_estructurado(), _total_fila_totales(), TestMontos

### Community 165 - "mensaje_contrasena"
Cohesion: 0.19
Nodes (4): cuerpo_contrasena_proveedor(), fecha_limite_recepcion(), _plantilla(), TestFechaLimite

### Community 167 - "_nit_proveedor_de_oc"
Cohesion: 0.23
Nodes (4): _es_nit_excluido(), _nit_proveedor_de_oc(), TestNitProveedorDeOc, TestNitsExcluidos

### Community 169 - "_agrupar_por_realizador"
Cohesion: 0.25
Nodes (3): _agrupar_por_realizador(), _normalizar_nombre(), TestAgruparPorGerente

### Community 170 - "_nit_emisor_de_la_hoja"
Cohesion: 0.24
Nodes (3): _nit_emisor_de_la_hoja(), TestNitEmisorEnImagen, falla()

### Community 171 - "corte_caja/configuracion.py"
Cohesion: 0.16
Nodes (9): Configuracion, ConfiguracionIncompleta, leer(), _valor(), Empresa, crear_archivador(), crear_buzon(), empresas_activas() (+1 more)

### Community 172 - "destinatarios_contrasena"
Cohesion: 0.27
Nodes (3): destinatarios_contrasena(), limpiar_correos(), TestDestinatarios

### Community 175 - "stod"
Cohesion: 0.18
Nodes (12): stod(), test_actualiza_datos_desde_stod(), test_admin_solo_registra_usuarios_aunque_fuerce_el_rol(), test_prerregistro_valida_contra_stod(), test_registrar_exige_nombre_y_apellido(), test_revalidacion_api_responde_401(), test_revalidacion_cierra_sesion_si_se_inactiva_en_stod(), test_revalidacion_con_stod_caido_mantiene_la_sesion() (+4 more)

### Community 180 - "e2e/test_corte_caja.py"
Cohesion: 0.47
Nodes (3): _caja(), _existe(), test_eliminar_una_tienda_pide_confirmacion_y_cancelar_no_borra()

### Community 181 - "_crystal_real"
Cohesion: 0.47
Nodes (6): _carpeta_crystal(), _crystal_real(), test_crystal_llama_al_ayudante_con_la_conexion_de_stod_de_pruebas(), ayudante(), test_si_el_ayudante_se_niega_se_muestra_su_motivo_y_no_queda_pdf(), test_sin_ayudante_o_sin_formato_avisa_sin_ejecutar_nada()

### Community 182 - "_tabla"
Cohesion: 0.40
Nodes (4): _filas(), _tabla(), test_filtrar_usuarios_por_modulo_y_nivel(), test_la_lista_muestra_el_nivel_de_cada_modulo()

### Community 184 - "_ConexionFalsa"
Cohesion: 0.29
Nodes (4): _ConexionFalsa, test_gerente_vigente_por_lotes_de_500(), test_ids_vacios_o_invalidos_no_consultan_stod(), test_stod_rechaza_todo_lo_que_no_sea_una_consulta()

### Community 185 - "test_si_stod_no_responde_el_error_es_claro_y_sin_datos_tecnicos"
Cohesion: 0.50
Nodes (4): test_paquete_del_gerente_avisa_si_crystal_falla(), falla(), test_si_stod_no_responde_el_error_es_claro_y_sin_datos_tecnicos(), falla()

## Knowledge Gaps
- **64 thin communities (<3 nodes) omitted from report** — run `graphify query` to explore isolated nodes.

## Suggested Questions
_Questions this graph is uniquely positioned to answer:_

- **Why does `get_logger()` connect `ejecuciones.py` to `os`, `aseguradoras.py`, `test_logs_ejecuciones.py`, `contrasenas/views.py`, `acciones.py`, `core/cli.py`, `Autorizador`, `EjecucionEnCurso`, `corte_caja/views.py`, `expedientes_seguros/servicios.py`, `avisos.py`, `ocr.py`, `Solicitud`, `admin.py`, `auth.py`, `contrasenas/__init__.py`, `emitir_si_corresponde`, `registro.py`, `app/__init__.py`, `robot/correo.py`, `re`, `Identidad`, `buscar_logs`, `expedientes_seguros/views.py`, `test_notificaciones.py`, `contrasenas/views.py`, `directorio.py`, `extensions.py`, `extensions.py`, `FacturaAcumulada`, `entrar`?**
  _High betweenness centrality (0.035) - this node is a cross-community bridge._
- **Are the 48 inferred relationships involving `Solicitud` (e.g. with `_solicitud_de()` and `control()`) actually correct?**
  _`Solicitud` has 48 INFERRED edges - model-reasoned connections that need verification._
- **Should `test_acceso.py` be split into smaller, more focused modules?**
  _Cohesion score 0.04242424242424243 - nodes in this community are weakly interconnected._
- **Why does `_conciliar_por_oc()` connect `_conciliar_por_oc` to `robot/correo.py`, `parametrize`, `FacturaAcumulada`, `_evaluar_registros`, `test_proceso_correo.py`, `_completar_con_sap`?**
  _High betweenness centrality (0.021) - this node is a cross-community bridge._
- **Are the 18 inferred relationships involving `Usuario` (e.g. with `_aplicar_permisos()` and `_avisar_resultado()`) actually correct?**
  _`Usuario` has 18 INFERRED edges - model-reasoned connections that need verification._
- **Should `aseguradoras.py` be split into smaller, more focused modules?**
  _Cohesion score 0.06885245901639345 - nodes in this community are weakly interconnected._
- **Why does `Solicitud` connect `Solicitud` to `TestNoResponderEnCiclo`, `contrasenas/views.py`, `acciones.py`, `parametrize`, `Autorizador`, `enviar_contrasena_al_proveedor`, `test_emision_automatica.py`, `parametrize`, `avisos.py`, `test_tarea_buzon.py`, `_pendiente`, `_guardar`, `tests/test_contrasenas_pestanas.py`, `tests/test_contrasenas.py`, `emitir_si_corresponde`, `e2e/test_contrasenas_pestanas.py`, `robot/correo.py`, `contrasenas/views.py`, `consulta.py`, `entrar`?**
  _High betweenness centrality (0.021) - this node is a cross-community bridge._