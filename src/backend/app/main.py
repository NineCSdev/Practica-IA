from pathlib import Path

from fastapi import FastAPI, HTTPException
from fastapi.staticfiles import StaticFiles

from .grafo import cargar_grafo,cargar_mapa,cargar_nombres
from .algoritmo import calcular_ruta

# da la api para el frontend

app = FastAPI()

FRONTEND = Path(__file__).resolve().parents[2] / "frontend"

grafo, coords = cargar_grafo(accesibilidad=False)
grafo_accesible, _ = cargar_grafo(accesibilidad=True)
datos_mapa = cargar_mapa()
nombres = cargar_nombres()

@app.get("/api/estaciones")
def estaciones():
    # una entrada por lugar de metro.json, con su nombre real
    return sorted(estacion["nombre"] for estacion in datos_mapa["estaciones"])

@app.get("/api/mapa")
def mapa():
    return datos_mapa

@app.get("/api/ruta")
def ruta(origen: str, destino: str, accesibilidad: bool):
    grafoEnUso = grafo_accesible if accesibilidad else grafo

    resultado = calcular_ruta(grafoEnUso,coords,nombres,origen,destino)

    if resultado is None:
        raise HTTPException(status_code=404, detail="Ruta no encontrada")
    return resultado


app.mount("/", StaticFiles(directory=FRONTEND, html=True), name="frontend")