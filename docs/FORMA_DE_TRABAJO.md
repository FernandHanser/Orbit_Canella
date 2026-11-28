# Forma de trabajo del equipo

ORBIT lo trabajan varias personas a la vez (hoy Fernando Hanser y Ricardo Cruz), cada una con
Claude Code. Esta guía es el acuerdo de cómo se trabaja para no pisarse ni romper lo que ya
funciona. Vale igual para las personas y para Claude Code (`CLAUDE.md` la cita).

## 1. Antes de tocar nada: bajar lo de los demás

Es lo **primero** de cada sesión, antes de crear una rama o editar un archivo:

```bash
git switch dev
git fetch origin
git log --oneline dev..origin/dev     # ¿qué hay en GitHub que yo no tengo?
```

Si sale algo:

1. Revisar qué trae (`git diff --stat dev...origin/dev`). Mirar con más cuidado lo que sale de un
   módulo: `app/core/`, `app/integraciones/`, `migrations/`, `scripts/`, `.env.example`.
2. Traerlo: `git merge origin/dev` (o `git pull`).
3. Correr `python -m pytest`: todo debe pasar antes de seguir.
4. **Migraciones nuevas:** la base de 128.1.200.70 la comparten los equipos de desarrollo y el
   servidor de pruebas, y `actualizar.ps1` **no** aplica migraciones. Ver con
   `flask --app wsgi db current` si faltan y aplicarlas con `flask --app wsgi db upgrade`
   (solo quien sea responsable de la base y con el equipo enterado).

## 2. Ramas

| Rama | Para qué |
|---|---|
| `main` | Producción. Solo lo ya probado en `dev` |
| `dev` | Integración. Cada push se prueba y se **despliega solo** en https://128.1.200.70:8443 |
| `feature/<tema>` | Una por tema, sale de `dev` actualizada (paso 1) |

Ciclo de un cambio:

1. `git switch -c feature/<tema>` desde `dev` ya actualizada.
2. Cambiar código **con su prueba y su documentación en el mismo cambio** (la guía de `docs/` que
   corresponda). Commits en español que digan qué cambia y por qué.
3. `python -m pytest` completo y, si cambia una pantalla, QA (sección 4).
4. Fusionar en `dev` **local**: `git switch dev && git merge --no-ff feature/<tema>`.
5. **Publicar es una decisión aparte.** Un push a `dev` despliega en el servidor de pruebas.
   Antes de subir, repetir el paso 1: si alguien subió algo mientras tanto, se integra y se prueba
   primero. Luego `git push origin dev`.

Claude Code no hace push ni pasa nada a `main` sin que se lo pidan.

## 3. Quién toca qué

- Cada persona trabaja en **su** tema (núcleo o un módulo). Si hace falta tocar algo del otro
  (sobre todo `app/core/`, `base.html`, CSS compartido, migraciones), avisar antes.
- Un módulo no toca a otro ni al núcleo: lo vigila `tests/test_arquitectura.py`
  ([ARQUITECTURA.md](ARQUITECTURA.md)). Así se puede trabajar en el hub sin romper módulos y al revés.
- Cambiar el contrato del núcleo con los módulos (lo que lista `CLAUDE.md`) afecta a todos: solo
  ampliarlo, y con acuerdo del equipo.

### Una sola base para todos

Los equipos de desarrollo (`flask run` en :5000) y el servidor de pruebas (128.1.200.70:8443) usan
**la misma base**. Lo que escribe uno (ejecuciones, usuarios, permisos, datos de los módulos) lo
ven todos al instante. Por eso las tareas programadas que corren en el .70, como la del corte de
caja, alimentan las dos vistas.

No chocan: el candado de «una ejecución a la vez por módulo» vive en la base (índice único de
`HUB_EJECUCIONES`). Si una tarea corre en el .70 y alguien la lanza desde su equipo, el hub la
rechaza con «ya tiene una ejecución en curso». Lo que sí hay que saber:

1. **Los logs no se comparten.** Cada equipo escribe los suyos en su carpeta `logs\`. El detalle
   de una ejecución hecha en el .70 muestra, en un equipo local, el estado y el error, pero no sus
   eventos: esos están en `C:\ORBIT\logs` del servidor (y en su pantalla de Logs).
2. **Las tareas con efectos externos corren solo en el .70.** Una tarea lanzada desde un equipo
   local usa el `.env` y los permisos de ese equipo: lee el buzón y escribe en las carpetas
   con otra configuración. En local se mira; no se ejecutan tareas de módulos que muevan correos
   o archivos reales.
3. **Código y base deben ir a la par.** Si una migración se aplica antes de que el otro tenga el
   código (o al revés), el que va atrás puede fallar con «Invalid column». Por eso el paso 1
   avisa de migraciones nuevas, y se aplican cuando todos ya bajaron el código.

## 4. Skills de Claude Code del proyecto

Viven en `.claude/skills/` y se versionan, así que todos tienen los mismos. Se usan pidiéndolo
con palabras normales («haz QA de…», «despliega…»).

| Skill | Para qué |
|---|---|
| `qa-orbit` | QA antes de subir a `dev` o pasar a `main`: pytest, reglas del hub y Playwright en un navegador real (servidor de QA en el puerto 5057, sin la base real). Ver [PRUEBAS.md](PRUEBAS.md) |
| `caddy-deploy` | Servidor de pruebas 128.1.200.70: Caddy compartido, servicios, GitHub Actions y la consola `cccaddy`. Ver [DESPLIEGUE.md](DESPLIEGUE.md) |
| `graphify` | Consultar el grafo del código en `graphify-out/`. **No** está en el repo: se instala una vez por equipo con `pip install graphifyy` y `graphify install --platform claude` |

Además, cada persona del equipo tiene instalados (en su cuenta de Claude, no en el repo) los
skills de diseño y código con que se hicieron las auditorías del hub. Se usan igual:

| Skill | Para qué |
|---|---|
| `hns-diseno-krug-atomico` | Diseñar o revisar pantallas con «No me hagas pensar» (Krug) y Diseño Atómico ([INTERFAZ.md](INTERFAZ.md)) |
| `hns-ui-ux-pro-max` | Detalle visual: color, tipografía, accesibilidad, diseño en celular |
| `hns-ingeniero-senior-pragmatico` | Entender, auditar o corregir código con el cambio mínimo seguro |

Tras cambiar código, regenerar el grafo: `python -m graphify update .` (y versionar
`graphify-out/`).

## 5. Lo que no se hace

- No conectar a las bases reales (AUTOMATE_CANELLA, STOD, SAP) ni aplicar migraciones allí sin
  que el responsable lo pida.
- No versionar `.env`, `instance/`, `contexto/` ni `logs/` (secretos y datos personales).
- No cambiar una prueba para que pase: si falla, se corrige el código o el diseño.

## 6. Cómo trabaja Claude Code en este repo

- Todo en español: código, comentarios, documentación, commits y respuestas.
- Explica en lenguaje simple qué cambió y por qué; los términos técnicos, la primera vez que salen.
- Cuando alguien debe correr algo: dice **dónde** (terminal de VS Code, Git Bash, servidor) y da
  el comando exacto listo para pegar. En el servidor, **un comando a la vez**.
- Los diseños o principios que le pasan los valida contra el código real antes de implementarlos.
- Revisa las pantallas en el navegador (escritorio y celular) antes de darlas por terminadas, y
  dice si usó el servidor de QA (usuarios de prueba) o el real.
