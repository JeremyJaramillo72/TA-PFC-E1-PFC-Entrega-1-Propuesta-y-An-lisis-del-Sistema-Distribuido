<#
.SYNOPSIS
    Prueba la autenticación JWT del API Gateway (Kong) con y sin token (Issue #34).

.DESCRIPTION
    Muestra el usuario, el equipo y la fecha/hora antes de cada llamada para que la captura
    de pantalla sirva como evidencia. Lee la cuenta de demostración desde .env y nunca
    imprime la contraseña ni el token completo.

.EXAMPLE
    powershell -ExecutionPolicy Bypass -File scripts\probar_gateway.ps1 -Caso ConToken
    powershell -ExecutionPolicy Bypass -File scripts\probar_gateway.ps1 -Caso SinToken
#>
param(
    [ValidateSet("ConToken", "SinToken")]
    [string]$Caso = "ConToken",
    [string]$Gateway = "http://localhost:8000",
    [string]$ArchivoEnv = (Join-Path $PSScriptRoot "..\.env")
)

$ErrorActionPreference = "Stop"
[Console]::OutputEncoding = [System.Text.Encoding]::UTF8

function Leer-Env([string]$ruta) {
    if (-not (Test-Path $ruta)) {
        throw "No existe $ruta. Copie .env.example como .env antes de continuar."
    }
    $valores = @{}
    foreach ($linea in Get-Content $ruta -Encoding UTF8) {
        if ($linea -match '^\s*([A-Z0-9_]+)\s*=\s*(.*)$') { $valores[$Matches[1]] = $Matches[2].Trim() }
    }
    return $valores
}

function Invocar([string]$metodo, [string]$url, [hashtable]$cabeceras, [string]$cuerpo) {
    # Windows PowerShell 5.1 lanza excepción ante 4xx/5xx: se captura para mostrar la respuesta.
    $opciones = @{ UseBasicParsing = $true; Method = $metodo; Uri = $url; Headers = $cabeceras }
    if ($cuerpo) {
        # Solo POST lleva cuerpo; en 5.1 un GET con Content-Type produce ProtocolViolationException.
        $opciones.Body = [System.Text.Encoding]::UTF8.GetBytes($cuerpo)
        $opciones.ContentType = "application/json; charset=utf-8"
    }
    try {
        $r = Invoke-WebRequest @opciones
        $texto = [System.Text.Encoding]::UTF8.GetString($r.RawContentStream.ToArray())
        return @{ Status = [int]$r.StatusCode; Cuerpo = $texto; Correlacion = $r.Headers["X-Correlation-ID"] }
    } catch [System.Net.WebException] {
        $resp = $_.Exception.Response
        if ($null -eq $resp) { throw "Kong no responde en $Gateway. Verifique 'docker compose ps'." }
        $lector = New-Object System.IO.StreamReader($resp.GetResponseStream(), [System.Text.Encoding]::UTF8)
        return @{ Status = [int]$resp.StatusCode; Cuerpo = $lector.ReadToEnd(); Correlacion = $resp.Headers["X-Correlation-ID"] }
    }
}

function Formatear-Json([string]$json) {
    # ConvertTo-Json de PowerShell 5.1 usa sangrías muy anchas; se re-indenta con 2 espacios.
    $salida = New-Object System.Text.StringBuilder
    $nivel = 0; $enTexto = $false; $escape = $false
    foreach ($c in $json.ToCharArray()) {
        if ($enTexto) {
            [void]$salida.Append($c)
            if ($escape) { $escape = $false } elseif ($c -eq '\') { $escape = $true } elseif ($c -eq '"') { $enTexto = $false }
            continue
        }
        switch ($c) {
            '"' { $enTexto = $true; [void]$salida.Append($c) }
            { $_ -eq '{' -or $_ -eq '[' } { $nivel++; [void]$salida.Append($c).Append("`n").Append('  ' * $nivel) }
            { $_ -eq '}' -or $_ -eq ']' } { $nivel--; [void]$salida.Append("`n").Append('  ' * $nivel).Append($c) }
            ',' { [void]$salida.Append(",`n").Append('  ' * $nivel) }
            ':' { [void]$salida.Append(': ') }
            default { if (-not [char]::IsWhiteSpace($c)) { [void]$salida.Append($c) } }
        }
    }
    # Los arreglos vacíos o de valores simples se dejan en una sola línea.
    $texto = $salida.ToString() -replace '\[\s*\]', '[]' -replace '\{\s*\}', '{}'
    return [regex]::Replace($texto, '\[\s*("[^"\[\]{}]*"(?:,\s*"[^"\[\]{}]*")*)\s*\]', {
        param($m) '[' + (($m.Groups[1].Value -split ',\s*') -join ', ') + ']' })
}

function Mostrar([string]$titulo, $respuesta) {
    Write-Host $titulo -ForegroundColor Cyan
    $color = if ($respuesta.Status -lt 400) { "Green" } else { "Red" }
    Write-Host ("HTTP {0} | X-Correlation-ID: {1}" -f $respuesta.Status, $respuesta.Correlacion) -ForegroundColor $color
    if ($respuesta.Cuerpo) { Formatear-Json $respuesta.Cuerpo }
}

Write-Host "==================== Evidencia API Gateway (Kong) ====================" -ForegroundColor Yellow
Write-Host ("whoami   : {0}" -f (whoami))
Write-Host ("hostname : {0}" -f (hostname))
Write-Host ("Fecha    : {0}" -f (Get-Date -Format "dddd dd/MM/yyyy HH:mm:ss zzz"))
Write-Host "======================================================================" -ForegroundColor Yellow

$recurso = "$Gateway/api/v1/ofertas?page=1&size=5"

if ($Caso -eq "SinToken") {
    Write-Host "GET $recurso (sin cabecera Authorization)"
    Mostrar "Respuesta del Gateway sin token:" (Invocar "GET" $recurso @{} $null)
    exit 0
}

$cfg = Leer-Env $ArchivoEnv
$login = @{ correo = $cfg["DEMO_GRAD_EMAIL"]; contrasena = $cfg["DEMO_GRAD_INITIAL_SECRET"] } | ConvertTo-Json
Write-Host ("POST {0}/api/v1/auth/login (cuenta de demostración {1})" -f $Gateway, $cfg["DEMO_GRAD_EMAIL"])
$sesion = Invocar "POST" "$Gateway/api/v1/auth/login" @{} $login
if ($sesion.Status -ne 200) { Mostrar "No se pudo iniciar sesión:" $sesion; exit 1 }
$token = ($sesion.Cuerpo | ConvertFrom-Json).accessToken
Write-Host ("HTTP 200 | accessToken JWT RS256: {0}...{1} (vigencia 15 min)" -f $token.Substring(0, 20), $token.Substring($token.Length - 8)) -ForegroundColor Green

Write-Host "GET $recurso (Authorization: Bearer <accessToken>)"
Mostrar "Respuesta del Gateway con token válido:" (Invocar "GET" $recurso @{ Authorization = "Bearer $token" } $null)
