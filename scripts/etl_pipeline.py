"""
etl_pipeline.py
Extracción, transformación y limpieza del dataset de CowFarm.

Uso:  python scripts/etl_pipeline.py
Entrada: data/raw/cowfarm_raw.csv
Salida:  data/clean/cowfarm_clean.csv  y  data/clean/reporte_etl.txt
"""
from pathlib import Path

import numpy as np
import pandas as pd

BASE = Path(__file__).resolve().parent.parent
ENTRADA = BASE / "data" / "raw" / "cowfarm_raw.csv"
SALIDA = BASE / "data" / "clean" / "cowfarm_clean.csv"
REPORTE = BASE / "data" / "clean" / "reporte_etl.txt"

COLS_FECHA = ["fecha_cosecha", "fecha_vencimiento", "fecha_pedido",
              "fecha_entrega_estimada", "fecha_entrega_real"]
COLS_BOOL = ["certificacion_organica", "devolucion", "es_cliente_recurrente"]
# Columnas de texto que pueden ir vacías sin que eso sea un error
COLS_OPCIONALES = ["resena_texto", "motivo_devolucion"]
RANGOS = {  # columna: (mínimo, máximo)
    "humedad_relativa_pct": (0, 100),
    "stock_disponible": (0, None),
    "calificacion_producto": (1, 5),
    "descuento_pct": (0, 100),
}

VALORES_SI = {"SI", "SÍ", "TRUE", "1", "YES"}


def extraer(ruta: Path) -> pd.DataFrame:
    df = pd.read_csv(ruta, encoding="utf-8", keep_default_na=True)
    print(f"[*] Extracción: {len(df)} filas, {len(df.columns)} columnas")
    return df


def transformar(df: pd.DataFrame, log: list) -> pd.DataFrame:
    df = df.copy()

    # 1. Duplicados
    antes = len(df)
    df = df.drop_duplicates()
    log.append(f"Duplicados eliminados: {antes - len(df)}")

    # 2. Normalizar textos: quitar espacios y dejar 'Tipo Título'
    texto = [c for c in df.select_dtypes(include=["object", "string"]).columns
             if c not in COLS_FECHA + COLS_BOOL and not c.startswith(("id_", "uuid", "codigo", "correo"))]
    for c in texto:
        df[c] = df[c].astype("string").str.strip().str.title()
    log.append(f"Columnas de texto normalizadas: {len(texto)}")

    # 3. Booleanos -> 0 / 1
    for c in COLS_BOOL:
        df[c] = df[c].astype(str).str.strip().str.upper().isin(VALORES_SI).astype(int)
    log.append(f"Columnas booleanas convertidas a 0/1: {', '.join(COLS_BOOL)}")

    # 4. Fechas en distintos formatos -> ISO 8601 (AAAA-MM-DD)
    #    Se prueba cada formato conocido; así 05/03/2026 nunca se confunde con 2026/05/03.
    for c in COLS_FECHA:
        resultado = pd.Series(pd.NaT, index=df.index)
        for formato in ["%Y-%m-%d", "%d/%m/%Y", "%Y/%m/%d"]:
            intento = pd.to_datetime(df[c], format=formato, errors="coerce")
            resultado = resultado.fillna(intento)
        df[c] = resultado.dt.strftime("%Y-%m-%d")
    log.append(f"Fechas convertidas a ISO 8601: {len(COLS_FECHA)} columnas")

    # 5. Valores fuera de rango -> se marcan como nulos para imputarlos después
    for c, (mn, mx) in RANGOS.items():
        mask = pd.Series(False, index=df.index)
        if mn is not None:
            mask |= df[c] < mn
        if mx is not None:
            mask |= df[c] > mx
        log.append(f"Fuera de rango en {c}: {int(mask.sum())}")
        df.loc[mask, c] = np.nan

    # 6. Imputar nulos: numéricos con la mediana de su categoría, textos con 'Desconocido'
    num = df.select_dtypes(include=np.number).columns
    nulos_num = int(df[num].isna().sum().sum())
    for c in num:
        df[c] = df[c].fillna(df.groupby("categoria")[c].transform("median")).fillna(df[c].median())
    obligatorias = [c for c in texto if c not in COLS_OPCIONALES]
    nulos_txt = int(df[obligatorias].isna().sum().sum())
    df[obligatorias] = df[obligatorias].fillna("Desconocido")
    df[COLS_OPCIONALES] = df[COLS_OPCIONALES].fillna("")
    log.append(f"Nulos numéricos imputados con mediana por categoría: {nulos_num}")
    log.append(f"Nulos de texto reemplazados por 'Desconocido': {nulos_txt}")

    # 7. Tipos enteros donde corresponde
    for c in ["altitud_m", "stock_disponible", "stock_minimo", "cantidad",
              "descuento_pct", "impuesto_pct", "calificacion_producto"]:
        df[c] = df[c].round().astype(int)

    # 8. Columna derivada: margen de ganancia
    df["margen_pct"] = ((df["precio_unitario_cop"] - df["costo_produccion_cop"])
                        / df["precio_unitario_cop"] * 100).round(2)
    return df


def run_etl() -> pd.DataFrame:
    log = []
    df = extraer(ENTRADA)
    log.append(f"Registros de entrada: {len(df)} | Columnas: {len(df.columns)}")
    df = transformar(df, log)
    log.append(f"Registros de salida: {len(df)} | Columnas: {len(df.columns)}")
    log.append(f"Nulos restantes: {int(df.isna().sum().sum())}")

    SALIDA.parent.mkdir(parents=True, exist_ok=True)
    df.to_csv(SALIDA, index=False, encoding="utf-8")
    REPORTE.write_text("REPORTE ETL - CowFarm\n" + "\n".join(log) + "\n", encoding="utf-8")
    print("\n".join("    " + l for l in log))
    print(f"[+] ETL completado -> {SALIDA}")
    return df


if __name__ == "__main__":
    run_etl()
