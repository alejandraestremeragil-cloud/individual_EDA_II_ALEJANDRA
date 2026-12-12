# dibujo.py  (dibuja el mapa, el árbol de decisiones y los escenarios con matplotlib)
# Instalar una vez:  pip install matplotlib
import os
import matplotlib
matplotlib.use("Agg")                    # dibuja en memoria y guarda un PNG
import matplotlib.pyplot as plt
from matplotlib.patches import FancyArrowPatch
from math import cos, sin, pi
from grafo import dijkstra, camino

def _abrir(archivo):
    """En Windows, abre la imagen directamente."""
    print(f"Gráfico guardado en {archivo}")
    if hasattr(os, "startfile"):
        try:
            os.startfile(archivo)
        except OSError:
            pass

# =====================================================================
# MAPA CON LAS RUTAS
# =====================================================================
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
    _abrir(archivo)

# =====================================================================
# ÁRBOL DE DECISIONES: cómo visita y cómo poda cada método
# =====================================================================
MOTIVOS = {"max": "más de\n4 tiendas", "cobertura": "no cubre\nla lista", "cota": "cota ≥\nmejor"}

def _layout_arbol(nodos):
    """Coloca los nodos: las hojas del dibujo en fila (una por hueco) y cada padre
    centrado sobre sus hijos. Un nodo cortado ocupa un solo hueco (su subárbol no se dibuja)."""
    hijos = {n["id"]: [] for n in nodos}
    for n in nodos:
        if n["padre"] is not None:
            hijos[n["padre"]].append(n["id"])
    x = {}
    contador = [0]
    def colocar(nid):
        if not hijos[nid]:
            x[nid] = contador[0]
            contador[0] += 1
        else:
            for h in hijos[nid]:
                colocar(h)
            x[nid] = sum(x[h] for h in hijos[nid]) / len(hijos[nid])
    colocar(0)
    return x, contador[0]

def _panel_arbol(ax, titulo, traza, total_completo):
    nodos, tiendas = traza["nodos"], traza["tiendas"]
    nodos = {n["id"]: n for n in nodos}
    x, ancho = _layout_arbol(list(nodos.values()))
    visitados = sum(1 for n in nodos.values() if n.get("orden") is not None)
    for n in nodos.values():                       # 1) aristas con SÍ / NO
        if n["padre"] is None:
            continue
        p = nodos[n["padre"]]
        x1, y1, x2, y2 = x[p["id"]], -p["nivel"], x[n["id"]], -n["nivel"]
        ax.plot([x1, x2], [y1, y2], color="#bbb", lw=1.2, zorder=1)
        ax.text((x1 + x2) / 2 + (-0.08 if n["decision"] == "SÍ" else 0.08), (y1 + y2) / 2 + 0.05,
                n["decision"], fontsize=7, ha="center", va="center", zorder=2,
                color="#2b8a3e" if n["decision"] == "SÍ" else "#868e96", weight="bold")
    for n in nodos.values():                       # 2) nodos según su estado
        nx, ny = x[n["id"]], -n["nivel"]
        est = n["estado"]
        if est in MOTIVOS:                         # cortado
            ax.scatter([nx], [ny], s=330, marker="s", color="#ffa8a8", edgecolor="#c92a2a", zorder=3)
            ax.text(nx, ny, "✕", ha="center", va="center", fontsize=9, color="#c92a2a", zorder=4, weight="bold")
            texto = MOTIVOS[est]
            if est == "cota" and n["cota"] is not None:
                texto = f"cota {n['cota']:.1f}\n≥ mejor"
            ahorro = 2 ** (len(tiendas) - n["nivel"] + 1) - 2       # nodos de su subárbol, que ya no se visitan
            if ahorro > 0:
                texto += f"\n(se evitan {ahorro})"
            ax.text(nx, ny - 0.22, texto, ha="center", va="top", fontsize=6.3, color="#c92a2a")
        elif est == "pendiente":                   # B&B: quedó en la cola y nunca se abrió
            ax.scatter([nx], [ny], s=330, marker="o", facecolor="white", edgecolor="#868e96",
                       linestyle="--", zorder=3)
            ahorro = 2 ** (len(tiendas) - n["nivel"] + 1) - 1       # él y todo su subárbol
            ax.text(nx, ny - 0.22, f"sin abrir\n(se evitan {ahorro})", ha="center", va="top", fontsize=6.3, color="#868e96")
        else:                                      # visitado y desarrollado, u hoja evaluada
            es_hoja = est == "hoja"
            es_mejor = n["id"] == traza["mejor_id"]
            ax.scatter([nx], [ny], s=330, marker="D" if es_hoja else "o",
                       color="#ffd43b" if es_hoja else "#74c0fc",
                       edgecolor="#2b8a3e" if es_mejor else "#333", linewidth=3 if es_mejor else 1, zorder=3)
            ax.text(nx, ny, str(n["orden"]), ha="center", va="center", fontsize=7.5, weight="bold", zorder=4)
            if es_hoja:
                ax.text(nx, ny - 0.22, f"{n['total']:.2f}" + ("\n★ mejor" if es_mejor else ""),
                        ha="center", va="top", fontsize=6.8, color="#2b8a3e" if es_mejor else "#333", weight="bold")
    for i, t in enumerate(tiendas):                # 3) a qué tienda corresponde cada nivel
        ax.text(-0.9, -(i + 0.5), f"¿Visito {t}?", ha="right", va="center", fontsize=8, color="#555")
    sub = "" if traza.get("inicial") is None else f"  |  parte del voraz como cota inicial ({traza['inicial']:.2f})"
    ax.set_title(f"{titulo}: {visitados} nodos visitados de {total_completo} posibles{sub}",
                 fontsize=11, weight="bold", loc="left")
    ax.set_xlim(-1, max(ancho, 6))
    ax.set_ylim(-len(tiendas) - 1.0, 0.6)
    ax.axis("off")

def dibujar_arboles(trazas, total_completo, archivo="arbol.png"):
    """trazas = [(titulo, traza), ...]. Un panel por método, uno encima de otro."""
    anchos = [_layout_arbol(t["nodos"])[1] for _, t in trazas]
    fig, axes = plt.subplots(len(trazas), 1, figsize=(max(13, 0.62 * max(anchos) + 3), 5.2 * len(trazas)))
    if len(trazas) == 1:
        axes = [axes]
    for ax, (titulo, traza) in zip(axes, trazas):
        _panel_arbol(ax, titulo, traza, total_completo)
    leyenda = ("Cada nodo es una decisión parcial: ¿visito esta tienda? (SÍ) o (NO).   "
               "Azul = nodo visitado (el número es el orden de visita)   Amarillo ◆ = solución completa (su coste total)\n"
               "Rojo ✕ = rama cortada (su subárbol entero NO se visita)   Gris discontinuo = quedó pendiente y nunca se abrió   "
               "Verde ★ = mejor solución")
    fig.text(0.5, 0.0, leyenda, ha="center", va="top", fontsize=8.5, color="#333")
    fig.tight_layout()
    fig.savefig(archivo, dpi=150, bbox_inches="tight")
    _abrir(archivo)

# =====================================================================
# ESCENARIOS: cuándo gana el voraz
# =====================================================================
def dibujar_escenarios(curvas, franjas, archivo="escenarios.png"):
    """curvas = {nombre_lista: (pesos, costes_voraz, costes_optimo)};
    franjas = [(nombre, peso)] para marcarlas en el eje horizontal."""
    n = len(curvas)
    filas = (n + 1) // 2
    fig, axes = plt.subplots(filas, 2, figsize=(13, 4.3 * filas), squeeze=False)
    for ax, (nombre, (pesos, voraz, optimo)) in zip(axes.flat, curvas.items()):
        ax.plot(pesos, voraz, color="#e03131", lw=2.2, label="Voraz")
        ax.plot(pesos, optimo, color="#1c7ed6", lw=2.2, linestyle="--", label="Exacto (óptimo)")
        iguales = [p for p, v, o in zip(pesos, voraz, optimo) if v - o <= 0.005]
        if iguales:                                # zona donde el voraz ya es óptimo
            ax.axvspan(min(iguales) - 0.003, max(iguales) + 0.003, color="#8ce99a", alpha=0.35,
                       label="El voraz basta")
        for nom, p in franjas:
            ax.axvline(p, color="#adb5bd", lw=0.8, linestyle=":")
            ax.text(p, ax.get_ylim()[1], nom, rotation=90, va="top", ha="right", fontsize=7, color="#868e96")
        ax.set_title(nombre, fontsize=10.5, weight="bold")
        ax.set_xlabel("Lo que vale tu minuto (€/min)")
        ax.set_ylabel("Coste total (€)")
        ax.legend(fontsize=8, loc="lower right")
        ax.grid(alpha=0.25)
    for ax in list(axes.flat)[n:]:
        ax.axis("off")
    fig.suptitle("¿Cuándo gana el voraz? Donde las dos líneas se tocan, el voraz es tan bueno como el óptimo",
                 fontsize=12, weight="bold")
    fig.tight_layout()
    fig.savefig(archivo, dpi=150, bbox_inches="tight")
    _abrir(archivo)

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