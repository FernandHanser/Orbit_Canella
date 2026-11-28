<#
.SYNOPSIS
    Arma en el escritorio la carpeta que se lleva al servidor de pruebas: instalador,
    despliegue.psd1, .env y LEEME.txt con los pasos del proyecto.

.DESCRIPTION
    Lo corre Claude (skill caddy-deploy) en el equipo de desarrollo, después del commit. Copia el
    .env sin leerlo. Avisa si la rama tiene commits sin subir: el servidor clona de GitHub.

.EXAMPLE
    powershell -NoProfile -File preparar_carpeta.ps1 -Proyecto "D:\...\AUTOMATE_CANELLA"
#>
param(
    [Parameter(Mandatory)][string]$Proyecto
)

$ErrorActionPreference = "Stop"
$psd1 = Join-Path $Proyecto "scripts\despliegue.psd1"
$instalador = Join-Path $Proyecto "scripts\instalar_pruebas.ps1"
foreach ($f in $psd1, $instalador) { if (-not (Test-Path $f)) { throw "Falta $f" } }
$P = Import-PowerShellDataFile $psd1
$envLocal = Join-Path $Proyecto ".env"

$destino = Join-Path ([Environment]::GetFolderPath("Desktop")) "$($P.Nombre)_al_servidor"
New-Item -ItemType Directory -Force $destino | Out-Null
Copy-Item $instalador, $psd1 $destino -Force
if ($P.Env) {
    if (-not (Test-Path $envLocal)) { throw "El proyecto no tiene .env en $envLocal" }
    Copy-Item $envLocal $destino -Force
}

$repoWeb = $P.Repositorio -replace '^git@github\.com:', '' -replace '\.git$', ''
$id = $P.Nombre.ToLower()
$archivos = "instalar_pruebas.ps1, despliegue.psd1" + $(if ($P.Env) { " y .env" } else { "" })
$odbc = if ($P.RequiereOdbc) { ", Git for Windows y el ODBC Driver 17 o 18 for SQL Server" } else { " y Git for Windows" }
$borrar = if ($P.Env) {
    "Despues de instalar, BORRAR esta carpeta del servidor y del escritorio: el .env tiene contrasenas.`r`nEl .env queda en $($P.Carpeta)\.env, protegido."
} else { "Despues de instalar, esta carpeta se puede borrar." }

$leeme = @"
$($P.Nombre) en el servidor de pruebas 128.1.200.70
Archivos: $archivos

Antes: en el servidor deben estar Python 3 (para todos los usuarios, con "Add to PATH")$odbc.

1. Copiar esta carpeta completa al servidor (por ejemplo, al escritorio).
2. Abrir PowerShell COMO ADMINISTRADOR dentro de la carpeta y correr:

     powershell -ExecutionPolicy Bypass -File .\instalar_pruebas.ps1

3. Cuando muestre una llave, pegarla en GitHub:
   $repoWeb -> Settings -> Deploy keys -> Add deploy key
   titulo "$id-pruebas", SIN marcar "Allow write access". Luego Enter.
4. Al terminar: https://128.1.200.70:$($P.PuertoPublico) (aceptar el aviso del certificado).

Si algo sale en rojo, copiar el mensaje y mandarlo.

5. Despliegue automatico: instalar el runner de GitHub Actions (Claude te guia paso a paso).
   Despues, cada push a $($P.Rama) se prueba y se despliega solo.

$borrar

Cada actualizacion despues de un push a $($P.Rama):
     cd $($P.Carpeta)
     .\scripts\actualizar.ps1
"@
[IO.File]::WriteAllText((Join-Path $destino "LEEME.txt"), $leeme, (New-Object Text.UTF8Encoding($true)))

Write-Host "Carpeta: $destino"
Get-ChildItem $destino | ForEach-Object { Write-Host "  $($_.Name)" }

# El servidor clona de GitHub: lo local sin subir no llega.
Push-Location $Proyecto
try {
    $anterior = $ErrorActionPreference; $ErrorActionPreference = "Continue"
    git fetch -q origin $P.Rama 2>$null
    $sinSubir = git rev-list --count "origin/$($P.Rama)..$($P.Rama)" 2>$null
    $ErrorActionPreference = $anterior
    if ($LASTEXITCODE -ne 0) { Write-Warning "No se pudo comparar con origin/$($P.Rama)." }
    elseif ([int]$sinSubir -gt 0) { Write-Warning "$sinSubir commit(s) de '$($P.Rama)' sin subir a GitHub: hacer push antes de instalar." }
    else { Write-Host "GitHub tiene todo '$($P.Rama)'." }
} finally { Pop-Location }
