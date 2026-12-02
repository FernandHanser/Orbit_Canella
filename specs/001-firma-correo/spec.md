# 001 · Firma de quien envía en el correo del paquete

Módulo: `expedientes_seguros`. Estado: **spec aprobada** (02/12/2026).

## Qué y por qué

El correo que se envía a Créditos y Cobros con el paquete de la aseguradora sale hoy **sin firma**:
es solo texto. Caja quiere que lleve la firma de la persona que lo envía, como cuando lo arma en
Outlook.

La firma que se usa hoy (`FIRMA PARA CORREOS.png`, de Henry Tecú) es una imagen mal armada:
- más de la mitad es espacio en blanco;
- tiene el rótulo «Móvil:» sin número;
- la dirección está cortada;
- trae grabado el subrayado rojo del corrector ortográfico;
- el logo sale borroso;
- no se puede pulsar ni el correo ni el teléfono.

Por eso la firma nueva **no será una sola imagen**. Los datos irán en texto real y el logo
corporativo (Canella 80 años, con Isuzu, Taller y DFSK) irá como imagen al lado, con el mismo
orden visual de la firma actual.

## Actores

| Actor | Qué hace |
|---|---|
| Quien **opera** el módulo (Caja) | Llena y mantiene **su propia** firma; envía o descarga el correo con ella |
| Quien **administra** el módulo | Carga el logo de la firma (uno para todos) |

## Requisitos (EARS)

- **RF-1** El sistema deberá permitir que cada usuario con nivel Opera o Administra guarde **su
  propia** firma con estos datos, en este orden:
  1. nombre;
  2. puesto;
  3. móvil (opcional);
  4. PBX;
  5. extensión (opcional);
  6. correo;
  7. dirección.
- **RF-2** Cuando un usuario abra su firma por primera vez, el sistema deberá proponer el nombre y
  el correo que ya conoce de su cuenta del hub. El usuario podrá cambiarlos.
- **RF-3** El sistema deberá mostrar, junto al formulario de la firma, una vista previa de cómo
  se verá en el correo.
- **RF-4** Si un dato opcional está vacío, el sistema no deberá mostrar su rótulo en la firma.
  Así se evita el «Móvil:» sin número.
- **RF-5** El sistema deberá permitir que quien administra el módulo cargue el logo de la firma:
  una imagen PNG o JPG de hasta 1 MB, la misma para todos.
- **RF-6** Cuando un usuario envíe el correo de un paquete desde el hub, el sistema deberá
  agregar al final del cuerpo la firma **de ese usuario**, no la de quien armó el paquete.
- **RF-7** Cuando un usuario descargue el borrador `.eml`, el sistema deberá incluir la firma
  **de ese usuario**.
- **RF-8** El correo deberá ir en dos versiones: texto y HTML.
  - La versión HTML lleva el cuerpo con sus saltos de línea y la firma, con el logo incrustado en
    el mensaje (no como adjunto) y el correo y el teléfono como enlaces que se pueden pulsar.
  - La versión de texto lleva el cuerpo y la firma en texto, para los programas de correo que no
    muestran HTML.
- **RF-9** Si el usuario no tiene firma guardada, el sistema deberá enviar el correo sin firma y
  avisarle antes de enviar, con un enlace para crearla. No se bloquea el envío.
- **RF-10** Mientras el envío esté en modo prueba, el sistema deberá incluir la firma igual que
  en producción, para poder revisarla en el correo de prueba.
- **RF-11** La vista previa del correo en el visor y en el detalle del paquete deberá mostrar la
  firma de quien está viendo la pantalla.
- **RF-12** Si no hay logo cargado, el sistema deberá mostrar y enviar la firma solo con el
  texto.

## Casos límite

- Un usuario cambia su firma después de armar un paquete. El correo sale con la firma **vigente
  al enviar**, porque la firma es de quien envía, no del paquete.
- Dos personas: una arma el paquete y otra lo envía. Va la firma de quien lo envía (RF-6).
- Texto en la firma con `<`, `&` o comillas. Debe verse tal cual en el correo, sin romper el HTML
  ni permitir que se inyecte código.
- El logo es muy grande o no es una imagen válida. Se rechaza al cargarlo, con un mensaje claro.
- Quien solo supervisa el módulo no tiene firma propia ni envía correos: no ve la opción.
- Un cuerpo con líneas en blanco o espacios al principio debe conservar su forma en la versión
  HTML.

## Fuera de alcance

- Firmas con varias imágenes o con diseño libre (editor visual).
- Usar la firma que cada persona tiene en Outlook: el hub no tiene acceso a ella.
- Firmas en otros módulos o en los avisos por correo del hub.
- Pasar `envio.py` al enviador del núcleo (pendiente aparte).

## Clarificaciones

- **02/12/2026, decisión del usuario:** la firma es de **cada usuario** y sale la de quien envía.
  No se elige por aseguradora ni por plantilla.
- **02/12/2026, decisión del usuario:** la firma se arma con datos en texto más el logo como
  imagen (opción «b»), no como una sola imagen.
- **02/12/2026, decisión del usuario:** la firma que se necesita ahora es **la que ya se tiene**
  (`FIRMA PARA CORREOS.png`). Eso fija lo siguiente:
  - **Un solo logo**: el de esa firma (Canella 80 años, con Isuzu, Taller y DFSK).
  - **Los datos y su orden son los de esa firma**:
    1. nombre;
    2. puesto;
    3. móvil;
    4. PBX con extensión;
    5. correo;
    6. dirección.
  - **Valores propuestos para todos**: PBX «2223-8000» y dirección «10 avenida 26-70 zona 13,
    colonia Santa Fe». Cada persona los puede cambiar en su firma.
  - **Origen de la imagen del logo**: se recorta de la firma actual. Si después llega el logo
    original en mejor calidad, se reemplaza desde la pantalla de RF-5.
