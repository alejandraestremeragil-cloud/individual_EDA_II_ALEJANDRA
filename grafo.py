import heapq

def dijkstra(grafo, origen):
    """Minutos mínimos desde 'origen' a todos los nodos, y el camino para reconstruir rutas.
    Tiempo: O((V + E) log V)
        - cada nodo se cierra una vez (V) y cada arista se relaja como mucho una vez (E)
        - cada inserción/extracción en el heap cuesta O(log V)
        - requiere pesos >= 0 (en la base de datos: CHECK minutos > 0)
    Espacio: O(V + E)   (dist, previo y cerrados son O(V); el heap puede llegar a O(E) entradas)
    Es un algoritmo VORAZ: fija siempre el nodo más cercano y no vuelve atrás."""

    # Al principio no sabemos llegar a ningún sitio: distancia infinita
    dist = {nodo: float("inf") for nodo in grafo}
    dist[origen] = 0                 
    previo = {origen: None}          
    cola = [(0, origen)]   
    cerrados = set()

    while cola:
        d, u = heapq.heappop(cola)
        if u in cerrados:  
            continue
        cerrados.add(u) 

        for v, peso in grafo[u].items():   
            if d + peso < dist[v]:        
                dist[v] = d + peso     
                previo[v] = u        
                heapq.heappush(cola, (dist[v], v))
    return dist, previo

def camino(previo, destino):
    """Reconstruye la ruta yendo hacia atrás desde el destino hasta el origen.
    Tiempo: O(V) en el peor caso (camino que pasa por todos los nodos)
    Espacio: O(V) (la lista de la ruta)."""
    ruta = []
    while destino is not None:
        ruta.append(destino)
        destino = previo[destino]
    return ruta[::-1]                


def matriz_distancias(grafo, nodos):
    """Minutos entre cada par de nodos de interés (casa y tiendas).
    Un Dijkstra por nodo. Esta matriz es la que usará luego el algoritmo de rutas.
    Tiempo: O(k (V + E) log V)   (k ejecuciones de Dijkstra, k = len(nodos))
    Espacio: O(k^2) para la matriz + O(V + E) del Dijkstra en curso.
    Compensa: calcularla una vez evita recalcular distancias en cada ruta probada."""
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