param(
    [Parameter(Mandatory=$true)][string]$MysqlExe,
    [ValidateSet('install','upgrade')][string]$Mode = 'upgrade',
    [string]$Database = 'sistema_hidrico',
    [string]$Server = '127.0.0.1',
    [int]$Port = 3306,
    [string]$User = 'root',
    [string]$DefaultsFile,
    [switch]$MaintenanceConfirmed
)
$ErrorActionPreference = 'Stop'
if ($Database -notmatch '^[a-z][a-z0-9_]{0,47}$') { throw 'Nombre de base invalido.' }
if (-not $MaintenanceConfirmed) { throw 'Confirme respaldo y escritores detenidos con -MaintenanceConfirmed.' }
if (-not (Test-Path -LiteralPath $MysqlExe)) { throw 'Cliente mysql no encontrado.' }
$OutputEncoding = New-Object System.Text.UTF8Encoding($false)
$mysqlArgs = @('--no-defaults')
if ($DefaultsFile) { $mysqlArgs = @("--defaults-extra-file=$((Resolve-Path -LiteralPath $DefaultsFile).Path)") }
$mysqlArgs += @('--protocol=TCP',"--host=$Server","--port=$Port","--user=$User",'--default-character-set=utf8mb4','--batch','--skip-column-names')
function Invoke-Sql([string]$Sql) {
    $result = $Sql | & $MysqlExe @mysqlArgs
    if ($LASTEXITCODE -ne 0) { throw 'MySQL fallo. Detenerse e inspeccionar estado parcial; no reintentar automaticamente.' }
    return ($result -join "`n")
}
$version = Invoke-Sql 'SELECT VERSION();'
if ($version -notmatch '^8\.(0|4)\.') { throw "Version no prevista: $version. Destino MySQL 8.4; compatibilidad ensayada 8.0.43." }
Write-Output "Servidor MySQL $version"
if ($Mode -eq 'install') {
    $exists = Invoke-Sql "SELECT COUNT(*) FROM information_schema.schemata WHERE schema_name='$Database';"
    if ($exists -ne '0') { throw 'La base existe. Usar upgrade o elegir una base nueva.' }
    $baseline = Get-Content -Raw -Encoding UTF8 -LiteralPath (Join-Path $PSScriptRoot '001_esquema_inicial.sql')
    $baseline = $baseline.Replace('CREATE DATABASE sistema_hidrico;',"CREATE DATABASE $Database;")
    $baseline = $baseline.Replace('CREATE DATABASE sistema_hidrico CHARACTER',"CREATE DATABASE $Database CHARACTER")
    $baseline = $baseline.Replace('USE sistema_hidrico;',"USE $Database;")
    Invoke-Sql $baseline | Write-Output
}
$current = Invoke-Sql "USE $Database; SELECT MAX(version) FROM esquema_versiones;"
if ($current -notin @('001','002','003','004','005','006','007','008')) { throw 'Version de esquema no reconocida.' }
$pendingRoutine = Invoke-Sql "SELECT COUNT(*) FROM information_schema.routines WHERE routine_schema='$Database' AND routine_name IN ('migrar_002','migrar_003','migrar_004','migrar_005','migrar_006','migrar_007','migrar_008');"
if ($pendingRoutine -ne '0') { throw 'Hay rutina de migracion pendiente: inspeccionar fallo anterior antes de continuar.' }
foreach ($entry in @(@('002','002_identidad.sql'),@('003','003_provisionamiento.sql'),@('004','004_trazabilidad.sql'),@('005','005_analytics.sql'),@('006','006_modelos_equipo.sql'),@('007','007_monitoreo_sensores.sql'),@('008','008_feedback_alertas.sql'))) {
    if ([int]$entry[0] -gt [int]$current) {
        $sql = Get-Content -Raw -Encoding UTF8 -LiteralPath (Join-Path $PSScriptRoot "migrations/$($entry[1])")
        Invoke-Sql "USE $Database;`n$sql" | Write-Output
        $current = Invoke-Sql "USE $Database; SELECT MAX(version) FROM esquema_versiones;"
        if ($current -ne $entry[0]) { throw 'La version registrada no coincide.' }
        Write-Output "Aplicada $current"
    }
}
$count = Invoke-Sql "SELECT COUNT(*) FROM information_schema.tables WHERE table_schema='$Database' AND table_type='BASE TABLE';"
if ($count -ne '43') { throw "Numero de tablas inesperado: $count" }
Write-Output "OK: $Database, version $current, $count tablas."
