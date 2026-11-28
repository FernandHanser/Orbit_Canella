---
name: caddy-deploy
description: Publica un proyecto web (Python/Flask u otro con servidor HTTP propio) en el servidor de pruebas de Canella 128.1.200.70, detrás del Caddy compartido con HTTPS, como servicio de Windows, con despliegue continuo por GitHub Actions (runner en el servidor) y scripts de instalación y actualización. Usar cuando el usuario pida montar, desplegar, publicar o subir un proyecto «al servidor de pruebas», «con Caddy», «en el .70», «para que otros lo prueben en la red», o actualizar los scripts de despliegue de un proyecto que ya lo usa. También para administrar ese servidor (servicios, logs, Caddy) o la consola `cccaddy`.
---

# caddy-deploy: proyectos en el servidor de pruebas 128.1.200.70

Un solo servidor de pruebas y **un solo Caddy compartido** para todos los proyectos. Cada
proyecto es un servicio de Windows que escucha solo en `127.0.0.1:<interno>`; Caddy le pone HTTPS
en `https://128.1.200.70:<público>`. El usuario no se conecta a nada a mano: copia tres archivos y
corre un script.

```
Navegador ──HTTPS <público>──▶ Caddy (C:\Caddy, servicio "Caddy") ──HTTP 127.0.0.1:<interno>──▶ servicio del proyecto
```

## El servidor

| Dato | Valor |
|---|---|
| Nombre / IP | `srv-desait5` / `128.1.200.70` (también tiene SQL Server con `AUTOMATE_CANELLA`) |
| Dominio | `consultoria.local` (NetBIOS `CONSULTORIA`) |
| Cuenta admin | `itcanella@consultoria.local`. La pone el usuario; Claude nunca la escribe |
| Ya instalado | Caddy y NSSM en `C:\Caddy`, Git for Windows, ODBC Driver, PowerShell Remoting abierto |
| Python | El del PATH es **3.10**; hay un 3.13 en `C:\Users\infofhanser\AppData\Local\Programs\Python\nuget-3.13.5\tools` (perfil de usuario: frágil). El instalador lo encuentra solo |

## Proyectos instalados

| Proyecto | Repositorio | Carpeta | Puertos (público → interno) | Runner | Desde |
|---|---|---|---|---|---|
| ORBIT Canella | FernandHanser/Orbit_Canella | `C:\ORBIT` | 8443 → 8000 | `srv70-orbit` | 24/11/2026 |

**Puertos y Python se eligen solos.** Los puertos de `despliegue.psd1` (8000 interno, 8443 público) son
preferidos: si están ocupados por cualquier programa, o los tiene otro proyecto en Caddy, el
instalador toma el siguiente libre. En una segunda corrida repite los que ya tenía. Los anota en
`C:\Caddy\sitios\<proyecto>.caddy`, que es de donde los lee `actualizar.ps1`, y la URL final
la imprime al terminar. Nunca usa el 80, el 443 ni el 2019 (administración de Caddy). De Python
usa el más nuevo que cumpla `PythonMinimo` (lanzador `py`, PATH y carpetas habituales), no el
primero del PATH, que en el .70 es 3.10. Si el `.venv` tiene un Python viejo, lo rehace.

## Lo que hay en el servidor

```
C:\Caddy\
  caddy.exe  nssm.exe          los descarga el primer proyecto que se instala
  Caddyfile                    global: sin redirección en el 80, sin tocar la confianza de Windows,
                               certificados en datos\, e import de sitios\*.caddy
  sitios\<proyecto>.caddy      uno por proyecto (lo escribe su instalar_pruebas.ps1)
  datos\pki\authorities\local\root.crt   raíz para quitar el aviso del navegador en un equipo
  logs\caddy.log
C:\<PROYECTO>\                 clon de la rama, .venv, .env, logs\servicio.log
```

Agregar un proyecto hace `caddy reload`: los demás siguen funcionando.

## Plantillas (en `plantillas/` junto a este archivo)

| Archivo | En el proyecto | Se edita |
|---|---|---|
| `instalar_pruebas.ps1` | `scripts/instalar_pruebas.ps1` | **No**: igual en todos los proyectos |
| `actualizar.ps1` | `scripts/actualizar.ps1` | **No**: igual en todos los proyectos |
| `despliegue.psd1` | `scripts/despliegue.psd1` | **Sí**: lo propio del proyecto, sin secretos |
| `despliegue-pruebas.yml` | `.github/workflows/despliegue-pruebas.yml` | **Sí**: `PROYECTO` → etiqueta (`<id>-pruebas`) y carpeta; la versión de Python; el archivo de dependencias de pruebas (`requirements-dev.txt` u otro) y el comando de pruebas |
| `test_scripts.py` | `tests/test_scripts.py` | Solo si el proyecto no usa pytest, no tiene `.env` o no usa `EnvPuerto = 'PORT'` |
| `../preparar_carpeta.ps1` | (no se copia) | No: lo corre Claude para armar la carpeta del escritorio |

Si cambias una plantilla, cópiala también a todos los proyectos de «Proyectos instalados».

## Despliegue continuo (GitHub Actions + runner en el servidor)

```
git push dev ──▶ Actions: 1. pruebas (windows-latest de GitHub)
                          2. si pasan ─▶ runner del proyecto en el .70 ─▶ actualizar.ps1 -Commit <sha>
```

- **Un runner por proyecto**: en una cuenta personal de GitHub, un runner sirve a un solo
  repositorio. Va en `C:\actions-runner\<id>`, con nombre `srv70-<id>` y etiqueta
  `<id>-pruebas` (`<id>` = `Nombre` del psd1 en minúsculas). El workflow apunta a esa etiqueta.
- **Corre como `LocalSystem`** para poder detener y arrancar el servicio. Por eso git necesita
  `safe.directory` (la carpeta es de otro usuario). Sale a GitHub por HTTPS: no abre puertos.
- **Riesgo**: quien pueda hacer push al repositorio ejecuta código en el servidor. Solo con
  repositorios privados y pocos colaboradores.
- `actualizar.ps1` corre los programas con `Invoke-Programa`: sin consola, PowerShell 5.1 puede
  tomar como errores los avisos que git, pip y alembic escriben en stderr.
- **Minutos**: el job de pruebas usa minutos de GitHub (Windows cuenta doble). El job del
  servidor no consume.

**Instalar el runner** (el usuario, una vez, PowerShell como administrador en el servidor):

1. GitHub → repositorio → *Settings → Actions → Runners → New self-hosted runner → Windows*.
   La página trae los comandos con un token que vale una hora.
2. Los comandos de **Download**, en `C:\actions-runner\<id>` en lugar de `C:\actions-runner`.
3. El `config.cmd` de **Configure**, agregando al final:
   `--name srv70-<id> --labels <id>-pruebas --runasservice --unattended`
4. Pasar el servicio a LocalSystem y confiar en la carpeta:

   ```powershell
   $s = (Get-Service "actions.runner.*<id>*").Name; sc.exe config $s obj= LocalSystem; Restart-Service $s
   git config --system --add safe.directory C:/<PROYECTO>
   ```

5. *Settings → Actions → Runners*: `srv70-<id>` en **Idle**. Primera prueba: *Actions → Run workflow*.

Darle los pasos **de uno en uno** y esperar su salida antes del siguiente.

## Cómo aplicarlo a un proyecto

1. **Leer el proyecto** (CLAUDE.md, README, cómo arranca) y comprobar que esté listo para un proxy:
   - **Servidor de producción**, no el de desarrollo de Flask. En Python, Waitress con un
     `serve.py` que lea `HOST`/`PORT` del entorno (ver abajo). El arranque va en `Arranque`.
   - **Escucha en 127.0.0.1**, en el puerto `PORT` del `.env`.
   - **Confía en las cabeceras del proxy solo desde 127.0.0.1**: `X-Forwarded-For` (IP real, si
     hay bloqueo de login por IP) y `X-Forwarded-Proto: https` (URLs y cookies). Caddy las manda;
     verificado.
   - **Ruta de salud** que responda 200 sin sesión (p. ej. `/salud`). Si no existe, agregarla con
     su prueba. Va en `Salud`.
   - **Cookie de sesión `Secure`** cuando corre detrás de HTTPS.
   Si falta algo, se agrega con prueba y se documenta, según las reglas del repositorio.
2. **Anotar el proyecto** en «Proyectos instalados», arriba. Puertos y Python no se eligen a mano.
3. **Copiar las plantillas**: los tres de PowerShell a `scripts/`, el workflow a
   `.github/workflows/` y la prueba a `tests/` (ver la tabla de plantillas). Llenar `despliegue.psd1`: `Nombre` sin espacios (es el
   servicio y el sitio), `Carpeta` sin espacios, `Requisitos` = todos los `requirements*.txt`
   menos los de desarrollo, `Migraciones` (`@()` si no hay), `RequiereOdbc` si usa SQL Server,
   `PythonMinimo` (el que pida el proyecto), `Env` = lo que cambia del `.env` del equipo al
   servidor, con `HOST = '127.0.0.1'` y **sin** el puerto: lo pone el script en la variable
   `EnvPuerto` (o en `{puerto}` dentro de `Arranque`). Apagar efectos reales en pruebas
   (correos, carpetas, SAP) con las variables del propio proyecto. `actualizar.ps1` vuelve a
   aplicar `Env` en **cada** despliegue: lo nuevo sin secretos llega solo al servidor. **Nunca un
   secreto en `Env`** (el psd1 se versiona): se referencia con `${VARIABLE}` a lo que ya está en
   el `.env` del servidor.
4. **Codificación**: los `.ps1` y `.psd1` van en **UTF-8 con BOM**; sin él, PowerShell 5.1 rompe
   los acentos. En Git Bash, los heredocs se comen las barras invertidas: escribir con la
   herramienta Write o con Python, y agregar el BOM con Python.
5. **Validar antes de entregar** (todo en el equipo, nunca en el servidor):
   - analizador de PowerShell sin errores en los tres archivos e `Import-PowerShellDataFile` del
     `.psd1`;
   - `caddy validate` del Caddyfile y del sitio que genera el script: descargar `caddy.exe` (la
     versión de `$VersionCaddy`) al scratchpad, en una carpeta propia;
   - las pruebas del proyecto, con `tests/test_scripts.py` incluido (revisa también el workflow).
6. **Documentar** en la guía de despliegue del proyecto una sección corta: los tres archivos a
   copiar, el comando, la llave de GitHub, la URL, el despliegue con Actions y su runner, y los
   cuidados propios (base compartida, carpetas de red, tareas programadas). Modelo: `docs/DESPLIEGUE.md` de Orbit_Canella, sección
   «Ambiente de pruebas».
7. **Commit en `dev` y push.** El push es **obligatorio antes de instalar**: el servidor clona
   de GitHub, y sin él queda una versión sin los scripts. Pedir la confirmación del usuario
   para el push si no la dio.
8. **Armar la carpeta para el servidor en el escritorio**, siempre, al terminar:

   ```powershell
   powershell -NoProfile -File "$HOME\.claude\skills\caddy-deploy\preparar_carpeta.ps1" -Proyecto "<ruta del repo>"
   ```

   Deja `<Escritorio>\<Nombre>_al_servidor\` con `instalar_pruebas.ps1`, `despliegue.psd1`, el
   `.env` (copiado sin leerlo) y un `LEEME.txt` con los pasos del proyecto. También avisa si hay
   commits sin subir; en ese caso, recordar el push. Se puede volver a correr: reemplaza la
   carpeta.
9. **Entregar al usuario los pasos exactos** (los mismos del `LEEME.txt`):
   1. Llevar la carpeta del escritorio al servidor.
   2. PowerShell **como administrador** en esa carpeta:
      `powershell -ExecutionPolicy Bypass -File .\instalar_pruebas.ps1`
   3. Pegar la llave que muestra en GitHub → *Settings → Deploy keys*, **sin** *write access*.
      Es una por repositorio: GitHub no acepta la misma en dos.
   4. Entrar a la URL que imprime al final (`https://128.1.200.70:<público>`).
   5. Instalar el runner (sección «Despliegue continuo»).
   Después, cada cambio es solo `git push origin dev`: Actions prueba y despliega. A mano sigue
   sirviendo `cd C:\<PROYECTO>; .\scripts\actualizar.ps1`. El proyecto aparece solo en
   `cccaddy`.
10. **Anotar en «Proyectos instalados»** los puertos que imprimió el instalador y el runner.

## Consola `cccaddy` (Git Bash, en el equipo del usuario)

Administra el servidor de pruebas sin escritorio remoto, con la misma estética que su comando `cc`.
Vive en `consola/` (`cccaddy.sh` se carga desde `~/.bashrc`; `cccaddy_remoto.ps1` hace el trabajo).

- Una fila por servicio: Caddy, la app de cada sitio de `C:\Caddy\sitios` y su runner, con estado,
  puertos, `/salud`, commit y edad. Los proyectos nuevos aparecen solos.
- Teclas: `i` iniciar, `d` detener, `r` reiniciar (con confirmación), `Enter`/`l` log, `c` recargar
  Caddy, `u` abrir el sitio, `g` GitHub Actions, `F5`/espacio refrescar, `Esc` salir.
- Usa PowerShell Remoting a `srv-desait5` con la cuenta admin que pide al abrir (por omisión
  `itcanella@consultoria.local`); la clave queda en memoria de esa terminal. `cccaddy -n` la olvida.
- Del lado del servidor solo acepta servicios conocidos; no ejecuta comandos libres.
- Probar la pantalla sin conectarse: `CCSRV_SIMULADO=1 cccaddy`.

## `serve.py` mínimo con Waitress (si el proyecto no tiene)

```python
import os

def opciones_servidor(entorno=os.environ) -> dict:
    opciones = {"host": entorno.get("HOST") or "127.0.0.1",
                "port": int(entorno.get("PORT") or "8000"),
                "threads": int(entorno.get("HILOS") or "8")}
    proxy = (entorno.get("PROXY_CONFIABLE") or "").strip()
    if proxy:
        opciones.update(trusted_proxy=proxy, trusted_proxy_count=1,
                        trusted_proxy_headers={"x-forwarded-for", "x-forwarded-proto"},
                        clear_untrusted_proxy_headers=True)  # nadie falsea su IP
    return opciones

if __name__ == "__main__":
    from waitress import serve
    from app import create_app   # ajustar a la fábrica del proyecto; debe cargar el .env
    serve(create_app(), **opciones_servidor())
```

Con `PROXY_CONFIABLE = '127.0.0.1'` en `Env`. Prueba de ejemplo: `tests/test_servidor.py` de
Orbit_Canella.

## Reglas

- **No conectarse al servidor ni a sus bases**: Claude prepara y valida en el equipo; el usuario
  corre los scripts. Si algo falla, pedir el mensaje en rojo y corregir la causa.
- **La carpeta del escritorio lleva el `.env`** (con contraseñas): recordar al usuario borrarla del
  escritorio y del servidor después de instalar.
- **El `.env` nunca se versiona.** El script lo toma junto a sí mismo y lo deja legible solo para
  Administradores y SYSTEM.
- Si el proyecto usa **la misma base que el equipo de desarrollo**, avisar: lo que se haga en
  pruebas se ve en local, y `actualizar.ps1` aplica allí las migraciones de `dev`.
- Los servicios corren como `LocalSystem`, que **no lee carpetas de red**. Para eso:
  `C:\Caddy\nssm.exe set <Nombre> ObjectName "CONSULTORIA\<usuario>" "<contraseña>"`, más
  `icacls <Carpeta>\.env /grant "CONSULTORIA\<usuario>:R"` y `Restart-Service <Nombre>`.
  La contraseña la escribe el usuario en el servidor; Claude nunca.
- Si el servidor sale a internet por proxy: `-Proxy http://128.1.200.140:8080` (para descargas y
  pip; el SSH a GitHub no pasa por ahí).

## Problemas comunes

| Síntoma | Causa probable |
|---|---|
| El job «Desplegar» se queda en *Queued* | Runner apagado o sin la etiqueta `<id>-pruebas`: *Settings → Actions → Runners* |
| «dubious ownership» / «No se pudo leer la rama» en Actions | Falta `git config --system --add safe.directory C:/<PROYECTO>` |
| «No hay puerto libre entre …» | Cien puertos seguidos ocupados: cambiar los preferidos en `despliegue.psd1` |
| «No hay Python 3.11 o más nuevo» | Instalar Python 3.13 de python.org para todos los usuarios |
| pip: «Requires-Python >=3.11» | `.venv` hecho con un Python viejo: volver a correr el instalador (lo rehace) |
| Aviso «No se pudo comprobar https://…» al final | Desde el propio servidor a veces no llega a su IP: probar desde otro equipo |
| No pasa de la llave de GitHub | La llave se pegó en otro repositorio, o el servidor no llega a github.com por el 22 |
| No responde `http://127.0.0.1:<interno>` | El servicio no arranca: `<Carpeta>\logs\servicio.log` (`.env`, base de datos) |
| Responde el interno pero no el HTTPS | `C:\Caddy\logs\caddy.log`; probar `C:\Caddy\caddy.exe validate --config C:\Caddy\Caddyfile` |
| El login entra y vuelve a pedir usuario | Se abrió por `http://`, o la app no confía en `X-Forwarded-Proto` |
| Todos los intentos fallidos con IP `127.0.0.1` | La app no confía en `X-Forwarded-For` de 127.0.0.1 |
| `cccaddy`: «Acceso denegado» | La cuenta no es admin del servidor; usar `itcanella@consultoria.local` (`cccaddy -n` para volver a pedirla) |
| `Get-Credential` no deja escribir | Su ventana queda detrás de las demás; por eso `cccaddy` pide usuario y clave en la terminal |
