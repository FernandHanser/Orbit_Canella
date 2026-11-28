# Avisos por correo (usuarios y permisos)

Cada vez que cambia lo que una persona puede hacer en ORBIT, le llega un correo con el tema de
ORBIT. Así nadie se entera «de casualidad» de que ya tiene (o ya no tiene) un módulo.

## Cuándo y a quién

| Evento | Asunto | Cuándo |
|---|---|---|
| `registrado` | Ya tienes acceso a ORBIT Canella | Un administrador la registra en **Usuarios y permisos** |
| `primer_ingreso` | Bienvenido a ORBIT Canella | Entra por primera vez sin estar registrada (queda como Operador y sin módulos) |
| `accesos` | Cambiaron tus accesos en ORBIT Canella | Se le asigna o quita un módulo, cambia su nivel, su rol, o se habilita de nuevo |
| `deshabilitado` | Se deshabilitó tu acceso a ORBIT Canella | Se deshabilita en el hub |

- **Para:** la persona afectada, a su correo de **STOD** (`aspnet_Membership.Email`, que el hub
  guarda en `HUB_USUARIOS.email` al registrarla y en cada inicio de sesión).
- **Copia:** todos los **Administradores del hub y superadministradores** activos con correo.
- **Un solo correo por cada «Guardar»**, con todo lo que cambió, no uno por módulo.
- Cambiar solo el nombre no avisa.
- Si la persona **no tiene correo en STOD**, el aviso va solo a los administradores, lo dice en
  el correo y en pantalla («no tiene correo en STOD»).

## Cómo funciona

```
Guardar ─▶ cambio + aviso en HUB_NOTIFICACIONES (misma transacción) ─▶ commit
                                                                         │
                                       envío en segundo plano ◀──────────┘
                                         │ sale → «enviada»
                                         └ falla → «pendiente» ─▶ flask notificaciones reintentar
```

- **Atomicidad** ([ARQUITECTURA.md](ARQUITECTURA.md#atomicidad)): el aviso se guarda en la misma
  transacción que el cambio (nunca un cambio sin aviso ni un aviso sin cambio) y el correo sale
  **después** de confirmarla. Si el correo falla, el cambio queda guardado.
- **Segundo plano:** con el servidor de correo caído, los reintentos pueden tardar más de un
  minuto; por eso «Guardar» y el inicio de sesión no esperan al correo.
- **Bandeja `HUB_NOTIFICACIONES`:** estado (`pendiente`, `enviada`, `fallida` tras 5 intentos,
  `omitida` con el envío apagado), intentos, error, quién hizo el cambio y el correo tal como
  salió. Es también el **historial en la base** de quién cambió qué, visible desde cualquier
  equipo (los logs son de cada equipo).
- **Envío:** contrato `Enviador` en `app/core/correo.py`; implementación SMTP en
  `app/integraciones/smtp.py` (STARTTLS, autenticación, reintentos ante 421 o tiempo agotado,
  errores en español). Es el mismo mecanismo de Expedientes y CODA Reports.

## Pantalla «Avisos por correo» (Administración)

El historial de la bandeja, para administradores:

- **Lista** con fecha, persona, aviso, para y copia, estado (*Enviado*, *Pendiente*, *No salió*,
  *No se envió* con el envío apagado) y quién hizo el cambio. Filtros por correo, tipo de aviso y
  estado. Desde la ficha de una persona, **Ver sus avisos** abre la lista solo con los suyos.
- **Detalle:** destinatarios, intentos, el error si no salió, el texto del correo y **Ver el
  correo** tal como salió. Si quedó pendiente o no salió, **Reintentar ahora** lo envía en ese
  momento y dice el resultado.

## Plantilla

`app/templates/correo/aviso.html` (y `aviso.txt`, la versión de texto plano). Reglas de correo,
no de página: tablas y estilos en cada etiqueta (Outlook ignora casi todo el CSS), ancho máximo
600 px, logo **incrustado** en el correo (Outlook bloquea las imágenes externas) y un color sólido
detrás del degradado de marca (Outlook de escritorio no dibuja degradados).

- **Vista previa** (administradores): `/admin/notificaciones/vista-previa?evento=accesos`
  (`registrado`, `primer_ingreso`, `deshabilitado`), con datos de muestra.
- **Probar el envío real:** `flask --app wsgi notificaciones probar tu.correo@canella.com.gt`.

## Configuración (`.env`)

| Variable | Valor |
|---|---|
| `CORREO_SMTP_SERVIDOR` | `128.1.200.106` (Exchange de Canella) |
| `CORREO_SMTP_PUERTO` / `CORREO_SMTP_TLS` | `587` / `1` |
| `CORREO_SMTP_USUARIO` / `CORREO_SMTP_CONTRASENA` | La cuenta del buzón de automatizaciones (la misma de Corte de caja y Expedientes). Vacías = relay sin autenticar |
| `CORREO_REMITENTE` | `ORBIT Canella <automatizacionescaja@canella.com.gt>` |
| `NOTIFICACIONES_MODO` | `apagado` (por defecto: no sale nada, queda en la bandeja como `omitida`) · `real` · `redirigir` |
| `NOTIFICACIONES_REDIRIGIR_A` | Con `redirigir`, todo llega aquí y el asunto dice a quién iba («[Para: … · CC: …]») |
| `HUB_URL_PUBLICA` | El botón «Entrar a ORBIT»: hoy `https://128.1.200.70:8443` |

En el **servidor de pruebas** estos valores llegan solos: están en `Env` de
`scripts/despliegue.psd1` y `actualizar.ps1` los aplica en cada despliegue
([DESPLIEGUE.md](DESPLIEGUE.md)). La cuenta del buzón no se copia: se referencia con
`${EXPEDIENTES_SMTP_…}`, que el `.env` del servidor ya tiene.

Las pruebas automáticas usan un enviador simulado: nunca sale nada a la red.

## Tarea programada

Para reenviar lo que quedó pendiente (por ejemplo, cada 15 minutos en el Programador de tareas
del servidor):

```
flask --app wsgi notificaciones reintentar
```

Sale con código 1 si algo siguió sin salir.

Pruebas: `tests/test_notificaciones.py`.
