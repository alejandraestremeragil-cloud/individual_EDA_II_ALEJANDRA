# benchmark.py  (tabla de eficiencia con datos aleatorios reproducibles)
# Uso:  python benchmark.py
# n = número de tiendas candidatas (el tamaño de la entrada); 8 productos; máximo 4 tiendas.
import random
import time
from optimo import resolver_optimo
from metodos import branch_and_bound, programacion_dinamica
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
    """Ejecuta f() y devuelve (resultado, milisegundos)."""
    t = time.perf_counter()
    r = f()
    return r, (time.perf_counter() - t) * 1000

def miles(x):
    return format(x, ",").replace(",", ".")    # 131071 -> 131.071

NS = range(8, 19, 2)                           # n = 8, 10, ..., 18
filas = []
for n in NS:
    g, pr, lista = generar(n, seed=n)
    (v, _), t_v = medir(lambda: (resolver_voraz(lista, g, pr), None))
    (sp, nodos_p), t_p = medir(lambda: resolver_optimo(lista, g, pr, poda=True))
    (sb, nodos_b), t_b = medir(lambda: branch_and_bound(lista, g, pr))
    (sd, estados), t_d = medir(lambda: programacion_dinamica(lista, g, pr))
    if n <= 16:                                # sin poda con n > 16 tarda demasiado
        (_, nodos_s), t_s = medir(lambda: resolver_optimo(lista, g, pr, poda=False))
    else:
        nodos_s, t_s = None, None
    filas.append((n, nodos_s, nodos_p, nodos_b, estados, t_s, t_p, t_b, t_d, t_v, v, sp, len(set(v[0].values()))))

print("TABLA 1: nodos visitados (cuánto trabajo hace cada método)")
print(f"{'n':>3} | {'Sin poda':>19} | {'Backtracking+poda':>17} | {'Branch and Bound':>16} | {'Prog. dinámica':>14}")
for n, ns, npd, nb, est, *_ in filas:
    sin = miles(ns) if ns is not None else miles(2 ** (n + 1) - 1) + " (teórico)"
    print(f"{n:>3} | {sin:>19} | {miles(npd):>17} | {miles(nb):>16} | {miles(est) + ' estados':>14}")

print("\nTABLA 2: tiempo en milisegundos (depende del ordenador)")
print(f"{'n':>3} | {'Sin poda':>9} | {'Backtracking+poda':>17} | {'Branch and Bound':>16} | {'Prog. dinámica':>14} | {'Voraz':>6}")
for n, ns, npd, nb, est, t_s, t_p, t_b, t_d, t_v, *_ in filas:
    sin = f"{t_s:.1f}" if t_s is not None else "-"
    print(f"{n:>3} | {sin:>9} | {t_p:>17.1f} | {t_b:>16.1f} | {t_d:>14.1f} | {t_v:>6.2f}")

print("\nTABLA 3: coste total (euros + minutos x 0,10) del voraz y del exacto")
print(f"{'n':>3} | {'Voraz':>7} | {'Exacto':>7} | Tiendas que usa el voraz")
for n, *_, v, sp, k_voraz in filas:
    print(f"{n:>3} | {v[4]:>7.2f} | {sp['total']:>7.2f} | {k_voraz}")