# voraz.py
# Notación: P = productos de la lista, T = tiendas, k = tiendas distintas que usa el voraz
# (k <= min(P, T)), V = nodos del mapa, E = aristas.
from db import cargar_grafo, cargar_precios
from grafo import matriz_distancias

# Lo que vale tu tiempo: euros por cada minuto de ruta.
# Es el parámetro que une precio y tiempo en un solo número (coste total)
PESO_TIEMPO = 0.10

def tienda_mas_barata_por_producto(precios, lista):
    """VORAZ nº1: cada producto se compra en la tienda donde cuesta menos,
    sin pensar en lo lejos que esté. Decisión local, no vuelve atrás.
    Tiempo: O(P * T)   (para cada producto, un min() sobre las tiendas que lo venden)
    Espacio: O(P)      (el diccionario compra)."""
    compra = {}
    for producto in lista:
        # min sobre las tiendas que venden ese producto, comparando por precio
        compra[producto] = min(precios[producto], key=precios[producto].get)
    return compra

def ruta_vecino_mas_cercano(matriz, tiendas):
    """VORAZ nº2: desde donde estés, ve a la tienda pendiente más cercana.
    Empieza y acaba en Casa.
    Tiempo: O(k^2)   (k pasos; en cada uno un min() sobre las tiendas pendientes)
    Espacio: O(k)    (la ruta y el conjunto de pendientes)
    No garantiza la ruta más corta: es una heurística."""
    ruta = ["Casa"]
    pendientes = set(tiendas)         # tiendas que aún nos faltan por visitar
    actual = "Casa"
    while pendientes:
        # la más cercana a donde estamos ahora, según la matriz de Dijkstra
        siguiente = min(pendientes, key=lambda t: matriz[actual][t])
        ruta.append(siguiente)
        pendientes.remove(siguiente)
        actual = siguiente
    ruta.append("Casa")               # volvemos a casa con la compra
    return ruta

def minutos_ruta(matriz, ruta):
    """Suma los minutos de cada tramo consecutivo de la ruta.
    Tiempo: O(k)   (k+1 tramos, cada consulta a la matriz es O(1))   Espacio: O(1)."""
    return sum(matriz[ruta[i]][ruta[i + 1]] for i in range(len(ruta) - 1))

def gasto_compra(precios, compra):
    """Euros totales: suma el precio de cada producto en la tienda elegida.
    Tiempo: O(P)   Espacio: O(1)."""
    return sum(precios[prod][tienda] for prod, tienda in compra.items())

def resolver_voraz(lista, grafo, precios, peso=PESO_TIEMPO):
    """Resuelve la compra con la estrategia voraz.
    Tiempo TOTAL: O(P*T + k (V + E) log V + k^2)
        - O(P*T): elegir la tienda más barata de cada producto
        - O(k (V+E) log V): matriz de distancias (k+1 Dijkstras)
        - O(k^2): ruta del vecino más cercano
      En la práctica domina el Dijkstra y es casi instantáneo (ver benchmark.py).
    Espacio TOTAL: O(V + E + k^2)  (Dijkstra en curso + matriz de distancias)."""
    compra = tienda_mas_barata_por_producto(precios, lista)
    tiendas = set(compra.values())                 # tiendas distintas que hay que visitar
    matriz = matriz_distancias(grafo, ["Casa"] + list(tiendas))
    ruta = ruta_vecino_mas_cercano(matriz, tiendas)
    euros = gasto_compra(precios, compra)
    minutos = minutos_ruta(matriz, ruta)
    total = euros + peso * minutos                 # coste total = euros + tiempo valorado
    return compra, ruta, euros, minutos, round(total, 2)

if __name__ == "__main__":
    lista = ["leche", "pan", "huevos", "pollo", "manzanas", "aceite"]
    compra, ruta, euros, minutos, total = resolver_voraz(lista, cargar_grafo(), cargar_precios())
    print("Compra:", compra)
    print("Ruta:", ruta)
    print(f"Gasto: {euros:.2f} € | Ruta: {minutos} min | Coste total: {total}")