# arbol.py  (registra el árbol de decisiones de cada método para poder dibujarlo)
# Repite la lógica de optimo.py (backtracking) y metodos.py (Branch and Bound), pero
# apuntando cada nodo: qué decisión se tomó, en qué orden se visitó y por qué se cortó.
import heapq
from itertools import permutations
from voraz import PESO_TIEMPO, minutos_ruta, resolver_voraz
from metodos import _preparar, _cubre, _compra_y_euros

def _mejor_ruta(conjunto, matriz):
    """Mejor orden de visita probando las permutaciones (k <= M, como mucho 24)."""
    mejor = float("inf")
    for orden in permutations(conjunto):
        mejor = min(mejor, minutos_ruta(matriz, ["Casa"] + list(orden) + ["Casa"]))
    return mejor

def _cota(elegidas, i, tiendas, matriz, lista, precios, peso, max_tiendas):
    """Límite inferior del coste de cualquier solución de esta rama.
    Devuelve (cota, motivo): motivo es None si la rama es viable."""
    if len(elegidas) > max_tiendas:
        return float("inf"), "max"
    posibles = elegidas + tiendas[i:]
    if not _cubre(posibles, lista, precios):
        return float("inf"), "cobertura"
    cota_e = sum(min(precios[p][t] for t in posibles if t in precios[p]) for p in lista)
    cota_t = 2 * max((matriz["Casa"][t] for t in elegidas), default=0)
    return cota_e + peso * cota_t, None

def trazar_backtracking(lista, grafo, precios, peso=PESO_TIEMPO, max_tiendas=4):
    """Devuelve un diccionario con los nodos del árbol. Cada nodo es un diccionario con:
    id, padre, nivel, decision ('SÍ'/'NO'), estado, cota, orden (de visita), total (hojas)."""
    tiendas, matriz = _preparar(lista, grafo, precios)
    nodos, mejor = [], {"total": float("inf"), "id": None}

    def rec(i, elegidas, padre, decision):
        nodo = {"id": len(nodos), "padre": padre, "nivel": i, "decision": decision,
                "estado": None, "cota": None, "orden": len(nodos) + 1, "total": None}
        nodos.append(nodo)                         # cada llamada = un nodo visitado
        cota, motivo = _cota(elegidas, i, tiendas, matriz, lista, precios, peso, max_tiendas)
        nodo["cota"] = None if cota == float("inf") else cota
        if motivo:                                 # PODA 0 o PODA 1
            nodo["estado"] = motivo
            return
        if cota >= mejor["total"]:                 # PODA 2: la cota no mejora la mejor solución
            nodo["estado"] = "cota"
            return
        if i == len(tiendas):                      # hoja: solución completa
            _, euros = _compra_y_euros(elegidas, lista, precios)
            total = euros + peso * _mejor_ruta(elegidas, matriz)
            nodo["estado"], nodo["total"] = "hoja", total
            if total < mejor["total"]:
                mejor["total"], mejor["id"] = total, nodo["id"]
            return
        nodo["estado"] = "expandido"
        rec(i + 1, elegidas + [tiendas[i]], nodo["id"], "SÍ")
        rec(i + 1, elegidas, nodo["id"], "NO")

    rec(0, [], None, None)
    return {"nodos": nodos, "tiendas": tiendas, "mejor_id": mejor["id"], "inicial": None}

def trazar_bb(lista, grafo, precios, peso=PESO_TIEMPO, max_tiendas=4):
    """Igual que trazar_backtracking, pero para Branch and Bound (best-first).
    Los nodos 'sin abrir' (orden None) no cuentan como visitados."""
    tiendas, matriz = _preparar(lista, grafo, precios)
    nodos, mejor = [], {"total": float("inf"), "id": None}

    compra_v, _, e_v, m_v, _ = resolver_voraz(lista, grafo, precios, peso)
    inicial = None
    if len(set(compra_v.values())) <= max_tiendas:
        mejor["total"] = inicial = e_v + peso * m_v      # el voraz como cota inicial

    def nuevo(i, elegidas, padre, decision):
        cota, motivo = _cota(elegidas, i, tiendas, matriz, lista, precios, peso, max_tiendas)
        nodo = {"id": len(nodos), "padre": padre, "nivel": i, "decision": decision,
                "estado": "pendiente", "cota": None if cota == float("inf") else cota,
                "orden": None, "total": None, "elegidas": elegidas}
        nodos.append(nodo)
        if motivo:
            nodo["estado"] = motivo                    # nunca entra en la cola
        elif cota >= mejor["total"]:
            nodo["estado"] = "cota"                    # no entra en la cola: no puede mejorar
        else:
            heapq.heappush(cola, (cota, nodo["id"]))
        return nodo

    cola = []
    nuevo(0, [], None, None)
    orden = 0
    while cola:
        c, nid = heapq.heappop(cola)
        if c >= mejor["total"]:                        # la mejor pendiente ya no mejora: PARAR
            break
        nodo = nodos[nid]
        orden += 1
        nodo["orden"] = orden
        i, elegidas = nodo["nivel"], nodo["elegidas"]
        if i == len(tiendas):
            _, euros = _compra_y_euros(elegidas, lista, precios)
            total = euros + peso * _mejor_ruta(elegidas, matriz)
            nodo["estado"], nodo["total"] = "hoja", total
            if total < mejor["total"]:
                mejor["total"], mejor["id"] = total, nid
            continue
        nodo["estado"] = "expandido"
        nuevo(i + 1, elegidas + [tiendas[i]], nid, "SÍ")
        nuevo(i + 1, elegidas, nid, "NO")
    return {"nodos": nodos, "tiendas": tiendas, "mejor_id": mejor["id"], "inicial": inicial}

if __name__ == "__main__":
    from db import cargar_grafo, cargar_precios
    from optimo import resolver_optimo
    from metodos import branch_and_bound
    g, pr = cargar_grafo(), cargar_precios()
    lista = ["leche", "pan", "huevos", "pollo", "manzanas", "aceite"]
    t1 = trazar_backtracking(lista, g, pr)
    t2 = trazar_bb(lista, g, pr)
    print("backtracking:", len(t1["nodos"]), "nodos | optimo.py:", resolver_optimo(lista, g, pr)[1])
    print("B&B:", sum(1 for n in t2["nodos"] if n["orden"]), "visitados | metodos.py:", branch_and_bound(lista, g, pr)[1])