# Graph Report - AUTOMATE_CANELLA  (2026-12-22)

## Corpus Check
- 168 files · ~320,820 words
- Verdict: corpus is large enough that graph structure adds value.
- Unclassified: 15 file(s) not represented in the graph (top: .css 6, (none) 4, .ini 2)

## Summary
- 4688 nodes · 11355 edges · 216 communities (140 shown, 76 thin omitted)
- Extraction: 95% EXTRACTED · 5% INFERRED · 0% AMBIGUOUS · INFERRED: 570 edges (avg confidence: 0.92)
- Token cost: 0 input · 0 output

## Graph Freshness
- Built from commit: `d61e0295`
- Run `git rev-parse HEAD` and compare to check if the graph is stale.
- Run `graphify update .` after code changes (no API cost).

## Community Hubs (Navigation)
- contrasenas/views.py
- test_acceso.py
- aseguradoras.py
- test_expedientes_sellos.py
- expedientes_seguros/reglas.py
- test_logs_ejecuciones.py
- armar_paquete
- logs.py
- sellos.js
- Correo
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
- validacion.py
- test_corte_caja.py
- Usuario
- _guardar
- expedientes_seguros/views.py
- tests/test_contrasenas.py
- archivador.py
- buscar_logs
- _propuesta_emision
- _avisos_del_registro
- registro
- contrasenas/reglas.py
- contrasenas/documentos.py
- vincular_por_monto
- robot/correo.py
- desplegar
- Solicitud
- sellos.py
- hub.py
- emblema-canella.js
- test_admin_usuarios.py
- armar_paquete
- instalar_pruebas.ps1
- acciones.py
- test_migraciones.py
- test_interfaz.py
- historial.py
- armar_contrasena_propuesta
- integraciones/stod.py
- crystal.py
- contrasenas/stod.py
- plantillas/instalar_pruebas.ps1
- ModuloDeshabilitado
- sesion.js
- correos.js
- BuzonFalso
- SmtpFalso
- test_notificaciones.py
- interaccion.js
- cccaddy.sh
- env.py
- _armar_registro_grupo
- _sumar_gastos_de_liquidacion
- consulta.py
- menu.js
- checklist.js
- inicio.js
- parallax-acceso.js
- actualizar.ps1
- test_oc_en_sap.py
- js/inicio.js
- TestRechazosPorLectura
- stod
- cccaddy_remoto.ps1
- firma.js
- plantillas/actualizar.ps1
- StodReporte
- smtp.py
- _SmtpFalso
- StodPruebas
- autorizacion.py
- armar_paquete
- candados.py
- TestBoletasDeclaraguate
- firma.js
- tests/conftest.py
- ventanas.js
- correo_saliente
- autorizacion.py
- command
- expedientes_seguros/configuracion.py
- StodNoDisponible
- fixture
- TestOcsYaConContrasena
- modo_envio
- serve.py
- roles.py
- test_si_la_numeracion_esta_ocupada_la_corrida_no_falla_y_numera_en_la_siguiente
- _completar_con_sap
- plantillas/test_scripts.py
- servidor.py
- _evaluar_registros
- normal
- _propuesta
- _avisar_proveedor
- contrasenas.js
- avisos.py
- Path
- parametrize
- configurar_logging
- contrasenas/configuracion.py
- Autorizador
- enviar_contrasena_al_proveedor
- tests/test_scripts.py
- EscrituraBloqueada
- parametrize
- contrasenas/__init__.py
- gerente_con_dos
- directorio.py
- ocr.py
- gerentes_de_persona
- _pendiente
- StodSimulado
- _leer_serie_dte
- tests/test_contrasenas_pestanas.py
- pytest
- test_cuenta_contable.py
- app/__init__.py
- extract_metadata_from_documents
- test_contrasena_propuesta.py
- entrar
- test_verificacion_facturas.py
- TestMontos
- TestFacturasCruzadas
- GenerarReporteDiario.cs
- e2e/test_contrasenas.py
- _separar_por_proveedor
- _nit_proveedor_de_oc
- _verificar_nit_emisor
- _agrupar_por_realizador
- _confirmar_totales_con_letras
- corte_caja/servicios.py
- contrasenas/cli.py
- BuzonOwa
- _total_en_letras
- corte_caja/buzon.py
- TestCorreoDeOtroTramite
- fecha_emision_factura
- _LectorOcr
- _classify_page
- test_inicio.py
- _numero_dte_de_tabla
- modo_envio
- TestNumeroDeFacturaDeOtroProveedor
- _CursorFalso
- TestFacturaFueraDeMes
- test_cartera_tesoreria.py
- TestChasisEnOcYFactura
- test_ocr_lectura.py
- TestContrasenaCreadaMientrasEsperaba
- TestOcYaConContrasenaPorSuTotal
- TestRegistroCompleto
- _metadata
- TestVariasFacturasSinSuOc
- BuzonConCarpetas
- test_recorridos.py
- _armar_combinado
- _nit_emisor_de_la_hoja
- test_si_no_se_puede_anotar_la_impresion_el_pdf_sale_igual
- _en_stod_por_oc
- PaginaLista
- e2e/test_corte_caja.py
- destinatarios_contrasena
- _alertas_de_emparejamiento
- Buzon
- _total_con_cuenta_ajena
- _ocs_con_contrasena

## God Nodes (most connected - your core abstractions)
1. `Solicitud` - 150 edges
2. `crear_usuario()` - 75 edges
3. `armar()` - 64 edges
4. `Usuario` - 62 edges
5. `extract_metadata_from_documents()` - 61 edges
6. `Autorizador` - 59 edges
7. `get_logger()` - 54 edges
8. `entrar()` - 45 edges
9. `_completar_con_sap()` - 42 edges
10. `StodNoDisponible` - 41 edges

## Surprising Connections (you probably didn't know these)
- `test_agregar_valida_el_gerente_contra_stod_y_guarda_su_nombre_exacto()` --uses--> `Autorizador`  [INFERRED]
  tests/test_contrasenas.py → app/modulos/contrasenas/models.py
- `test_una_persona_puede_tener_varios_gerentes()` --uses--> `Autorizador`  [INFERRED]
  tests/test_contrasenas.py → app/modulos/contrasenas/models.py
- `test_departamentos_se_registran_cambian_y_quitan()` --uses--> `DepartamentoGerente`  [INFERRED]
  tests/test_contrasenas.py → app/modulos/contrasenas/models.py
- `test_documentos_genera_la_contrasena_oficial_que_falta()` --uses--> `Solicitud`  [INFERRED]
  tests/test_contrasenas.py → app/modulos/contrasenas/models.py
- `test_el_modelo_lee_las_columnas_que_dejo_el_prototipo()` --uses--> `Solicitud`  [INFERRED]
  tests/test_contrasenas.py → app/modulos/contrasenas/models.py

## Import Cycles
- 2-file cycle: `app/modulos/corte_caja/__init__.py -> app/modulos/corte_caja/directorio.py -> app/modulos/corte_caja/__init__.py`
- 2-file cycle: `app/modulos/corte_caja/__init__.py -> app/modulos/corte_caja/cli.py -> app/modulos/corte_caja/__init__.py`
- 2-file cycle: `app/modulos/contrasenas/__init__.py -> app/modulos/contrasenas/paquete_gerente.py -> app/modulos/contrasenas/__init__.py`
- 2-file cycle: `app/modulos/contrasenas/__init__.py -> app/modulos/contrasenas/models.py -> app/modulos/contrasenas/__init__.py`
- 2-file cycle: `app/modulos/contrasenas/__init__.py -> app/modulos/contrasenas/validacion.py -> app/modulos/contrasenas/__init__.py`
- 2-file cycle: `app/modulos/contrasenas/__init__.py -> app/modulos/contrasenas/tareas.py -> app/modulos/contrasenas/__init__.py`
- 2-file cycle: `app/modulos/contrasenas/__init__.py -> app/modulos/contrasenas/cli.py -> app/modulos/contrasenas/__init__.py`
- 2-file cycle: `app/modulos/contrasenas/__init__.py -> app/modulos/contrasenas/autorizadores.py -> app/modulos/contrasenas/__init__.py`
- 2-file cycle: `app/modulos/contrasenas/__init__.py -> app/modulos/contrasenas/acciones.py -> app/modulos/contrasenas/__init__.py`
- 2-file cycle: `app/modulos/expedientes_seguros/__init__.py -> app/modulos/expedientes_seguros/firmas.py -> app/modulos/expedientes_seguros/__init__.py`
- 2-file cycle: `app/modulos/expedientes_seguros/__init__.py -> app/modulos/expedientes_seguros/cli.py -> app/modulos/expedientes_seguros/__init__.py`
- 2-file cycle: `app/modulos/expedientes_seguros/__init__.py -> app/modulos/expedientes_seguros/aseguradoras.py -> app/modulos/expedientes_seguros/__init__.py`
- 3-file cycle: `app/modulos/corte_caja/__init__.py -> app/modulos/corte_caja/directorio.py -> app/modulos/corte_caja/views.py -> app/modulos/corte_caja/__init__.py`
- 3-file cycle: `app/modulos/corte_caja/__init__.py -> app/modulos/corte_caja/cli.py -> app/modulos/corte_caja/views.py -> app/modulos/corte_caja/__init__.py`
- 3-file cycle: `app/modulos/corte_caja/__init__.py -> app/modulos/corte_caja/cli.py -> app/modulos/corte_caja/historial.py -> app/modulos/corte_caja/__init__.py`
- 3-file cycle: `app/modulos/contrasenas/__init__.py -> app/modulos/contrasenas/paquete_gerente.py -> app/modulos/contrasenas/documentos.py -> app/modulos/contrasenas/__init__.py`
- 3-file cycle: `app/modulos/contrasenas/__init__.py -> app/modulos/contrasenas/paquete_gerente.py -> app/modulos/contrasenas/consulta.py -> app/modulos/contrasenas/__init__.py`
- 3-file cycle: `app/modulos/contrasenas/__init__.py -> app/modulos/contrasenas/paquete_gerente.py -> app/modulos/contrasenas/models.py -> app/modulos/contrasenas/__init__.py`
- 3-file cycle: `app/modulos/contrasenas/__init__.py -> app/modulos/contrasenas/paquete_gerente.py -> app/modulos/contrasenas/views.py -> app/modulos/contrasenas/__init__.py`
- 3-file cycle: `app/modulos/contrasenas/__init__.py -> app/modulos/contrasenas/validacion.py -> app/modulos/contrasenas/documentos.py -> app/modulos/contrasenas/__init__.py`

## Communities (216 total, 76 thin omitted)

### Community 0 - "contrasenas/views.py"
Cohesion: 0.07
Nodes (39): archivos(), notas_elegidas(), paginas_elegidas(), paquete(), _armado(), armar(), _dia(), _filtros() (+31 more)

### Community 1 - "test_acceso.py"
Cohesion: 0.03
Nodes (60): crear_usuario(), entrar(), stod(), _cliente(), _con_nivel(), _filas(), _input(), _tabla() (+52 more)

### Community 2 - "aseguradoras.py"
Cohesion: 0.08
Nodes (31): aseguradora_editar(), aseguradora_eliminar(), aseguradora_nueva(), aseguradoras(), _campos_sello(), checklist(), _codigos(), _errores_checklist() (+23 more)

### Community 3 - "test_expedientes_sellos.py"
Cohesion: 0.05
Nodes (32): Parametro, Anexo, Factura, _fecha(), Llamada, Pendiente, RepositorioSap, SapNoDisponible (+24 more)

### Community 4 - "expedientes_seguros/reglas.py"
Cohesion: 0.05
Nodes (41): Adjunto, aplicar_plantilla(), correo_eml(), correo_invalido(), cuerpo_html(), DatosFirma, definicion_sello_valida(), direcciones() (+33 more)

### Community 5 - "test_logs_ejecuciones.py"
Cohesion: 0.06
Nodes (42): ejecutar_tarea(), mantenimiento_al_iniciar(), Ejecucion, _ejecucion_con_error(), _ejecucion_en_curso(), _ejecucion_sin_cambios(), _eventos(), _proceso_muerto_dejo() (+34 more)

### Community 6 - "armar_paquete"
Cohesion: 0.12
Nodes (6): armar(), factura(), TestArmarPropuesta, TestNumeroImposible, tipos(), TestPropuesta

### Community 7 - "logs.py"
Cohesion: 0.08
Nodes (22): ejecucion(), _en_curso(), _iniciar(), _liberar_si_su_proceso_murio(), marcar_interrumpidas(), mensaje_de_error(), purgar_sin_cambios(), _rechazar() (+14 more)

### Community 8 - "sellos.js"
Cohesion: 0.12
Nodes (25): agregar(), avisar(), destinatarios(), pintar(), separar(), sincronizar(), valor(), campo() (+17 more)

### Community 9 - "Correo"
Cohesion: 0.18
Nodes (6): Buzon, Correo, Archivo, Clasificacion, html_rechazo(), _Procesador

### Community 10 - "02_esquema.sql"
Cohesion: 0.10
Nodes (34): alembic_version, CORTE_CAJA_ARCHIVOS, CORTE_CAJA_CORREOS, CORTE_CAJA_EMPRESAS, EXPEDIENTES_SEGUROS_ASEGURADORAS, EXPEDIENTES_SEGUROS_CODIGOS, EXPEDIENTES_SEGUROS_DOCUMENTOS, EXPEDIENTES_SEGUROS_PAQUETES (+26 more)

### Community 11 - "EjecucionEnCurso"
Cohesion: 0.10
Nodes (10): ContextoEjecucion, EjecucionEnCurso, ResumenEjecucion, ultimas_ejecuciones(), crear_ejecucion(), estado(), tarea_demo(), ejecutar() (+2 more)

### Community 12 - "core/cli.py"
Cohesion: 0.09
Nodes (22): instalar(), listar_usuarios(), logs_buscar(), modulos_listar(), modulos_sincronizar(), notificaciones_probar(), notificaciones_reintentar(), quitar_superadmin() (+14 more)

### Community 13 - "test_arquitectura.py"
Cohesion: 0.08
Nodes (29): _carpetas_de_modulos(), _id_declarado(), _imports(), _modifica_configuracion_comun(), _nombre(), _resolver(), _tablas(), test_cada_modulo_tiene_sus_pruebas() (+21 more)

### Community 14 - "desplegar"
Cohesion: 0.07
Nodes (29): concurrency, cancel-in-progress, group, name, needs, runs-on, steps, timeout-minutes (+21 more)

### Community 15 - "corte_caja/views.py"
Cohesion: 0.11
Nodes (24): caja_de(), CajaDirectorio, _coincide_nombre(), correos(), dia_inicial(), es_de_la_caja(), estado_de_la_caja(), estado_del_dia() (+16 more)

### Community 16 - "test_emision_automatica.py"
Cohesion: 0.05
Nodes (37): _es_la_factura(), revisar_contrasenas_creadas_en_stod(), revisar_forma_de_pago_pendiente(), revisar_gerentes_asignados(), revisar_forma_pago(), StodFalso, _emitir(), encendida() (+29 more)

### Community 17 - "visor.js"
Cohesion: 0.19
Nodes (24): actualizarChecklist(), actualizarContador(), alternar(), asignar(), asignarPorAsignar(), avisarCompleto(), cancelarTodo(), cerrarYIr() (+16 more)

### Community 18 - "expedientes_seguros/servicios.py"
Cohesion: 0.07
Nodes (31): _formato_logo(), FormFirma, logo_firma(), mi_firma(), _propuesta(), ArchivoConfiguracion, Firma, adjuntos_de() (+23 more)

### Community 19 - "corte_caja/reglas.py"
Cohesion: 0.06
Nodes (39): carpeta_destino(), clasificar(), dominio(), Error, _error_de_fecha(), es_adjunto_ignorable(), es_mensaje_automatico(), es_sin_movimiento() (+31 more)

### Community 20 - "test_tarea_buzon.py"
Cohesion: 0.18
Nodes (20): _adjunto(), BuzonFalso, _correr(), _de_un_dia_anterior(), _mensaje(), test_cada_correo_toma_el_siguiente_numero_de_su_lista(), test_cada_corrida_pasa_a_hoy_lo_que_sigue_en_tramite(), test_cada_corrida_toma_hasta_el_lote() (+12 more)

### Community 21 - "validacion.py"
Cohesion: 0.10
Nodes (27): nivel_actual(), puede_administrar(), puede_operar(), envoltura(), propuesta_vigente(), json_cargar(), _aceptar(), _ahora() (+19 more)

### Community 22 - "test_corte_caja.py"
Cohesion: 0.14
Nodes (25): Adjunto, Correo, _cajas_ejemplo(), correo(), _fila(), procesar(), test_adjuntos_auxiliares_se_archivan_junto_al_corte(), test_cada_empresa_usa_su_plantilla_de_carpetas() (+17 more)

### Community 24 - "Usuario"
Cohesion: 0.05
Nodes (32): _aplicar_permisos(), _avisar_resultado(), aviso_correo(), aviso_detalle(), avisos(), _contexto_admin(), ejecucion_detalle(), ejecuciones() (+24 more)

### Community 25 - "_guardar"
Cohesion: 0.07
Nodes (34): contar_consultas(), _enlace_tarjeta(), _estado_elegido(), _guardar(), _ids_del_dia(), _pantalla(), test_buscar_por_oc_desde_la_lista(), test_buscar_por_oc_en_aceptadas_y_rechazadas() (+26 more)

### Community 26 - "expedientes_seguros/views.py"
Cohesion: 0.07
Nodes (26): salud(), ceco_por_defecto(), armar(), contar_paginas(), imagen_pagina(), leer(), PdfInvalido, ruta_accesible() (+18 more)

### Community 27 - "tests/test_contrasenas.py"
Cohesion: 0.03
Nodes (61): _detallada(), _dias(), _eventos(), _fila_sin_numero(), _filas(), _nueva(), _numeros(), _opciones() (+53 more)

### Community 28 - "archivador.py"
Cohesion: 0.19
Nodes (7): Archivador, ArchivoGuardado, _candidatos(), sha256(), _sha256_archivo(), test_archivador_no_duplica_el_mismo_contenido(), test_archivador_no_sale_de_la_raiz()

### Community 29 - "buscar_logs"
Cohesion: 0.18
Nodes (5): ArchivoDiarioHandler, buscar_logs(), _leer_inverso(), _nivel_num(), test_cambiar_el_nivel_se_guarda_y_queda_en_el_log()

### Community 30 - "_propuesta_emision"
Cohesion: 0.07
Nodes (37): estado(), estado_propuesta(), exigir_forma_de_pago(), insignia_contrasena(), motivo_emision_manual(), tipo_emision_de(), _propuesta_cuenta_6(), _propuesta_emision() (+29 more)

### Community 31 - "_avisos_del_registro"
Cohesion: 0.15
Nodes (7): _avisos_del_registro(), _dia_mes_anio(), _facturas_fuera_de_mes(), _facturas_por_el_total(), _llegada_de_tramites_aceptados(), TestAvisoDeDocumentosYaRecibidos, test_avisos_del_registro_detecta_cada_motivo()

### Community 32 - "registro"
Cohesion: 0.13
Nodes (14): cargar_modulos(), DefinicionModulo, _descubrir(), registro(), RegistroModulos, _pedir(), _rutas_de_modulos(), test_hay_modulos_y_rutas_que_revisar() (+6 more)

### Community 33 - "contrasenas/reglas.py"
Cohesion: 0.06
Nodes (34): a_hora_local(), contar_correos(), control_mes(), _correo(), correos_distintos(), dia_de_llegada(), dia_en_lista(), _fecha() (+26 more)

### Community 34 - "contrasenas/documentos.py"
Cohesion: 0.08
Nodes (17): CrystalNoDisponible, armar_pdf(), carpeta_de(), CarpetaNoDisponible, es_imagen(), _escribir_notas(), _hojas_guardadas(), _latin() (+9 more)

### Community 35 - "vincular_por_monto"
Cohesion: 0.16
Nodes (3): vincular_por_monto(), TestRepartoEnGrupos, TestVincularPorMonto

### Community 36 - "robot/correo.py"
Cohesion: 0.05
Nodes (32): _ahora_local(), _ahora_utc(), _datos_del_proveedor(), _duplicado_si_oc_ya_cubierta(), _es_anticipo_interno(), _es_de_otro_tramite(), es_imagen(), _extraer_paginas() (+24 more)

### Community 37 - "desplegar"
Cohesion: 0.07
Nodes (29): concurrency, cancel-in-progress, group, name, needs, runs-on, steps, timeout-minutes (+21 more)

### Community 38 - "Solicitud"
Cohesion: 0.09
Nodes (23): AnulacionContrasena, CorreoProcesado, _dia_de_llegada(), FacturaAcumulada, Solicitud, base_de_pruebas(), limpiar(), PaseNoPermitido (+15 more)

### Community 39 - "sellos.py"
Cohesion: 0.19
Nodes (10): ajustar(), ancho_texto(), _cadena(), escala(), estampar(), estampar_hoja(), medidas(), operadores() (+2 more)

### Community 40 - "hub.py"
Cohesion: 0.10
Nodes (14): guardar_orden(), ModuloDisponible, modulos_de_usuario(), Atencion, Cifras, cifras(), inicio(), _inicio_del_dia_utc() (+6 more)

### Community 41 - "emblema-canella.js"
Cohesion: 0.15
Nodes (5): contenedor, iniciar(), animar(), pintar(), TINTE

### Community 42 - "test_admin_usuarios.py"
Cohesion: 0.32
Nodes (7): _abrir_edicion_del_operador(), _elegir_rol(), _opcion(), _rol_en_base(), test_confirmar_si_da_el_rol_de_administrador(), test_guardar_sin_tocar_el_rol_no_pide_confirmacion(), test_marcar_administrador_pide_confirmacion_y_cancelar_no_guarda_nada()

### Community 43 - "armar_paquete"
Cohesion: 0.12
Nodes (17): sha256(), _limpio(), nombre_documento_separado(), nombre_factura(), nombre_paquete(), separar_por_documento(), armar_paquete(), _evidencia_sellos() (+9 more)

### Community 44 - "instalar_pruebas.ps1"
Cohesion: 0.19
Nodes (5): Assert-Salida(), Find-Python(), Get-VersionPython(), Install-Servicio(), Write-Hecho()

### Community 45 - "acciones.py"
Cohesion: 0.14
Nodes (13): anular_contrasena(), _bloqueo(), _buscar(), cambiar_autorizador(), _id_stod(), _quien(), _solicitud_de(), nombre_stod() (+5 more)

### Community 46 - "test_migraciones.py"
Cohesion: 0.06
Nodes (18): _bool(), Config, DevelopmentConfig, _env(), _lista(), ProductionConfig, TestingConfig, incluir_en_migracion() (+10 more)

### Community 48 - "test_interfaz.py"
Cohesion: 0.09
Nodes (6): _ids_en_menu(), _ids_en_pantalla(), test_el_orden_de_las_tarjetas_se_guarda_y_lo_sigue_el_menu(), test_portada_saluda_con_fecha_y_cifras(), test_tarjeta_muestra_ultima_ejecucion_y_titulo_de_seccion(), test_un_modulo_asignado_despues_aparece_al_final()

### Community 49 - "historial.py"
Cohesion: 0.21
Nodes (12): a_utc(), convertir_procesados(), convertir_rechazados(), CorreoImportado, _empresa(), _fecha_corte(), _grupos(), _identificador() (+4 more)

### Community 50 - "armar_contrasena_propuesta"
Cohesion: 0.09
Nodes (17): _marcar_fuera_de_cartera(), armar_contrasena_propuesta(), alerta(), dias_de_condicion(), _es_factura_fel(), _fecha_segun_sap(), feriado(), _nit() (+9 more)

### Community 51 - "integraciones/stod.py"
Cohesion: 0.08
Nodes (15): Identidad, IdentidadNoDisponible, normalizar_usuario(), proveedor_identidad(), ProveedorIdentidad, registrar_proveedor(), _cadena_conexion(), conexion_stod() (+7 more)

### Community 52 - "crystal.py"
Cohesion: 0.13
Nodes (7): _ancho(), CrystalStod, _ejecutar_programa(), formato_vigente(), GeneradorPdf, subtotal_en_hojas_intermedias(), test_el_formato_que_cambio_en_stod_se_copia_y_el_anterior_se_respalda()

### Community 53 - "contrasenas/stod.py"
Cohesion: 0.12
Nodes (9): _conectar_pyodbc(), _fecha_valida(), _linea_comparable(), bd(), ConexionBloqueada, sin_conexiones_externas(), bloqueada(), stod_falso() (+1 more)

### Community 54 - "plantillas/instalar_pruebas.ps1"
Cohesion: 0.19
Nodes (5): Assert-Salida(), Find-Python(), Get-VersionPython(), Install-Servicio(), Write-Hecho()

### Community 56 - "sesion.js"
Cohesion: 0.44
Nodes (9): consultar(), entendido(), extender(), formato(), guardar(), mostrar(), ocultar(), salir() (+1 more)

### Community 57 - "correos.js"
Cohesion: 0.09
Nodes (12): describir_cuentas(), ResultadoConciliacion, _conciliar_por_oc(), resultado_cuenta_no_admitida(), resultado_fuera_de_cartera(), resultado_gestion_propia(), _monto_cero(), _nombre_del_mes() (+4 more)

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

### Community 64 - "_armar_registro_grupo"
Cohesion: 0.21
Nodes (4): _armar_registro(), _armar_registro_grupo(), resultado(), TestArmarRegistro

### Community 65 - "_sumar_gastos_de_liquidacion"
Cohesion: 0.16
Nodes (8): _apartar_facturas_sin_su_oc(), _corregir_ocs_con_sap(), _monto_factura(), _mover_hojas_de_factura(), _sumar_gastos_de_liquidacion(), suma(), _vincular_con_totales_de_sap(), TestLiquidacionDeGestora

### Community 66 - "consulta.py"
Cohesion: 0.05
Nodes (29): _alertas_de_lineas_corregidas(), control(), _corregir_lineas(), datos_del_detalle(), donde_esta_la_oc(), _entero(), gerente_del_detalle(), GerenteDetalle (+21 more)

### Community 72 - "test_oc_en_sap.py"
Cohesion: 0.11
Nodes (9): revalidar_en_stod(), alertas_oc_en_sap(), _un_digito_distinto(), TestRevalidarYParametros, _rearmar(), test_alertas_oc_en_sap_sin_nit_no_compara_proveedor(), test_un_digito_distinto(), TestCandadoAntesDeGrabar (+1 more)

### Community 80 - "js/inicio.js"
Cohesion: 0.31
Nodes (8): anunciar(), aviso, contenedor, guardar(), moverConAnimacion(), ordenarMenu(), sinMovimiento, soltar()

### Community 81 - "TestRechazosPorLectura"
Cohesion: 0.13
Nodes (5): ReglaProveedor, _juntar_letras_espaciadas(), _pegado_a_su_serie(), _total_con_descuento(), TestRechazosPorLectura

### Community 84 - "firma.js"
Cohesion: 0.67
Nodes (5): actualizar(), enlaceTelefono(), marca(), poner(), valor()

### Community 97 - "StodReporte"
Cohesion: 0.18
Nodes (6): _fila_reporte(), StodReporte, test_reporte_agrupa_por_gerente_con_totales(), test_reporte_con_stod_caido_avisa_y_queda_vacio(), test_reporte_en_dolares_y_fechas_al_reves(), test_reporte_en_pantalla()

### Community 98 - "smtp.py"
Cohesion: 0.11
Nodes (11): CorreoNoEnviado, Enviador, enviador(), registrar_enviador(), EnviadorSimulado, EnviadorSmtp, _explicar(), instalar() (+3 more)

### Community 99 - "_SmtpFalso"
Cohesion: 0.42
Nodes (3): alertas_fecha(), armar(), TestFechaSegunSAP

### Community 100 - "StodPruebas"
Cohesion: 0.09
Nodes (9): StodPruebas, _ConexionFalsa, test_autorizadores_de_una_empresa(), test_contrasenas_vigentes_de_las_ocs_es_solo_consulta(), test_facturas_en_contrasenas_vigentes_y_anticipos_son_solo_consultas(), test_gerente_vigente_por_lotes_de_500(), test_ids_vacios_o_invalidos_no_consultan_stod(), test_si_stod_no_responde_el_error_es_claro_y_sin_datos_tecnicos() (+1 more)

### Community 101 - "autorizacion.py"
Cohesion: 0.03
Nodes (64): concatenar(), checklist_de(), guardar_modo_envio(), purgar_antiguos(), anchos(), _aseguradora_formulario(), cajero(), ceiba_con_sello() (+56 more)

### Community 104 - "candados.py"
Cohesion: 0.23
Nodes (10): _abrir(), _bloquear(), _desbloquear(), duenio_terminado(), soltar(), tomar(), _ruta_candado(), test_el_sistema_operativo_suelta_el_candado_de_un_proceso_terminado() (+2 more)

### Community 105 - "TestBoletasDeclaraguate"
Cohesion: 0.13
Nodes (7): orden(), _hay_reparto_exacto(), buscar(), _reparto_exacto_unico(), buscar(), _sumar_boletas(), TestBoletasDeclaraguate

### Community 109 - "tests/conftest.py"
Cohesion: 0.11
Nodes (8): _corregir_serie(), _cuadra_con_confusiones(), _juntar_autorizacion_partida(), _numero_segun_autorizacion(), _numero_verificado_fel(), TestAutorizacionPartidaConEspacio, TestConfusionesDelEscaneoEnLaAutorizacion, TestNumeroVerificadoFel

### Community 110 - "ventanas.js"
Cohesion: 0.15
Nodes (25): abrirSelector(), abrirVentana(), actualizarConteo(), ajustarNotas(), botonesHoja(), cargarArchivos(), cargarHojas(), claveVisor() (+17 more)

### Community 111 - "correo_saliente"
Cohesion: 0.10
Nodes (19): aviso_documentos_incompletos(), aviso_duplicados(), aviso_proveedor(), _rechazar_si_ya_pagada(), test_la_firma_de_los_avisos_sale_del_env(), _registro_aceptado(), _StodConAnticipos, test_anticipo_parcial_no_cambia_el_registro() (+11 more)

### Community 112 - "autorizacion.py"
Cohesion: 0.05
Nodes (39): acceso(), _bloqueado(), cargar_usuario(), _ip(), _registrar_fallo(), revalidar_sesion(), salir(), sesion_estado() (+31 more)

### Community 113 - "command"
Cohesion: 0.08
Nodes (10): cuentas_no_admitidas(), motivo_por_cuenta(), tipo_emision(), ultimo_dia_automatico_cuenta_6(), TestEmisionAutomatica, TestTipoEmision, test_ultimo_dia_automatico_cuenta_6(), TestMotivoPorCuenta (+2 more)

### Community 116 - "expedientes_seguros/configuracion.py"
Cohesion: 0.07
Nodes (23): probar_correo(), ConfigCorreo, ConfigSap, ConfiguracionIncompleta, correo(), _identificador(), retencion_dias(), sap() (+15 more)

### Community 117 - "StodNoDisponible"
Cohesion: 0.13
Nodes (9): aplicar_correcciones(), gerente_a_pendientes(), _SinStod, StodNoDisponible, TestCorrecciones, __getattr__(), falla(), test_sin_stod_las_correcciones_de_fecha_y_facturas_se_aplican_igual() (+1 more)

### Community 119 - "fixture"
Cohesion: 0.13
Nodes (20): _ahora(), ConciliadorLogico, DatosFacturaExtraidos, _fmt(), _conciliar_una_oc(), backlog(), conciliar(), facturas() (+12 more)

### Community 122 - "serve.py"
Cohesion: 0.25
Nodes (4): opciones_servidor(), test_con_proxy_confia_en_su_ip_real_y_https(), test_sin_variables_escucha_solo_en_el_equipo(), test_variables_vacias_usan_los_valores_por_defecto()

### Community 123 - "roles.py"
Cohesion: 0.09
Nodes (4): Conexion, Cursor, _ConexionEscritura, test_el_servidor_real_tiene_que_ser_el_que_dice_el_env()

### Community 124 - "test_si_la_numeracion_esta_ocupada_la_corrida_no_falla_y_numera_en_la_siguiente"
Cohesion: 0.18
Nodes (6): apartar_la_numeracion(), NumeracionOcupada, test_si_la_numeracion_esta_ocupada_la_corrida_no_falla_y_numera_en_la_siguiente(), numerar(), test_en_sql_server_la_numeracion_se_aparta_hasta_confirmar(), test_las_pendientes_se_numeran_por_orden_de_llegada()

### Community 125 - "_completar_con_sap"
Cohesion: 0.17
Nodes (6): _completar_con_sap(), _renombrar_oc(), _md(), _sap(), TestCorreccionConSap, TestCompletarConSap

### Community 126 - "plantillas/test_scripts.py"
Cohesion: 0.13
Nodes (10): clase_de_hoja(), numero_oc(), oc_de_hoja(), test_con_bom_para_powershell_5(), test_el_puerto_interno_lo_pone_el_instalador(), test_el_workflow_despliega_solo_si_pasan_las_pruebas(), test_instala_todos_los_requirements(), test_powershell_sin_errores_de_sintaxis() (+2 more)

### Community 127 - "servidor.py"
Cohesion: 0.09
Nodes (14): _informe_md(), main(), _nombre_archivo(), recorrer(), _ruta(), errores_js(), servidor(), servidor_aparte() (+6 more)

### Community 128 - "_evaluar_registros"
Cohesion: 0.20
Nodes (5): _anotar_ya_con_contrasena(), _creada_mientras_esperaba(), _evaluar_registros(), _marcar_numero_de_otro_proveedor(), TestFacturaSinSuOc

### Community 129 - "normal"
Cohesion: 0.11
Nodes (13): condiciones_manuales(), empleados_nuevos(), gerente_por_departamento(), nombre_empleado(), normal(), normal_nombre(), persona_excluida(), persona_sin_gerente() (+5 more)

### Community 130 - "_propuesta"
Cohesion: 0.08
Nodes (34): parametros_stod(), _ConexionGrabacion, _editar(), _grabador(), _propuesta(), StodGerentes, StodValidacion, test_alerta_de_condicion_que_se_crea_con_aceptar() (+26 more)

### Community 131 - "_avisar_proveedor"
Cohesion: 0.10
Nodes (9): _avisar_proveedor(), _copiar_aviso(), _envia_correos(), _facturas_ya_avisadas(), _avisos(), TestCopiaDelAvisoEnLaCarpetaDeRechazos, Buzon, TestNoResponderEnCiclo (+1 more)

### Community 133 - "avisos.py"
Cohesion: 0.07
Nodes (14): ConfiguracionAvisos, aviso_ya_recibidos(), cuerpo_contrasena_proveedor(), enviar_aviso(), enviar_smtp(), fecha_limite_recepcion(), _limite_del_mes(), mensaje_contrasena() (+6 more)

### Community 134 - "Path"
Cohesion: 0.09
Nodes (8): _es_nit_excluido(), _guiones_normales(), _numero_de_autorizacion(), numero_oc(), TestGuionesUnicode, TestNitsExcluidos, TestNumeroPegado, TestNumerosDeOcYFactura

### Community 136 - "parametrize"
Cohesion: 0.11
Nodes (21): _celda_contrasena(), _con_nivel(), test_quien_supervisa_no_cambia_nada_por_ninguna_pestana(), test_al_imprimir_una_aceptada_la_lista_la_muestra_impresa(), test_anular_se_bloquea_como_el_prototipo(), test_autorizadores_es_solo_para_quien_administra(), test_cambiar_autorizador_se_bloquea_como_el_prototipo(), test_cambiar_y_anular_son_solo_para_quien_administra() (+13 more)

### Community 139 - "configurar_logging"
Cohesion: 0.16
Nodes (11): configurar_logging(), ContextoFilter, _hora_local(), JsonFormatter, _modulo_desde_registro(), sanear_datos(), sanear_texto(), SinAccesosHttpFilter (+3 more)

### Community 140 - "contrasenas/configuracion.py"
Cohesion: 0.19
Nodes (16): ConfiguracionCrystal, ConfiguracionIncompleta, leer(), leer_avisos(), leer_crystal(), leer_robot(), _lista(), _si() (+8 more)

### Community 141 - "Autorizador"
Cohesion: 0.12
Nodes (25): solo_quien_administra(), autorizador_agregar(), autorizador_editar(), autorizador_quitar(), autorizadores(), departamento_agregar(), departamento_editar(), departamento_quitar() (+17 more)

### Community 142 - "enviar_contrasena_al_proveedor"
Cohesion: 0.15
Nodes (4): enviar_contrasena_al_proveedor(), pdf(), StodCorreos, TestEnvio

### Community 143 - "tests/test_scripts.py"
Cohesion: 0.12
Nodes (8): test_con_bom_para_powershell_5(), test_el_despliegue_no_elige_el_stod_de_contrasenas(), test_el_puerto_interno_lo_pone_el_instalador(), test_el_workflow_despliega_solo_si_pasan_las_pruebas(), test_env_del_despliegue_no_lleva_secretos(), test_instala_todos_los_requirements(), test_powershell_sin_errores_de_sintaxis(), _valor()

### Community 144 - "EscrituraBloqueada"
Cohesion: 0.10
Nodes (11): ConfiguracionStod, _deshacer(), EscrituraBloqueada, GrabadorStodPruebas, _NumeroEnDisputa, GrabadorFalso, GrabadorValidacion, test_el_grabador_solo_escribe_en_stod_de_pruebas_o_de_produccion() (+3 more)

### Community 145 - "parametrize"
Cohesion: 0.10
Nodes (5): area_gestion_propia(), area_gestion_propia_en_texto(), mencion_otra_empresa(), TestDatosDelProveedor, TestOtraEmpresaDelGrupo

### Community 146 - "contrasenas/__init__.py"
Cohesion: 0.14
Nodes (11): configurar(), emitidas_hoy(), emitir_si_corresponde(), _hoy(), _utc(), enviar_si_corresponde(), _emitir(), fuente_buzon() (+3 more)

### Community 147 - "gerente_con_dos"
Cohesion: 0.09
Nodes (19): administra(), _carpeta_crystal(), con_crystal(), _crystal_real(), CrystalFalso, _fila_vigente(), gerente_con_dos(), hoy_es_el_dia_de_las_pruebas() (+11 more)

### Community 148 - "directorio.py"
Cohesion: 0.22
Nodes (10): caja_editar(), caja_eliminar(), caja_nueva(), cajas(), _datos(), FormCaja, _llenar(), _ahora_utc() (+2 more)

### Community 149 - "ocr.py"
Cohesion: 0.09
Nodes (16): _cajas(), _carpeta_cache(), convert_from_path(), _convertir_con_pdfium(), _convertir_con_poppler(), _extract_pages_from_pdf(), _get_poppler_path(), _guardar_cache() (+8 more)

### Community 150 - "gerentes_de_persona"
Cohesion: 0.10
Nodes (9): departamento_de_oc(), _clave_persona(), elegir_gerente(), gerente_de_persona(), gerentes_de_persona(), _normal_nombre(), TestGerenteDePersona, TestPersonaConVariosGerentes (+1 more)

### Community 151 - "_pendiente"
Cohesion: 0.11
Nodes (36): PersonaExcluida, _accion(), _lineas_del_formulario(), _pendiente(), _recargar(), test_aceptar_aprende_el_gerente_del_departamento(), test_aceptar_con_grabacion_genera_el_pdf_oficial_en_la_carpeta(), test_aceptar_crea_la_contrasena_aunque_el_proveedor_no_tenga_forma_de_pago() (+28 more)

### Community 152 - "StodSimulado"
Cohesion: 0.17
Nodes (17): gerentes_de(), _generada(), _solicitud(), StodSimulado, test_el_cambio_de_gerente_se_ve_con_su_nombre(), test_el_detalle_muestra_el_mismo_gerente_que_la_lista(), test_generada_anulada_en_stod_no_tiene_gerente(), test_generada_toma_el_gerente_vigente_en_stod() (+9 more)

### Community 153 - "_leer_serie_dte"
Cohesion: 0.10
Nodes (7): _es_serie_fel(), _leer_serie_dte(), _moneda_factura(), _necesita_relectura(), _serie_dte(), TestSegundaLecturaFel, TestSerieYMoneda

### Community 154 - "tests/test_contrasenas_pestanas.py"
Cohesion: 0.16
Nodes (14): stod(), _contrasena_stod(), _sin_error(), test_cada_nivel_ve_y_abre_solo_sus_pestanas(), test_cada_parametro_suelto_con_valor_invalido(), test_cada_pestana_abre_y_se_marca_como_activa(), test_documentos_y_paquetes_con_datos_raros(), test_fechas_y_monedas_fuera_de_rango() (+6 more)

### Community 155 - "pytest"
Cohesion: 0.13
Nodes (18): _empresas(), stod_con(), conectar(), test_condiciones_del_proveedor_y_sin_respuesta_de_stod(), caido(), responder(), test_datos_de_las_oc_en_sap_con_moneda_proveedor_y_centros(), test_empresa_por_nombre_completo_o_por_su_palabra_principal() (+10 more)

### Community 156 - "test_cuenta_contable.py"
Cohesion: 0.26
Nodes (3): _stod(), TestCuentaNoAdmitida, TestPropuestaGuardaLasCuentas

### Community 157 - "app/__init__.py"
Cohesion: 0.05
Nodes (27): sincronizar_catalogo(), sincronizar_si_hay_esquema(), PermisoModulo, url_pagina(), instalar_cabeceras(), create_app(), _instalar_plantillas(), admin() (+19 more)

### Community 158 - "extract_metadata_from_documents"
Cohesion: 0.08
Nodes (11): _es_numero_de_nit(), _escrito_en(), extract_metadata_from_documents(), buscar_autorizador(), realizada_por(), _fechas_de_autorizaciones(), _fel_vigente_por_fecha(), _numeros_de_autorizacion() (+3 more)

### Community 159 - "test_contrasena_propuesta.py"
Cohesion: 0.12
Nodes (6): _estado(), _nivel(), test_la_factura_con_boletas_avisa_de_donde_sale_su_monto(), test_la_factura_de_la_gestora_avisa_de_los_gastos_sin_factura(), TestAutorizador, TestEstado

### Community 160 - "entrar"
Cohesion: 0.25
Nodes (16): entrar(), _gerente(), _pestanas(), _sembrar_noviembre(), test_anular_exige_motivo_y_confirma(), test_autorizadores_asignar_desde_stod_y_quitar(), test_autorizadores_buscar_gerente_y_desplegar_sus_personas(), test_autorizadores_cambiar_el_gerente_de_una_persona_desde_la_lista() (+8 more)

### Community 161 - "test_verificacion_facturas.py"
Cohesion: 0.18
Nodes (4): _documentos_fel(), _tiene_autorizacion_fel(), TestAutorizacionPartida, TestDocumentosFel

### Community 162 - "TestMontos"
Cohesion: 0.16
Nodes (4): _a_numero(), _total_estructurado(), _total_fila_totales(), TestMontos

### Community 165 - "e2e/test_contrasenas.py"
Cohesion: 0.32
Nodes (11): _sembrar(), test_el_detalle_muestra_el_documento_y_la_fila_abre_con_espera(), test_el_ojo_muestra_los_archivos_y_el_rechazo(), test_elegir_el_estado_filtra_sin_pulsar_filtrar(), test_elegir_hojas_escribir_una_nota_e_imprimir(), test_elegir_paginas_desde_la_lista_con_el_lapiz(), test_elegir_un_gerente_filtra_sin_pulsar_filtrar(), test_en_la_vista_ampliada_esc_y_las_flechas_actuan_sobre_ella() (+3 more)

### Community 169 - "_agrupar_por_realizador"
Cohesion: 0.25
Nodes (3): _agrupar_por_realizador(), _normalizar_nombre(), TestAgruparPorGerente

### Community 170 - "_confirmar_totales_con_letras"
Cohesion: 0.21
Nodes (4): _confirmar_totales_con_letras(), total_sin_punto_confirma(), TestTotalEnLetrasConfirmadoPorSap, TestTotalSinPuntoConfirmadoPorSap

### Community 171 - "corte_caja/servicios.py"
Cohesion: 0.16
Nodes (9): Configuracion, ConfiguracionIncompleta, leer(), _valor(), Empresa, crear_archivador(), crear_buzon(), empresas_activas() (+1 more)

### Community 172 - "contrasenas/cli.py"
Cohesion: 0.20
Nodes (5): limpiar(), pase_produccion(), respaldar(), revisar(), _tabla()

### Community 173 - "BuzonOwa"
Cohesion: 0.11
Nodes (6): BuzonOwa, mensaje_de_copia(), _registrar_banderas_mapi(), ConfiguracionRobot, test_el_buzon_entrega_los_correos_como_el_prototipo(), test_la_copia_del_aviso_se_guarda_como_enviada_y_leida()

### Community 174 - "_total_en_letras"
Cohesion: 0.09
Nodes (10): _centavos_en_letras(), _palabras_en_letras(), _palabras_parecidas(), _segmento_en_letras(), _total_en_letras(), total_en_letras_confirma(), _valor_de_palabras(), _vocabulario_tolerante() (+2 more)

### Community 175 - "corte_caja/buzon.py"
Cohesion: 0.14
Nodes (4): BuzonEws, BuzonNoDisponible, _usar_proxy(), send()

### Community 177 - "fecha_emision_factura"
Cohesion: 0.24
Nodes (3): _fecha_de_coincidencia(), fecha_emision_factura(), TestFechaEmisionFactura

### Community 179 - "_classify_page"
Cohesion: 0.12
Nodes (6): _boleta_declaraguate(), _classify_page(), _es_factura_de_canella(), _boleta(), TestClasificarPagina, TestFacturaEmitidaPorCanella

### Community 180 - "test_inicio.py"
Cohesion: 0.36
Nodes (8): test_poner_escribir_mover_recargar_y_generar_con_sello(), test_sello_en_la_factura_adjunta(), _valor_sello(), _orden(), _orden_menu(), test_arrastrar_una_tarjeta_la_reordena_y_se_guarda(), test_con_el_teclado_tambien_se_ordena(), test_el_menu_sigue_el_orden_aunque_el_html_venga_compacto()

### Community 182 - "modo_envio"
Cohesion: 0.29
Nodes (5): modo_envio(), ModoEnvio, _modo_envio(), test_el_administrador_cambia_el_modo_de_envio(), test_el_cajero_no_cambia_el_modo_de_envio()

### Community 186 - "test_cartera_tesoreria.py"
Cohesion: 0.30
Nodes (5): _historial(), _mapear(), _md(), _stod(), TestFueraDeCartera

### Community 190 - "test_ocr_lectura.py"
Cohesion: 0.12
Nodes (5): _ocs_que_nombran_factura(), TestCacheOcr, TestEtiquetaNoDte, TestOcQueNombraSuFactura, TestTotalSoloEnLetras

### Community 194 - "_metadata"
Cohesion: 0.21
Nodes (8): _metadata(), robot(), leer(), _sin_oc_ni_factura(), leer(), test_si_una_oc_del_registro_si_es_de_tesoreria_el_rechazo_se_muestra(), leer(), leer()

### Community 196 - "BuzonConCarpetas"
Cohesion: 0.29
Nodes (4): BuzonConCarpetas, _generada(), test_mover_generados_espera_a_que_todas_sus_contrasenas_terminen(), test_mover_generados_esta_apagado_por_defecto()

### Community 197 - "test_recorridos.py"
Cohesion: 0.33
Nodes (7): test_aviso_de_sesion_por_vencer_y_extender(), test_deshabilitar_un_modulo_pide_confirmacion_y_cancelar_no_cambia_nada(), test_login_correcto_lleva_al_inicio_sin_errores_js(), test_login_incorrecto_avisa_en_espanol_y_no_entra(), test_ojo_muestra_y_oculta_la_contrasena(), test_operador_entra_a_un_modulo_asignado(), test_sin_modulo_asignado_ve_acceso_denegado()

### Community 198 - "_armar_combinado"
Cohesion: 0.29
Nodes (4): mapa_paginas(), paginas_por_linea(), _armar_combinado(), test_mapa_de_paginas_combina_varios_anexos_en_un_solo_consecutivo()

### Community 199 - "_nit_emisor_de_la_hoja"
Cohesion: 0.24
Nodes (3): _nit_emisor_de_la_hoja(), TestNitEmisorEnImagen, falla()

### Community 200 - "test_si_no_se_puede_anotar_la_impresion_el_pdf_sale_igual"
Cohesion: 0.40
Nodes (4): test_paquete_del_gerente_avisa_si_crystal_falla(), falla(), test_si_no_se_puede_anotar_la_impresion_el_pdf_sale_igual(), falla()

### Community 203 - "e2e/test_corte_caja.py"
Cohesion: 0.47
Nodes (3): _caja(), _existe(), test_eliminar_una_tienda_pide_confirmacion_y_cancelar_no_borra()

### Community 207 - "destinatarios_contrasena"
Cohesion: 0.27
Nodes (3): destinatarios_contrasena(), limpiar_correos(), TestDestinatarios

## Knowledge Gaps
- **76 thin communities (<3 nodes) omitted from report** — run `graphify query` to explore isolated nodes.

## Suggested Questions
_Questions this graph is uniquely positioned to answer:_

- **Why does `Solicitud` connect `Solicitud` to `contrasenas/views.py`, `normal`, `_avisar_proveedor`, `avisos.py`, `parametrize`, `Autorizador`, `enviar_contrasena_al_proveedor`, `test_emision_automatica.py`, `parametrize`, `contrasenas/__init__.py`, `test_tarea_buzon.py`, `validacion.py`, `_pendiente`, `_guardar`, `tests/test_contrasenas_pestanas.py`, `tests/test_contrasenas.py`, `_propuesta_emision`, `_avisos_del_registro`, `entrar`, `robot/correo.py`, `e2e/test_contrasenas.py`, `acciones.py`, `TestCorreoDeOtroTramite`, `consulta.py`, `_metadata`, `BuzonConCarpetas`, `test_si_no_se_puede_anotar_la_impresion_el_pdf_sale_igual`, `StodNoDisponible`, `test_si_la_numeracion_esta_ocupada_la_corrida_no_falla_y_numera_en_la_siguiente`?**
  _High betweenness centrality (0.038) - this node is a cross-community bridge._
- **Are the 104 inferred relationships involving `Solicitud` (e.g. with `_solicitud_de()` and `autorizadores()`) actually correct?**
  _`Solicitud` has 104 INFERRED edges - model-reasoned connections that need verification._
- **Should `contrasenas/views.py` be split into smaller, more focused modules?**
  _Cohesion score 0.06861239119303636 - nodes in this community are weakly interconnected._
- **Why does `get_logger()` connect `logs.py` to `contrasenas/views.py`, `test_acceso.py`, `aseguradoras.py`, `test_logs_ejecuciones.py`, `avisos.py`, `EjecucionEnCurso`, `core/cli.py`, `Autorizador`, `corte_caja/views.py`, `contrasenas/__init__.py`, `expedientes_seguros/servicios.py`, `directorio.py`, `ocr.py`, `validacion.py`, `Usuario`, `expedientes_seguros/views.py`, `app/__init__.py`, `registro`, `robot/correo.py`, `hub.py`, `acciones.py`, `BuzonOwa`, `armar_contrasena_propuesta`, `integraciones/stod.py`, `crystal.py`, `contrasenas/stod.py`, `ModuloDeshabilitado`, `test_notificaciones.py`, `stod`, `autorizacion.py`?**
  _High betweenness centrality (0.036) - this node is a cross-community bridge._
- **Are the 18 inferred relationships involving `Usuario` (e.g. with `_aplicar_permisos()` and `_avisar_resultado()`) actually correct?**
  _`Usuario` has 18 INFERRED edges - model-reasoned connections that need verification._
- **Should `test_acceso.py` be split into smaller, more focused modules?**
  _Cohesion score 0.02912087912087912 - nodes in this community are weakly interconnected._
- **Why does `armar_contrasena_propuesta()` connect `armar_contrasena_propuesta` to `TestRegistroCompleto`, `_SmtpFalso`, `robot/correo.py`, `TestFacturasCruzadas`, `armar_paquete`, `test_oc_en_sap.py`, `Autorizador`, `_alertas_de_emparejamiento`, `test_emision_automatica.py`, `parametrize`, `TestNumeroDeFacturaDeOtroProveedor`, `test_cuenta_contable.py`, `plantillas/test_scripts.py`, `test_contrasena_propuesta.py`?**
  _High betweenness centrality (0.030) - this node is a cross-community bridge._