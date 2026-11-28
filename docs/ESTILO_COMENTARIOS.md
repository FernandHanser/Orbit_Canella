# Estilo de comentarios

**Regla:** el código dice *qué* hace y *cómo*; el comentario dice solo lo que el código no puede
decir por sí mismo: **por qué** se hizo así, qué alternativa se descartó, qué se rompe si se
cambia. Si un comentario hace falta para entender *cómo* funciona algo, primero se intenta
simplificar el código (mejor nombre, función aparte) hasta que sobre.

Vale para Python, JavaScript, CSS y plantillas, en `app/` y en `tests/`, del hub y de los módulos.

## Qué sí

| Tipo | Ejemplo real del repo |
|---|---|
| Una restricción externa que obliga a algo raro | `# "== True" y no ".is_(True)": en SQL Server "IS 1" no es válido.` (`app/core/catalogo.py`) |
| Lo que se rompe si se cambia | El porqué de fijar el tipo de `.js` en `app/core/seguridad.py`: con «nosniff» el navegador no ejecutaría los scripts |
| Una alternativa descartada | El mutex de `app/core/ejecuciones.py`: consultar y luego insertar no basta con READ COMMITTED |
| Un incidente que explica una regla, con su fecha | «pasó el 28/09/2026 con la llamada 51595» (`expedientes_seguros/documentos.py`) |
| La documentación de una API para quien la usa | El encabezado de `static/js/interaccion.js` (atributos `data-*`) y los docstrings |
| Divisores rotulados en archivos largos | `# ------ ejecuciones y logs`: son un índice del archivo, no una explicación |

## Qué no

| Tipo | En su lugar |
|---|---|
| Repetir la línea siguiente (`# suma 1 al contador`) | Nada: borrarlo |
| Explicar paso a paso un cómo enredado | Simplificar el código |
| Código desactivado con `#` o `//`, o archivos de respaldo que no carga nadie | Borrarlo: git lo guarda (`git log -- <archivo>` para recuperarlo) |
| Autoría o bitácora («Modificado por…», «Autor:») | Git (`git blame`, `git log`) |
| `TODO`, `FIXME`, `XXX`, `HACK` | Un pendiente con dueño en un plan de `docs/` |
| Comentarios que ya no son ciertos | Corregirlos en el mismo cambio que cambia el código |

Una fecha **sí** puede ir cuando cuenta un hecho que justifica el código (un incidente); lo que
no va es la fecha como firma de quién cambió qué.

## Cómo se hace cumplir

`tests/test_comentarios.py` falla, sobre todo `app/` y `tests/` (sin `static/vendor/`), si
encuentra marcas de pendiente, autoría, código Python comentado o archivos de respaldo
(`*_old`, `*_respaldo`, `*.bak`…). Lo que una prueba no puede juzgar (si un comentario explica un
porqué o repite el cómo) se revisa al leer el cambio antes de fusionarlo.

Origen: [PLAN_COMENTARIOS.md](PLAN_COMENTARIOS.md).
