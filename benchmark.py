# benchmark.py
import random
import time
from optimo import resolver_optimo
from voraz import resolver_voraz

def generar(n_tiendas, n_prod=8, seed=0):
    """Crea una instancia aleatoria: precios y un mapa conexo. Con seed es reproducible."""
    rnd = random.Random(seed)
    tiendas = [f"T{i}" for i in range(1, n_tiendas + 1)]
    productos = [f"P{i}" for i in range(1, n_prod + 1)]
    precios = {}
    for p in productos:
        # cada tienda vende el producto con probabilidad 0.8, a un precio aleatorio
        precios[p] = {t: round(rnd.uniform(1, 10), 2) for t in tiendas if rnd.random() < 0.8}
        if not precios[p]:                     # que cada producto lo venda alguien
            precios[p][rnd.choice(tiendas)] = 5.0
    nodos = ["Casa"] + tiendas
    grafo = {n: {} for n in nodos}
    def arista(a, b):
        m = rnd.randint(3, 20)                 # minutos entre 3 y 20
        grafo[a][b] = m
        grafo[b][a] = m
    for i in range(1, len(nodos)):             # cada nodo se conecta a uno anterior: grafo conexo
        arista(nodos[i], nodos[rnd.randrange(i)])
    for _ in range(n_tiendas):                 # aristas extra para que haya atajos
        a, b = rnd.sample(nodos, 2)
        if b not in grafo[a]:
            arista(a, b)
    return grafo, precios, productos

def medir(f):
    """Ejecuta f() y devuelve (resultado, segundos)."""
    t = time.perf_counter()
    r = f()
    return r, time.perf_counter() - t

print(f"{'n':>3} | {'nodos sin':>9} | {'nodos con':>9} | {'s sin':>7} | {'s con':>7} | {'voraz':>6} | {'óptimo':>6} | tiendas voraz")
for n in range(4, 19, 2):                      # de 4 a 18 tiendas
    g, pr, lista = generar(n, seed=n)
    voraz, _ = medir(lambda: resolver_voraz(lista, g, pr))
    (sol_p, nodos_p), t_p = medir(lambda: resolver_optimo(lista, g, pr, poda=True))
    if n <= 16:                                # sin poda con n>16 tarda demasiado
        (_, nodos_s), t_s = medir(lambda: resolver_optimo(lista, g, pr, poda=False))
    else:
        nodos_s, t_s = None, None
    n_voraz = len(set(voraz[0].values()))      # tiendas distintas que visita el voraz
    print(f"{n:>3} | {str(nodos_s):>9} | {nodos_p:>9} | "
          f"{('-' if t_s is None else format(t_s, '.3f')):>7} | {t_p:>7.3f} | "
          f"{voraz[4]:>6.2f} | {sol_p['total']:>6.2f} | {n_voraz}")