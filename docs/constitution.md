# Constitución de ORBIT Canella

Seis principios innegociables, derivados del código actual. Si una spec o un plan choca con uno, gana este documento; cambiarlo requiere aprobación explícita.

1. **Stack simple:** un solo monolito Flask + SQLAlchemy/Alembic sobre SQL Server (`AUTOMATE_CANELLA`), servido con Waitress. Nada de servicios, colas ni frameworks nuevos sin justificarlo en el plan; las dependencias de un módulo van en `requirements-<modulo>.txt` con import diferido.
2. **La spec manda:** todo cambio no trivial nace en `specs/NNN-nombre/`; si falta una decisión o el código contradice la spec, se pregunta, no se improvisa. Todo cambio de comportamiento se documenta en su guía de `docs/`.
3. **Separación por capas y módulos:** `core` no importa `modulos` ni `integraciones`; un módulo no importa ni nombra a otro y solo usa el contrato público del núcleo; la lógica vive en servicios/reglas, no en vistas ni plantillas (sin JS en línea por la CSP). Lo vigila `tests/test_arquitectura.py`: si falla, se corrige el diseño.
4. **Pruebas primero y en verde:** toda funcionalidad nueva lleva prueba; `python -m pytest` pasa completo antes de fusionar en `dev`; los sistemas externos se usan detrás de un `Protocol` con un simulado para las pruebas.
5. **Datos y frontera crítica:** tablas `HUB_*` del núcleo y `<ID_MODULO>_*` de cada módulo; sin `commit` dentro de una tarea; efectos externos al final e idempotentes. SAP, STOD, Exchange, SMTP, carpetas de red y cualquier SQL Server ajeno son **de solo lectura** salvo que el plan declare la escritura y el usuario la apruebe; no se conecta a bases reales ni se migra sin el responsable; `.env`, `instance/`, `contexto/` y `logs/` nunca se versionan.
6. **Español en todo:** código, comentarios (solo el porqué), mensajes de interfaz, logs, commits y documentación.
