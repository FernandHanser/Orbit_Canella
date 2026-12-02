# Specs de ORBIT Canella

Una carpeta por cambio, con número correlativo de 3 dígitos y nombre corto en kebab-case
(`001-nombre-cambio/`; los fixes con prefijo `fix-`). Cada una tiene `spec.md` (qué y por qué),
`plan.md` (cómo) y `tasks.md` (tareas y validación). El flujo está en [AGENTS.md](../AGENTS.md);
los principios que ninguna spec puede romper, en [docs/constitution.md](../docs/constitution.md).

| Spec | Estado |
|---|---|
| [001-contrasenas-consulta](001-contrasenas-consulta/spec.md) | Implementada (módulo Contraseñas, fase 1; ver [PLAN_INTEGRACION_CONTRASENAS.md](../docs/PLAN_INTEGRACION_CONTRASENAS.md)) |
| [002-firma-correo](002-firma-correo/spec.md) | Implementada y validada en pruebas (02/12/2026); falta revisar el `.eml` en Outlook |
| [003-sellos-documentos](003-sellos-documentos/spec.md) | Implementada y validada en pruebas (02/12/2026); falta que el usuario apruebe el aspecto con las tres muestras (T9) |
| [004-contrasenas-pantallas](004-contrasenas-pantallas/spec.md) | Implementada: Control de correos, Reporte por gerente, documentos e impresión, Autorizadores, Facturas de terceros, Cambiar autorizador y Anular (STOD de pruebas) |
