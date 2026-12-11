"""
migrar_mysql.py
Carga el CSV limpio en MySQL/MariaDB (XAMPP) repartiéndolo en 5 tablas normalizadas (3FN).

Antes de correrlo:
  1. Encender MySQL en el panel de XAMPP.
  2. Ejecutar sql/schema.sql en phpMyAdmin (crea la base cowfarm_datos y las tablas).
  3. Revisar MYSQL_URL en el archivo .env

Uso:  python scripts/migrar_mysql.py
"""
import os
from pathlib import Path

import pandas as pd
from dotenv import load_dotenv
from sqlalchemy import create_engine, text

BASE = Path(__file__).resolve().parent.parent
load_dotenv(BASE / ".env")
MYSQL_URL = os.getenv("MYSQL_URL", "mysql+pymysql://root:@localhost:3306/cowfarm_datos")
CSV = BASE / "data" / "clean" / "cowfarm_clean.csv"

TABLAS = {
    "vendedores": ("id_vendedor", ["id_vendedor", "nombre_finca", "departamento", "municipio",
                                   "latitud", "longitud", "altitud_m"]),
    "productos": ("codigo_producto", ["codigo_producto", "nombre_producto", "categoria", "unidad_medida"]),
    "compradores": ("id_comprador", ["id_comprador", "tipo_comprador", "ciudad_comprador", "correo_comprador"]),
    "distribuidores": ("id_distribuidor", ["id_distribuidor"]),
}
COLS_PEDIDOS = ["id_registro", "uuid_transaccion", "codigo_pedido", "id_vendedor", "codigo_producto",
                "id_comprador", "id_distribuidor", "fecha_pedido", "cantidad", "precio_unitario_cop",
                "costo_produccion_cop", "subtotal_cop", "descuento_pct", "impuesto_pct",
                "costo_envio_cop", "total_cop", "metodo_pago", "estado_pago", "estado_pedido",
                "canal_venta", "margen_pct"]


def migrar_mysql(df: pd.DataFrame, url: str = MYSQL_URL):
    engine = create_engine(url, echo=False)
    with engine.begin() as con:
        # Vaciar en orden inverso a las llaves foráneas para poder correr el script varias veces
        for t in ["pedidos", *reversed(list(TABLAS))]:
            con.execute(text(f"DELETE FROM {t}"))

        # Tablas catálogo: una fila por llave primaria (la primera que aparezca)
        for tabla, (pk, cols) in TABLAS.items():
            cat = df[cols].drop_duplicates(subset=pk, keep="first")
            cat.to_sql(tabla, con, if_exists="append", index=False, chunksize=100)
            print(f"    {tabla:<15} {len(cat):>4} filas")

        # Tabla de hechos
        df[COLS_PEDIDOS].to_sql("pedidos", con, if_exists="append", index=False, chunksize=100)
        print(f"    {'pedidos':<15} {len(df):>4} filas")
    print("[✓] Migración a MySQL finalizada.")


if __name__ == "__main__":
    datos = pd.read_csv(CSV, encoding="utf-8")
    print(f"[*] Migrando {len(datos)} registros a MySQL...")
    migrar_mysql(datos)
