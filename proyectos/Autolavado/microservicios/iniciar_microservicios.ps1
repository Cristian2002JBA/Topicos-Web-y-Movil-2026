# Inicia localmente los 3 microservicios + API Gateway del Autolavado (Windows PowerShell 5.1)
# Uso: .\iniciar_microservicios.ps1

$ErrorActionPreference = 'Stop'

$MicroserviciosDir = $PSScriptRoot
$AutolavadoDir = Split-Path -Parent $MicroserviciosDir
$BackendDir = Join-Path $AutolavadoDir 'autolavado_backend'
$LogsDir = Join-Path $MicroserviciosDir 'logs'
$PidsFile = Join-Path $MicroserviciosDir '.pids.json'

if (-not (Test-Path $LogsDir)) {
    New-Item -ItemType Directory -Path $LogsDir | Out-Null
}

function Resolve-PythonExe {
    $candidatos = @(
        (Join-Path $env:LOCALAPPDATA 'Programs\Python\Python313\python.exe'),
        (Join-Path $env:LOCALAPPDATA 'Programs\Python\Python312\python.exe'),
        'python'
    )
    foreach ($cand in $candidatos) {
        try {
            $ver = & $cand -c "import django, joblib, sklearn, pandas, requests; print('OK')" 2>$null
            if ($LASTEXITCODE -eq 0 -and $ver -eq 'OK') {
                return $cand
            }
        } catch {
        }
    }
    throw 'No se encontro un interprete de Python con Django, scikit-learn, joblib, pandas y requests.'
}

$PythonExe = Resolve-PythonExe
Write-Host "[1/5] Python detectado: $PythonExe" -ForegroundColor Cyan

# Asegurar procesos previos detenidos en puertos 8000-8003
& (Join-Path $MicroserviciosDir 'detener_microservicios.ps1') -Servicio todos -Silencioso

# Preparar SQLite y catalogo inicial
Write-Host "[2/5] Ejecutando migrate y seed_catalogo en SQLite..." -ForegroundColor Cyan
Push-Location $BackendDir
try {
    & $PythonExe manage.py migrate --noinput | Out-Host
    & $PythonExe manage.py seed_catalogo | Out-Host
} finally {
    Pop-Location
}

function Start-Servicio {
    param(
        [string]$Nombre,
        [string[]]$Argumentos,
        [string]$WorkDir,
        [hashtable]$EnvVars
    )
    $prev = @{}
    foreach ($k in $EnvVars.Keys) {
        $prev[$k] = [Environment]::GetEnvironmentVariable($k, 'Process')
        [Environment]::SetEnvironmentVariable($k, $EnvVars[$k], 'Process')
    }
    try {
        $outLog = Join-Path $LogsDir "$Nombre.out.log"
        $errLog = Join-Path $LogsDir "$Nombre.err.log"
        $proc = Start-Process -FilePath $PythonExe `
            -ArgumentList $Argumentos `
            -WorkingDirectory $WorkDir `
            -WindowStyle Hidden `
            -RedirectStandardOutput $outLog `
            -RedirectStandardError $errLog `
            -PassThru
        return $proc.Id
    } finally {
        foreach ($k in $EnvVars.Keys) {
            [Environment]::SetEnvironmentVariable($k, $prev[$k], 'Process')
        }
    }
}

Write-Host "[3/5] Levantando los 3 microservicios y el API Gateway..." -ForegroundColor Cyan

$pidRecomendador = Start-Servicio -Nombre 'ms-recomendador' `
    -Argumentos @((Join-Path $MicroserviciosDir 'ms_recomendador\app.py')) `
    -WorkDir $MicroserviciosDir `
    -EnvVars @{ HOST = '0.0.0.0'; PORT = '8002'; PYTHONUNBUFFERED = '1' }

$pidCatalogo = Start-Servicio -Nombre 'ms-catalogo-ordenes' `
    -Argumentos @('manage.py', 'runserver', '0.0.0.0:8001', '--noreload') `
    -WorkDir $BackendDir `
    -EnvVars @{
        RECOMENDAR_SERVICE_URL = 'http://127.0.0.1:8002'
        RECOMENDAR_TIMEOUT = '3.0'
        TERM_PROGRAM = 'vscode'
        PYTHONUNBUFFERED = '1'
    }

$pidAsistente = Start-Servicio -Nombre 'ms-asistente' `
    -Argumentos @((Join-Path $MicroserviciosDir 'ms_asistente\app.py')) `
    -WorkDir $MicroserviciosDir `
    -EnvVars @{
        HOST = '0.0.0.0'
        PORT = '8003'
        CATALOGO_SERVICE_URL = 'http://127.0.0.1:8001'
        CATALOGO_TIMEOUT = '3.0'
        PYTHONUNBUFFERED = '1'
    }

$pidGateway = Start-Servicio -Nombre 'api-gateway' `
    -Argumentos @((Join-Path $MicroserviciosDir 'gateway\app.py')) `
    -WorkDir $MicroserviciosDir `
    -EnvVars @{
        HOST = '0.0.0.0'
        PORT = '8000'
        CATALOGO_SERVICE_URL = 'http://127.0.0.1:8001'
        RECOMENDAR_SERVICE_URL = 'http://127.0.0.1:8002'
        ASISTENTE_SERVICE_URL = 'http://127.0.0.1:8003'
        PYTHONUNBUFFERED = '1'
    }

$pids = [ordered]@{
    'api-gateway'         = @{ pid = $pidGateway; puerto = 8000 }
    'ms-catalogo-ordenes' = @{ pid = $pidCatalogo; puerto = 8001 }
    'ms-recomendador'     = @{ pid = $pidRecomendador; puerto = 8002 }
    'ms-asistente'        = @{ pid = $pidAsistente; puerto = 8003 }
}
$pids | ConvertTo-Json | Set-Content -Path $PidsFile -Encoding UTF8

Write-Host "[4/5] Esperando a que el API Gateway (http://127.0.0.1:8000/health/) responda..." -ForegroundColor Cyan
$listo = $false
for ($i = 0; $i -lt 45; $i++) {
    Start-Sleep -Seconds 1
    try {
        $health = Invoke-RestMethod -Uri 'http://127.0.0.1:8000/health/' -TimeoutSec 2
        if ($health.estado -eq 'ok') {
            $listo = $true
            break
        }
    } catch {
    }
}

Write-Host "[5/5] PIDs guardados en $PidsFile" -ForegroundColor Green
$pids.GetEnumerator() | ForEach-Object {
    Write-Host ("  - {0,-22} Puerto :{1}  PID {2}" -f $_.Key, $_.Value.puerto, $_.Value.pid)
}

if ($listo) {
    Write-Host "`nArquitectura lista en http://127.0.0.1:8000 (Flutter sigue conectandose igual)." -ForegroundColor Green
} else {
    Write-Host "`nAviso: revisa http://127.0.0.1:8000/health/ o los logs en $LogsDir" -ForegroundColor Yellow
}

Write-Host "`nPara probar tolerancia a fallos matando UN microservicio:" -ForegroundColor Cyan
Write-Host "  .\detener_microservicios.ps1 -Servicio ms-recomendador"
Write-Host "  .\detener_microservicios.ps1 -Servicio ms-asistente"
Write-Host "Para apagar todo:"
Write-Host "  .\detener_microservicios.ps1 -Servicio todos"
