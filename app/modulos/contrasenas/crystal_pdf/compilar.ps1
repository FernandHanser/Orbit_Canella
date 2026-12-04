# Compila GenerarPdfContrasena.exe y GenerarReporteDiario.exe (copia de tools/crystal_pdf del prototipo) con el
# compilador de .NET Framework que trae Windows y las librerías de Crystal Reports for .NET Framework 4.0 instaladas
# en el equipo. Los .exe van a la carpeta de CONTRASENAS_CRYSTAL_DIR: no se versionan.
#   powershell -File app\modulos\contrasenas\crystal_pdf\compilar.ps1 -Salida C:\orbit\crystal
param([Parameter(Mandatory = $true)][string]$Salida)
$ErrorActionPreference = 'Stop'
New-Item -ItemType Directory -Force $Salida | Out-Null

$gac = "$env:WINDIR\Microsoft.NET\assembly\GAC_MSIL"
$refs = 'CrystalDecisions.CrystalReports.Engine', 'CrystalDecisions.Shared' | ForEach-Object {
    $dll = Get-ChildItem "$gac\$_" -Recurse -Filter "$_.dll" | Sort-Object FullName -Descending | Select-Object -First 1
    if (-not $dll) { throw "No se encontró $_ (¿está instalado Crystal Reports for .NET Framework 4.0?)" }
    "/reference:$($dll.FullName)"
}
foreach ($programa in 'GenerarPdfContrasena', 'GenerarReporteDiario') {
    & "$env:WINDIR\Microsoft.NET\Framework64\v4.0.30319\csc.exe" /nologo /platform:x64 /target:exe `
        "/out:$Salida\$programa.exe" /reference:System.Data.dll @refs `
        (Join-Path $PSScriptRoot "$programa.cs")
    if ($LASTEXITCODE -ne 0) { throw "Falló la compilación de $programa" }
    Write-Output "Compilado: $Salida\$programa.exe"
}
