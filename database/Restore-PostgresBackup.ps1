param(
    [Parameter(Mandatory = $true)][string]$PgRestoreExe,
    [Parameter(Mandatory = $true)][string]$PsqlExe,
    [Parameter(Mandatory = $true)][string]$BackupFile,
    [Parameter(Mandatory = $true)][string]$TargetDatabase,
    [Parameter(Mandatory = $true)][string]$Username,
    [string]$HostName = 'localhost',
    [ValidateRange(1, 65535)][int]$Port = 5432,
    [string]$ManifestFile,
    [ValidateSet('verify-full', 'disable')][string]$SslMode = 'verify-full'
)

$ErrorActionPreference = 'Stop'
$restorePath = (Resolve-Path -LiteralPath $PgRestoreExe).Path
$psqlPath = (Resolve-Path -LiteralPath $PsqlExe).Path
if (-not (Test-Path -LiteralPath $BackupFile -PathType Leaf)) { throw 'Backup file does not exist.' }
$backupPath = (Resolve-Path -LiteralPath $BackupFile).Path
if (-not $ManifestFile) { $ManifestFile = "$backupPath.manifest.json" }
if (-not (Test-Path -LiteralPath $ManifestFile -PathType Leaf)) { throw 'Backup manifest does not exist.' }
$manifestPath = (Resolve-Path -LiteralPath $ManifestFile).Path
if ($SslMode -eq 'disable' -and $HostName -notin @('localhost', '127.0.0.1', '::1')) {
    throw 'SSL may be disabled only for a loopback PostgreSQL server.'
}
if ($HostName -notin @('localhost', '127.0.0.1', '::1')) {
    throw 'This restore helper is restricted to an isolated loopback PostgreSQL target.'
}
if (-not $TargetDatabase.StartsWith('hidrico_luna_test_', [StringComparison]::OrdinalIgnoreCase)) {
    throw 'Target database must use the hidrico_luna_test_ prefix.'
}

$manifest = Get-Content -LiteralPath $manifestPath -Raw -Encoding UTF8 | ConvertFrom-Json
if ($manifest.schema_version -ne 1 -or $manifest.format -ne 'postgresql_custom') {
    throw 'Unsupported or invalid PostgreSQL backup manifest.'
}
$fileInfo = Get-Item -LiteralPath $backupPath
$digest = (Get-FileHash -LiteralPath $backupPath -Algorithm SHA256).Hash.ToLowerInvariant()
if ($fileInfo.Length -ne [long]$manifest.bytes -or $digest -ne [string]$manifest.sha256) {
    throw 'Backup size or SHA-256 does not match its manifest.'
}
if ([System.IO.Path]::GetFileName($backupPath) -ne [string]$manifest.file) {
    throw 'Backup filename does not match its manifest.'
}
$loopbackHosts = @('localhost', '127.0.0.1', '::1')
$sameHost = if ($HostName -in $loopbackHosts -and [string]$manifest.host -in $loopbackHosts) { $true }
            else { $HostName.Equals([string]$manifest.host, [StringComparison]::OrdinalIgnoreCase) }
if ($sameHost -and $Port -eq [int]$manifest.port -and
    $TargetDatabase.Equals([string]$manifest.database, [StringComparison]::OrdinalIgnoreCase)) {
    throw 'Refusing to restore over the source database; choose a separate empty target.'
}

$previousSslMode = $env:PGSSLMODE
try {
    $env:PGSSLMODE = $SslMode
    $common = @('--no-password', '--host', $HostName, '--port', "$Port", '--username', $Username, '--dbname', $TargetDatabase)
    $emptyQuery = "SELECT (SELECT count(*) FROM pg_namespace WHERE nspname NOT IN ('pg_catalog','information_schema','public') AND nspname !~ '^pg_toast') + (SELECT count(*) FROM pg_class c JOIN pg_namespace n ON n.oid=c.relnamespace WHERE n.nspname='public') + (SELECT count(*) FROM pg_proc p JOIN pg_namespace n ON n.oid=p.pronamespace WHERE n.nspname='public') + (SELECT count(*) FROM pg_type t JOIN pg_namespace n ON n.oid=t.typnamespace WHERE n.nspname='public') + (SELECT count(*) FROM pg_extension WHERE extname <> 'plpgsql');"
    $psqlArguments = @('--no-password', '--no-psqlrc', '--tuples-only', '--no-align', '--set=ON_ERROR_STOP=1',
        "--host=$HostName", "--port=$Port", "--username=$Username", "--dbname=$TargetDatabase", "--command=$emptyQuery")
    $output = & $psqlPath @psqlArguments
    if ($LASTEXITCODE -ne 0) { throw "Could not inspect target database (psql exit code $LASTEXITCODE)." }
    $objectCount = ($output | Out-String).Trim()
    if ($objectCount -ne '0') { throw 'Target database is not empty; restore stopped without changing it.' }

    $restoreArguments = @('--exit-on-error', '--no-owner', '--no-privileges') + $common + @($backupPath)
    & $restorePath @restoreArguments
    if ($LASTEXITCODE -ne 0) { throw "pg_restore failed with exit code $LASTEXITCODE; inspect and discard this isolated target before retrying." }
    [pscustomobject]@{ status = 'restored'; source_database = $manifest.database; target_database = $TargetDatabase;
        backup_sha256 = $digest; backup_bytes = $fileInfo.Length }
}
finally {
    if ($null -eq $previousSslMode) { Remove-Item Env:PGSSLMODE -ErrorAction SilentlyContinue }
    else { $env:PGSSLMODE = $previousSslMode }
}
