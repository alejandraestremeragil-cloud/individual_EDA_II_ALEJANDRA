# graficos.py  (genera las imágenes del documento; NO forma parte del programa)
# Uso:  python graficos.py
# Crea rutas.png y arbol.png reutilizando los módulos del proyecto.
from db import init_db, cargar_grafo, cargar_precios
from voraz import resolver_voraz
from optimo import resolver_optimo
from arbol import trazar_backtracking, trazar_bb
from dibujo import dibujar_rutas, dibujar_arboles

SEMANAL = ["leche", "pan", "huevos", "pollo", "manzanas", "aceite"]

init_db()
grafo, precios = cargar_grafo(), cargar_precios()
n = len({t for p in SEMANAL for t in precios[p]})          # tiendas candidatas

# 1) Mapa con las rutas del voraz y del exacto (fin de semana: 0,05 €/min)
peso = 0.05
c, r, e, m, _ = resolver_voraz(SEMANAL, grafo, precios, peso)
voraz = {"compra": c, "ruta": r, "euros": e, "minutos": m, "total": e + peso * m}
exacto, _ = resolver_optimo(SEMANAL, grafo, precios, peso=peso)
dibujar_rutas(grafo, [("Voraz", voraz), ("Exacto", exacto)], "rutas.png")

# 2) Árbol de decisiones del backtracking y de Branch and Bound (madrugada: 0,30 €/min)
peso = 0.30
dibujar_arboles([("Backtracking + poda", trazar_backtracking(SEMANAL, grafo, precios, peso)),
                 ("Branch and Bound", trazar_bb(SEMANAL, grafo, precios, peso))],
                2 ** (n + 1) - 1, "arbol.png")