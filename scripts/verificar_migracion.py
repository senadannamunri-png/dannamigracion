"""
verificar_migracion.py
Compara el CSV limpio contra lo que quedó en MySQL y MongoDB (conciliación).
Uso:  python scripts/verificar_migracion.py
"""
import os
from pathlib import Path

import pandas as pd
from dotenv import load_dotenv
from pymongo import MongoClient
from sqlalchemy import create_engine, text

BASE = Path(__file__).resolve().parent.parent
load_dotenv(BASE / ".env")
MYSQL_URL = os.getenv("MYSQL_URL", "mysql+pymysql://root:@localhost:3306/cowfarm_datos")
MONGO_URL = os.getenv("MONGO_URL", "mongodb://localhost:27017/")
MONGO_DB = os.getenv("MONGO_DB", "cowfarm_datos")

df = pd.read_csv(BASE / "data" / "clean" / "cowfarm_clean.csv")
origen = len(df)
ok = True


def check(nombre, esperado, obtenido):
    global ok
    estado = "OK " if esperado == obtenido else "ERROR"
    ok &= esperado == obtenido
    print(f"  [{estado}] {nombre:<45} esperado={esperado:<6} obtenido={obtenido}")


print("== MySQL ==")
engine = create_engine(MYSQL_URL)
with engine.connect() as con:
    q = lambda s: con.execute(text(s)).scalar()
    check("Total pedidos (COUNT(*))", origen, q("SELECT COUNT(*) FROM pedidos"))
    check("Vendedores distintos", df.id_vendedor.nunique(), q("SELECT COUNT(*) FROM vendedores"))
    check("Productos distintos", df.codigo_producto.nunique(), q("SELECT COUNT(*) FROM productos"))
    check("Compradores distintos", df.id_comprador.nunique(), q("SELECT COUNT(*) FROM compradores"))
    check("Pedidos sin vendedor (FK huérfana)", 0, q(
        "SELECT COUNT(*) FROM pedidos p LEFT JOIN vendedores v USING(id_vendedor) WHERE v.id_vendedor IS NULL"))
    check("Suma total_cop (redondeada)", round(df.total_cop.sum()),
          round(float(q("SELECT SUM(total_cop) FROM pedidos"))))

print("== MongoDB ==")
col = MongoClient(MONGO_URL, serverSelectionTimeoutMS=5000)[MONGO_DB]["pedidos_logistica"]
check("Total documentos", origen, col.count_documents({}))
check("Documentos con humedad > 100", 0, col.count_documents({"logistica.condiciones.humedad_relativa_pct": {"$gt": 100}}))
check("id_registro únicos", origen, len(col.distinct("id_registro")))

print("\nRESULTADO:", "✓ Migración conciliada sin pérdida de datos" if ok else "✗ Hay diferencias, revisa arriba")
