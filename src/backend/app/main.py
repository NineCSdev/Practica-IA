from pathlib import Path

from fastapi import FastAPI, HTTPException
from fastapi.staticfiles import StaticFiles

from .grafo import cargar_grafo,calcular_ruta

# da la api para el frontend

app = FastAPI()

FRONTEND = Path(__file__).resolve().parents[2] / "frontend"

grafo, coords = cargar_grafo(dis=False)

@app.get("/api/estaciones")
def estaciones():
    return sorted(coords.keys())

@app.get("/api/ruta")
def ruta(origen: str, destino: str):
    resultado = calcular_ruta(grafo,coords,origen,destino)
    if resultado is None:
        raise HTTPException(status_code=404, detail="Ruta no encontrada")
    return resultado


app.mount("/", StaticFiles(directory=FRONTEND, html=True), name="frontend")