param(
    [Parameter(Mandatory=$true)][string]$MysqlExe,
    [string]$Server='127.0.0.1', [int]$Port=3306,
    [string]$User='root', [string]$DefaultsFile
)
$ErrorActionPreference='Stop'
$OutputEncoding=New-Object System.Text.UTF8Encoding($false)
$db='hidrico_test_'+[guid]::NewGuid().ToString('N').Substring(0,12)
$argsSql=@('--no-defaults')
if ($DefaultsFile) { $argsSql=@("--defaults-extra-file=$((Resolve-Path -LiteralPath $DefaultsFile).Path)") }
$argsSql+=@('--protocol=TCP',"--host=$Server","--port=$Port","--user=$User",'--default-character-set=utf8mb4','--batch','--skip-column-names')
function Sql([string]$query) {
    $out=$query | & $MysqlExe @argsSql
    if ($LASTEXITCODE -ne 0) { throw "Prueba fallida; inspeccionar $db. No se elimina automaticamente." }
    return $out
}
$root=Split-Path $PSScriptRoot -Parent
Write-Output "Base aislada: $db (se conserva para inspeccion)"
$base=Get-Content -Raw -Encoding UTF8 (Join-Path $root '001_esquema_inicial.sql')
Sql ($base.Replace('sistema_hidrico',$db))
$fixture=Get-Content -Raw -Encoding UTF8 (Join-Path $PSScriptRoot 'fixture_001.sql')
Sql "USE $db;`n$fixture"
& (Join-Path $root 'Invoke-Migrations.ps1') -MysqlExe $MysqlExe -Server $Server -Port $Port -User $User -DefaultsFile $DefaultsFile -Database $db -MaintenanceConfirmed
$tests=Get-Content -Raw -Encoding UTF8 (Join-Path $PSScriptRoot 'integridad.sql')
Sql "USE $db;`n$tests"
Write-Output "Pruebas de integridad completadas en $db. No prueban autorizacion del futuro backend."
