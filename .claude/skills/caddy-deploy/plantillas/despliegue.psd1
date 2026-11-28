# Despliegue de este proyecto en el servidor de pruebas 128.1.200.70 (skill caddy-deploy).
# Lo leen scripts\instalar_pruebas.ps1 y scripts\actualizar.ps1, que son iguales en todos los
# proyectos. Aquí va solo lo propio del proyecto. Ningún secreto: este archivo se versiona.
@{
    # Nombre del servicio de Windows, de la regla del firewall y del sitio en Caddy (sin espacios)
    Nombre        = 'PROYECTO'
    Repositorio   = 'git@github.com:FernandHanser/PROYECTO.git'
    Rama          = 'dev'
    Carpeta       = 'C:\PROYECTO'

    # Preferidos. Si están ocupados, instalar_pruebas.ps1 toma el siguiente libre y lo anota en el
    # sitio de Caddy; no hace falta elegirlos a mano. El interno solo escucha en 127.0.0.1; el
    # público es el que usan los navegadores (https://128.1.200.70:<público>).
    PuertoInterno = 8000
    PuertoPublico = 8443

    # Versión mínima de Python; el instalador busca la más nueva que cumpla, no la del PATH
    PythonMinimo  = '3.11'

    # Argumentos para el python del .venv que arrancan el servidor (Waitress, nunca el de desarrollo).
    # {puerto} se cambia por el puerto interno elegido, si el proyecto no lo lee del .env.
    Arranque      = 'serve.py'
    # Ruta que responde 200 sin sesión
    Salud         = '/salud'
    # requirements a instalar (sin los de desarrollo)
    Requisitos    = @('requirements.txt')
    # Argumentos para el python del .venv que aplican migraciones; @() si no hay
    Migraciones   = @()
    RequiereOdbc  = $false

    # .env: el del equipo de desarrollo, con estos valores cambiados para el servidor
    EnvObligatorias = @('DATABASE_URL')   # deben tener valor y no apuntar a LocalDB
    EnvSecreto      = 'SECRET_KEY'        # se genera si está vacío; '' si el proyecto no tiene
    EnvPuerto       = 'PORT'              # variable donde el script pone el puerto interno elegido
    Env = @{
        HOST = '127.0.0.1'
    }
}
