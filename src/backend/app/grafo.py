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

# Nodos del grafo: "<lugar>/calle", "<lugar>/bus" y "<lugar>/<linea>" (andén, p. ej. "cuauhtemoc/L1")
METRO, BUS, CALLE = 0, 1, 2

def partes(nodo: str) -> tuple[str, str]:
    """"cuauhtemoc/L1" -> ("cuauhtemoc", "L1")"""
    lugar, tipo = nodo.split("/")
    return lugar, tipo

def cargar_grafo(accesibilidad) -> tuple[dict,dict]:
    """
    Lee metro.json y genera el grafo. Devuelve (grafo, coords).
    grafo: {nodo: {vecino: peso_seg}}
    coords: {nodo: (tipo,(lat, lon))} con tipo METRO, BUS o CALLE
    Con accesibilidad, en los lugares no accesibles no se puede entrar ni salir del andén.
    El bus y los caminos a pie se pueden usar siempre.
    """
    with open(Path(__file__).resolve().parent.parent / "metro.json", "r", encoding="utf-8") as archivo:
        datos = json.load(archivo)
    lugares = datos["lugares"]
    conexiones = datos["conexiones"]
    grafo = {}
    coords = {}
    andenes = {lugar: [] for lugar in lugares}
    con_bus = set()

    def añadir_nodo(nodo, tipo):
        if nodo not in grafo:
            grafo[nodo] = {}
            lugar = lugares[partes(nodo)[0]]
            coords[nodo] = (tipo, (lugar["lat"], lugar["lon"]))

    def añadir_arista(desde, hasta, peso, t_simetrico=False):
        # TODO: si dos lineas de bus hacen el mismo tramo, nos quedamos con la ultima, esto habria que cambiarlo o aceptarlo como una limitacion
        grafo[desde][hasta] = peso
        if t_simetrico:
            grafo[hasta][desde] = peso

    for lugar in lugares:
        añadir_nodo(f"{lugar}/calle", CALLE)

    # metro y bus
    for id_linea, linea in datos["lineas"].items():
        paradas = linea["paradas"]
        if linea["modo"] == "metro":
            for lugar in paradas:
                añadir_nodo(f"{lugar}/{id_linea}", METRO)
                andenes[lugar].append(f"{lugar}/{id_linea}")
            for i, tiempo in enumerate(linea["tiempos"]):
                añadir_arista(f"{paradas[i]}/{id_linea}", f"{paradas[i+1]}/{id_linea}", tiempo, t_simetrico=True)
        else:
            for lugar in paradas:
                añadir_nodo(f"{lugar}/bus", BUS)
                con_bus.add(lugar)
            # vuelta[i] es el tramo i recorrido al revés; null(None) si ese tramo no existe
            for i in range(len(paradas)-1):
                if linea["ida"][i] is not None:
                    añadir_arista(f"{paradas[i]}/bus", f"{paradas[i+1]}/bus", linea["ida"][i])
                if linea["vuelta"][i] is not None:
                    añadir_arista(f"{paradas[i+1]}/bus", f"{paradas[i]}/bus", linea["vuelta"][i])

    # conexiones dentro de cada lugar
    for lugar, info in lugares.items():
        calle = f"{lugar}/calle"
        bus = f"{lugar}/bus"
        anden_bloqueado = accesibilidad and not info["accesible"]

        if lugar in con_bus:
            añadir_arista(calle, bus, conexiones["calle_bus"])
            añadir_arista(bus, calle, conexiones["calle"])

        # conectar los transbordos, salida a calle y a bus
        for anden in andenes[lugar]:
            for otro in andenes[lugar]:
                if otro != anden:
                    añadir_arista(anden, otro, conexiones["transbordo_metro"], t_simetrico=True)
            if not anden_bloqueado:
                añadir_arista(calle, anden, conexiones["calle_anden"])
                añadir_arista(anden, calle, conexiones["calle"])
                if lugar in con_bus:
                    añadir_arista(bus, anden, conexiones["bus_a_metro"])
                    añadir_arista(anden, bus, conexiones["metro_a_bus"])

    # conexiones por la calle (para evitar que algunas estaciones no sean alcanzables)
    for desde, hasta, tiempo in datos["caminos"]:
        añadir_arista(f"{desde}/calle", f"{hasta}/calle", tiempo, t_simetrico=True)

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
        if(tipo == METRO):
            heuristica[nombre] = (3600 * haversine(lat,lon,lat_m,lon_m))/VELOCIDAD_MAX_M_KMH
        elif(tipo == BUS):
            heuristica[nombre] = (3600 * haversine(lat,lon,lat_m,lon_m))/VELOCIDAD_MAX_B_KMH
        elif(tipo == CALLE):
            heuristica[nombre] = (3600 * haversine(lat,lon,lat_m,lon_m))/VELOCIDAD_MAX_P_KMH
    return heuristica


def cargar_nombres() -> dict:
    """Devuelve {id_lugar: nombre}, nombre siendo el nombre del lugar para el usuario."""
    with open(Path(__file__).resolve().parent.parent / "metro.json", "r", encoding="utf-8") as archivo:
        datos = json.load(archivo)
    return {lugar: info["nombre"] for lugar, info in datos["lugares"].items()}

def cargar_mapa() -> dict:
    """
    Devuelve los datos para dibujar el mapa del frontend:
    {
      "estaciones": [{"nombre", "lat", "lon", "lineas": ["L1", ...]}],  (lineas vacio = solo bus)
      "lineas": {"L1": [nombre, nombre, ...]},                          paradas en orden
      "buses": [[nombre, nombre], ...]                                  tramos de bus sin repetir
    }
    """
    with open(Path(__file__).resolve().parent.parent / "metro.json", "r", encoding="utf-8") as archivo:
        datos = json.load(archivo)
    lugares = datos["lugares"]

    lineas = {}
    lineas_lugar = {lugar: [] for lugar in lugares}
    buses = []
    vistos = set()
    for id_linea, linea in datos["lineas"].items():
        paradas = linea["paradas"]
        if linea["modo"] == "metro":
            lineas[id_linea] = [lugares[parada]["nombre"] for parada in paradas]
            for parada in paradas:
                lineas_lugar[parada].append(id_linea)
        else:
            for i in range(len(paradas)-1):
                if linea["ida"][i] is None and linea["vuelta"][i] is None:
                    continue
                tramo = tuple(sorted((lugares[paradas[i]]["nombre"], lugares[paradas[i+1]]["nombre"])))
                if tramo not in vistos:
                    vistos.add(tramo)
                    buses.append(list(tramo))

    estaciones = []
    for lugar, info in lugares.items():
        estaciones.append({"nombre": info["nombre"], "lat": info["lat"], "lon": info["lon"], "lineas": lineas_lugar[lugar]})

    return {"estaciones": estaciones, "lineas": lineas, "buses": buses}


def simplificar_camino(camino: list, nombres: dict) -> tuple[list, list]:
    """
    Pasa el camino del grafo (nodos "<lugar>/<tipo>") a nombres reales.
    nombres: {id_lugar: nombre}
    Devuelve (paradas, tramos) con
    tramos = [{"desde", "hasta", "tipo": metro|bus|pie, "linea": "L1" | None}].
    Los transbordos dentro de un mismo lugar no cuentan como tramo.
    """
    paradas = [nombres[partes(camino[0])[0]]]
    tramos = []
    for i in range(len(camino)-1):
        a, b = camino[i], camino[i+1]
        lugar_a, tipo_a = partes(a)
        lugar_b, tipo_b = partes(b)
        if lugar_a == lugar_b:
            continue
        linea = None
        if tipo_a == "bus":
            tipo = "bus"
        elif tipo_a == "calle":
            tipo = "pie"
        else:
            tipo = "metro"
            linea = tipo_a
        desde, hasta = nombres[lugar_a], nombres[lugar_b]
        tramos.append({"desde": desde, "hasta": hasta, "tipo": tipo, "linea": linea})
        paradas.append(hasta)
    return paradas, tramos


def calcular_ruta(grafo: dict, coords: dict, nombres: dict, origen: str, destino: str) -> dict|None:
    """
    nombres: {id_lugar: nombre}
    origen/destino: nombres reales de estacion (como los ve el usuario)
    Devuelve {"camino": [...], "tramos": [...], "coste": segundos} o None si no hay camino.
    """
    id_de = {nombre: lugar for lugar, nombre in nombres.items()}
    if origen not in id_de or destino not in id_de:
        return None
    origen, destino = id_de[origen] + "/calle", id_de[destino] + "/calle"

    heuristica = calcular_heuristica(coords, destino)

    camino, coste = a_estrella(grafo,heuristica,origen,destino)

    if camino is None:
        return None

    paradas, tramos = simplificar_camino(camino, nombres)
    return {"camino": paradas, "tramos": tramos, "coste": coste}

if __name__ == "__main__":
    grafo, coords = cargar_grafo(False)
    nombres = cargar_nombres()

    inicio = "Mitras"
    meta = "Ruiz Cortines"
    optimo = calcular_ruta(grafo, coords, nombres, inicio, meta)
    if optimo is None:
        print("Ruta no encontrada o origen/destino inexistente")
    else:
        print(f"Ruta: {optimo['camino']}")
        print(f"Tiempo : {optimo['coste']/60} min")