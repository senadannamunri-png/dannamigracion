"""
migrar_mongodb.py
Convierte cada registro limpio en un documento JSON anidado y lo inserta en MongoDB.
Aquí va la información flexible: logística, condiciones de transporte, origen y reseñas.
La colección se crea con un validador JSON Schema que obliga los tipos de los campos clave.

Antes de correrlo: tener MongoDB Community Server encendido (servicio "MongoDB" en Windows).
Uso:  python scripts/migrar_mongodb.py
"""
import os
from pathlib import Path

import pandas as pd
from dotenv import load_dotenv
from pymongo import MongoClient

BASE = Path(__file__).resolve().parent.parent
load_dotenv(BASE / ".env")
MONGO_URL = os.getenv("MONGO_URL", "mongodb://localhost:27017/")
MONGO_DB = os.getenv("MONGO_DB", "cowfarm_datos")
COLECCION = "pedidos_logistica"
CSV = BASE / "data" / "clean" / "cowfarm_clean.csv"

VALIDADOR = {
    "$jsonSchema": {
        "bsonType": "object",
        "required": ["id_registro", "codigo_pedido", "origen", "logistica", "fecha_pedido"],
        "properties": {
            "id_registro": {"bsonType": "string"},
            "codigo_pedido": {"bsonType": "string"},
            "fecha_pedido": {"bsonType": "string", "pattern": r"^\d{4}-\d{2}-\d{2}$"},
            "origen": {
                "bsonType": "object",
                "required": ["id_vendedor", "ubicacion"],
                "properties": {
                    "ubicacion": {
                        "bsonType": "object",
                        "required": ["type", "coordinates"],
                        "properties": {"type": {"enum": ["Point"]},
                                       "coordinates": {"bsonType": "array", "minItems": 2, "maxItems": 2}},
                    }
                },
            },
            "logistica": {
                "bsonType": "object",
                "properties": {
                    "distancia_km": {"bsonType": ["double", "int"], "minimum": 0},
                    "condiciones": {
                        "bsonType": "object",
                        "properties": {"humedad_relativa_pct": {"bsonType": ["double", "int"],
                                                                "minimum": 0, "maximum": 100}},
                    },
                },
            },
            "experiencia": {
                "bsonType": "object",
                "properties": {"calificacion": {"bsonType": "int", "minimum": 1, "maximum": 5}},
            },
        },
    }
}


def a_documento(r: dict) -> dict:
    return {
        "id_registro": r["id_registro"],
        "codigo_pedido": r["codigo_pedido"],
        "fecha_pedido": r["fecha_pedido"],
        "origen": {
            "id_vendedor": r["id_vendedor"],
            "finca": r["nombre_finca"],
            "municipio": r["municipio"],
            "departamento": r["departamento"],
            "altitud_m": int(r["altitud_m"]),
            # Formato GeoJSON: [longitud, latitud]
            "ubicacion": {"type": "Point", "coordinates": [float(r["longitud"]), float(r["latitud"])]},
        },
        "producto": {
            "codigo": r["codigo_producto"],
            "nombre": r["nombre_producto"],
            "calidad": r["calidad_grado"],
            "organico": bool(r["certificacion_organica"]),
            "fecha_cosecha": r["fecha_cosecha"],
            "fecha_vencimiento": r["fecha_vencimiento"],
            "peso_kg": float(r["peso_kg"]),
            "inventario": {"stock_disponible": int(r["stock_disponible"]),
                           "stock_minimo": int(r["stock_minimo"])},
        },
        "logistica": {
            "id_distribuidor": r["id_distribuidor"],
            "vehiculo": r["tipo_vehiculo"],
            "distancia_km": float(r["distancia_km"]),
            "fecha_entrega_estimada": r["fecha_entrega_estimada"],
            "fecha_entrega_real": r["fecha_entrega_real"],
            "condiciones": {"temperatura_c": float(r["temperatura_transporte_c"]),
                            "humedad_relativa_pct": float(r["humedad_relativa_pct"])},
        },
        "experiencia": {
            "calificacion": int(r["calificacion_producto"]),
            "resena": r["resena_texto"] or None,
            "devolucion": bool(r["devolucion"]),
            "motivo_devolucion": r["motivo_devolucion"] or None,
            "cliente_recurrente": bool(r["es_cliente_recurrente"]),
        },
    }


def migrar_mongodb(df: pd.DataFrame):
    cliente = MongoClient(MONGO_URL, serverSelectionTimeoutMS=5000)
    db = cliente[MONGO_DB]
    if COLECCION in db.list_collection_names():
        db.drop_collection(COLECCION)  # permite correr el script varias veces
    col = db.create_collection(COLECCION, validator=VALIDADOR)
    col.create_index("id_registro", unique=True)
    col.create_index([("origen.ubicacion", "2dsphere")])

    docs = [a_documento(r) for r in df.fillna("").to_dict(orient="records")]
    resultado = col.insert_many(docs)
    print(f"[✓] Migración a MongoDB exitosa. Documentos insertados: {len(resultado.inserted_ids)}")


if __name__ == "__main__":
    datos = pd.read_csv(CSV, encoding="utf-8", keep_default_na=False)
    print(f"[*] Migrando {len(datos)} registros a MongoDB...")
    migrar_mongodb(datos)
