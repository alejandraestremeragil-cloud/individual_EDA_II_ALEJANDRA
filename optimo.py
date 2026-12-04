# optimo.py
from itertools import permutations
from db import cargar_grafo, cargar_precios
from grafo import matriz_distancias
from voraz import PESO_TIEMPO, minutos_ruta, resolver_voraz

def resolver_optimo(lista, grafo, precios, poda=True, max_tiendas=4):
    """Backtracking: decide para cada tienda si se visita o no.
    Devuelve la mejor solución y cuántos nodos del árbol se han explorado."""
    # Tiendas que venden algo de la lista
    tiendas = sorted({t for p in lista for t in precios[p]})
    matriz = matriz_distancias(grafo, ["Casa"] + tiendas)
    # Ordenamos las tiendas de cerca a lejos: así se encuentran pronto buenas
    # soluciones y la poda corta más ramas
    tiendas.sort(key=lambda t: matriz["Casa"][t])

    mejor = {"total": float("inf")}   # mejor solución hasta ahora (al principio, infinita)
    nodos = [0]                       # contador de nodos explorados (lista para poder modificarlo dentro)

    def cubre(conjunto):
        """¿Entre estas tiendas hay alguna que venda cada producto de la lista?"""
        return all(any(t in precios[p] for t in conjunto) for p in lista)

    def mejor_ruta(conjunto):
        """Prueba todos los órdenes de visita (permutaciones) y se queda con el más corto.
        Es el problema del viajante: k! órdenes para k tiendas."""
        mejor_r, mejor_m = None, float("inf")
        for orden in permutations(conjunto):
            ruta = ["Casa"] + list(orden) + ["Casa"]
            m = minutos_ruta(matriz, ruta)
            if m < mejor_m:
                mejor_r, mejor_m = ruta, m
        return mejor_r, mejor_m

    def evaluar(conjunto):
        """Coste de una solución completa; si mejora la mejor, la guardamos."""
        # cada producto, en la tienda más barata DENTRO del conjunto elegido
        compra = {p: min((t for t in conjunto if t in precios[p]),
                         key=lambda t: precios[p][t]) for p in lista}
        euros = sum(precios[p][t] for p, t in compra.items())
        ruta, minutos = mejor_ruta(conjunto)
        total = euros + PESO_TIEMPO * minutos
        if total < mejor["total"]:
            mejor.update(total=total, compra=compra, ruta=ruta, euros=euros, minutos=minutos)

    def backtrack(i, elegidas):
        """i = tienda que toca decidir; elegidas = tiendas incluidas hasta ahora."""
        nodos[0] += 1

        if poda:
            # PODA 0: no visitamos más de max_tiendas (nadie recorre 8 supermercados)
            if len(elegidas) > max_tiendas:
                return
            posibles = elegidas + tiendas[i:]
            ...   # el resto queda igual
        
        if poda:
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
            if cota_e + PESO_TIEMPO * cota_t >= mejor["total"]:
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

