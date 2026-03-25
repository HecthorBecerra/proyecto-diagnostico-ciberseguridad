"""
app.py — Componente Visualizer del proyecto de análisis estático.

Expone una API REST con FastAPI para consultar el ranking de palabras
extraídas por el Miner y sirve la interfaz web estática.
"""

import json
import os

import uvicorn
from fastapi import FastAPI, Query
from fastapi.responses import JSONResponse
from fastapi.staticfiles import StaticFiles

# ──────────────────────────────────────────────
# Constantes
# ──────────────────────────────────────────────
JSON_PATH: str = "./shared_data/ranking.json"

# ──────────────────────────────────────────────
# Aplicación FastAPI
# ──────────────────────────────────────────────
app: FastAPI = FastAPI(
    title="Visualizer — Ranking de Palabras",
    description="API para consultar el ranking de palabras extraídas del análisis estático de código.",
    version="1.0.0",
)


# ──────────────────────────────────────────────
# Endpoints
# ──────────────────────────────────────────────
@app.get("/api/ranking", summary="Obtener ranking de palabras")
def obtener_ranking(
    top_n: int = Query(default=10, ge=1, description="Cantidad de palabras a retornar"),
) -> list[dict[str, str | int]]:
    """Retorna las palabras más frecuentes del análisis estático.

    Lee el archivo ``ranking.json`` generado por el Miner, ordena las
    palabras de mayor a menor frecuencia y retorna las primeras *top_n*.

    Args:
        top_n: Número máximo de palabras a incluir en la respuesta.

    Returns:
        Lista de diccionarios con las claves ``palabra`` y ``cantidad``,
        ordenada de mayor a menor.  Si el archivo aún no existe,
        retorna una lista vacía.
    """
    # Resolver ruta relativa al directorio de este archivo
    ruta_absoluta: str = os.path.join(os.path.dirname(__file__), JSON_PATH)

    try:
        with open(ruta_absoluta, "r", encoding="utf-8") as archivo:
            datos: dict[str, int] = json.load(archivo)
    except FileNotFoundError:
        return JSONResponse(content=[], status_code=200)
    except json.JSONDecodeError:
        return JSONResponse(content=[], status_code=200)

    # Ordenar de mayor a menor por cantidad
    ranking_ordenado: list[tuple[str, int]] = sorted(
        datos.items(), key=lambda item: item[1], reverse=True
    )

    # Limitar a top_n
    resultado: list[dict[str, str | int]] = [
        {"palabra": palabra, "cantidad": cantidad}
        for palabra, cantidad in ranking_ordenado[:top_n]
    ]

    return resultado


# ──────────────────────────────────────────────
# Archivos estáticos (HTML / JS / CSS)
# ──────────────────────────────────────────────
static_dir: str = os.path.join(os.path.dirname(__file__), "static")
os.makedirs(static_dir, exist_ok=True)
app.mount("/", StaticFiles(directory=static_dir, html=True), name="static")


# ──────────────────────────────────────────────
# Punto de entrada
# ──────────────────────────────────────────────
if __name__ == "__main__":
    uvicorn.run("app:app", host="0.0.0.0", port=8000, reload=True)
