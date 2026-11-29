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

def cargar_grafo(accesibilidad) -> tuple[dict,dict]:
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

    if(accesibilidad):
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

    tipo,coord = coords[meta]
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

def nombre_limpio(nodo: str) -> str:
    """Quita los sufijos internos del grafo: Cuauhtémoc L1/Central_B/Central_P -> nombre real."""
    if nodo.endswith("_P") or nodo.endswith("_B"):
        nodo = nodo[:-2]
    if len(nodo) > 3 and nodo[-3:-1] == " L" and nodo[-1].isdigit():
        nodo = nodo[:-3]
    return nodo

def cargar_mapa() -> dict:
    """
    Devuelve los datos para dibujar el mapa del frontend, ya con nombres limpios:
    {
      "estaciones": [{"nombre", "lat", "lon", "lineas": ["L1", ...]}],  (lineas vacio = solo bus)
      "lineas": {"L1": [nombre, nombre, ...]},                          paradas en orden
      "buses": [[nombre, nombre], ...]                                  tramos de bus sin repetir
    }
    """
    with open(Path(__file__).resolve().parent.parent / "metro.json", "r", encoding="utf-8") as archivo:
        datos = json.load(archivo)

    lineas = {}
    lineas_estacion = {}
    for id_linea, linea in datos["lineas"].items():
        lineas[id_linea] = [nombre_limpio(p) for p in linea["paradas"]]
        for parada in lineas[id_linea]:
            lineas_estacion.setdefault(parada, []).append(id_linea)

    # cada estacion real tiene un nodo _P en el mismo punto que su metro y su bus
    estaciones = []
    for punto in datos["intermedios"]:
        nombre = nombre_limpio(punto["nombre"])
        estaciones.append({"nombre": nombre, "lat": punto["lat"], "lon": punto["lon"],"lineas": lineas_estacion.get(nombre, [])})

    buses = []
    vistos = set()
    for arista in datos["aristasB"]:
        tramo = tuple(sorted((nombre_limpio(arista["desde"]), nombre_limpio(arista["hasta"]))))
        if tramo not in vistos:
            vistos.add(tramo)
            buses.append(list(tramo))

    return {"estaciones": estaciones, "lineas": lineas, "buses": buses}


def simplificar_camino(camino: list, lineas: dict) -> tuple[list, list]:
    """
    Pasa el camino del grafo (con _P, _B, L1...) a nombres reales.
    lineas: {"L1": [nombres limpios en orden]} (lo que devuelve cargar_mapa)
    Devuelve (paradas, tramos) con
    tramos = [{"desde", "hasta", "tipo": metro|bus|pie, "linea": "L1" | None}].
    Los transbordos dentro de una misma estacion no cuentan como tramo.
    """
    # cada par de estaciones seguidas pertenece a una sola linea
    linea_de = {}
    for id_linea, paradas_linea in lineas.items():
        for x, y in zip(paradas_linea, paradas_linea[1:]):
            linea_de[frozenset((x, y))] = id_linea

    paradas = [nombre_limpio(camino[0])]
    tramos = []
    for a, b in zip(camino, camino[1:]):
        desde, hasta = nombre_limpio(a), nombre_limpio(b)
        if desde == hasta:
            continue
        linea = None
        if a.endswith("_B") and b.endswith("_B"):
            tipo = "bus"
        elif a.endswith("_P") and b.endswith("_P"):
            tipo = "pie"
        else:
            tipo = "metro"
            linea = linea_de.get(frozenset((desde, hasta)))
        tramos.append({"desde": desde, "hasta": hasta, "tipo": tipo, "linea": linea})
        paradas.append(hasta)
    return paradas, tramos


def calcular_ruta(grafo: dict, coords: dict, lineas: dict, origen: str, destino: str) -> dict|None:
    """
    lineas: {"L1": [nombres limpios en orden]} (lo que devuelve cargar_mapa)
    origen/destino: nombres reales de estacion (sin _P).
    Devuelve {"camino": [...], "tramos": [...], "coste": segundos} o None si no hay camino.
    """
    origen, destino = origen + "_P", destino + "_P"
    if origen not in coords or destino not in coords:
        return None

    heuristica = calcular_heuristica(coords, destino)

    camino, coste = a_estrella(grafo,heuristica,origen,destino)

    if camino is None:
        return None

    paradas, tramos = simplificar_camino(camino, lineas)
    return {"camino": paradas, "tramos": tramos, "coste": coste}

if __name__ == "__main__":
    grafo, coords = cargar_grafo(True)
    lineas = cargar_mapa()["lineas"]

    inicio = "Hospital Metropolitano"
    meta = "Universidad"
    optimo = calcular_ruta(grafo, coords, lineas, inicio, meta)
    if optimo is None:
        print("Ruta no encontrada o origen/destino inexistente")
    else:
        print(f"Ruta: {optimo['camino']}")
        print(f"Tiempo : {optimo['coste']/60} min")