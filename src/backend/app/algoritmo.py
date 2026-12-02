import heapq
import math

from .grafo import partes, cargar_grafo, cargar_nombres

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

def calcular_heuristica(coords: dict, meta: str) -> dict:
    """Devuelve {nodo: segundos estimados hasta meta}."""
    VELOCIDAD_MAX_M_KMH = 50  # velocidad maxima que hay en algun punto del metro
    heuristica = {}

    tipo,coord = coords[meta]
    lat_m,lon_m = coord
    for nombre, coor in coords.items():
        tipo,a = coor
        lat,lon = a
        heuristica[nombre] = (3600 * haversine(lat,lon,lat_m,lon_m))/VELOCIDAD_MAX_M_KMH
    return heuristica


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