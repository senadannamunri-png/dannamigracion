# Informe técnico: procesamiento, migración y respaldo de datos de CowFarm

**Presentado por:** Danna Muñoz Rincón
**Programa:** Tecnólogo en Análisis y Desarrollo de Software (ADSO)
**Centro:** Centro de Gestión de Mercados, Logística y Tecnologías de la Información — SENA, Regional Distrito Capital
**Fecha:** diciembre de 2026

---

## Resumen

Este informe documenta el tratamiento de los datos de **CowFarm**, un marketplace web (FastAPI) donde productores agrícolas colombianos venden sus productos a personas, restaurantes y tiendas. Se construyó un dataset de 500 registros y 50 columnas, se depuró con un pipeline ETL en Python, se migró a una arquitectura de persistencia políglota (MySQL para lo transaccional y MongoDB para la información logística y flexible) y se formuló un plan de respaldo basado en la regla 3-2-1, con scripts que generan los respaldos y prueban su restauración. Todo el código y las evidencias están en el repositorio del proyecto.

---

## 1. Dataset de CowFarm

El dataset simula las ventas de la plataforma durante 2026: cada fila es un pedido de un producto, con datos de la finca que lo vende, el comprador, el pago, el transporte y la experiencia del cliente. Lo genera `scripts/generar_dataset.py` con semilla fija (2026), de modo que siempre produce los mismos datos.

Para que el ETL tuviera trabajo real, se introdujeron errores a propósito: espacios y mayúsculas inconsistentes, fechas en tres formatos (`2026-03-05`, `05/03/2026`, `2026/03/05`), booleanos escritos de diez formas (`Si`, `SI`, `true`, `1`, `no`…), cerca de 3 % de nulos, valores imposibles (humedad de 135 %, stock negativo, calificación 9 sobre 5, descuento de 150 %) y 5 filas duplicadas.

### 1.1 Diccionario de datos (50 columnas)

| Grupo | Columnas | Tipo | Descripción |
|---|---|---|---|
| Identificación (4) | id_registro, uuid_transaccion, codigo_pedido, codigo_producto | VARCHAR / UUID | Llaves del registro, la transacción, el pedido y el producto |
| Vendedor / finca (7) | id_vendedor, nombre_finca, departamento, municipio, latitud, longitud, altitud_m | VARCHAR / FLOAT / INT | Origen del producto y ubicación GPS (WGS84) |
| Producto (8) | nombre_producto, categoria, unidad_medida, certificacion_organica, calidad_grado, fecha_cosecha, fecha_vencimiento, peso_kg | VARCHAR / BOOL / DATE / FLOAT | Ficha del producto y su frescura |
| Inventario y costos (4) | stock_disponible, stock_minimo, precio_unitario_cop, costo_produccion_cop | INT / DECIMAL | Existencias y precios en pesos colombianos |
| Comprador (4) | id_comprador, tipo_comprador, ciudad_comprador, correo_comprador | VARCHAR | Quién compra y desde dónde |
| Pedido y pago (9) | fecha_pedido, cantidad, subtotal_cop, descuento_pct, impuesto_pct, total_cop, metodo_pago, estado_pago, estado_pedido | DATE / INT / DECIMAL / VARCHAR | Transacción comercial (Nequi, Daviplata, PSE, tarjeta, contra entrega) |
| Logística (8) | id_distribuidor, tipo_vehiculo, distancia_km, costo_envio_cop, fecha_entrega_estimada, fecha_entrega_real, temperatura_transporte_c, humedad_relativa_pct | VARCHAR / FLOAT / DATE | Entrega y condiciones de la cadena de frío |
| Experiencia (6) | calificacion_producto, resena_texto, devolucion, motivo_devolucion, canal_venta, es_cliente_recurrente | INT / TEXT / BOOL | Satisfacción y fidelización |

### 1.2 Muestra del dataset limpio

| id_registro | nombre_finca | nombre_producto | cantidad | total_cop | estado_pedido |
|---|---|---|---|---|---|
| REG-00001 | Hacienda El Roble | Aguacate Hass | 77 | 630,942 | Preparando |
| REG-00002 | Finca Buenavista | Plátano Hartón | 62 | 925,459 | Cancelado |
| REG-00003 | Finca El Cafetal | Mora De Castilla | 24 | 174,982 | En Camino |
| REG-00004 | Granja Los Naranjos | Cebolla Larga | 10 | 44,959 | Cancelado |
| REG-00005 | Parcela San Isidro | Plátano Hartón | 40 | 484,969 | Preparando |

---

## 2. Proceso ETL

El pipeline está en `scripts/etl_pipeline.py` y usa Pandas.

**Extracción.** Lee `data/raw/cowfarm_raw.csv` en UTF-8 y registra filas y columnas recibidas.

**Transformación.** Aplica estas reglas, en este orden:

1. Elimina filas duplicadas exactas.
2. Normaliza textos: quita espacios sobrantes y los deja en formato título ("  tomate chonto " → "Tomate Chonto").
3. Convierte los booleanos a 0/1 reconociendo todas las variantes escritas.
4. Convierte las fechas a ISO 8601 (`AAAA-MM-DD`) probando cada formato conocido por separado. Se evitó el parseo automático porque, al probarlo, convertía `2026/03/05` en 3 de mayo en lugar de 5 de marzo.
5. Marca como nulos los valores fuera de rango (humedad fuera de 0–100, stock negativo, calificación fuera de 1–5, descuento fuera de 0–100).
6. Imputa los nulos numéricos con la **mediana de la categoría del producto** (por ejemplo, el peso faltante de un queso se completa con la mediana de los lácteos, no con la de todos los productos) y los textos obligatorios con "Desconocido".
7. Ajusta tipos enteros y agrega la columna derivada `margen_pct`.

**Carga.** Guarda `data/clean/cowfarm_clean.csv` y un `reporte_etl.txt` con las cifras del proceso.

### 2.1 Resultados

| Indicador | Valor |
|---|---|
| Registros de entrada | 500 × 50 columnas |
| Duplicados eliminados | 5 |
| Valores fuera de rango corregidos | 18 (humedad 6, stock 5, calificación 4, descuento 3) |
| Nulos numéricos imputados | 105 |
| Nulos de texto reemplazados | 30 |
| Registros de salida | 495 × 51 columnas |
| Nulos restantes | 0 |

---

## 3. Migración a MySQL y MongoDB

CowFarm usa **persistencia políglota**: cada tipo de dato va al motor que mejor lo maneja.

### 3.1 MySQL (relacional, 3FN)

`sql/schema.sql` crea la base `cowfarm_datos` con cinco tablas: `vendedores`, `productos`, `compradores`, `distribuidores` (catálogos) y `pedidos` (tabla de hechos), unidas por llaves foráneas. Así los datos de una finca se guardan una sola vez y no se repiten en cada pedido. La tabla `pedidos` tiene restricciones `CHECK` (cantidad mayor que 0, descuento entre 0 y 100), un `UNIQUE` sobre el UUID e índices por fecha y estado.

`scripts/migrar_mysql.py` lee el CSV limpio, separa los catálogos sin duplicados y carga todo con SQLAlchemy en lotes de 100 dentro de una sola transacción: si algo falla, no queda nada a medias.

| Tabla | Filas cargadas |
|---|---|
| vendedores | 8 |
| productos | 10 |
| compradores | 115 |
| distribuidores | 4 |
| pedidos | 495 |

### 3.2 MongoDB (documentos)

`scripts/migrar_mongodb.py` convierte cada fila en un documento anidado de la colección `pedidos_logistica`, con los subdocumentos `origen`, `producto`, `logistica` y `experiencia`. La ubicación de la finca se guarda en formato **GeoJSON** con índice `2dsphere`, lo que permite consultas como "fincas a menos de 50 km de Bogotá".

```json
{
  "id_registro": "REG-00001",
  "codigo_pedido": "PED-202600001",
  "fecha_pedido": "2026-09-15",
  "origen": {
    "finca": "Hacienda El Roble",
    "municipio": "Tunja",
    "ubicacion": { "type": "Point", "coordinates": [-73.328324, 5.491074] }
  },
  "producto": { "nombre": "Aguacate Hass", "calidad": "Extra", "organico": false },
  "logistica": {
    "vehiculo": "Camioneta",
    "distancia_km": 166.8,
    "condiciones": { "temperatura_c": 10.8, "humedad_relativa_pct": 72.2 }
  }
}
```

La colección se crea con un **validador JSON Schema** que exige los campos clave, el formato de fecha, las coordenadas como arreglo de dos números, la humedad entre 0 y 100 y la calificación entre 1 y 5. Además tiene un índice único sobre `id_registro`.

### 3.3 Verificación

`scripts/verificar_migracion.py` compara origen y destinos:

- Total de pedidos en MySQL y de documentos en MongoDB igual a las 495 filas del CSV.
- Número de vendedores, productos y compradores igual a los valores distintos del CSV.
- Cero pedidos con llave foránea huérfana (`LEFT JOIN … IS NULL`).
- Suma de `total_cop` idéntica en CSV y MySQL.
- Cero documentos con humedad mayor a 100 % y `id_registro` sin repetir en MongoDB.

> Evidencia: pega aquí la captura de la salida del script.

---

## 4. Metodología del plan de respaldo

El plan sigue la **regla 3-2-1**, recomendada en la guía de contingencia NIST SP 800-34 y alineada con los controles de respaldo de ISO/IEC 27001:

- **3 copias**: la base en producción y dos respaldos.
- **2 medios distintos**: disco local del servidor y un disco externo o NAS.
- **1 copia fuera del sitio**: almacenamiento en la nube (por ejemplo, Google Drive institucional o un bucket cifrado).

Se combinan tres tipos de respaldo:

| Tipo | Qué copia | Frecuencia en CowFarm |
|---|---|---|
| Completo | Toda la base (`mysqldump` y `mongodump`) | Semanal, domingo 00:00 |
| Diferencial | Lo que cambió desde el último completo | Miércoles 01:00 |
| Incremental | Lo que cambió desde el último respaldo de cualquier tipo (binlog de MySQL y oplog de MongoDB) | Diario, 01:00 |

Los respaldos completos se automatizan con `backups/respaldo.ps1`, que además calcula un hash SHA-256 de cada archivo, lo anota en `bitacora_respaldos.csv` y borra los respaldos locales con más de 7 días. La restauración se prueba con `backups/restaurar_prueba.ps1`, que restaura el último respaldo en una base aparte (`cowfarm_restore`), cuenta los registros y mide el tiempo para compararlo con el RTO.

---

## 5. Formato diligenciado del plan de respaldo

| Componente | Especificación |
|---|---|
| Sistema | CowFarm — Marketplace agrícola (FastAPI + MySQL + MongoDB) |
| Datos respaldados | Base MySQL `cowfarm_datos` (5 tablas), base MongoDB `cowfarm_datos` (colección `pedidos_logistica`), código fuente en GitHub |
| Entornos | Producción y pruebas |
| Respaldo completo | Semanal, domingos 00:00 (UTC-5) |
| Respaldo diferencial | Semanal, miércoles 01:00 |
| Respaldo incremental | Diario, 01:00, a partir de binlog y oplog |
| Herramientas | `mysqldump`, `mongodump`, `mongoexport`, PowerShell, Programador de tareas de Windows |
| Medios | Medio 1: disco local · Medio 2: disco externo/NAS · Fuera del sitio: nube cifrada |
| Ventana de respaldo | 00:00 – 03:00 (mínimo tráfico de compradores) |
| RTO (tiempo objetivo de recuperación) | ≤ 2 horas |
| RPO (pérdida máxima de datos) | ≤ 24 horas con respaldos diarios; ≤ 1 hora si se habilita la copia de binlog/oplog cada hora |
| Seguridad | Archivos comprimidos y cifrados (AES-256) antes de subirlos a la nube; transferencia por HTTPS/TLS; el archivo `.env` con credenciales nunca se sube al repositorio |
| Integridad | Hash SHA-256 de cada respaldo registrado en bitácora |
| Pruebas de restauración | Mensual, en base aislada `cowfarm_restore` |
| Retención | Diarios: 7 días · Semanales: 4 semanas · Mensuales: 12 meses |
| Responsable | Administrador(a) de base de datos del equipo CowFarm |

---

## 6. Enlaces del proyecto

Repositorio: https://github.com/senadannamunri-png/dannamigracion

- Dataset original: https://github.com/senadannamunri-png/dannamigracion/blob/main/data/raw/cowfarm_raw.csv
- Dataset limpio: https://github.com/senadannamunri-png/dannamigracion/blob/main/data/clean/cowfarm_clean.csv
- Pipeline ETL: https://github.com/senadannamunri-png/dannamigracion/blob/main/scripts/etl_pipeline.py
- Esquema relacional: https://github.com/senadannamunri-png/dannamigracion/blob/main/sql/schema.sql
- Respaldos MySQL: https://github.com/senadannamunri-png/dannamigracion/tree/main/backups/mysql
- Respaldos MongoDB: https://github.com/senadannamunri-png/dannamigracion/tree/main/backups/mongodb
- Scripts de respaldo: https://github.com/senadannamunri-png/dannamigracion/tree/main/backups

---

## 7. Referencias

International Organization for Standardization. (2022). *ISO/IEC 27001:2022 Information security, cybersecurity and privacy protection — Information security management systems — Requirements*. ISO.

McKinney, W. (2022). *Python for data analysis: Data wrangling with pandas, NumPy, and Jupyter* (3.ª ed.). O'Reilly Media.

MongoDB, Inc. (s. f.). *Schema validation*. MongoDB Manual. https://www.mongodb.com/docs/manual/core/schema-validation/

MongoDB, Inc. (s. f.). *mongodump*. MongoDB Database Tools. https://www.mongodb.com/docs/database-tools/mongodump/

Oracle Corporation. (s. f.). *mysqldump — A database backup program*. MySQL 8.4 Reference Manual. https://dev.mysql.com/doc/refman/8.4/en/mysqldump.html

Swanson, M., Bowen, P., Phillips, A. W., Gallup, D., & Lynes, D. (2010). *Contingency planning guide for federal information systems* (NIST SP 800-34 Rev. 1). National Institute of Standards and Technology. https://doi.org/10.6028/NIST.SP.800-34r1

The pandas development team. (s. f.). *pandas documentation*. https://pandas.pydata.org/docs/
