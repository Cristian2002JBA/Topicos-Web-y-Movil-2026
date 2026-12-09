# Prepara el proyecto Flutter para Android (permiso INTERNET y HTTP cleartext para microservicios)
# Ejecutar desde proyectos\Autolavado\autolavado_app:
#   .\preparar_android.ps1

$ErrorActionPreference = 'Stop'

$AppDir = $PSScriptRoot
Push-Location $AppDir
try {
    $flutterCmd = Get-Command flutter -ErrorAction SilentlyContinue
    if (-not $flutterCmd) {
        throw 'No se encontro el comando flutter en tu PATH. Abre una terminal donde flutter funcione y vuelve a intentarlo.'
    }

    if (-not (Test-Path (Join-Path $AppDir 'android'))) {
        Write-Host '[1/3] Generando carpeta android/ con flutter create --platforms=android .' -ForegroundColor Cyan
        & flutter create --platforms=android .
        if ($LASTEXITCODE -ne 0) {
            throw 'Fallo flutter create --platforms=android .'
        }
    } else {
        Write-Host '[1/3] La carpeta android/ ya existe.' -ForegroundColor Green
    }

    $manifestPath = Join-Path $AppDir 'android\app\src\main\AndroidManifest.xml'
    if (-not (Test-Path $manifestPath)) {
        throw "No se encontro $manifestPath"
    }

    Write-Host '[2/3] Configurando permiso INTERNET y usesCleartextTraffic="true" en AndroidManifest.xml...' -ForegroundColor Cyan
    $xml = Get-Content -Path $manifestPath -Raw -Encoding UTF8

    if ($xml -notmatch 'android\.permission\.INTERNET') {
        $xml = $xml -replace '<application\b', "<uses-permission android:name=`"android.permission.INTERNET`" />`r`n    <application"
    }

    if ($xml -notmatch 'android:usesCleartextTraffic') {
        $xml = $xml -replace '<application\b', '<application android:usesCleartextTraffic="true"'
    }

    $xml = [regex]::Replace($xml, 'android:label="[^"]*"', 'android:label="Autolavado"', 1)

    Set-Content -Path $manifestPath -Value $xml -Encoding UTF8

    Write-Host '[3/3] Descargando dependencias con flutter pub get...' -ForegroundColor Cyan
    & flutter pub get
    if ($LASTEXITCODE -ne 0) {
        throw 'Fallo flutter pub get'
    }

    Write-Host "`nListo. Siguientes pasos para usar en movil:" -ForegroundColor Green
    Write-Host '  - Con celular/emulador conectado: flutter run'
    Write-Host '  - Para generar APK instalable:   flutter build apk --release'
    Write-Host '  - En emulador Android usa URL:   http://10.0.2.2:8000'
    Write-Host '  - En celular fisico por Wi-Fi:   http://<IP_DE_TU_PC>:8000'
} finally {
    Pop-Location
}
