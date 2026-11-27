import heapq
import json
import math
from pathlib import Path

def a_estrella(grafo, heuristica, inicio, meta) -> tuple[list|None, float]:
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

def cargar_grafo(dis) -> tuple[dict,dict]:
    """
    Lee metro.json. Devuelve (grafo, coords).
    grafo: {nodo: {vecino: peso_seg}}
    coords: {nodo: (tipo,(lat, lon))}
    """
    with open(Path(__file__).resolve().parent.parent / "metro.json", "r", encoding="utf-8") as archivo:
        datos = json.load(archivo)
    grafo = {}
    coords = {}

    # Crear todos los nodos
    for estacion in datos["estaciones"]:
        grafo[estacion["nombre"]] = {}
        lat = estacion["lat"]
        lon = estacion["lon"]
        coords[estacion["nombre"]] = (0,(lat,lon))

    for estacion in datos["buses"]:
        grafo[estacion["nombre"]] = {}
        lat = estacion["lat"]
        lon = estacion["lon"]
        coords[estacion["nombre"]] = (1,(lat,lon))

    for estacion in datos["intermedios"]:
        grafo[estacion["nombre"]] = {}
        lat = estacion["lat"]
        lon = estacion["lon"]
        coords[estacion["nombre"]] = (2,(lat,lon))

    # Crear las conexiones

    for arista in datos["aristas"]:
        desde = arista["desde"]
        hasta = arista["hasta"]
        peso = arista["peso"]

        grafo[desde][hasta] = peso
        grafo[hasta][desde] = peso

    for arista in datos["aristasB"]:
        desde = arista["desde"]
        hasta = arista["hasta"]
        peso = arista["peso"]

        grafo[desde][hasta] = peso

    if(dis):
        for arista in datos["aristasC"]:
            if(arista["accesible"]):
                
                desde = arista["desde"]
                hasta = arista["hasta"]
                peso = arista["peso"]

                grafo[desde][hasta] = peso


        for arista in datos["aristasP"]:
            if(arista["accesible"]):
                desde = arista["desde"]
                hasta = arista["hasta"]
                peso = arista["peso"]   
                grafo[desde][hasta] = peso
                grafo[hasta][desde] = peso
    else:

        for arista in datos["aristasC"]:
            desde = arista["desde"]
            hasta = arista["hasta"]
            peso = arista["peso"]
    
            grafo[desde][hasta] = peso

        for arista in datos["aristasP"]:
            desde = arista["desde"]
            hasta = arista["hasta"]
            peso = arista["peso"]   
            grafo[desde][hasta] = peso
            grafo[hasta][desde] = peso

    return grafo, coords

def calcular_heuristica(coords: dict, meta: str) -> dict:
    """Devuelve {nodo: segundos estimados hasta meta}."""
    VELOCIDAD_MAX_M_KMH = 50
    VELOCIDAD_MAX_B_KMH = 30 
    VELOCIDAD_MAX_P_KMH = 2  # velocidad maxima que hay en algun punto del metro
    heuristica = {}

    tip,coord = coords[meta]
    lat_m,lon_m = coord
    for nombre, coor in coords.items():
        tipo,a = coor
        lat,lon = a
        if(tipo == 0):
            heuristica[nombre] = (3600 * haversine(lat,lon,lat_m,lon_m))/VELOCIDAD_MAX_M_KMH
        elif(tipo == 1):
            heuristica[nombre] = (3600 * haversine(lat,lon,lat_m,lon_m))/VELOCIDAD_MAX_B_KMH
        elif(tipo == 2):
            heuristica[nombre] = (3600 * haversine(lat,lon,lat_m,lon_m))/VELOCIDAD_MAX_P_KMH
    return heuristica


def calcular_ruta(grafo: dict, coords: dict, origen: str, destino: str) -> dict|None:
    """Devuelve {"camino": [...], "coste": ...} o None si no hay camino."""
    if origen not in coords or destino not in coords:
        return None

    heuristica = calcular_heuristica(coords, destino)

    camino, coste = a_estrella(grafo,heuristica,origen,destino)

    if camino is None:
        return None

    return {"camino": camino, "coste": coste}

if __name__ == "__main__":
    grafo, coords = cargar_grafo(True)
    
    inicio = "Simón Bolívar_P"
    meta = "Hospital_P"
    optimo = calcular_ruta(grafo, coords, inicio, meta)
    if optimo is None:
        print("Ruta no encontrada o origen/destino inexistente")
    else:
        print(f"Ruta: {optimo['camino']}")
        print(f"Tiempo : {optimo['coste']/60} min")