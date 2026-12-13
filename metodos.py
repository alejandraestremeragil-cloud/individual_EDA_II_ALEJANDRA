# metodos.py  (Branch and Bound y Programación Dinámica)
# Notación: n = tiendas que venden algo de la lista, P = productos de la lista,
# k = tiendas de una solución, M = max_tiendas (4), V = nodos del mapa, E = aristas.
import heapq                         # cola de prioridad (Branch and Bound)
from itertools import permutations
from grafo import matriz_distancias
from voraz import PESO_TIEMPO, minutos_ruta, resolver_voraz

def _preparar(lista, grafo, precios):
    """Tiendas que venden algo de la lista (cerca primero) y matriz de minutos."""
    tiendas = sorted({t for p in lista for t in precios[p]})
    matriz = matriz_distancias(grafo, ["Casa"] + tiendas)
    tiendas.sort(key=lambda t: matriz["Casa"][t])
    return tiendas, matriz

def _cubre(conjunto, lista, precios):
    """¿Entre estas tiendas hay alguna que venda cada producto?  O(P * |conjunto|)."""
    return all(any(t in precios[p] for t in conjunto) for p in lista)

def _compra_y_euros(conjunto, lista, precios):
    """Cada producto, en la tienda más barata DENTRO del conjunto.  O(P * |conjunto|)."""
    compra = {p: min((t for t in conjunto if t in precios[p]),
                     key=lambda t: precios[p][t]) for p in lista}
    return compra, sum(precios[p][t] for p, t in compra.items())

# =====================================================================
# BRANCH AND BOUND (ramificación y poda con cola de prioridad)
# =====================================================================
def branch_and_bound(lista, grafo, precios, max_tiendas=4, peso=PESO_TIEMPO):
    """Como el backtracking, pero en vez de recorrer el árbol en profundidad,
    SIEMPRE abre antes la rama con la cota (límite inferior) más baja: best-first.
    Si la cota más baja de la cola ya no mejora la mejor solución, TODAS las demás
    tampoco: se para (eso el backtracking no puede hacerlo).
    Además parte de la solución del VORAZ como mejor solución conocida (si es válida),
    como se indica en la S16: 'guardar la mejor solución conocida, o la que dé un voraz'.

    Tiempo: en el peor caso igual que el backtracking (el mismo árbol de decisiones SÍ/NO),
            más O(log n) por cada operación del heap; en la práctica explora menos nodos.
    Espacio: O(nodos en la cola), que puede llegar a ser mayor que el backtracking
            (el backtracking solo guarda la rama actual: O(n^2)). Es su contrapartida."""
    tiendas, matriz = _preparar(lista, grafo, precios)
    mejor = {"total": float("inf")}

    # Cota superior inicial: la solución voraz, solo si respeta el máximo de tiendas
    compra_v, ruta_v, e_v, m_v, _ = resolver_voraz(lista, grafo, precios, peso)
    if len(set(compra_v.values())) <= max_tiendas:
        mejor.update(total=e_v + peso * m_v, compra=compra_v, ruta=ruta_v, euros=e_v, minutos=m_v)

    def cota(elegidas, i):
        """Límite inferior del coste de CUALQUIER solución que salga de esta rama.
        Devuelve infinito si la rama no puede dar una solución válida.  O(P * n)."""
        if len(elegidas) > max_tiendas:
            return float("inf")
        posibles = elegidas + tiendas[i:]
        if not _cubre(posibles, lista, precios):
            return float("inf")
        cota_e = sum(min(precios[p][t] for t in posibles if t in precios[p]) for p in lista)
        cota_t = 2 * max((matriz["Casa"][t] for t in elegidas), default=0)
        return cota_e + peso * cota_t

    contador = 0                      # desempata entradas con la misma cota en el heap
    nodos = 0                         # nodos explorados (los que sacamos de la cola)
    cola = [(cota([], 0), contador, 0, [])]    # (cota, desempate, tienda que toca, elegidas)
    while cola:
        c, _, i, elegidas = heapq.heappop(cola)   # la rama más prometedora
        if c >= mejor["total"]:       # ni la mejor de las pendientes mejora: terminamos
            break
        nodos += 1
        if i == len(tiendas):         # hoja: conjunto de tiendas decidido
            compra, euros = _compra_y_euros(elegidas, lista, precios)
            # mejor orden de visita: probamos las k! permutaciones (k <= M, como mucho 24)
            ruta, minutos = None, float("inf")
            for orden in permutations(elegidas):
                r = ["Casa"] + list(orden) + ["Casa"]
                m = minutos_ruta(matriz, r)
                if m < minutos:
                    ruta, minutos = r, m
            total = euros + peso * minutos
            if total < mejor["total"]:
                mejor.update(total=total, compra=compra, ruta=ruta, euros=euros, minutos=minutos)
            continue
        for nuevas in (elegidas + [tiendas[i]], elegidas):   # rama SÍ y rama NO
            c2 = cota(nuevas, i + 1)
            if c2 < mejor["total"]:   # solo guardamos las ramas que aún pueden mejorar
                contador += 1
                heapq.heappush(cola, (c2, contador, i + 1, nuevas))
    return mejor, nodos

# =====================================================================
# PROGRAMACIÓN DINÁMICA (Held-Karp para el orden de visita)
# =====================================================================
def programacion_dinamica(lista, grafo, precios, max_tiendas=4, peso=PESO_TIEMPO):
    """Resuelve el orden de visita sin probar todas las permutaciones.
    Subproblema: dp[(conjunto, j)] = minutos mínimos para salir de Casa, visitar
    EXACTAMENTE las tiendas del conjunto y acabar en la tienda j.
    Se construye por tamaños: los de k+1 tiendas salen de los de k tiendas, así cada
    subproblema se calcula UNA vez aunque aparezca en muchas rutas (subproblemas
    solapados), que es lo que la fuerza bruta recalcula una y otra vez.

    Tiempo: O(n^(M+1))  con límite de M tiendas (hay O(n^M) estados y cada uno
            tiene como mucho n transiciones). Sin límite: O(2^n * n^2) (Held-Karp), frente
            a O(n!) de probar todas las permutaciones.
    Espacio: O(n^M) estados guardados (sin límite: O(2^n * n)). Es su contrapartida:
            gasta memoria para ganar tiempo.
    Los conjuntos se guardan como números binarios (máscaras): el bit j vale 1 si la
    tienda j está en el conjunto."""
    tiendas, matriz = _preparar(lista, grafo, precios)
    n = len(tiendas)
    dp = {}                                     # (máscara, j) -> (minutos, j anterior)
    capa = {}
    for j in range(n):                          # conjuntos de 1 tienda: Casa -> j
        capa[(1 << j, j)] = (matriz["Casa"][tiendas[j]], None)
    dp.update(capa)
    estados = len(capa)
    for _ in range(max_tiendas - 1):            # ampliamos de k a k+1 tiendas
        nueva = {}
        for (mask, j), (m, _prev) in capa.items():
            for k in range(n):
                if mask >> k & 1:               # la tienda k ya está en el conjunto
                    continue
                clave = (mask | (1 << k), k)
                cand = m + matriz[tiendas[j]][tiendas[k]]
                if clave not in nueva or cand < nueva[clave][0]:
                    nueva[clave] = (cand, j)
        dp.update(nueva)
        estados += len(nueva)
        capa = nueva

    # Para cada conjunto que cubra la lista: cerrar la ruta volviendo a Casa y calcular el coste
    mejor = {"total": float("inf")}
    mejor_por_mask = {}                         # mask -> (minutos totales, última tienda)
    for (mask, j), (m, _prev) in dp.items():
        vuelta = m + matriz[tiendas[j]]["Casa"]
        if mask not in mejor_por_mask or vuelta < mejor_por_mask[mask][0]:
            mejor_por_mask[mask] = (vuelta, j)
    for mask, (minutos, j) in mejor_por_mask.items():
        conjunto = [tiendas[b] for b in range(n) if mask >> b & 1]
        if not _cubre(conjunto, lista, precios):
            continue
        compra, euros = _compra_y_euros(conjunto, lista, precios)
        total = euros + peso * minutos
        if total < mejor["total"]:
            # reconstruimos la ruta yendo hacia atrás con los 'anteriores' guardados
            orden, m_actual, j_actual = [], mask, j
            while j_actual is not None:
                orden.append(tiendas[j_actual])
                anterior = dp[(m_actual, j_actual)][1]
                m_actual &= ~(1 << j_actual)
                j_actual = anterior
            ruta = ["Casa"] + orden[::-1] + ["Casa"]
            mejor.update(total=total, compra=compra, ruta=ruta, euros=euros, minutos=minutos)
    return mejor, estados

if __name__ == "__main__":
    from db import cargar_grafo, cargar_precios
    lista = ["leche", "pan", "huevos", "pollo", "manzanas", "aceite"]
    g, pr = cargar_grafo(), cargar_precios()
    for nombre, f in (("Branch and Bound", branch_and_bound), ("Prog. dinámica", programacion_dinamica)):
        sol, n = f(lista, g, pr)
        print(f"{nombre}: {sol['euros']:.2f} € + {sol['minutos']} min -> {sol['total']:.2f} | {n} nodos/estados | {sol['ruta']}")