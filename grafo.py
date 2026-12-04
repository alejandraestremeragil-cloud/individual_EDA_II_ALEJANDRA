# grafo.py
import heapq   # cola de prioridad: siempre nos da el elemento con menor valor

def dijkstra(grafo, origen):
    """Minutos mínimos desde 'origen' a todos los nodos, y el camino para reconstruir rutas."""
    # Al principio no sabemos llegar a ningún sitio: distancia infinita
    dist = {nodo: float("inf") for nodo in grafo}
    dist[origen] = 0                  # llegar al origen cuesta 0
    previo = {origen: None}           # de qué nodo venimos (para reconstruir la ruta)
    cola = [(0, origen)]              # cola de pendientes: (distancia, nodo)
    cerrados = set()                  # nodos con distancia ya definitiva

    while cola:
        d, u = heapq.heappop(cola)    # el pivote: el nodo más cercano sin cerrar
        if u in cerrados:             # entrada antigua de la cola, ya la tratamos
            continue
        cerrados.add(u)               # su distancia ya es definitiva

        for v, peso in grafo[u].items():     # miramos sus vecinos
            if d + peso < dist[v]:           # relajar: ¿es mejor llegar a v pasando por u?
                dist[v] = d + peso           # sí: actualizamos la distancia
                previo[v] = u                # y apuntamos que venimos de u
                heapq.heappush(cola, (dist[v], v))
    return dist, previo

def camino(previo, destino):
    """Reconstruye la ruta yendo hacia atrás desde el destino hasta el origen."""
    ruta = []
    while destino is not None:
        ruta.append(destino)
        destino = previo[destino]
    return ruta[::-1]                 # le damos la vuelta: de origen a destino

def matriz_distancias(grafo, nodos):
    """Minutos entre cada par de nodos de interés (casa y tiendas).
    Un Dijkstra por nodo. Esta matriz es la que usará luego el algoritmo de rutas."""
    matriz = {}
    for a in nodos:
        dist, _ = dijkstra(grafo, a)
        matriz[a] = {b: dist[b] for b in nodos}
    return matriz

if __name__ == "__main__":
    from db import cargar_grafo
    g = cargar_grafo()
    dist, previo = dijkstra(g, "Casa")
    print(dist)
    print(camino(previo, "Alcampo"))