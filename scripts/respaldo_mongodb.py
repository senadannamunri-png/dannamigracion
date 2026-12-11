"""
respaldo_mongodb.py
Respaldo y restauración de MongoDB usando solo Python (pymongo), para cuando
no están instaladas las MongoDB Database Tools (mongodump / mongorestore).

Uso:
  python scripts/respaldo_mongodb.py respaldar
      -> backups/mongodb/cowfarm_mongo_AAAAMMDD_HHMM.json  (Extended JSON, conserva tipos)
  python scripts/respaldo_mongodb.py restaurar
      -> restaura el respaldo .json más reciente en la base cowfarm_restore
"""
import hashlib
import os
import sys
from datetime import datetime
from pathlib import Path

from bson import json_util
from dotenv import load_dotenv
from pymongo import MongoClient

BASE = Path(__file__).resolve().parent.parent
load_dotenv(BASE / ".env")
MONGO_URL = os.getenv("MONGO_URL", "mongodb://localhost:27017/")
MONGO_DB = os.getenv("MONGO_DB", "cowfarm_datos")
DIR = BASE / "backups" / "mongodb"


def respaldar():
    db = MongoClient(MONGO_URL, serverSelectionTimeoutMS=5000)[MONGO_DB]
    respaldo = {"base": MONGO_DB, "fecha": datetime.now().isoformat(), "colecciones": {}}
    for nombre in db.list_collection_names():
        info = db.command("listCollections", filter={"name": nombre})["cursor"]["firstBatch"][0]
        respaldo["colecciones"][nombre] = {
            "opciones": info.get("options", {}),            # incluye el validador JSON Schema
            "indices": list(db[nombre].list_indexes()),
            "documentos": list(db[nombre].find()),
        }
    DIR.mkdir(parents=True, exist_ok=True)
    archivo = DIR / f"cowfarm_mongo_{datetime.now():%Y%m%d_%H%M}.json"
    archivo.write_text(json_util.dumps(respaldo, indent=2, ensure_ascii=False), encoding="utf-8")
    sha = hashlib.sha256(archivo.read_bytes()).hexdigest().upper()
    total = sum(len(c["documentos"]) for c in respaldo["colecciones"].values())
    print(f"[+] {archivo}  documentos={total}  SHA256={sha}")
    return archivo, sha


def restaurar(destino="cowfarm_restore"):
    archivos = sorted(DIR.glob("cowfarm_mongo_*.json"), key=lambda p: p.stat().st_mtime)
    if not archivos:
        sys.exit("No hay respaldos .json de MongoDB; corre primero el respaldo.")
    archivo = archivos[-1]
    respaldo = json_util.loads(archivo.read_text(encoding="utf-8"))
    cliente = MongoClient(MONGO_URL, serverSelectionTimeoutMS=5000)
    cliente.drop_database(destino)
    db = cliente[destino]
    for nombre, c in respaldo["colecciones"].items():
        db.create_collection(nombre, **c["opciones"])
        if c["documentos"]:
            db[nombre].insert_many(c["documentos"])
        for idx in c["indices"]:
            if idx["name"] != "_id_":
                opciones = {k: v for k, v in idx.items() if k not in ("key", "v", "ns")}
                db[nombre].create_index(list(idx["key"].items()), **opciones)
        print(f"[+] {destino}.{nombre}: {db[nombre].count_documents({})} documentos restaurados")
    print(f"[+] Restaurado desde {archivo.name}")


if __name__ == "__main__":
    accion = sys.argv[1] if len(sys.argv) > 1 else "respaldar"
    respaldar() if accion == "respaldar" else restaurar()