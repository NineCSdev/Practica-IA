from pathlib import Path

from fastapi import FastAPI, HTTPException
from fastapi.staticfiles import StaticFiles

from .grafo import cargar_grafo,calcular_ruta,cargar_mapa

# da la api para el frontend

app = FastAPI()

FRONTEND = Path(__file__).resolve().parents[2] / "frontend"

grafo, coords = cargar_grafo(accesibilidad=False)
grafo_accesible, _ = cargar_grafo(accesibilidad=True)
datos_mapa = cargar_mapa()

@app.get("/api/estaciones")
def estaciones():
    # una entrada por estacion real (sacadas de los nodos _P), con el nombre limpio
    return sorted(estacion["nombre"] for estacion in datos_mapa["estaciones"])

@app.get("/api/mapa")
def mapa():
    return datos_mapa

@app.get("/api/ruta")
def ruta(origen: str, destino: str, accesibilidad: bool):
    grafoEnUso = grafo_accesible if accesibilidad else grafo

    resultado = calcular_ruta(grafoEnUso,coords,datos_mapa["lineas"],origen,destino)

    if resultado is None:
        raise HTTPException(status_code=404, detail="Ruta no encontrada")
    return resultado


app.mount("/", StaticFiles(directory=FRONTEND, html=True), name="frontend")