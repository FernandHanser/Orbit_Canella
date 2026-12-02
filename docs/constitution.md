# Constitución — ORBIT Canella

Principios innegociables. Si una decisión los contradice, se detiene el trabajo y se pregunta.

1. **Simplicidad:** monolito modular en Python y Flask, con SQLAlchemy/Alembic sobre SQL Server. Las dependencias de un módulo van en `requirements-<id>.txt`; nada se agrega sin justificarlo en un plan.
2. **La spec manda:** el código implementa `specs/`; si falta una decisión, se pregunta, no se supone.
3. **Separación:** un módulo solo depende del contrato del núcleo. Su lógica de negocio no depende de Flask, y cada sistema externo va detrás de un `Protocol` con su simulado (lo verifica `tests/test_arquitectura.py`).
4. **Tests como compuerta:** `python -m pytest` en verde antes de fusionar en `dev`. Toda funcionalidad nueva lleva su prueba, y con pruebas en rojo no se avanza.
5. **Datos y fronteras:** tablas `HUB_*` del núcleo y `<ID_MODULO>_*` de cada módulo, con migraciones revisadas que aplica solo el responsable (la base es compartida). STOD, SAP, SQL Server, buzones y carpetas de red son de solo lectura salvo plan aprobado.
6. **Idioma:** código, identificadores, mensajes, documentación y commits en español.
