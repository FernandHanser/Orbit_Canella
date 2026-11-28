<#
.SYNOPSIS
    Parte remota de la consola cccaddy: consulta y controla los servicios del servidor de pruebas.

.DESCRIPTION
    La llama cccaddy.sh (Git Bash). Corre en el equipo del usuario y ejecuta en el servidor, por
    PowerShell Remoting, solo acciones fijas sobre servicios conocidos: Caddy, el de cada sitio en
    C:\Caddy\sitios y los runners de GitHub Actions. No acepta comandos libres.

    Credenciales: variables de entorno CCSRV_USUARIO y CCSRV_CLAVE, que pone cccaddy.sh para este
    proceso y nada más. La clave se borra del entorno apenas se lee.

    Salida: una línea por dato, campos separados por |. Si algo falla: "ERROR|<tipo>|<mensaje>"
    y código de salida 1 (tipo "acceso" cuando el usuario o la clave no sirven).

    -Servidor local corre lo mismo en este equipo, sin remoting (para probar con -Raiz).
#>
param(
    [ValidateSet("estado", "iniciar", "detener", "reiniciar", "log", "recargar")]
    [string]$Accion = "estado",
    [string]$Servicio = "",
    [string]$Servidor = "srv-desait5",
    [string]$Raiz = "C:\Caddy",
    [int]$Lineas = 80
)

$ErrorActionPreference = "Stop"
[Console]::OutputEncoding = [Text.UTF8Encoding]::new($false)

# ---------------------------------------------------------------- lo que corre en el servidor
$remoto = {
    param($Accion, $Servicio, $Raiz, $Lineas)
    $ErrorActionPreference = "Stop"

    function Get-Sitios {
        foreach ($f in Get-ChildItem (Join-Path $Raiz "sitios") -Filter *.caddy -ErrorAction SilentlyContinue) {
            $t = Get-Content $f.FullName -Raw
            $publico = if ($t -match ':(\d+)\s*\{') { $Matches[1] } else { "" }
            $interno = if ($t -match 'reverse_proxy 127\.0\.0\.1:(\d+)') { $Matches[1] } else { "" }
            [pscustomobject]@{ Id = $f.BaseName; Publico = $publico; Interno = $interno }
        }
    }
    function Get-Carpeta([string]$servicio) {
        # NSSM guarda la carpeta de trabajo del servicio en el registro
        (Get-ItemProperty "HKLM:\SYSTEM\CurrentControlSet\Services\$servicio\Parameters" -ErrorAction SilentlyContinue).AppDirectory
    }
    function Get-Runner([string]$id) {
        Get-Service "actions.runner.*.srv70-$id" -ErrorAction SilentlyContinue | Select-Object -First 1
    }
    # Solo servicios conocidos: Caddy, el de un sitio o un runner de un sitio.
    function Assert-Permitido([string]$nombre) {
        if ($nombre -eq "Caddy") { return }
        $ids = @(Get-Sitios | ForEach-Object { $_.Id })
        if ($ids -contains $nombre.ToLower()) { return }
        foreach ($id in $ids) { if ($nombre -like "actions.runner.*.srv70-$id") { return } }
        throw "Servicio no permitido: $nombre"
    }

    switch ($Accion) {
        "estado" {
            $caddy = Get-Service Caddy -ErrorAction SilentlyContinue
            $version = ""
            $exe = Join-Path $Raiz "caddy.exe"
            if (Test-Path $exe) { $version = ((& $exe version) -split ' ')[0] }
            "CADDY|Caddy|$(if ($caddy) { $caddy.Status } else { 'NoExiste' })|$(if ($caddy) { $caddy.StartType } else { '' })|$version"
            foreach ($s in Get-Sitios) {
                $svc = Get-Service $s.Id -ErrorAction SilentlyContinue
                $estado = if ($svc) { $svc.Status } else { "NoExiste" }
                $nombre = if ($svc) { $svc.Name } else { $s.Id }
                $salud = "-"; $commit = "-"; $epoch = "0"
                $dir = if ($svc) { Get-Carpeta $svc.Name } else { $null }
                $rutaSalud = "/salud"
                if ($dir -and (Test-Path (Join-Path $dir "scripts\despliegue.psd1"))) {
                    $p = Import-PowerShellDataFile (Join-Path $dir "scripts\despliegue.psd1")
                    if ($p.Salud) { $rutaSalud = $p.Salud }
                }
                if ($estado -eq "Running" -and $s.Interno) {
                    try { $salud = (Invoke-WebRequest "http://127.0.0.1:$($s.Interno)$rutaSalud" -UseBasicParsing -TimeoutSec 3).StatusCode }
                    catch { $salud = if ($_.Exception.Response) { [int]$_.Exception.Response.StatusCode } else { "sin respuesta" } }
                }
                $origen = ""
                if ($dir -and (Test-Path (Join-Path $dir ".git"))) {
                    $anterior = $ErrorActionPreference; $ErrorActionPreference = "Continue"
                    $info = & git -C $dir log -1 --format="%h|%ct" 2>$null
                    if ($LASTEXITCODE -eq 0 -and $info) { $commit, $epoch = $info -split '\|' }
                    $origen = & git -C $dir remote get-url origin 2>$null
                    $ErrorActionPreference = $anterior
                }
                "SITIO|$nombre|$estado|$($s.Publico)|$($s.Interno)|$salud|$commit|$epoch|$dir|$origen"
                $runner = Get-Runner $s.Id
                if ($runner) { "RUNNER|$($runner.Name)|$($runner.Status)|$($s.Id)" }
            }
        }
        { $_ -in "iniciar", "detener", "reiniciar" } {
            Assert-Permitido $Servicio
            switch ($Accion) {
                "iniciar"   { Start-Service $Servicio }
                "detener"   { Stop-Service $Servicio -Force }
                "reiniciar" { Restart-Service $Servicio -Force }
            }
            "OK|$Servicio|$((Get-Service $Servicio).Status)"
        }
        "log" {
            Assert-Permitido $Servicio
            if ($Servicio -eq "Caddy") {
                $archivo = Join-Path $Raiz "logs\caddy.log"
            } elseif ($Servicio -like "actions.runner.*") {
                $id = $Servicio -replace '^.*\.srv70-', ''
                $archivo = Get-ChildItem "C:\actions-runner\$id\_diag\Worker_*.log", "C:\actions-runner\$id\_diag\Runner_*.log" -ErrorAction SilentlyContinue |
                    Sort-Object LastWriteTime -Descending | Select-Object -First 1 -ExpandProperty FullName
            } else {
                $archivo = Join-Path (Get-Carpeta $Servicio) "logs\servicio.log"
            }
            if (-not $archivo -or -not (Test-Path $archivo)) { "LOG|(sin log: $archivo)"; return }
            "ARCHIVO|$archivo"
            Get-Content $archivo -Tail $Lineas | ForEach-Object { "LOG|$_" }
        }
        "recargar" {
            $exe = Join-Path $Raiz "caddy.exe"; $conf = Join-Path $Raiz "Caddyfile"
            $anterior = $ErrorActionPreference; $ErrorActionPreference = "Continue"
            $salida = & $exe validate --config $conf --adapter caddyfile 2>&1 | Select-Object -Last 1
            if ($LASTEXITCODE -ne 0) { $ErrorActionPreference = $anterior; throw "Configuración inválida: $salida" }
            & $exe reload --config $conf --adapter caddyfile 2>&1 | Out-Null
            $codigo = $LASTEXITCODE; $ErrorActionPreference = $anterior
            if ($codigo -ne 0) { throw "caddy reload falló (código $codigo). ¿Está corriendo el servicio Caddy?" }
            "OK|Caddy|recargado"
        }
    }
}

# ---------------------------------------------------------------- simulación (para probar la pantalla)
if ($env:CCSRV_SIMULADO) {
    $ahora = [DateTimeOffset]::UtcNow.ToUnixTimeSeconds()
    switch ($Accion) {
        "estado" {
            "CADDY|Caddy|Running|Automatic|v2.10.0"
            "SITIO|ORBIT|Running|8443|8000|200|479c8f7|$($ahora - 1500)|C:\ORBIT|git@github.com:FernandHanser/Orbit_Canella.git"
            "RUNNER|actions.runner.FernandHanser-Orbit_Canella.srv70-orbit|Running|orbit"
            "SITIO|TABLERO|Stopped|8444|8001|-|a1b2c3d|$($ahora - 400000)|C:\TABLERO|"
        }
        "log" { "ARCHIVO|C:\ORBIT\logs\servicio.log"; 1..5 | ForEach-Object { "LOG|línea simulada $_" } }
        default { "OK|$Servicio|simulado" }
    }
    exit 0
}

# ---------------------------------------------------------------- ejecutar
try {
    if ($Servidor -eq "local") {
        & $remoto $Accion $Servicio $Raiz $Lineas
    } else {
        if (-not $env:CCSRV_USUARIO -or -not $env:CCSRV_CLAVE) { throw [UnauthorizedAccessException]::new("Faltan usuario o clave") }
        $clave = ConvertTo-SecureString $env:CCSRV_CLAVE -AsPlainText -Force
        Remove-Item Env:\CCSRV_CLAVE
        $cred = [Management.Automation.PSCredential]::new($env:CCSRV_USUARIO, $clave)
        Invoke-Command -ComputerName $Servidor -Credential $cred -ScriptBlock $remoto -ArgumentList $Accion, $Servicio, $Raiz, $Lineas
    }
} catch {
    $mensaje = ($_.Exception.Message -replace '\s+', ' ').Trim()
    $tipo = if ($_.Exception -is [UnauthorizedAccessException] -or $mensaje -match 'Acceso denegado|Access is denied|nombre de usuario o la contraseña|user name or password|logon failure') { "acceso" } else { "error" }
    "ERROR|$tipo|$mensaje"
    exit 1
}
