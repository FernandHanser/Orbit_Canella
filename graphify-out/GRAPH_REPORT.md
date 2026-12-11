# Graph Report - Orbit_Canella  (2026-12-11)

## Corpus Check
- 168 files · ~277,875 words
- Verdict: corpus is large enough that graph structure adds value.
- Unclassified: 9 file(s) not represented in the graph (top: (none) 4, .ini 2, .example 1)

## Summary
- 3960 nodes · 9501 edges · 186 communities (125 shown, 61 thin omitted)
- Extraction: 95% EXTRACTED · 5% INFERRED · 0% AMBIGUOUS · INFERRED: 468 edges (avg confidence: 0.92)
- Token cost: 0 input · 0 output

## Graph Freshness
- Built from commit: `799e9c02`
- Run `git rev-parse HEAD` and compare to check if the graph is stale.
- Run `graphify update .` after code changes (no API cost).

## Community Hubs (Navigation)
- corte_caja/cli.py
- test_acceso.py
- aseguradoras.py
- sap.py
- expedientes_seguros/reglas.py
- test_logs_ejecuciones.py
- armar
- ejecucion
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
- configurar_logging
- auth.py
- _armar_registro
- extensions.py
- contrasenas/reglas.py
- registro
- factura
- robot/correo.py
- desplegar
- Identidad
- armar_paquete
- emblema-canella.js
- test_admin_usuarios.py
- pathlib
- scripts/instalar_pruebas.ps1
- entrar
- test_migraciones.py
- test_interfaz.py
- historial.py
- re
- integraciones/stod.py
- CrystalNoDisponible
- typing
- plantillas/instalar_pruebas.ps1
- Usuario
- sesion.js
- _conciliar_por_oc
- BuzonFalso
- SmtpFalso
- test_notificaciones.py
- interaccion.js
- cccaddy.sh
- env.py
- contrasenas/views.py
- original
- consulta.py
- menu.js
- checklist.js
- static/inicio.js
- parallax-acceso.js
- scripts/actualizar.ps1
- test_oc_en_sap.py
- js/inicio.js
- BuzonEws
- extensions.py
- cccaddy_remoto.ps1
- modo_envio
- plantillas/actualizar.ps1
- StodReporte
- smtp.py
- test_fecha_cheque.py
- StodPruebas
- test_expedientes_seguros.py
- _proveedor_segun_sap
- TestPdfQuePopplerNoAbre
- ConsultasRobot
- _numero_verificado_fel
- ventanas.js
- test_seguridad_robot.py
- extensions.py
- tipo_emision
- expedientes_seguros/configuracion.py
- aplicar_correcciones
- FacturaAcumulada
- _evaluar_registros
- _SmtpFalso
- serve.py
- Cursor
- crear_usuario
- _completar_con_sap
- entrar
- Lista de solicitudes del rango con sus filtros. Las tarjetas y las opciones de…
- test_contrasena_propuesta.py
- os
- parametros_stod
- TestNoResponderEnCiclo
- contrasenas.js
- paquete_gerente.py
- parametrize
- acciones.py
- _con_nivel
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
- revalidar_en_stod
- e2e/test_contrasenas_pestanas.py
- test_inicio.py
- TestMontos
- TestFacturasCruzadas
- GenerarReporteDiario.cs
- _tabla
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
- _LectorOcr
- _ocs_que_nombran_factura
- e2e/test_corte_caja.py
- _crystal_real
- modo_envio
- _ConexionFalsa

## God Nodes (most connected - your core abstractions)
1. `Solicitud` - 91 edges
2. `crear_usuario()` - 75 edges
3. `armar()` - 62 edges
4. `Usuario` - 62 edges
5. `get_logger()` - 52 edges
6. `Autorizador` - 50 edges
7. `Paquete` - 47 edges
8. `entrar()` - 45 edges
9. `extract_metadata_from_documents()` - 43 edges
10. `solo_quien_administra()` - 41 edges

## Surprising Connections (you probably didn't know these)
- `test_si_stod_rechaza_el_cambio_no_se_registra_nada()` --uses--> `CambioAutorizador`  [INFERRED]
  tests/test_contrasenas.py → app/modulos/contrasenas/models.py
- `test_agregar_valida_el_gerente_contra_stod_y_guarda_su_nombre_exacto()` --uses--> `Autorizador`  [INFERRED]
  tests/test_contrasenas.py → app/modulos/contrasenas/models.py
- `test_una_persona_puede_tener_varios_gerentes()` --uses--> `Autorizador`  [INFERRED]
  tests/test_contrasenas.py → app/modulos/contrasenas/models.py
- `test_departamentos_se_registran_cambian_y_quitan()` --uses--> `DepartamentoGerente`  [INFERRED]
  tests/test_contrasenas.py → app/modulos/contrasenas/models.py
- `test_el_visor_trae_el_sello_solo_si_la_aseguradora_lo_tiene()` --uses--> `Aseguradora`  [INFERRED]
  tests/test_expedientes_seguros.py → app/modulos/expedientes_seguros/models.py

## Import Cycles
- 2-file cycle: `app/modulos/contrasenas/__init__.py -> app/modulos/contrasenas/paquete_gerente.py -> app/modulos/contrasenas/__init__.py`
- 2-file cycle: `app/modulos/contrasenas/__init__.py -> app/modulos/contrasenas/acciones.py -> app/modulos/contrasenas/__init__.py`
- 2-file cycle: `app/modulos/contrasenas/__init__.py -> app/modulos/contrasenas/models.py -> app/modulos/contrasenas/__init__.py`
- 2-file cycle: `app/modulos/contrasenas/__init__.py -> app/modulos/contrasenas/autorizadores.py -> app/modulos/contrasenas/__init__.py`
- 2-file cycle: `app/modulos/contrasenas/__init__.py -> app/modulos/contrasenas/tareas.py -> app/modulos/contrasenas/__init__.py`
- 2-file cycle: `app/modulos/contrasenas/__init__.py -> app/modulos/contrasenas/validacion.py -> app/modulos/contrasenas/__init__.py`
- 2-file cycle: `app/modulos/corte_caja/__init__.py -> app/modulos/corte_caja/cli.py -> app/modulos/corte_caja/__init__.py`
- 2-file cycle: `app/modulos/corte_caja/__init__.py -> app/modulos/corte_caja/directorio.py -> app/modulos/corte_caja/__init__.py`
- 2-file cycle: `app/modulos/expedientes_seguros/__init__.py -> app/modulos/expedientes_seguros/cli.py -> app/modulos/expedientes_seguros/__init__.py`
- 2-file cycle: `app/modulos/expedientes_seguros/__init__.py -> app/modulos/expedientes_seguros/firmas.py -> app/modulos/expedientes_seguros/__init__.py`
- 2-file cycle: `app/modulos/expedientes_seguros/__init__.py -> app/modulos/expedientes_seguros/aseguradoras.py -> app/modulos/expedientes_seguros/__init__.py`
- 3-file cycle: `app/modulos/contrasenas/__init__.py -> app/modulos/contrasenas/paquete_gerente.py -> app/modulos/contrasenas/consulta.py -> app/modulos/contrasenas/__init__.py`
- 3-file cycle: `app/modulos/contrasenas/__init__.py -> app/modulos/contrasenas/paquete_gerente.py -> app/modulos/contrasenas/documentos.py -> app/modulos/contrasenas/__init__.py`
- 3-file cycle: `app/modulos/contrasenas/__init__.py -> app/modulos/contrasenas/paquete_gerente.py -> app/modulos/contrasenas/models.py -> app/modulos/contrasenas/__init__.py`
- 3-file cycle: `app/modulos/contrasenas/__init__.py -> app/modulos/contrasenas/paquete_gerente.py -> app/modulos/contrasenas/views.py -> app/modulos/contrasenas/__init__.py`
- 3-file cycle: `app/modulos/contrasenas/__init__.py -> app/modulos/contrasenas/validacion.py -> app/modulos/contrasenas/documentos.py -> app/modulos/contrasenas/__init__.py`
- 3-file cycle: `app/modulos/contrasenas/__init__.py -> app/modulos/contrasenas/tareas.py -> app/modulos/contrasenas/robot/correo.py -> app/modulos/contrasenas/__init__.py`
- 3-file cycle: `app/modulos/contrasenas/__init__.py -> app/modulos/contrasenas/tareas.py -> app/modulos/contrasenas/robot/emision.py -> app/modulos/contrasenas/__init__.py`
- 3-file cycle: `app/modulos/contrasenas/__init__.py -> app/modulos/contrasenas/tareas.py -> app/modulos/contrasenas/views.py -> app/modulos/contrasenas/__init__.py`
- 3-file cycle: `app/modulos/contrasenas/__init__.py -> app/modulos/contrasenas/validacion.py -> app/modulos/contrasenas/models.py -> app/modulos/contrasenas/__init__.py`

## Communities (186 total, 61 thin omitted)

### Community 0 - "corte_caja/cli.py"
Cohesion: 0.14
Nodes (10): _buscar(), cajas_importar(), empresa_agregar(), empresa_modificar(), empresas(), historial_importar(), _plantilla_valida(), _registrar() (+2 more)

### Community 1 - "test_acceso.py"
Cohesion: 0.04
Nodes (14): _cliente(), _con_nivel(), _input(), test_acceso_foco_en_usuario_al_abrir(), test_acceso_permite_mostrar_la_contrasena(), test_admin_asigna_y_retira_acceso(), test_admin_deshabilita_usuario_y_cierra_su_sesion(), test_alcanza_compara_niveles() (+6 more)

### Community 2 - "aseguradoras.py"
Cohesion: 0.07
Nodes (32): aseguradora_editar(), aseguradora_eliminar(), aseguradora_nueva(), aseguradoras(), _campos_sello(), checklist(), _codigos(), _errores_checklist() (+24 more)

### Community 3 - "sap.py"
Cohesion: 0.07
Nodes (22): Parametro, Anexo, Factura, _fecha(), Llamada, Pendiente, RepositorioSap, SapNoDisponible (+14 more)

### Community 4 - "expedientes_seguros/reglas.py"
Cohesion: 0.04
Nodes (49): Adjunto, aplicar_plantilla(), correo_eml(), correo_saliente(), cuerpo_html(), DatosFirma, definicion_sello_valida(), documentos_sin_sello() (+41 more)

### Community 5 - "test_logs_ejecuciones.py"
Cohesion: 0.07
Nodes (39): ejecutar_tarea(), mantenimiento_al_iniciar(), Ejecucion, _ejecucion_con_error(), _ejecucion_en_curso(), _ejecucion_sin_cambios(), _eventos(), _registrar() (+31 more)

### Community 6 - "armar"
Cohesion: 0.18
Nodes (3): armar(), TestArmarPropuesta, tipos()

### Community 7 - "ejecucion"
Cohesion: 0.15
Nodes (8): ejecucion(), mensaje_de_error(), _serializar(), establecer_ejecucion(), establecer_usuario(), restablecer_ejecucion(), restablecer_usuario(), test_ejecucion_fallida_revierte_los_cambios_de_la_tarea()

### Community 8 - "expedientes_seguros/configuracion.py"
Cohesion: 0.12
Nodes (25): agregar(), avisar(), destinatarios(), pintar(), separar(), sincronizar(), valor(), campo() (+17 more)

### Community 9 - "corte_caja/servicios.py"
Cohesion: 0.19
Nodes (6): Buzon, Correo, Archivo, Clasificacion, html_rechazo(), _Procesador

### Community 10 - "02_esquema.sql"
Cohesion: 0.10
Nodes (34): alembic_version, CORTE_CAJA_ARCHIVOS, CORTE_CAJA_CORREOS, CORTE_CAJA_EMPRESAS, EXPEDIENTES_SEGUROS_ASEGURADORAS, EXPEDIENTES_SEGUROS_CODIGOS, EXPEDIENTES_SEGUROS_DOCUMENTOS, EXPEDIENTES_SEGUROS_PAQUETES (+26 more)

### Community 11 - "EjecucionEnCurso"
Cohesion: 0.07
Nodes (20): ContextoEjecucion, EjecucionEnCurso, _en_curso(), _exigir_habilitado(), _iniciar(), marcar_interrumpidas(), ModuloDeshabilitado, _rechazar() (+12 more)

### Community 12 - "core/cli.py"
Cohesion: 0.12
Nodes (15): instalar(), listar_usuarios(), logs_buscar(), modulos_listar(), modulos_sincronizar(), notificaciones_probar(), notificaciones_reintentar(), quitar_superadmin() (+7 more)

### Community 13 - "test_arquitectura.py"
Cohesion: 0.08
Nodes (29): _carpetas_de_modulos(), _id_declarado(), _imports(), _modifica_configuracion_comun(), _nombre(), _resolver(), _tablas(), test_cada_modulo_tiene_sus_pruebas() (+21 more)

### Community 14 - "desplegar"
Cohesion: 0.07
Nodes (29): concurrency, cancel-in-progress, group, name, needs, runs-on, steps, timeout-minutes (+21 more)

### Community 15 - "corte_caja/views.py"
Cohesion: 0.08
Nodes (33): caja_de(), CajaDirectorio, _coincide_nombre(), correos(), dia_inicial(), es_de_la_caja(), estado_de_la_caja(), estado_del_dia() (+25 more)

### Community 16 - "test_emision_automatica.py"
Cohesion: 0.07
Nodes (27): revisar_forma_de_pago_pendiente(), StodFalso, _emitir(), encendida(), recalcular(), _registro(), StodGrabador, test_apagada_no_graba() (+19 more)

### Community 17 - "visor.js"
Cohesion: 0.19
Nodes (24): actualizarChecklist(), actualizarContador(), alternar(), asignar(), asignarPorAsignar(), avisarCompleto(), cancelarTodo(), cerrarYIr() (+16 more)

### Community 18 - "expedientes_seguros/servicios.py"
Cohesion: 0.05
Nodes (37): _formato_logo(), logo_firma(), mi_firma(), _propuesta(), ArchivoConfiguracion, Firma, _ahora(), aseguradora_de() (+29 more)

### Community 19 - "corte_caja/reglas.py"
Cohesion: 0.06
Nodes (40): carpeta_destino(), clasificar(), dominio(), Empresa, Error, _error_de_fecha(), es_adjunto_ignorable(), es_mensaje_automatico() (+32 more)

### Community 20 - "test_tarea_buzon.py"
Cohesion: 0.14
Nodes (21): CorreoProcesado, _adjunto(), BuzonConCarpetas, BuzonFalso, _correr(), _generada(), _mensaje(), _metadata() (+13 more)

### Community 21 - "Solicitud"
Cohesion: 0.09
Nodes (33): puede_operar(), propuesta_vigente(), Solicitud, estado(), estado_propuesta(), exigir_forma_de_pago(), json_cargar(), nivel() (+25 more)

### Community 22 - "tests/test_corte_caja.py"
Cohesion: 0.14
Nodes (25): Adjunto, Correo, _cajas_ejemplo(), correo(), _fila(), procesar(), test_adjuntos_auxiliares_se_archivan_junto_al_corte(), test_cada_empresa_usa_su_plantilla_de_carpetas() (+17 more)

### Community 24 - "admin.py"
Cohesion: 0.07
Nodes (33): _aplicar_permisos(), _avisar_resultado(), aviso_correo(), aviso_detalle(), avisos(), _contexto_admin(), ejecucion_detalle(), ejecuciones() (+25 more)

### Community 25 - "_guardar"
Cohesion: 0.11
Nodes (21): contar_consultas(), _enlace_tarjeta(), _guardar(), _pantalla(), test_control_de_correos_en_pantalla(), test_filtro_por_estado(), test_filtro_por_gerente_y_combinado_con_estado(), test_la_lista_avisa_si_stod_no_responde() (+13 more)

### Community 26 - "expedientes_seguros/views.py"
Cohesion: 0.21
Nodes (10): buscar(), correo(), descargar(), _disposicion(), _entero(), inicio(), _inicio_de_hoy_utc(), paquetes() (+2 more)

### Community 27 - "tests/test_contrasenas.py"
Cohesion: 0.03
Nodes (51): _ConexionEscritura, _detallada(), _eventos(), _filas(), _opciones(), _pdf_como_crystal(), _s(), test_abrir_una_solicitud_queda_en_el_log() (+43 more)

### Community 28 - "archivador.py"
Cohesion: 0.19
Nodes (7): Archivador, ArchivoGuardado, _candidatos(), sha256(), _sha256_archivo(), test_archivador_no_duplica_el_mismo_contenido(), test_archivador_no_sale_de_la_raiz()

### Community 29 - "configurar_logging"
Cohesion: 0.09
Nodes (16): ArchivoDiarioHandler, buscar_logs(), configurar_logging(), ContextoFilter, _hora_local(), JsonFormatter, _leer_inverso(), _modulo_desde_registro() (+8 more)

### Community 30 - "auth.py"
Cohesion: 0.07
Nodes (22): acceso(), _bloqueado(), _ip(), _registrar_fallo(), salir(), sesion_estado(), sesion_extender(), sincronizar_usuario() (+14 more)

### Community 31 - "_armar_registro"
Cohesion: 0.16
Nodes (6): _armar_registro(), _armar_registro_grupo(), _facturas_por_el_total(), resultado(), TestArmarRegistro, TestOtraEmpresaDelGrupo

### Community 32 - "extensions.py"
Cohesion: 0.11
Nodes (15): guardar_orden(), ModuloDisponible, modulos_de_usuario(), Atencion, Cifras, cifras(), inicio(), _inicio_del_dia_utc() (+7 more)

### Community 33 - "contrasenas/reglas.py"
Cohesion: 0.05
Nodes (32): a_hora_local(), clase_de_hoja(), condiciones_manuales(), contar_correos(), control_mes(), _correo(), correos_distintos(), empleados_nuevos() (+24 more)

### Community 34 - "registro"
Cohesion: 0.10
Nodes (17): sincronizar_catalogo(), cargar_modulos(), DefinicionModulo, _descubrir(), registro(), RegistroModulos, _sembrar(), UsuarioQA (+9 more)

### Community 35 - "factura"
Cohesion: 0.19
Nodes (4): _alertas_de_emparejamiento(), factura(), TestEmparejamiento, TestPropuesta

### Community 36 - "robot/correo.py"
Cohesion: 0.07
Nodes (26): _ahora_local(), _ahora_utc(), _corregir_ocs_con_sap(), es_imagen(), _extraer_paginas(), _fecha_recibido(), _guardar_hojas_oc(), _hash_archivo() (+18 more)

### Community 37 - "desplegar"
Cohesion: 0.07
Nodes (29): concurrency, cancel-in-progress, group, name, needs, runs-on, steps, timeout-minutes (+21 more)

### Community 38 - "Identidad"
Cohesion: 0.18
Nodes (4): Identidad, normalizar_usuario(), ProveedorSimulado, test_nombre_visible()

### Community 39 - "armar_paquete"
Cohesion: 0.07
Nodes (26): armar_pdf(), _escribir_notas(), armar(), concatenar(), contar_paginas(), imagen_pagina(), PdfInvalido, ajustar() (+18 more)

### Community 41 - "emblema-canella.js"
Cohesion: 0.15
Nodes (5): contenedor, iniciar(), animar(), pintar(), TINTE

### Community 42 - "test_admin_usuarios.py"
Cohesion: 0.32
Nodes (7): _abrir_edicion_del_operador(), _elegir_rol(), _opcion(), _rol_en_base(), test_confirmar_si_da_el_rol_de_administrador(), test_guardar_sin_tocar_el_rol_no_pide_confirmacion(), test_marcar_administrador_pide_confirmacion_y_cancelar_no_guarda_nada()

### Community 43 - "pathlib"
Cohesion: 0.12
Nodes (9): _bool(), Config, DevelopmentConfig, _env(), _lista(), ProductionConfig, TestingConfig, _datos_iniciales() (+1 more)

### Community 44 - "scripts/instalar_pruebas.ps1"
Cohesion: 0.19
Nodes (5): Assert-Salida(), Find-Python(), Get-VersionPython(), Install-Servicio(), Write-Hecho()

### Community 45 - "entrar"
Cohesion: 0.33
Nodes (7): test_aviso_de_sesion_por_vencer_y_extender(), test_deshabilitar_un_modulo_pide_confirmacion_y_cancelar_no_cambia_nada(), test_login_correcto_lleva_al_inicio_sin_errores_js(), test_login_incorrecto_avisa_en_espanol_y_no_entra(), test_ojo_muestra_y_oculta_la_contrasena(), test_operador_entra_a_un_modulo_asignado(), test_sin_modulo_asignado_ve_acceso_denegado()

### Community 46 - "test_migraciones.py"
Cohesion: 0.11
Nodes (9): incluir_en_migracion(), app_vacia(), _conservar_logging(), _diferencias(), _tablas(), test_downgrade_deshace_todo_y_se_puede_volver_a_aplicar(), test_ignora_tablas_de_modulos_no_cargados(), test_sigue_detectando_tablas_nuevas_de_los_modulos_cargados() (+1 more)

### Community 48 - "test_interfaz.py"
Cohesion: 0.09
Nodes (6): _ids_en_menu(), _ids_en_pantalla(), test_el_orden_de_las_tarjetas_se_guarda_y_lo_sigue_el_menu(), test_portada_saluda_con_fecha_y_cifras(), test_tarjeta_muestra_ultima_ejecucion_y_titulo_de_seccion(), test_un_modulo_asignado_despues_aparece_al_final()

### Community 49 - "historial.py"
Cohesion: 0.21
Nodes (12): a_utc(), convertir_procesados(), convertir_rechazados(), CorreoImportado, _empresa(), _fecha_corte(), _grupos(), _identificador() (+4 more)

### Community 50 - "re"
Cohesion: 0.06
Nodes (25): _datos_del_proveedor(), _marcar_fuera_de_cartera(), recalcular_propuesta(), _tiene_autorizacion_fel(), armar_contrasena_propuesta(), dias_de_condicion(), _es_factura_fel(), _estado() (+17 more)

### Community 51 - "integraciones/stod.py"
Cohesion: 0.16
Nodes (7): _cadena_conexion(), conexion_stod(), instalar(), ProveedorStod, StodNoDisponible, verificar_hash_membership(), test_verificacion_hash_membership()

### Community 52 - "CrystalNoDisponible"
Cohesion: 0.23
Nodes (3): CrystalNoDisponible, CrystalStod, GeneradorPdf

### Community 53 - "typing"
Cohesion: 0.14
Nodes (7): ConfiguracionStod, _conectar_pyodbc(), bd(), ConexionBloqueada, sin_conexiones_externas(), bloqueada(), stod_falso()

### Community 54 - "plantillas/instalar_pruebas.ps1"
Cohesion: 0.19
Nodes (5): Assert-Salida(), Find-Python(), Get-VersionPython(), Install-Servicio(), Write-Hecho()

### Community 55 - "Usuario"
Cohesion: 0.10
Nodes (4): cargar_usuario(), Usuario, Rol, test_iniciales_y_color_estable()

### Community 56 - "sesion.js"
Cohesion: 0.44
Nodes (9): consultar(), entendido(), extender(), formato(), guardar(), mostrar(), ocultar(), salir() (+1 more)

### Community 57 - "_conciliar_por_oc"
Cohesion: 0.10
Nodes (9): ResultadoConciliacion, _conciliar_por_oc(), resultado_fuera_de_cartera(), resultado_gestion_propia(), _monto_cero(), _resultado_oc_en_cero(), TestConciliarPorOc, TestGestionPropia (+1 more)

### Community 60 - "test_notificaciones.py"
Cohesion: 0.07
Nodes (35): aviso_reintentar(), Notificacion, _admins_con_correo(), Cambio, describir(), despachar(), tarea(), ejemplo() (+27 more)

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
Cohesion: 0.07
Nodes (35): archivos(), carpeta_de(), CarpetaNoDisponible, es_imagen(), _hojas_guardadas(), _latin(), paginas_elegidas(), paquete() (+27 more)

### Community 65 - "original"
Cohesion: 0.13
Nodes (9): leer(), mapa_paginas(), paginas_por_linea(), ruta_accesible(), original(), paginas_combinadas(), test_leer_archivo_inexistente_da_file_not_found(), test_mapa_de_paginas_combina_varios_anexos_en_un_solo_consecutivo() (+1 more)

### Community 66 - "consulta.py"
Cohesion: 0.07
Nodes (20): control(), datos_del_detalle(), _entero(), gerente_a_pendientes(), gerente_del_detalle(), GerenteDetalle, Gerentes, _gerentes_con_aviso() (+12 more)

### Community 72 - "test_oc_en_sap.py"
Cohesion: 0.21
Nodes (4): _rearmar(), test_un_digito_distinto(), TestCandadoAntesDeGrabar, TestPropuesta

### Community 80 - "js/inicio.js"
Cohesion: 0.31
Nodes (8): anunciar(), aviso, contenedor, guardar(), moverConAnimacion(), ordenarMenu(), sinMovimiento, soltar()

### Community 81 - "BuzonEws"
Cohesion: 0.14
Nodes (4): BuzonEws, BuzonNoDisponible, _usar_proxy(), send()

### Community 84 - "modo_envio"
Cohesion: 0.67
Nodes (5): actualizar(), enlaceTelefono(), marca(), poner(), valor()

### Community 97 - "StodReporte"
Cohesion: 0.06
Nodes (20): stod(), _contrasena_stod(), _fila_reporte(), GrabadorFalso, GrabadorValidacion, stod_acciones(), StodAcciones, StodGerentes (+12 more)

### Community 98 - "smtp.py"
Cohesion: 0.09
Nodes (14): CorreoNoEnviado, Enviador, enviador(), registrar_enviador(), EnviadorSimulado, EnviadorSmtp, _explicar(), instalar() (+6 more)

### Community 99 - "test_fecha_cheque.py"
Cohesion: 0.27
Nodes (6): alertas_fecha(), armar(), test_dias_de_condicion(), test_feriados(), test_viernes_de_pago(), TestFechaSegunSAP

### Community 100 - "StodPruebas"
Cohesion: 0.15
Nodes (4): StodPruebas, test_autorizadores_de_una_empresa(), test_facturas_en_contrasenas_vigentes_y_anticipos_son_solo_consultas(), test_stod_rechaza_todo_lo_que_no_sea_una_consulta()

### Community 101 - "test_expedientes_seguros.py"
Cohesion: 0.05
Nodes (58): sha256(), Paquete, adjuntos_de(), checklist_de(), guardar_modo_envio(), purgar_antiguos(), sellos_de(), paquete() (+50 more)

### Community 109 - "_numero_verificado_fel"
Cohesion: 0.11
Nodes (8): _corregir_serie(), _cuadra_con_confusiones(), _juntar_autorizacion_partida(), _numero_segun_autorizacion(), _numero_verificado_fel(), TestAutorizacionPartidaConEspacio, TestConfusionesDelEscaneoEnLaAutorizacion, TestNumeroVerificadoFel

### Community 110 - "ventanas.js"
Cohesion: 0.15
Nodes (25): abrirSelector(), abrirVentana(), actualizarConteo(), ajustarNotas(), botonesHoja(), cargarArchivos(), cargarHojas(), claveVisor() (+17 more)

### Community 111 - "test_seguridad_robot.py"
Cohesion: 0.08
Nodes (21): aviso_documentos_incompletos(), aviso_duplicados(), aviso_proveedor(), _avisos_del_registro(), _rechazar_si_ya_pagada(), test_la_firma_de_los_avisos_sale_del_env(), _registro_aceptado(), _StodConAnticipos (+13 more)

### Community 112 - "extensions.py"
Cohesion: 0.06
Nodes (28): revalidar_sesion(), controlar_acceso(), instalar(), respuesta_denegada(), respuesta_modulo_no_disponible(), respuesta_no_autenticado(), sincronizar_si_hay_esquema(), url_pagina() (+20 more)

### Community 113 - "tipo_emision"
Cohesion: 0.12
Nodes (16): tipo_emision(), TestEmisionAutomatica, TestTipoEmision, _propuesta_emision(), test_automatica_solo_con_todos_los_numeros_comprobados(), test_con_alertas_la_emision_es_manual(), test_emision_segun_condicion_de_pago_de_sap(), test_factura_de_entrega_anterior_no_se_exige() (+8 more)

### Community 116 - "expedientes_seguros/configuracion.py"
Cohesion: 0.07
Nodes (23): ceco_por_defecto(), ConfigCorreo, ConfigSap, ConfiguracionIncompleta, correo(), _identificador(), retencion_dias(), sap() (+15 more)

### Community 119 - "FacturaAcumulada"
Cohesion: 0.15
Nodes (20): FacturaAcumulada, _ahora(), ConciliadorLogico, DatosFacturaExtraidos, _fmt(), _conciliar_una_oc(), backlog(), conciliar() (+12 more)

### Community 120 - "_evaluar_registros"
Cohesion: 0.12
Nodes (5): _anotar_ya_con_contrasena(), _evaluar_registros(), _ocs_con_contrasena(), TestOcsYaConContrasena, TestRegistroCompleto

### Community 122 - "serve.py"
Cohesion: 0.25
Nodes (4): opciones_servidor(), test_con_proxy_confia_en_su_ip_real_y_https(), test_sin_variables_escucha_solo_en_el_equipo(), test_variables_vacias_usan_los_valores_por_defecto()

### Community 124 - "crear_usuario"
Cohesion: 0.07
Nodes (32): crear_usuario(), entrar(), test_admin_no_deshabilita_a_otro_admin(), test_bloqueo_por_intentos_incluso_sin_usuario_local(), test_bloqueo_vence(), test_contrasena_incorrecta(), test_csrf_activo_en_formularios_y_api(), test_deshabilitado_en_hub_no_entra() (+24 more)

### Community 125 - "_completar_con_sap"
Cohesion: 0.13
Nodes (11): _completar_con_sap(), _renombrar_oc(), _historial(), _mapear(), _md(), _stod(), TestFueraDeCartera, _md() (+3 more)

### Community 126 - "entrar"
Cohesion: 0.29
Nodes (11): _sembrar(), test_el_detalle_muestra_el_documento_y_la_fila_abre_con_espera(), test_el_ojo_muestra_los_archivos_y_el_rechazo(), test_elegir_el_estado_filtra_sin_pulsar_filtrar(), test_elegir_hojas_escribir_una_nota_e_imprimir(), test_elegir_paginas_desde_la_lista_con_el_lapiz(), test_elegir_un_gerente_filtra_sin_pulsar_filtrar(), test_en_la_vista_ampliada_esc_y_las_flechas_actuan_sobre_ella() (+3 more)

### Community 127 - "Lista de solicitudes del rango con sus filtros. Las tarjetas y las opciones de…"
Cohesion: 0.09
Nodes (14): _informe_md(), main(), _nombre_archivo(), recorrer(), _ruta(), errores_js(), servidor(), servidor_aparte() (+6 more)

### Community 129 - "os"
Cohesion: 0.08
Nodes (13): _ancho(), _ejecutar_programa(), formato_vigente(), subtotal_en_hojas_intermedias(), test_con_bom_para_powershell_5(), test_el_puerto_interno_lo_pone_el_instalador(), test_el_workflow_despliega_solo_si_pasan_las_pruebas(), test_instala_todos_los_requirements() (+5 more)

### Community 130 - "parametros_stod"
Cohesion: 0.21
Nodes (8): parametros_stod(), _ConexionGrabacion, _grabador(), test_grabar_crea_p1_y_una_p2_por_factura_y_verifica_lo_grabado(), test_grabar_deshace_todo_si_el_detalle_no_coincide(), test_grabar_exige_una_sola_serie_del_robot(), test_grabar_nunca_escribe_fuera_de_stod_de_pruebas(), test_parametros_exactos_de_p1_y_p2()

### Community 131 - "TestNoResponderEnCiclo"
Cohesion: 0.15
Nodes (6): _avisar_proveedor(), _envia_correos(), _facturas_ya_avisadas(), _avisos(), TestNoResponderEnCiclo, Buzon

### Community 133 - "paquete_gerente.py"
Cohesion: 0.13
Nodes (13): miniatura(), notas_elegidas(), _armado(), armar(), _dia(), _filtros(), generadas_del_gerente(), _hojas_de() (+5 more)

### Community 134 - "parametrize"
Cohesion: 0.10
Nodes (6): _guiones_normales(), _numero_de_autorizacion(), numero_oc(), TestGuionesUnicode, TestNumeroPegado, TestNumerosDeOcYFactura

### Community 139 - "acciones.py"
Cohesion: 0.13
Nodes (12): anular_contrasena(), _bloqueo(), _buscar(), cambiar_autorizador(), _id_stod(), _quien(), _solicitud_de(), asignar_gerente() (+4 more)

### Community 140 - "_con_nivel"
Cohesion: 0.10
Nodes (25): insignia_contrasena(), _con_nivel(), _propuesta_json(), test_anular_se_bloquea_como_el_prototipo(), test_autorizadores_es_solo_para_quien_administra(), test_cambiar_autorizador_se_bloquea_como_el_prototipo(), test_cambiar_y_anular_son_solo_para_quien_administra(), test_con_el_modulo_entra_con_cualquier_nivel() (+17 more)

### Community 141 - "Autorizador"
Cohesion: 0.11
Nodes (27): solo_quien_administra(), autorizador_agregar(), autorizador_editar(), autorizador_quitar(), autorizadores(), departamento_agregar(), departamento_editar(), departamento_quitar() (+19 more)

### Community 142 - "enviar_contrasena_al_proveedor"
Cohesion: 0.11
Nodes (7): _ahora(), enviar_contrasena_al_proveedor(), enviar_si_corresponde(), _guardar_eml(), pdf(), StodCorreos, TestEnvio

### Community 143 - "_documentos_fel"
Cohesion: 0.24
Nodes (3): _documentos_fel(), TestAutorizacionPartida, TestDocumentosFel

### Community 144 - "EscrituraBloqueada"
Cohesion: 0.17
Nodes (5): _deshacer(), EscrituraBloqueada, GrabadorStodPruebas, _linea_comparable(), TestGrabadoEnStod

### Community 145 - "parametrize"
Cohesion: 0.14
Nodes (4): area_gestion_propia(), area_gestion_propia_en_texto(), mencion_otra_empresa(), TestDatosDelProveedor

### Community 146 - "contrasenas/configuracion.py"
Cohesion: 0.14
Nodes (18): ConfiguracionCrystal, ConfiguracionIncompleta, ConfiguracionRobot, leer(), leer_avisos(), leer_crystal(), leer_robot(), _lista() (+10 more)

### Community 147 - "fixture"
Cohesion: 0.11
Nodes (13): administra(), con_crystal(), config_stod(), CrystalFalso, _fila_vigente(), gerente_con_dos(), opera(), _pdf() (+5 more)

### Community 148 - "avisos.py"
Cohesion: 0.10
Nodes (10): ConfiguracionAvisos, cuerpo_contrasena_proveedor(), enviar_aviso(), enviar_smtp(), fecha_limite_recepcion(), mensaje_contrasena(), _nombre_archivo(), _plantilla() (+2 more)

### Community 149 - "ocr.py"
Cohesion: 0.14
Nodes (14): _cajas(), _carpeta_cache(), convert_from_path(), _convertir_con_pdfium(), _convertir_con_poppler(), _extract_pages_from_pdf(), _get_poppler_path(), _guardar_cache() (+6 more)

### Community 150 - "gerentes_de_persona"
Cohesion: 0.13
Nodes (7): departamento_de_oc(), elegir_gerente(), gerente_de_persona(), gerentes_de_persona(), _normal_nombre(), TestGerenteDePersona, TestPersonaConVariosGerentes

### Community 151 - "_pendiente"
Cohesion: 0.14
Nodes (31): PersonaExcluida, _accion(), _pendiente(), _propuesta(), _recargar(), test_aceptar_aprende_el_gerente_del_departamento(), test_aceptar_con_grabacion_genera_el_pdf_oficial_en_la_carpeta(), test_aceptar_dos_veces_solo_valida_una() (+23 more)

### Community 152 - "StodSimulado"
Cohesion: 0.18
Nodes (16): gerentes_de(), _generada(), _solicitud(), StodSimulado, test_el_cambio_de_gerente_se_ve_con_su_nombre(), test_el_detalle_muestra_el_mismo_gerente_que_la_lista(), test_generada_anulada_en_stod_no_tiene_gerente(), test_generada_toma_el_gerente_vigente_en_stod() (+8 more)

### Community 153 - "_leer_serie_dte"
Cohesion: 0.14
Nodes (5): _es_serie_fel(), _leer_serie_dte(), _moneda_factura(), _serie_dte(), TestSerieYMoneda

### Community 154 - "tests/test_contrasenas_pestanas.py"
Cohesion: 0.16
Nodes (15): ProveedorTercero, _sin_error(), test_cada_nivel_ve_y_abre_solo_sus_pestanas(), test_cada_parametro_suelto_con_valor_invalido(), test_cada_pestana_abre_y_se_marca_como_activa(), test_documentos_y_paquetes_con_datos_raros(), test_fechas_y_monedas_fuera_de_rango(), test_ningun_formulario_raro_da_error_ni_escribe_en_stod() (+7 more)

### Community 155 - "pytest"
Cohesion: 0.18
Nodes (15): _empresas(), stod_con(), conectar(), test_condiciones_del_proveedor_y_sin_respuesta_de_stod(), caido(), responder(), test_datos_de_las_oc_en_sap_con_moneda_proveedor_y_centros(), test_empresa_por_nombre_completo_o_por_su_palabra_principal() (+7 more)

### Community 156 - "test_ocr_lectura.py"
Cohesion: 0.15
Nodes (5): _classify_page(), _necesita_relectura(), TestCacheOcr, TestClasificarPagina, TestSegundaLecturaFel

### Community 157 - "tests/conftest.py"
Cohesion: 0.10
Nodes (16): admin(), aislar_peticiones(), app(), autorizado(), client(), entrar_como(), _entrar(), sin_permiso() (+8 more)

### Community 158 - "extract_metadata_from_documents"
Cohesion: 0.08
Nodes (11): ReglaProveedor, _es_numero_de_nit(), _escrito_en(), extract_metadata_from_documents(), buscar_autorizador(), realizada_por(), _fechas_de_autorizaciones(), _fel_vigente_por_fecha() (+3 more)

### Community 159 - "revalidar_en_stod"
Cohesion: 0.12
Nodes (5): revalidar_en_stod(), alertas_oc_en_sap(), TestAutorizador, TestRevalidarYParametros, test_alertas_oc_en_sap_sin_nit_no_compara_proveedor()

### Community 160 - "e2e/test_contrasenas_pestanas.py"
Cohesion: 0.21
Nodes (19): entrar(), _gerente(), _pestanas(), _sembrar_noviembre(), test_anular_exige_motivo_y_confirma(), test_autorizadores_asignar_desde_stod_y_quitar(), test_autorizadores_buscar_gerente_y_desplegar_sus_personas(), test_autorizadores_cambiar_el_gerente_de_una_persona_desde_la_lista() (+11 more)

### Community 161 - "test_inicio.py"
Cohesion: 0.52
Nodes (5): _orden(), _orden_menu(), test_arrastrar_una_tarjeta_la_reordena_y_se_guarda(), test_con_el_teclado_tambien_se_ordena(), test_el_menu_sigue_el_orden_aunque_el_html_venga_compacto()

### Community 162 - "TestMontos"
Cohesion: 0.19
Nodes (4): _a_numero(), _total_estructurado(), _total_fila_totales(), TestMontos

### Community 165 - "_tabla"
Cohesion: 0.40
Nodes (4): _filas(), _tabla(), test_filtrar_usuarios_por_modulo_y_nivel(), test_la_lista_muestra_el_nivel_de_cada_modulo()

### Community 167 - "_nit_proveedor_de_oc"
Cohesion: 0.22
Nodes (4): _es_nit_excluido(), _nit_proveedor_de_oc(), TestNitProveedorDeOc, TestNitsExcluidos

### Community 169 - "_agrupar_por_realizador"
Cohesion: 0.25
Nodes (3): _agrupar_por_realizador(), _normalizar_nombre(), TestAgruparPorGerente

### Community 170 - "_nit_emisor_de_la_hoja"
Cohesion: 0.24
Nodes (3): _nit_emisor_de_la_hoja(), TestNitEmisorEnImagen, falla()

### Community 171 - "corte_caja/configuracion.py"
Cohesion: 0.14
Nodes (9): Configuracion, ConfiguracionIncompleta, leer(), _valor(), _ahora_utc(), crear_archivador(), crear_buzon(), empresas_activas() (+1 more)

### Community 172 - "destinatarios_contrasena"
Cohesion: 0.27
Nodes (3): destinatarios_contrasena(), limpiar_correos(), TestDestinatarios

### Community 174 - "_total_en_letras"
Cohesion: 0.14
Nodes (4): _juntar_letras_espaciadas(), _total_en_letras(), TestRechazosPorLectura, TestTotalEnLetras

### Community 175 - "stod"
Cohesion: 0.18
Nodes (12): stod(), test_actualiza_datos_desde_stod(), test_admin_solo_registra_usuarios_aunque_fuerce_el_rol(), test_prerregistro_valida_contra_stod(), test_registrar_exige_nombre_y_apellido(), test_revalidacion_api_responde_401(), test_revalidacion_cierra_sesion_si_se_inactiva_en_stod(), test_revalidacion_con_stod_caido_mantiene_la_sesion() (+4 more)

### Community 180 - "e2e/test_corte_caja.py"
Cohesion: 0.47
Nodes (3): _caja(), _existe(), test_eliminar_una_tienda_pide_confirmacion_y_cancelar_no_borra()

### Community 181 - "_crystal_real"
Cohesion: 0.47
Nodes (6): _carpeta_crystal(), _crystal_real(), test_crystal_llama_al_ayudante_con_la_conexion_de_stod_de_pruebas(), ayudante(), test_si_el_ayudante_se_niega_se_muestra_su_motivo_y_no_queda_pdf(), test_sin_ayudante_o_sin_formato_avisa_sin_ejecutar_nada()

### Community 182 - "modo_envio"
Cohesion: 0.14
Nodes (10): modo_envio(), FormFirma, correo_invalido(), direcciones(), modo_envio(), ModoEnvio, _modo_envio(), test_direcciones_y_validacion() (+2 more)

### Community 184 - "_ConexionFalsa"
Cohesion: 0.13
Nodes (8): _ConexionFalsa, _CursorFalso, test_gerente_vigente_por_lotes_de_500(), test_ids_vacios_o_invalidos_no_consultan_stod(), test_paquete_del_gerente_avisa_si_crystal_falla(), falla(), test_si_stod_no_responde_el_error_es_claro_y_sin_datos_tecnicos(), falla()

## Knowledge Gaps
- **61 thin communities (<3 nodes) omitted from report** — run `graphify query` to explore isolated nodes.

## Suggested Questions
_Questions this graph is uniquely positioned to answer:_

- **Why does `get_logger()` connect `EjecucionEnCurso` to `corte_caja/cli.py`, `os`, `aseguradoras.py`, `test_logs_ejecuciones.py`, `paquete_gerente.py`, `ejecucion`, `acciones.py`, `core/cli.py`, `Autorizador`, `enviar_contrasena_al_proveedor`, `corte_caja/views.py`, `expedientes_seguros/servicios.py`, `avisos.py`, `Solicitud`, `ocr.py`, `admin.py`, `expedientes_seguros/views.py`, `configurar_logging`, `auth.py`, `extensions.py`, `registro`, `robot/correo.py`, `Buzon`, `re`, `integraciones/stod.py`, `test_notificaciones.py`, `contrasenas/views.py`, `extensions.py`, `extensions.py`, `FacturaAcumulada`, `crear_usuario`?**
  _High betweenness centrality (0.040) - this node is a cross-community bridge._
- **Are the 59 inferred relationships involving `Solicitud` (e.g. with `_solicitud_de()` and `autorizadores()`) actually correct?**
  _`Solicitud` has 59 INFERRED edges - model-reasoned connections that need verification._
- **Should `corte_caja/cli.py` be split into smaller, more focused modules?**
  _Cohesion score 0.13666666666666666 - nodes in this community are weakly interconnected._
- **Why does `Solicitud` connect `Solicitud` to `TestNoResponderEnCiclo`, `paquete_gerente.py`, `acciones.py`, `_con_nivel`, `Autorizador`, `enviar_contrasena_al_proveedor`, `test_emision_automatica.py`, `test_tarea_buzon.py`, `_pendiente`, `_guardar`, `tests/test_contrasenas_pestanas.py`, `tests/test_contrasenas.py`, `e2e/test_contrasenas_pestanas.py`, `contrasenas/reglas.py`, `robot/correo.py`, `contrasenas/views.py`, `consulta.py`, `FacturaAcumulada`, `entrar`?**
  _High betweenness centrality (0.023) - this node is a cross-community bridge._
- **Are the 18 inferred relationships involving `Usuario` (e.g. with `_aplicar_permisos()` and `_avisar_resultado()`) actually correct?**
  _`Usuario` has 18 INFERRED edges - model-reasoned connections that need verification._
- **Should `test_acceso.py` be split into smaller, more focused modules?**
  _Cohesion score 0.04242424242424243 - nodes in this community are weakly interconnected._
- **Why does `crear_usuario()` connect `crear_usuario` to `test_acceso.py`, `aseguradoras.py`, `sap.py`, `_con_nivel`, `corte_caja/views.py`, `test_emision_automatica.py`, `expedientes_seguros/servicios.py`, `fixture`, `tests/test_corte_caja.py`, `admin.py`, `_guardar`, `tests/test_contrasenas.py`, `tests/conftest.py`, `registro`, `_tabla`, `stod`, `test_interfaz.py`, `modo_envio`, `Usuario`, `test_notificaciones.py`, `test_expedientes_seguros.py`?**
  _High betweenness centrality (0.022) - this node is a cross-community bridge._