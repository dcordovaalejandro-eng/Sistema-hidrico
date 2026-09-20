param(
    [Parameter(Mandatory=$true)][string]$MysqldumpExe,
    [Parameter(Mandatory=$true)][string]$OutputFile,
    [string]$Database='sistema_hidrico',
    [string]$Server='127.0.0.1', [int]$Port=3306,
    [string]$User='root', [string]$DefaultsFile
)
$ErrorActionPreference='Stop'
if ($Database -notmatch '^[a-z][a-z0-9_]{0,47}$') { throw 'Nombre invalido' }
if (Test-Path -LiteralPath $OutputFile) { throw 'El destino ya existe; elegir otro archivo.' }
$target=[System.IO.Path]::GetFullPath($OutputFile)
if (-not (Test-Path -LiteralPath (Split-Path $target -Parent))) { throw 'La carpeta destino no existe.' }
$dumpArgs=@('--no-defaults')
if ($DefaultsFile) { $dumpArgs=@("--defaults-extra-file=$((Resolve-Path -LiteralPath $DefaultsFile).Path)") }
$dumpArgs+=@('--protocol=TCP',"--host=$Server","--port=$Port","--user=$User",'--default-character-set=utf8mb4','--single-transaction','--skip-lock-tables','--no-tablespaces','--set-gtid-purged=OFF','--routines','--triggers','--skip-add-drop-table',"--result-file=$target",$Database)
& $MysqldumpExe @dumpArgs
if ($LASTEXITCODE -ne 0) { throw 'Backup fallo; el archivo parcial no es una copia valida.' }
Get-FileHash -Algorithm SHA256 -LiteralPath $target
