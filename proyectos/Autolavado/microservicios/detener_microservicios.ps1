# Detiene todos o un microservicio especifico por nombre (simula caida de un servicio)
# Ejemplos:
#   .\detener_microservicios.ps1 -Servicio ms-recomendador
#   .\detener_microservicios.ps1 -Servicio ms-asistente
#   .\detener_microservicios.ps1 -Servicio todos

param(
    [ValidateSet('todos', 'api-gateway', 'ms-catalogo-ordenes', 'ms-recomendador', 'ms-asistente')]
    [string]$Servicio = 'todos',
    [switch]$Silencioso
)

$MicroserviciosDir = $PSScriptRoot
$PidsFile = Join-Path $MicroserviciosDir '.pids.json'

$MapaPuertos = @{
    'api-gateway'         = 8000
    'ms-catalogo-ordenes' = 8001
    'ms-recomendador'     = 8002
    'ms-asistente'        = 8003
}

$Objetivos = if ($Servicio -eq 'todos') {
    @('api-gateway', 'ms-catalogo-ordenes', 'ms-recomendador', 'ms-asistente')
} else {
    @($Servicio)
}

$pidsData = $null
if (Test-Path $PidsFile) {
    try {
        $pidsData = Get-Content -Path $PidsFile -Raw | ConvertFrom-Json
    } catch {
        $pidsData = $null
    }
}

function Stop-ByPort {
    param([int]$Port)
    $detenidos = 0
    try {
        $conns = Get-NetTCPConnection -LocalPort $Port -State Listen -ErrorAction SilentlyContinue
        foreach ($c in $conns) {
            if ($c.OwningProcess -gt 0) {
                Stop-Process -Id $c.OwningProcess -Force -ErrorAction SilentlyContinue
                $detenidos++
            }
        }
    } catch {
    }
    return $detenidos
}

foreach ($nombre in $Objetivos) {
    $detenido = $false
    if ($pidsData -and $pidsData.PSObject.Properties.Name -contains $nombre) {
        $pidVal = [int]$pidsData.$nombre.pid
        if ($pidVal -gt 0) {
            $proc = Get-Process -Id $pidVal -ErrorAction SilentlyContinue
            if ($proc) {
                Stop-Process -Id $pidVal -Force -ErrorAction SilentlyContinue
                $detenido = $true
            }
        }
    }

    $puerto = $MapaPuertos[$nombre]
    if ((Stop-ByPort -Port $puerto) -gt 0) {
        $detenido = $true
    }

    if (-not $Silencioso) {
        if ($detenido) {
            Write-Host "[MATADO] $nombre (puerto :$puerto) detenido correctamente." -ForegroundColor Yellow
        } else {
            Write-Host "[INFO] $nombre (puerto :$puerto) no estaba ejecutandose." -ForegroundColor DarkGray
        }
    }
}

if ($Servicio -eq 'todos' -and (Test-Path $PidsFile)) {
    Remove-Item -Path $PidsFile -Force -ErrorAction SilentlyContinue
}

if (-not $Silencioso -and $Servicio -ne 'todos') {
    Write-Host "`nVerifica que el resto de la aplicacion sigue funcionando:" -ForegroundColor Cyan
    Write-Host "  Invoke-RestMethod http://127.0.0.1:8000/health/ | ConvertTo-Json -Depth 5"
    Write-Host "  Invoke-RestMethod http://127.0.0.1:8000/api/catalogo/"
}
