import heapq
import json
import math
from pathlib import Path

def a_estrella(grafo, heuristica, inicio, meta):
    """
    grafo: dict {nodo: {vecino: coste_arista}}
    heuristica: dict {nodo: estimacion_a_meta}
    """
    cola_prioridad = [(heuristica.get(inicio, 0), 0, inicio, [inicio])]
    mejor_coste_g = {inicio: 0}

    while cola_prioridad:
        f_actual, g_actual, actual, camino = heapq.heappop(cola_prioridad)

        if actual == meta:
            return camino, g_actual

        if g_actual > mejor_coste_g.get(actual, float("inf")):
            continue

        for vecino, coste_arista in grafo.get(actual, {}).items():
            nuevo_g = g_actual + coste_arista
            if nuevo_g < mejor_coste_g.get(vecino, float("inf")):
                mejor_coste_g[vecino] = nuevo_g
                nuevo_f = nuevo_g + heuristica.get(vecino, 0)
                heapq.heappush(
                    cola_prioridad, (nuevo_f, nuevo_g, vecino, camino + [vecino])
                )

    return None, float("inf")

def haversine(lat1,lon1,lat2,lon2):

    """
    lat1: latitud del origen
    lon1: longitud del origen
    lat2: latitud del destino
    lon2: longitud del destino
    """


    lat1 = math.radians(lat1)
    lon1 = math.radians(lon1)

    lat2 = math.radians(lat2)
    lon2 = math.radians(lon2)

    dlat = lat2 - lat1
    dlon = lon2 - lon1

    a = (math.sin(dlat / 2)**2 +
         math.cos(lat1) * math.cos(lat2) *
         math.sin(dlon / 2)**2)

    c = 2 * math.atan2(math.sqrt(a), math.sqrt(1 - a))

    R = 6371  # Radio terrestre en kilómetros

    return R * c

with open(Path(__file__).resolve().parent.parent / "metro.json", "r", encoding="utf-8") as archivo:
    datos = json.load(archivo)
grafo = {}


inicio = "Talleres"
meta = "Universidad"

# Crear todos los nodos
for estacion in datos["estaciones"]:
    grafo[estacion["nombre"]] = {}
    if(estacion["nombre"] == meta):
        lat_m = estacion["lat"]
        lon_m = estacion["lon"]

# Crear las conexiones
for arista in datos["aristas"]:
    desde = arista["desde"]
    hasta = arista["hasta"]
    peso = arista["peso"]

    grafo[desde][hasta] = peso
    grafo[hasta][desde] = peso


heuristica = {}

for estacion in datos["estaciones"]:
    lat = estacion["lat"]
    lon = estacion["lon"]
    heuristica[estacion["nombre"]] = (3600 * haversine(lat,lon,lat_m,lon_m))/30 

ruta, coste = a_estrella(grafo,heuristica,inicio,meta)

print("Ruta:", ruta)
print("Coste:", coste/60)


# lee el metro.json