# voraz.py
from db import cargar_grafo, cargar_precios
from grafo import matriz_distancias

# Lo que vale tu tiempo: euros por cada minuto de ruta.
# Es el parámetro que une precio y tiempo en un solo número (coste total)
PESO_TIEMPO = 0.10

def tienda_mas_barata_por_producto(precios, lista):
    """VORAZ nº1: cada producto se compra en la tienda donde cuesta menos,
    sin pensar en lo lejos que esté. Decisión local, no vuelve atrás."""
    compra = {}
    for producto in lista:
        # min sobre las tiendas que venden ese producto, comparando por precio
        compra[producto] = min(precios[producto], key=precios[producto].get)
    return compra

def ruta_vecino_mas_cercano(matriz, tiendas):
    """VORAZ nº2: desde donde estés, ve a la tienda pendiente más cercana.
    Empieza y acaba en Casa."""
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
    """Suma los minutos de cada tramo consecutivo de la ruta."""
    return sum(matriz[ruta[i]][ruta[i + 1]] for i in range(len(ruta) - 1))

def gasto_compra(precios, compra):
    """Euros totales: suma el precio de cada producto en la tienda elegida."""
    return sum(precios[prod][tienda] for prod, tienda in compra.items())

def resolver_voraz(lista, grafo, precios, peso=PESO_TIEMPO):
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