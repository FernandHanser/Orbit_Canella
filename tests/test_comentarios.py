"""Reglas de comentarios (docs/ESTILO_COMENTARIOS.md), verificadas sobre todo ``app/`` y ``tests/``.

* Sin marcas de pendiente (``TODO``, ``FIXME``, ``XXX``, ``HACK``): lo pendiente va a un plan en
  ``docs/``, con dueño, no a un comentario que nadie vuelve a leer.
* Sin autoría ni bitácora de cambios («Modificado por…», «Autor:»): para eso está git.
* Sin código Python desactivado con ``#``: si no se usa, se borra; git lo guarda.
* Sin archivos de respaldo que no carga nadie (``*_old``, ``*_respaldo``, ``*.bak``).

Lo que ninguna prueba puede juzgar (si un comentario explica un porqué o repite el cómo) queda
para la revisión de código.
"""
import ast
import re
import tokenize
from pathlib import Path

RAIZ = Path(__file__).resolve().parent.parent
CARPETAS = (RAIZ / "app", RAIZ / "tests")
EXTENSIONES = {".py", ".js", ".html", ".css"}
TERCEROS = {"vendor", "__pycache__"}

# «TODO» también es español («TODO módulo»): cuenta solo tras la marca de un comentario o con «:» / «(».
PENDIENTE = re.compile(r"(#|//|/\*|\{#|<!--)\s*(TODO|FIXME|XXX|HACK)\b|\b(TODO|FIXME|XXX|HACK)\s*[:(]")
# Solo dentro de un comentario: «autor: Usuario» como parámetro de una función es código, no una firma.
AUTORIA = re.compile(r"(#|//|/\*|^\s*\*|\{#|<!--).*((modificado|creado|escrito|actualizado) por\b|\bautor(es)?\s*:|@author)",
                     re.IGNORECASE)
RESPALDO = re.compile(r"(_old|_viejo|_respaldo|_backup|\.bak|\.orig)$", re.IGNORECASE)
# Una llamada se escribe pegada al paréntesis; «OSCL.customer (C000078)» es una referencia, no código.
LLAMADA = re.compile(r"\w\(")
# Sentencias que en un comentario solo pueden ser código desactivado, nunca una frase.
SENTENCIAS = (ast.Assign, ast.AugAssign, ast.AnnAssign, ast.Import, ast.ImportFrom, ast.Return, ast.FunctionDef,
              ast.ClassDef, ast.If, ast.For, ast.While, ast.With, ast.Try, ast.Raise, ast.Delete)


def _archivos():
    for carpeta in CARPETAS:
        for archivo in carpeta.rglob("*"):
            if archivo.suffix in EXTENSIONES and not TERCEROS & set(archivo.parts):
                yield archivo


def _comentarios_python(archivo: Path):
    with archivo.open("rb") as f:
        for tok in tokenize.tokenize(f.readline):
            if tok.type == tokenize.COMMENT:
                yield tok.start[0], tok.string.lstrip("#").strip()


def _es_codigo(texto: str) -> bool:
    if not texto or texto.startswith(("noqa", "type:", "pragma", "pylint")):
        return False
    try:
        arbol = ast.parse(texto)
    except SyntaxError:
        return False
    return any(
        isinstance(n, SENTENCIAS) or (isinstance(n, ast.Expr) and isinstance(n.value, ast.Call) and LLAMADA.search(texto))
        for n in arbol.body
    )


def _relativo(archivo: Path) -> str:
    return archivo.relative_to(RAIZ).as_posix()


def test_sin_marcas_de_pendiente_ni_autoria():
    este = Path(__file__).resolve()
    hallazgos = []
    for archivo in _archivos():
        if archivo == este:  # aquí se nombran las marcas para buscarlas
            continue
        for n, linea in enumerate(archivo.read_text(encoding="utf-8").splitlines(), 1):
            if PENDIENTE.search(linea) or AUTORIA.search(linea):
                hallazgos.append(f"{_relativo(archivo)}:{n}: {linea.strip()}")
    assert not hallazgos, "Ver docs/ESTILO_COMENTARIOS.md:\n" + "\n".join(hallazgos)


def test_sin_codigo_python_comentado():
    hallazgos = [
        f"{_relativo(archivo)}:{n}: # {texto}"
        for archivo in _archivos() if archivo.suffix == ".py"
        for n, texto in _comentarios_python(archivo) if _es_codigo(texto)
    ]
    assert not hallazgos, "Código desactivado: borrarlo (git lo guarda).\n" + "\n".join(hallazgos)


def test_sin_archivos_de_respaldo():
    hallazgos = [_relativo(a) for a in _archivos() if RESPALDO.search(a.stem) or RESPALDO.search(a.name)]
    assert not hallazgos, "Archivos de respaldo: borrarlos (git los guarda).\n" + "\n".join(hallazgos)


def test_el_detector_de_pendientes_distingue_el_espanol():
    for marca in ("# TODO revisar", "// FIXME", "{# TODO #}", "TODO: quitar", "HACK(fhanser)"):
        assert PENDIENTE.search(marca), marca
    for frase in ('"""Contrato que cumple TODO módulo', "# Revisar TODO lo que llega"):
        assert not PENDIENTE.search(frase), frase


def test_el_detector_de_autoria_solo_mira_comentarios():
    for firma in ("# Autor: Juan", "// Modificado por Ana el lunes", " * @author fhanser", "{# Creado por Luis #}"):
        assert AUTORIA.search(firma), firma
    for codigo in ("def preparar(evento: str, autor: Usuario | None = None):", 'autor = "nadie"'):
        assert not AUTORIA.search(codigo), codigo


def test_el_detector_reconoce_codigo_y_respeta_las_frases():
    for codigo in ("x = 1", "import os", "return valor", "print(x)", "db.session.commit()", "if a: b()"):
        assert _es_codigo(codigo), codigo
    for frase in ("Sesiones", "Flask-Login", "Logs", "endpoint conciliacion.inicio", "pool_pre_ping: antes de usar",
                  '"== True" y no ".is_(True)": en SQL Server "IS 1" no es válido.', "noqa: E712",
                  "type: ignore[override]", "ya registrado", "OSCL.customer (C000078)", "1 = hash, 2 = cifrado"):
        assert not _es_codigo(frase), frase
