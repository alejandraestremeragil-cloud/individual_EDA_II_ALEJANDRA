# bfs_vs_dijkstra.py
# Demostración: BFS cuenta SALTOS (aristas); Dijkstra suma MINUTOS (pesos).
# Grafo de la S8 (el de Dijkstra con origen C), solo los tramos que importan aquí:
#   C -> A cuesta 42 directo,  C -> B cuesta 3,  B -> A cuesta 11
import heapq
from collections import deque

grafo = {"C": {"A": 42, "B": 3}, "B": {"A": 11}, "A": {}}

def bfs(grafo, origen, destino):
    """Camino con MENOS ARISTAS. Tiempo O(V + E). Ignora los pesos."""
    cola = deque([(origen, [origen])])   # cola FIFO: primero los más cercanos en saltos
    visto = {origen}
    while cola:
        nodo, ruta = cola.popleft()
        if nodo == destino:
            return ruta
        for v in grafo[nodo]:
            if v not in visto:
                visto.add(v)
                cola.append((v, ruta + [v]))

def dijkstra_ruta(grafo, origen, destino):
    """Camino con MENOS PESO total. Tiempo O((V + E) log V)."""
    dist = {n: float("inf") for n in grafo}
    dist[origen] = 0
    previo = {origen: None}
    cola = [(0, origen)]
    while cola:
        d, u = heapq.heappop(cola)
        if d > dist[u]:
            continue
        for v, peso in grafo[u].items():
            if d + peso < dist[v]:
                dist[v] = d + peso
                previo[v] = u
                heapq.heappush(cola, (dist[v], v))
    ruta, n = [], destino
    while n is not None:
        ruta.append(n)
        n = previo[n]
    return ruta[::-1]

def coste(grafo, ruta):
    return sum(grafo[a][b] for a, b in zip(ruta, ruta[1:]))

r_bfs = bfs(grafo, "C", "A")
r_dij = dijkstra_ruta(grafo, "C", "A")
print("BFS     :", r_bfs, "->", len(r_bfs) - 1, "salto(s),", coste(grafo, r_bfs), "min")
print("Dijkstra:", r_dij, "->", len(r_dij) - 1, "salto(s),", coste(grafo, r_dij), "min")