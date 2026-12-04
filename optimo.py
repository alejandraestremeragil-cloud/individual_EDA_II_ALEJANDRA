# optimo.py
# Notación: T = tiendas que venden algo de la lista, P = productos de la lista,
# k = tiendas de una solución, M = max_tiendas (4), V = nodos del mapa, E = aristas.
from itertools import permutations   # genera todos los órdenes posibles de visita
from db import cargar_grafo, cargar_precios
from grafo import matriz_distancias
from voraz import PESO_TIEMPO, minutos_ruta, resolver_voraz

def resolver_optimo(lista, grafo, precios, poda=True, max_tiendas=4, peso=PESO_TIEMPO):
    """Backtracking: decide para cada tienda si se visita o no.
    Devuelve la mejor solución y cuántos nodos del árbol se han explorado.

    COMPLEJIDAD
    Preparación: matriz de distancias O((T+1)(V+E) log V) + ordenar tiendas O(T log T).
    Búsqueda (árbol de decisiones SÍ/NO por tienda):
      - Sin poda: el árbol tiene 2^(T+1) - 1 nodos  ->  tiempo O(2^T), exponencial.
      - Cada hoja válida (k <= M tiendas) cuesta O(P*k) para asignar la compra
        y O(k! * k) para probar los órdenes de visita (problema del viajante).
      - Sin límite de tiendas (M = T) lo dominaría el factorial: O(T! * T).
      - Con el límite M, k! <= M! = 24 es una constante y hay O(T^M) hojas válidas.
      - Con poda: los nodos con más de M tiendas se cortan, y quedan como mucho
        O(T^(M+2)) nodos (polinómico para M fijo); además la cota de coste corta
        muchísimas más ramas (ver benchmark.py: 131071 -> 2975 nodos con T = 16).
        En el PEOR caso teórico la poda por cota no mejora la cota asintótica;
        su efecto es práctico, no teórico.
    Espacio: O(V + E + T^2)
        - matriz de distancias O(T^2), Dijkstra en curso O(V + E)
        - recursión de profundidad T con listas 'elegidas' de hasta T elementos: O(T^2)
        - permutations() genera los órdenes uno a uno: O(k) de memoria, no k!."""
    # Tiendas que venden algo de la lista
    tiendas = sorted({t for p in lista for t in precios[p]})
    matriz = matriz_distancias(grafo, ["Casa"] + tiendas)
    # Ordenamos las tiendas de cerca a lejos: así se encuentran pronto buenas
    # soluciones y la poda corta más ramas
    tiendas.sort(key=lambda t: matriz["Casa"][t])

    mejor = {"total": float("inf")}   # mejor solución hasta ahora (al principio, infinita)
    nodos = [0]                       # contador de nodos explorados (lista para poder modificarlo dentro)

    def cubre(conjunto):
        """¿Entre estas tiendas hay alguna que venda cada producto de la lista?
        Tiempo: O(P * |conjunto|)   Espacio: O(1)."""
        return all(any(t in precios[p] for t in conjunto) for p in lista)

    def mejor_ruta(conjunto):
        """Prueba todos los órdenes de visita (permutaciones) y se queda con el más corto.
        Es el problema del viajante: k! órdenes para k tiendas.
        Tiempo: O(k! * k)   (k! órdenes, cada uno suma k+1 tramos)   Espacio: O(k)."""
        mejor_r, mejor_m = None, float("inf")
        for orden in permutations(conjunto):
            ruta = ["Casa"] + list(orden) + ["Casa"]
            m = minutos_ruta(matriz, ruta)
            if m < mejor_m:
                mejor_r, mejor_m = ruta, m
        return mejor_r, mejor_m

    def evaluar(conjunto):
        """Coste de una solución completa; si mejora la mejor, la guardamos.
        Tiempo: O(P*k + k! * k)   Espacio: O(P + k)."""
        # cada producto, en la tienda más barata DENTRO del conjunto elegido
        compra = {p: min((t for t in conjunto if t in precios[p]),
                         key=lambda t: precios[p][t]) for p in lista}
        euros = sum(precios[p][t] for p, t in compra.items())
        ruta, minutos = mejor_ruta(conjunto)
        total = euros + peso * minutos
        if total < mejor["total"]:
            mejor.update(total=total, compra=compra, ruta=ruta, euros=euros, minutos=minutos)

    def backtrack(i, elegidas):
        """i = tienda que toca decidir; elegidas = tiendas incluidas hasta ahora.
        Coste por nodo: O(P*T) por las comprobaciones de la poda (cubre y cota_e)."""
        nodos[0] += 1
        if poda:
            # PODA 0: no visitamos más de max_tiendas (nadie recorre 8 supermercados)
            if len(elegidas) > max_tiendas:
                return
            posibles = elegidas + tiendas[i:]     # tiendas que aún podrían formar parte
            # PODA 1 (factibilidad): si ni con todas las posibles se cubre la lista, sin salida
            if not cubre(posibles):
                return
            # PODA 2 (cota): lo MÍNIMO que podría costar cualquier solución de esta rama
            #   euros: cada producto a su mejor precio entre las posibles
            cota_e = sum(min(precios[p][t] for t in posibles if t in precios[p]) for p in lista)
            #   tiempo: ida y vuelta hasta la tienda elegida más lejana (no se puede tardar menos)
            cota_t = 2 * max((matriz["Casa"][t] for t in elegidas), default=0)
            # si ni siquiera en el mejor caso superamos la mejor solución, retrocedemos
            if cota_e + peso * cota_t >= mejor["total"]:
                return
        if i == len(tiendas):                     # hemos decidido todas las tiendas
            if len(elegidas) <= max_tiendas and cubre(elegidas):
                evaluar(elegidas)
            return
        backtrack(i + 1, elegidas + [tiendas[i]])  # rama 1: SÍ visito esta tienda
        backtrack(i + 1, elegidas)                 # rama 2: NO la visito (backtrack)

    backtrack(0, [])
    return mejor, nodos[0]

if __name__ == "__main__":
    lista = ["leche", "pan", "huevos", "pollo", "manzanas", "aceite"]
    grafo, precios = cargar_grafo(), cargar_precios()

    _, _, e_v, m_v, t_v = resolver_voraz(lista, grafo, precios)
    sol, n_con = resolver_optimo(lista, grafo, precios, poda=True)
    _, n_sin = resolver_optimo(lista, grafo, precios, poda=False)

    print(f"Voraz : {e_v:.2f} € + {m_v} min -> coste total {t_v}")
    print(f"Óptimo: {sol['euros']:.2f} € + {sol['minutos']} min -> coste total {sol['total']:.2f}")
    print("Compra óptima:", sol["compra"])
    print("Ruta óptima:", sol["ruta"])
    print(f"Nodos explorados: sin poda {n_sin} | con poda {n_con}")