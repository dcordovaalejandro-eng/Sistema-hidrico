param(
    [Parameter(Mandatory = $true)][string]$PgDumpExe,
    [Parameter(Mandatory = $true)][string]$Database,
    [Parameter(Mandatory = $true)][string]$OutputFile,
    [string]$HostName = 'localhost',
    [ValidateRange(1, 65535)][int]$Port = 5432,
    [Parameter(Mandatory = $true)][string]$Username,
    [ValidateSet('verify-full', 'disable')][string]$SslMode = 'verify-full'
)

$ErrorActionPreference = 'Stop'
$dumpPath = (Resolve-Path -LiteralPath $PgDumpExe).Path
$destination = [System.IO.Path]::GetFullPath($OutputFile)
$directory = [System.IO.Path]::GetDirectoryName($destination)
$manifestPath = "$destination.manifest.json"
$partialPath = "$destination.partial"

if (-not (Test-Path -LiteralPath $directory -PathType Container)) { throw 'Output directory must already exist.' }
if ((Test-Path -LiteralPath $destination) -or (Test-Path -LiteralPath $manifestPath) -or
    (Test-Path -LiteralPath $partialPath) -or (Test-Path -LiteralPath "$manifestPath.partial")) {
    throw 'Refusing to overwrite an existing backup, manifest or partial file.'
}
if ($SslMode -eq 'disable' -and $HostName -notin @('localhost', '127.0.0.1', '::1')) {
    throw 'SSL may be disabled only for a loopback PostgreSQL server.'
}

$previousSslMode = $env:PGSSLMODE
$publishedBackup = $false
$publishedManifest = $false
try {
    $env:PGSSLMODE = $SslMode
    $arguments = @('--format=custom', '--compress=6', '--no-owner', '--no-privileges', '--no-password',
        "--host=$HostName", "--port=$Port", "--username=$Username", "--dbname=$Database", "--file=$partialPath")
    & $dumpPath @arguments
    if ($LASTEXITCODE -ne 0) { throw "pg_dump failed with exit code $LASTEXITCODE." }
    if (-not (Test-Path -LiteralPath $partialPath -PathType Leaf)) { throw 'pg_dump returned success without creating the backup.' }

    $file = Get-Item -LiteralPath $partialPath
    $digest = (Get-FileHash -LiteralPath $partialPath -Algorithm SHA256).Hash.ToLowerInvariant()
    $manifest = [ordered]@{
        schema_version = 1
        created_at_utc = [DateTime]::UtcNow.ToString('o')
        format = 'postgresql_custom'
        host = $HostName
        port = $Port
        database = $Database
        username = $Username
        file = [System.IO.Path]::GetFileName($destination)
        bytes = $file.Length
        sha256 = $digest
        encrypted = $false
    }
    $json = ConvertTo-Json -InputObject $manifest -Depth 4
    $encoding = New-Object System.Text.UTF8Encoding($false)
    [System.IO.File]::WriteAllText("$manifestPath.partial", $json + "`n", $encoding)
    Move-Item -LiteralPath $partialPath -Destination $destination
    $publishedBackup = $true
    Move-Item -LiteralPath "$manifestPath.partial" -Destination $manifestPath
    $publishedManifest = $true
    [pscustomobject]@{ backup = $destination; manifest = $manifestPath; bytes = $file.Length; sha256 = $digest }
}
catch {
    Remove-Item -LiteralPath $partialPath -Force -ErrorAction SilentlyContinue
    Remove-Item -LiteralPath "$manifestPath.partial" -Force -ErrorAction SilentlyContinue
    if ($publishedManifest) { Remove-Item -LiteralPath $manifestPath -Force -ErrorAction SilentlyContinue }
    if ($publishedBackup) { Remove-Item -LiteralPath $destination -Force -ErrorAction SilentlyContinue }
    throw
}
finally {
    if ($null -eq $previousSslMode) { Remove-Item Env:PGSSLMODE -ErrorAction SilentlyContinue }
    else { $env:PGSSLMODE = $previousSslMode }
}
