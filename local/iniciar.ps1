# Inicia Yaku Insight 100 % local: base PGlite + FastAPI + web en http://127.0.0.1:8000
# Uso:  powershell -ExecutionPolicy Bypass -File local\iniciar.ps1
param([switch]$SinNavegador, [switch]$SinPrototipo)
$ErrorActionPreference = 'Stop'
$root = Split-Path -Parent $PSScriptRoot
$python = Join-Path $root 'backend\.venv\Scripts\python.exe'
$dbScript = Join-Path $root 'database\supabase\tests\serve-local-db.mjs'
$dbPort = 55432

function Test-Port([int]$port) {
    $client = New-Object Net.Sockets.TcpClient
    try { $client.Connect('127.0.0.1', $port); return $true } catch { return $false } finally { $client.Close() }
}

$logs = Join-Path $PSScriptRoot 'logs'
New-Item -ItemType Directory -Force $logs | Out-Null

# Detiene procesos de una ejecución anterior de este proyecto (base, API, prototipo).
function Stop-Stack {
    $owners = Get-NetTCPConnection -State Listen -LocalPort $dbPort, 8000, 8100 -ErrorAction SilentlyContinue |
        Select-Object -ExpandProperty OwningProcess -Unique
    Get-CimInstance Win32_Process | Where-Object {
        ($owners -contains $_.ProcessId -or $owners -contains $_.ParentProcessId -or $_.CommandLine -like '*prototipo_virtual.py*') -and
        ($_.CommandLine -like '*serve-local-db.mjs*' -or $_.CommandLine -like '*uvicorn app.main:app*' -or $_.CommandLine -like '*prototipo_virtual.py*')
    } | ForEach-Object { Stop-Process -Id $_.ProcessId -Force -ErrorAction SilentlyContinue }
}
Stop-Stack
Start-Sleep -Milliseconds 500

# 1. Base de datos local (proceso oculto: no hay ventana que cerrar por error)
Write-Host 'Encendiendo base de datos local...'
$db = Start-Process node -ArgumentList "`"$dbScript`"" -WorkingDirectory (Split-Path $dbScript) `
    -WindowStyle Hidden -PassThru `
    -RedirectStandardOutput (Join-Path $logs 'base.log') -RedirectStandardError (Join-Path $logs 'base-error.log')
for ($i = 0; $i -lt 120 -and -not (Test-Port $dbPort); $i++) { Start-Sleep -Milliseconds 500 }
if (-not (Test-Port $dbPort)) { throw "La base local no respondió. Revisa $logs\base-error.log" }

# 2. Configuración local (prevalece sobre backend\.env; nada sale a Internet)
$env:APP_ENV = 'development'
$env:DATABASE_URL = "postgresql://postgres:postgres@127.0.0.1:$dbPort/postgres?sslmode=disable"
$env:EXPECTED_SCHEMA_VERSION = '009'
$env:DB_POOL_SIZE = '1'; $env:DB_POOL_TIMEOUT = '30'; $env:DB_DISABLE_PREPARED = 'true'
$env:JWT_SECRET = 'local-presentacion-solo-en-esta-laptop-0123456789'
$env:CORS_ORIGINS = '["http://127.0.0.1:8000","http://localhost:8000"]'
$env:DIAGNOSTICS_TOKEN = ''
$env:SMTP_HOST = ''; $env:SMTP_USER = ''; $env:SMTP_PASSWORD = ''; $env:SMTP_FROM = ''
$env:PUBLIC_WEB_URL = 'http://127.0.0.1:8000'
$env:LOGIN_ALIAS_DOMAIN = 'example.com'   # permite ingresar como "admin"

# 3. Datos de demostración (la base vive en memoria: se cargan en cada arranque)
$env:PYTHONWARNINGS = 'ignore'
& $python (Join-Path $PSScriptRoot 'seed_demo.py')
if ($LASTEXITCODE -ne 0) { throw 'No se pudieron cargar los datos de demostración.' }

# 4. Prototipo virtual con panel 3D en el puerto 8100 (encola hasta que el API responda)
$proto = $null
if (-not $SinPrototipo) {
    $proto = Start-Process $python -ArgumentList "`"$(Join-Path $PSScriptRoot 'prototipo_virtual.py')`" --puerto 8100" `
        -WorkingDirectory $root -WindowStyle Hidden -PassThru `
        -RedirectStandardOutput (Join-Path $logs 'prototipo.log') -RedirectStandardError (Join-Path $logs 'prototipo-error.log')
}

# 5. Abrir las páginas cuando cada servidor responda (proceso oculto aparte)
if (-not $SinNavegador) {
    $urls = @('http://127.0.0.1:8000/?origen=simulado')
    if (-not $SinPrototipo) { $urls += 'http://127.0.0.1:8100' }
    $opener = ($urls | ForEach-Object {
        $port = ([uri]$_).Port
        "for(`$i=0;`$i -lt 120;`$i++){try{(New-Object Net.Sockets.TcpClient).Connect('127.0.0.1',$port);break}catch{Start-Sleep -Milliseconds 500}}; Start-Process '$_';"
    }) -join ' '
    Start-Process powershell -ArgumentList '-NoProfile', '-Command', $opener -WindowStyle Hidden
}

# 6. Servidor web + API
Write-Host ''
Write-Host 'Dashboard:          http://127.0.0.1:8000/?origen=simulado'
if (-not $SinPrototipo) { Write-Host 'Prototipo virtual:  http://127.0.0.1:8100' }
Write-Host '(Ctrl+C para detener todo)'
try {
    Push-Location (Join-Path $root 'backend')
    & $python -m uvicorn app.main:app --host 127.0.0.1 --port 8000 --no-access-log
} finally {
    Pop-Location
    Write-Host 'Deteniendo base de datos y prototipo...'
    Stop-Stack
}
