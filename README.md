# CowFarm · Procesamiento, migración y respaldo de datos

Actividad 3 — Tecnólogo en Análisis y Desarrollo de Software (SENA)
Autora: **Danna Muñoz Rincón**

Pipeline completo sobre los datos de **CowFarm**, marketplace agrícola para productores colombianos:

1. Generación de un dataset de **500 registros × 50 columnas** (con errores a propósito).
2. **ETL** en Python/Pandas: limpieza, normalización, fechas ISO, nulos, outliers y duplicados.
3. **Migración políglota**: MySQL (modelo relacional en 3FN) + MongoDB (documentos anidados con validación JSON Schema).
4. **Verificación** (conciliación de conteos y sumas entre origen y destinos).
5. **Plan de respaldo 3-2-1** con scripts de respaldo y prueba de restauración.

📄 Informe técnico: [`docs/informe.md`](docs/informe.md)

---

## Estructura

```
cowfarm-datos/
├── data/
│   ├── raw/cowfarm_raw.csv          ← dataset sucio (500 x 50)
│   └── clean/cowfarm_clean.csv      ← dataset limpio + reporte_etl.txt
├── scripts/
│   ├── generar_dataset.py
│   ├── etl_pipeline.py
│   ├── migrar_mysql.py
│   ├── migrar_mongodb.py
│   └── verificar_migracion.py
├── sql/schema.sql                   ← tablas MySQL en 3FN
├── backups/
│   ├── respaldo.ps1                 ← respaldo completo MySQL + MongoDB
│   ├── restaurar_prueba.ps1         ← prueba de restauración (sandbox)
│   ├── mysql/                       ← dumps .sql
│   └── mongodb/                     ← exports .json
├── docs/informe.md
├── requirements.txt
└── .env.example
```

---

## 1. Qué necesitas instalado (Windows)

| Programa | Para qué | Dónde se consigue |
|---|---|---|
| Python 3.11+ | Correr los scripts | python.org (marca *Add Python to PATH*) |
| VS Code | Editar y usar la terminal | code.visualstudio.com |
| XAMPP | MySQL/MariaDB + phpMyAdmin | apachefriends.org |
| MongoDB Community Server | Base NoSQL (instálalo como servicio) | mongodb.com/try/download/community |
| MongoDB Database Tools | `mongodump`, `mongoexport`, `mongorestore` | mongodb.com/try/download/database-tools |
| MongoDB Compass (opcional) | Ver los documentos gráficamente | viene con el instalador del Server |
| Git | Subir a GitHub | git-scm.com |

## 2. Cómo ejecutarlo

Abre la carpeta del proyecto en **VS Code** → menú *Terminal → New Terminal* (PowerShell).

```powershell
# 1) Entorno virtual e instalación de librerías
python -m venv venv
.\venv\Scripts\Activate.ps1
pip install -r requirements.txt

# 2) Archivo de conexión
copy .env.example .env

# 3) Generar el dataset y limpiarlo
python scripts\generar_dataset.py
python scripts\etl_pipeline.py
```

> Si `Activate.ps1` da error de permisos: `Set-ExecutionPolicy -Scope CurrentUser RemoteSigned`

**MySQL:** abre XAMPP → *Start* en MySQL → entra a `http://localhost/phpmyadmin` → pestaña **SQL** → pega el contenido de `sql/schema.sql` → *Continuar*.

**MongoDB:** verifica que el servicio esté corriendo (abre Compass y conéctate a `mongodb://localhost:27017`).

```powershell
# 4) Migrar y verificar
python scripts\migrar_mysql.py
python scripts\migrar_mongodb.py
python scripts\verificar_migracion.py

# 5) Respaldo y prueba de restauración
powershell -ExecutionPolicy Bypass -File .\backups\respaldo.ps1
powershell -ExecutionPolicy Bypass -File .\backups\restaurar_prueba.ps1
```

Toma capturas de cada salida: son tu evidencia para el informe.

## 3. Resultados del ETL

| Indicador | Valor |
|---|---|
| Registros de entrada | 500 (50 columnas) |
| Duplicados eliminados | 5 |
| Valores fuera de rango corregidos | 18 |
| Nulos numéricos imputados (mediana por categoría) | 105 |
| Nulos de texto → "Desconocido" | 30 |
| Registros de salida | 495 (51 columnas, incluye `margen_pct`) |
| Nulos restantes | 0 |

## Tecnologías

Python · Pandas · SQLAlchemy · PyMySQL · PyMongo · MySQL/MariaDB (XAMPP) · MongoDB · PowerShell
# cowfarm_datos
# migracion-y-copias
# dannamigracion
