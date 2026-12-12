# dibujo.py  (dibuja el mapa y las rutas con matplotlib)
# Instalar una vez:  pip install matplotlib
import os
import matplotlib
matplotlib.use("Agg")                    # dibuja en memoria y guarda un PNG
import matplotlib.pyplot as plt
from matplotlib.patches import FancyArrowPatch
from math import cos, sin, pi
from grafo import dijkstra, camino

# Posición (x, y) de cada nodo en el dibujo. Es solo estética: no está a escala.
POSICIONES = {
    "Casa": (4.6, 0), "Mercadona": (2.6, 2.8), "Dia": (2.6, -2.8),
    "Carrefour": (8.2, 0), "Lidl": (10.6, 2.4), "Alcampo": (10.6, -2.4),
}

def _posiciones(grafo):
    """Usa POSICIONES; si hay nodos que no están, coloca todos en círculo."""
    if all(n in POSICIONES for n in grafo):
        return POSICIONES
    nodos = sorted(grafo)
    return {n: (3 * cos(2 * pi * i / len(nodos)), 3 * sin(2 * pi * i / len(nodos)))
            for i, n in enumerate(nodos)}

def _camino_real(grafo, ruta):
    """La ruta ['Casa','Lidl','Casa'] salta entre tiendas; aquí la convertimos en los
    tramos reales del mapa (con Dijkstra y camino()). Devuelve una lista de tramos (u, v)."""
    tramos = []
    for a, b in zip(ruta, ruta[1:]):
        _, previo = dijkstra(grafo, a)
        pasos = camino(previo, b)        # p.ej. Casa -> Carrefour -> Lidl
        tramos += list(zip(pasos, pasos[1:]))
    return tramos

def _dibujar_panel(ax, grafo, pos, titulo, sol):
    ruta = sol["ruta"]
    tramos = _camino_real(grafo, ruta)
    visitadas = set(ruta) - {"Casa"}
    # 1) todas las aristas del mapa, en gris, con sus minutos
    for u in grafo:
        for v, minutos in grafo[u].items():
            if u < v:                    # cada arista una sola vez
                (x1, y1), (x2, y2) = pos[u], pos[v]
                ax.plot([x1, x2], [y1, y2], color="#c8c8c8", lw=1.5, zorder=1)
                ax.text((x1 + x2) / 2, (y1 + y2) / 2, str(minutos), fontsize=9, color="#555",
                        ha="center", va="center", zorder=2,
                        bbox=dict(boxstyle="round,pad=0.15", fc="white", ec="none"))
    # 2) los tramos de la ruta, como flechas curvas (así ida y vuelta no se pisan)
    for u, v in tramos:
        ax.add_patch(FancyArrowPatch(pos[u], pos[v], arrowstyle="-|>", mutation_scale=18,
                                     connectionstyle="arc3,rad=0.18", color="#d6336c",
                                     lw=2.5, zorder=3, shrinkA=28, shrinkB=28))
    # 3) los nodos: casa, tiendas visitadas (con su número de visita) y resto
    orden = {t: i for i, t in enumerate([n for n in ruta if n != "Casa"], start=1)}
    for n, (x, y) in pos.items():
        color = "#4c6ef5" if n == "Casa" else ("#fab005" if n in visitadas else "#f1f3f5")
        ax.scatter([x], [y], s=3000, color=color, edgecolor="#333", zorder=4)
        etiqueta = n if n not in orden else f"{n}\nvisita {orden[n]}"
        ax.text(x, y, etiqueta, ha="center", va="center", fontsize=8.5, weight="bold",
                zorder=5, color="white" if n == "Casa" else "black")
    compra = {}
    for prod, tienda in sol["compra"].items():
        compra.setdefault(tienda, []).append(prod)
    detalle = "\n".join(f"{t}: {', '.join(p)}" for t, p in compra.items())
    ax.set_title(f"{titulo}\n{sol['euros']:.2f} € + {sol['minutos']} min  ->  coste {sol['total']:.2f}",
                 fontsize=11, weight="bold")
    ax.text(0.5, -0.04, detalle, transform=ax.transAxes, ha="center", va="top", fontsize=8.5)
    ax.margins(0.12)                     # margen para que los nodos no se corten
    ax.set_aspect("equal")
    ax.axis("off")

def dibujar_rutas(grafo, soluciones, archivo="rutas.png"):
    """soluciones = [(titulo, solucion), ...]; cada solucion es un dict con compra,
    ruta, euros, minutos y total (el mismo formato que devuelven los métodos)."""
    pos = _posiciones(grafo)
    fig, axes = plt.subplots(1, len(soluciones), figsize=(7 * len(soluciones), 5.8))
    if len(soluciones) == 1:
        axes = [axes]
    for ax, (titulo, sol) in zip(axes, soluciones):
        _dibujar_panel(ax, grafo, pos, titulo, sol)
    fig.tight_layout()
    fig.savefig(archivo, dpi=150, bbox_inches="tight")
    print(f"Gráfico guardado en {archivo}")
    if hasattr(os, "startfile"):         # en Windows, abre la imagen directamente
        try:
            os.startfile(archivo)
        except OSError:
            pass

if __name__ == "__main__":
    from db import cargar_grafo, cargar_precios
    from optimo import resolver_optimo
    from voraz import resolver_voraz
    lista = ["leche", "pan", "huevos", "pollo", "manzanas", "aceite"]
    g, pr = cargar_grafo(), cargar_precios()
    peso = 0.05                          # fin de semana
    c, r, e, m, _ = resolver_voraz(lista, g, pr, peso)
    voraz = {"compra": c, "ruta": r, "euros": e, "minutos": m, "total": e + peso * m}
    optimo, _ = resolver_optimo(lista, g, pr, peso=peso)
    dibujar_rutas(g, [("Voraz", voraz), ("Óptimo", optimo)])