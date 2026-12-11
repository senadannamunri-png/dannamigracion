"""
generar_dataset.py
Genera un dataset sintético de 500 registros x 50 columnas para CowFarm
(marketplace agrícola colombiano). El dataset trae "suciedad" a propósito
(espacios, mayúsculas mezcladas, nulos, fechas en distintos formatos,
valores fuera de rango y duplicados) para que el ETL tenga algo que limpiar.

Uso:  python scripts/generar_dataset.py
Salida: data/raw/cowfarm_raw.csv
"""
import random
import uuid
from datetime import date, timedelta
from pathlib import Path

import numpy as np
import pandas as pd

SEED = 2026
random.seed(SEED)
np.random.seed(SEED)

N = 500
BASE = Path(__file__).resolve().parent.parent
SALIDA = BASE / "data" / "raw" / "cowfarm_raw.csv"

# ---------- Catálogos ----------
FINCAS = [
    ("VEN-001", "Finca La Esperanza", "Cundinamarca", "Fusagasugá", 4.34, -74.36, 1728),
    ("VEN-002", "Hacienda El Roble", "Boyacá", "Tunja", 5.53, -73.36, 2810),
    ("VEN-003", "Granja Los Naranjos", "Tolima", "Ibagué", 4.44, -75.23, 1285),
    ("VEN-004", "Finca Monteverde", "Antioquia", "Rionegro", 6.15, -75.37, 2125),
    ("VEN-005", "Parcela San Isidro", "Meta", "Villavicencio", 4.14, -73.63, 467),
    ("VEN-006", "Finca El Cafetal", "Huila", "Pitalito", 1.85, -76.05, 1318),
    ("VEN-007", "Granja Santa Rosa", "Valle del Cauca", "Palmira", 3.54, -76.30, 1001),
    ("VEN-008", "Finca Buenavista", "Santander", "San Gil", 6.55, -73.13, 1114),
]
PRODUCTOS = [  # codigo, nombre, categoria, unidad, precio_base
    ("PRD-101", "Papa pastusa", "Tubérculos", "kg", 2200),
    ("PRD-102", "Tomate chonto", "Hortalizas", "kg", 3500),
    ("PRD-103", "Café pergamino", "Granos", "kg", 15800),
    ("PRD-104", "Leche cruda", "Lácteos", "litro", 1900),
    ("PRD-105", "Queso campesino", "Lácteos", "kg", 18000),
    ("PRD-106", "Aguacate Hass", "Frutas", "kg", 6500),
    ("PRD-107", "Plátano hartón", "Frutas", "racimo", 12000),
    ("PRD-108", "Mora de Castilla", "Frutas", "kg", 5200),
    ("PRD-109", "Cebolla larga", "Hortalizas", "atado", 2500),
    ("PRD-110", "Huevos AA", "Avícola", "panal", 16500),
]
DISTRIBUIDORES = ["DIS-01", "DIS-02", "DIS-03", "DIS-04"]
VEHICULOS = ["Camión refrigerado", "Furgón", "Camioneta", "Moto de carga"]
CIUDADES = ["Bogotá", "Medellín", "Cali", "Bucaramanga", "Tunja", "Ibagué"]
TIPO_COMPRADOR = ["Persona natural", "Restaurante", "Tienda de barrio", "Supermercado"]
METODOS_PAGO = ["Nequi", "Daviplata", "Tarjeta crédito", "PSE", "Contra entrega"]
ESTADO_PAGO = ["Aprobado", "Pendiente", "Rechazado"]
ESTADO_PEDIDO = ["Entregado", "En camino", "Preparando", "Cancelado"]
CALIDAD = ["Extra", "Primera", "Segunda"]
CANALES = ["Web", "App móvil", "WhatsApp"]
MOTIVOS_DEV = ["Producto dañado", "Llegó tarde", "No coincide con la foto"]


def fecha_sucia(d: date) -> str:
    """Devuelve la fecha en formatos distintos para simular datos de varias fuentes."""
    formato = random.choice(["%Y-%m-%d", "%d/%m/%Y", "%Y/%m/%d"])
    return d.strftime(formato)


def bool_sucio(v: bool) -> str:
    opciones_si = ["Si", "SI", "true", "1", "sí"]
    opciones_no = ["No", "NO", "false", "0", "no"]
    return random.choice(opciones_si if v else opciones_no)


def texto_sucio(t: str) -> str:
    """Mete espacios y cambia mayúsculas al azar."""
    r = random.random()
    if r < 0.15:
        t = f"  {t} "
    elif r < 0.25:
        t = t.lower()
    elif r < 0.30:
        t = t.upper()
    return t


filas = []
for i in range(1, N + 1):
    ven = random.choice(FINCAS)
    prod = random.choice(PRODUCTOS)
    fecha_pedido = date(2026, 1, 1) + timedelta(days=random.randint(0, 330))
    fecha_cosecha = fecha_pedido - timedelta(days=random.randint(1, 10))
    fecha_venc = fecha_cosecha + timedelta(days=random.randint(5, 60))
    fecha_est = fecha_pedido + timedelta(days=random.randint(1, 4))
    fecha_real = fecha_est + timedelta(days=random.randint(-1, 3))

    cantidad = random.randint(1, 80)
    precio = round(prod[4] * random.uniform(0.85, 1.2), 0)
    subtotal = cantidad * precio
    desc = random.choice([0, 0, 0, 5, 10, 15])
    iva = random.choice([0, 5, 19])
    envio = round(random.uniform(5000, 45000), 0)
    total = subtotal * (1 - desc / 100) * (1 + iva / 100) + envio
    devolucion = random.random() < 0.08

    fila = {
        # Identificación (4)
        "id_registro": f"REG-{i:05d}",
        "uuid_transaccion": str(uuid.UUID(int=random.getrandbits(128))),
        "codigo_pedido": f"PED-{2026}{i:05d}",
        "codigo_producto": prod[0],
        # Vendedor / finca (7)
        "id_vendedor": ven[0],
        "nombre_finca": texto_sucio(ven[1]),
        "departamento": texto_sucio(ven[2]),
        "municipio": texto_sucio(ven[3]),
        "latitud": round(ven[4] + random.uniform(-0.05, 0.05), 6),
        "longitud": round(ven[5] + random.uniform(-0.05, 0.05), 6),
        "altitud_m": ven[6] + random.randint(-50, 50),
        # Producto (8)
        "nombre_producto": texto_sucio(prod[1]),
        "categoria": texto_sucio(prod[2]),
        "unidad_medida": prod[3],
        "certificacion_organica": bool_sucio(random.random() < 0.3),
        "calidad_grado": random.choice(CALIDAD),
        "fecha_cosecha": fecha_sucia(fecha_cosecha),
        "fecha_vencimiento": fecha_sucia(fecha_venc),
        "peso_kg": round(random.uniform(0.5, 40), 2),
        # Inventario y costos (4)
        "stock_disponible": random.randint(0, 2000),
        "stock_minimo": random.choice([20, 50, 100]),
        "precio_unitario_cop": precio,
        "costo_produccion_cop": round(precio * random.uniform(0.4, 0.75), 0),
        # Comprador (4)
        "id_comprador": f"COM-{random.randint(1, 120):04d}",
        "tipo_comprador": random.choice(TIPO_COMPRADOR),
        "ciudad_comprador": texto_sucio(random.choice(CIUDADES)),
        "correo_comprador": f"cliente{random.randint(1, 120)}@correo.com",
        # Pedido y pago (9)
        "fecha_pedido": fecha_sucia(fecha_pedido),
        "cantidad": cantidad,
        "subtotal_cop": subtotal,
        "descuento_pct": desc,
        "impuesto_pct": iva,
        "total_cop": round(total, 0),
        "metodo_pago": texto_sucio(random.choice(METODOS_PAGO)),
        "estado_pago": random.choice(ESTADO_PAGO),
        "estado_pedido": random.choice(ESTADO_PEDIDO),
        # Logística (8)
        "id_distribuidor": random.choice(DISTRIBUIDORES),
        "tipo_vehiculo": random.choice(VEHICULOS),
        "distancia_km": round(random.uniform(5, 450), 1),
        "costo_envio_cop": envio,
        "fecha_entrega_estimada": fecha_sucia(fecha_est),
        "fecha_entrega_real": fecha_sucia(fecha_real),
        "temperatura_transporte_c": round(random.uniform(2, 24), 1),
        "humedad_relativa_pct": round(random.uniform(40, 95), 1),
        # Calidad y experiencia (6)
        "calificacion_producto": random.randint(1, 5),
        "resena_texto": random.choice(["Muy fresco", "Buen precio", "Llegó bien", "Regular", ""]),
        "devolucion": bool_sucio(devolucion),
        "motivo_devolucion": random.choice(MOTIVOS_DEV) if devolucion else "",
        "canal_venta": random.choice(CANALES),
        "es_cliente_recurrente": bool_sucio(random.random() < 0.45),
    }
    filas.append(fila)

df = pd.DataFrame(filas)
assert df.shape[1] == 50, f"Se esperaban 50 columnas y hay {df.shape[1]}"

# ---------- Ensuciar a propósito ----------
# 1) Nulos (~3 % en columnas numéricas y de texto)
for col in ["altitud_m", "peso_kg", "temperatura_transporte_c", "humedad_relativa_pct",
            "ciudad_comprador", "metodo_pago", "calificacion_producto", "distancia_km"]:
    idx = df.sample(frac=0.03, random_state=random.randint(0, 9999)).index
    df.loc[idx, col] = np.nan

# 2) Valores fuera de rango
df.loc[df.sample(6, random_state=1).index, "humedad_relativa_pct"] = 135.0
df.loc[df.sample(5, random_state=2).index, "stock_disponible"] = -40
df.loc[df.sample(4, random_state=3).index, "calificacion_producto"] = 9
df.loc[df.sample(3, random_state=4).index, "descuento_pct"] = 150

# 3) Duplicados exactos (se reemplazan las últimas 5 filas por copias de otras)
df.iloc[-5:] = df.iloc[10:15].values

SALIDA.parent.mkdir(parents=True, exist_ok=True)
df.to_csv(SALIDA, index=False, encoding="utf-8")
print(f"[+] Dataset generado: {SALIDA}")
print(f"    {df.shape[0]} filas x {df.shape[1]} columnas")
