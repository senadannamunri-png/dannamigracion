# respaldo.ps1 — Respaldo completo de MySQL (XAMPP) y MongoDB para CowFarm
# Uso (desde la carpeta del proyecto, en PowerShell):
#     powershell -ExecutionPolicy Bypass -File .\backups\respaldo.ps1
#
# Genera:
#   backups\mysql\cowfarm_mysql_AAAAMMDD_HHmm.sql        (dump completo de MySQL)
#   backups\mongodb\cowfarm_mongo_AAAAMMDD_HHmm.archive.gz (mongodump comprimido)
#   backups\mongodb\cowfarm_mongo_AAAAMMDD_HHmm.json      (export legible en JSON)
# y borra respaldos con más de $DiasRetencion días.

$ErrorActionPreference = "Stop"

# ---------- Configuración (ajústala si tus rutas son distintas) ----------
$MySqlBin       = "C:\xampp\mysql\bin"
$MySqlUser      = "root"
$MySqlPassword  = ""              # XAMPP trae root sin contraseña
$BaseDatos      = "cowfarm_datos"
$MongoUri       = "mongodb://localhost:27017"
$MongoToolsBin  = "C:\Program Files\MongoDB\Tools\100\bin"
$DiasRetencion  = 7
# --------------------------------------------------------------------------

$Raiz    = Split-Path -Parent $PSScriptRoot
$Fecha   = Get-Date -Format "yyyyMMdd_HHmm"
$DirSql  = Join-Path $PSScriptRoot "mysql"
$DirMongo = Join-Path $PSScriptRoot "mongodb"
New-Item -ItemType Directory -Force -Path $DirSql, $DirMongo | Out-Null

function Buscar-Exe($nombre, $carpeta) {
    $cmd = Get-Command $nombre -ErrorAction SilentlyContinue
    if ($cmd) { return $cmd.Source }
    $ruta = Join-Path $carpeta "$nombre.exe"
    if (Test-Path $ruta) { return $ruta }
    throw "No encontré $nombre. Revisa la ruta '$carpeta' en la configuración del script."
}

# ---------- 1. MySQL ----------
Write-Host "[*] Respaldando MySQL ($BaseDatos)..." -ForegroundColor Cyan
$mysqldump = Buscar-Exe "mysqldump" $MySqlBin
$archivoSql = Join-Path $DirSql "cowfarm_mysql_$Fecha.sql"
$argsDump = @("-u", $MySqlUser, "--databases", $BaseDatos, "--routines", "--triggers",
              "--single-transaction", "--default-character-set=utf8mb4", "--result-file=$archivoSql")
if ($MySqlPassword -ne "") { $argsDump = @("-p$MySqlPassword") + $argsDump }
& $mysqldump @argsDump
if ($LASTEXITCODE -ne 0) { throw "mysqldump falló (¿está encendido MySQL en XAMPP?)" }
$hashSql = (Get-FileHash $archivoSql -Algorithm SHA256).Hash
Write-Host "[+] $archivoSql  SHA256=$hashSql" -ForegroundColor Green

# ---------- 2. MongoDB ----------
Write-Host "[*] Respaldando MongoDB ($BaseDatos)..." -ForegroundColor Cyan
$tieneTools = $true
try { $mongodump = Buscar-Exe "mongodump" $MongoToolsBin } catch { $tieneTools = $false }

if ($tieneTools) {
    # Opción A: herramientas oficiales (mongodump + mongoexport)
    $mongoexport = Buscar-Exe "mongoexport" $MongoToolsBin
    $archivoMongo = Join-Path $DirMongo "cowfarm_mongo_$Fecha.archive.gz"
    & $mongodump --uri=$MongoUri --db=$BaseDatos --archive=$archivoMongo --gzip
    if ($LASTEXITCODE -ne 0) { throw "mongodump falló (¿está encendido el servicio MongoDB?)" }
    $archivoJson = Join-Path $DirMongo "cowfarm_mongo_$Fecha.json"
    & $mongoexport --uri=$MongoUri --db=$BaseDatos --collection=pedidos_logistica --jsonArray --pretty --out=$archivoJson
} else {
    # Opción B: sin Database Tools, respaldo en JSON con Python (pymongo)
    Write-Host "    (No están las MongoDB Database Tools: se usa el respaldo con Python)" -ForegroundColor Yellow
    & python (Join-Path $Raiz "scripts\respaldo_mongodb.py") respaldar
    if ($LASTEXITCODE -ne 0) { throw "El respaldo de MongoDB con Python falló (¿está encendido MongoDB?)" }
    $archivoMongo = (Get-ChildItem $DirMongo -Filter "cowfarm_mongo_*.json" | Sort-Object LastWriteTime -Descending | Select-Object -First 1).FullName
}
$hashMongo = (Get-FileHash $archivoMongo -Algorithm SHA256).Hash
Write-Host "[+] $archivoMongo  SHA256=$hashMongo" -ForegroundColor Green

# ---------- 3. Bitácora ----------
$log = Join-Path $PSScriptRoot "bitacora_respaldos.csv"
if (-not (Test-Path $log)) { "fecha,tipo,archivo,sha256" | Out-File $log -Encoding utf8 }
"$Fecha,MySQL-completo,$(Split-Path -Leaf $archivoSql),$hashSql"   | Out-File $log -Append -Encoding utf8
"$Fecha,Mongo-completo,$(Split-Path -Leaf $archivoMongo),$hashMongo" | Out-File $log -Append -Encoding utf8

# ---------- 4. Retención ----------
$limite = (Get-Date).AddDays(-$DiasRetencion)
Get-ChildItem $DirSql, $DirMongo -File | Where-Object { $_.LastWriteTime -lt $limite } | ForEach-Object {
    Write-Host "[-] Borrando respaldo antiguo: $($_.Name)"
    Remove-Item $_.FullName
}

Write-Host "`n[OK] Respaldo completo terminado." -ForegroundColor Green