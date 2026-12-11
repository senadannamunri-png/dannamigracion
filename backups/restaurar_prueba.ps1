# restaurar_prueba.ps1 — Prueba de restauración en bases "sandbox" (no toca las originales)
# Uso:  powershell -ExecutionPolicy Bypass -File .\backups\restaurar_prueba.ps1
# Toma el respaldo más reciente, lo restaura en cowfarm_restore y cuenta los registros.

$ErrorActionPreference = "Stop"
$MySqlBin      = "C:\xampp\mysql\bin"
$MongoToolsBin = "C:\Program Files\MongoDB\Tools\100\bin"
$MongoUri      = "mongodb://localhost:27017"

$inicio = Get-Date

# ---------- MySQL ----------
$sql = Get-ChildItem (Join-Path $PSScriptRoot "mysql") -Filter *.sql | Sort-Object LastWriteTime -Descending | Select-Object -First 1
if (-not $sql) { throw "No hay respaldos .sql; corre primero respaldo.ps1" }
Write-Host "[*] Restaurando $($sql.Name) en cowfarm_restore..." -ForegroundColor Cyan
# Se cambia el nombre de la base dentro del dump para no sobrescribir la original
$contenido = (Get-Content $sql.FullName -Raw -Encoding utf8) -replace '`cowfarm_datos`', '`cowfarm_restore`'
$tmp = Join-Path $env:TEMP "cowfarm_restore.sql"
[IO.File]::WriteAllText($tmp, $contenido)
& "$MySqlBin\mysql.exe" -u root -e "DROP DATABASE IF EXISTS cowfarm_restore;"
Get-Content $tmp -Raw | & "$MySqlBin\mysql.exe" -u root --default-character-set=utf8mb4
$filas = & "$MySqlBin\mysql.exe" -u root -N -e "SELECT COUNT(*) FROM cowfarm_restore.pedidos;"
Write-Host "[+] MySQL restaurado: $filas pedidos" -ForegroundColor Green

# ---------- MongoDB ----------
$arch = Get-ChildItem (Join-Path $PSScriptRoot "mongodb") -Filter *.archive.gz | Sort-Object LastWriteTime -Descending | Select-Object -First 1
$mongorestore = Join-Path $MongoToolsBin "mongorestore.exe"
if ($arch -and (Test-Path $mongorestore)) {
    Write-Host "[*] Restaurando $($arch.Name) en cowfarm_restore..." -ForegroundColor Cyan
    & $mongorestore --uri=$MongoUri --archive=$($arch.FullName) --gzip --drop `
        --nsFrom="cowfarm_datos.*" --nsTo="cowfarm_restore.*"
} else {
    Write-Host "[*] Restaurando el respaldo JSON de MongoDB con Python en cowfarm_restore..." -ForegroundColor Cyan
    $Raiz = Split-Path -Parent $PSScriptRoot
    & python (Join-Path $Raiz "scripts\respaldo_mongodb.py") restaurar
    if ($LASTEXITCODE -ne 0) { throw "La restauración de MongoDB falló" }
}
Write-Host "[+] MongoDB restaurado (revisa en Compass la base cowfarm_restore)" -ForegroundColor Green

$min = [math]::Round(((Get-Date) - $inicio).TotalMinutes, 2)
Write-Host "`n[OK] Prueba de restauración terminada en $min minutos (compáralo con el RTO del plan)." -ForegroundColor Green