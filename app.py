# app.py
# Menú de la aplicación: lo único que habla con el usuario.
# No sabe SQL ni Dijkstra: llama a los demás módulos (como en S13).
import time
from datetime import datetime
from db import init_db, cargar_grafo, cargar_precios
from voraz import resolver_voraz
from optimo import resolver_optimo
from metodos import branch_and_bound, programacion_dinamica

def tiendas_de_la_compra(compra):
    """Agrupa {producto: tienda} en {tienda: [productos]} para mostrarlo ordenado."""
    por_tienda = {}
    for producto, tienda in compra.items():
        por_tienda.setdefault(tienda, []).append(producto)
    return por_tienda

def pedir_lista(precios):
    """Pide los productos por teclado y se queda solo con los que existen."""
    print("Productos disponibles:", ", ".join(sorted(precios)))
    texto = input("Escribe tu lista separada por comas: ")
    lista = []
    for nombre in texto.split(","):
        nombre = nombre.strip().lower()           # quita espacios y pasa a minúsculas
        if nombre in precios and nombre not in lista:
            lista.append(nombre)
        elif nombre:                              # si no está vacío y no existe, avisamos
            print(f"  (ignorado: '{nombre}' no está en la base de datos)")
    return lista

# Tabla de franjas: cuánto vale un minuto de tu tiempo según CUÁNDO vas a comprar.
# (nombre, cuándo, € por minuto, por qué)
FRANJAS = [
    ("Madrugada",       "00:00-07:00 (cualquier día)", 0.30, "cansancio y sin transporte: perder tiempo sale caro"),
    ("Horario laboral", "07:00-18:00 (lunes a viernes)", 0.20, "tiempo escaso: cada minuto cuenta"),
    ("Tarde-noche",     "18:00-24:00 (lunes a viernes)", 0.12, "ya has acabado, pero quieres llegar a casa"),
    ("Fin de semana",   "sábado y domingo (desde las 07:00)", 0.05, "tiempo libre: te compensa ahorrar aunque tardes"),
]

def franja_actual():
    """Mira el reloj del ordenador y devuelve el número de franja (0-3) que toca ahora."""
    ahora = datetime.now()
    if ahora.hour < 7:                 # madrugada manda sobre todo lo demás
        return 0
    if ahora.weekday() >= 5:           # weekday(): lunes=0 ... sábado=5, domingo=6
        return 3
    if ahora.hour < 18:
        return 1
    return 2

def pedir_peso():
    """Enseña la tabla de franjas y devuelve los € que vale un minuto de tu tiempo."""
    print("\n¿Cuándo vas a hacer la compra? Cuánto vale tu tiempo:")
    print(f"  {'':2}{'Franja':<16}{'Cuándo':<37}{'€/min':<7}Motivo")
    for i, (nombre, cuando, peso, motivo) in enumerate(FRANJAS, start=1):
        print(f"  {i}. {nombre:<16}{cuando:<37}{peso:<7.2f}{motivo}")
    print("  5. Personalizado (escribes tú el valor)")
    sugerida = franja_actual() + 1     # la que corresponde a la hora actual
    eleccion = input(f"Elige 1-5 (Enter = {sugerida}, la de ahora mismo): ").strip() or str(sugerida)
    if eleccion in ("1", "2", "3", "4"):
        return FRANJAS[int(eleccion) - 1][2]
    if eleccion == "5":
        try:
            peso = float(input("€ por minuto (ej. 0.10): ").replace(",", "."))
            return peso if peso >= 0 else 0.10
        except ValueError:
            pass
    print("  Opción no válida: uso 0.10 €/min.")
    return 0.10

def _voraz(lista, grafo, precios, peso):
    """Adapta resolver_voraz para que devuelva lo mismo que los demás métodos."""
    compra, ruta, euros, minutos, _ = resolver_voraz(lista, grafo, precios, peso)
    return {"compra": compra, "ruta": ruta, "euros": euros, "minutos": minutos,
            "total": euros + peso * minutos}, None

MAX_TIENDAS = 4                         # el mismo límite que usan los métodos exactos

def explicar(nombre, T, P, nodos, k_voraz):
    """Texto de qué hace cada método y CUÁNTO CUESTA, con los números de esta compra.
    T = tiendas candidatas, P = productos de la lista, nodos = nodos/estados medidos."""
    completo = 2 ** (T + 1) - 1         # nodos del árbol de decisiones completo
    if nombre == "Voraz":
        return [f"Decide en un solo paso: cada producto, a su tienda más barata. No explora alternativas.",
                f"Coste: O(P·T) = {P}·{T} = {P * T} comparaciones (+ Dijkstra). Es el más rápido.",
                f"Pero NO mira el tiempo al elegir y no respeta el máximo de {MAX_TIENDAS} tiendas (usa {k_voraz})."]
    if nombre == "Fuerza bruta":
        return [f"Prueba TODAS las combinaciones: cada tienda se visita o no, así que hay 2^T = 2^{T} = {2 ** T} combinaciones.",
                f"Coste: O(2^T) ({completo} nodos del árbol). Cada tienda nueva DUPLICA el trabajo:",
                "con 30 tiendas serían " + format(2 ** 30, ",").replace(",", ".") + " combinaciones. Es exacto, pero muy costoso."]
    if nombre == "Backtracking + poda":
        return [f"Recorre el mismo árbol de decisiones SÍ/NO, pero corta las ramas que ya no pueden ganar.",
                f"Peor caso igual que la fuerza bruta, O(2^T); aquí visitó {nodos} de los {completo} nodos.",
                f"Memoria pequeña: solo guarda la rama que está explorando."]
    if nombre == "Branch and Bound":
        return [f"Como el backtracking, pero con cola de prioridad: abre siempre la rama de menor cota",
                f"y arranca con la solución del voraz como mejor conocida. Visitó {nodos} de los {completo} nodos.",
                f"Gasta más memoria que el backtracking porque guarda la cola de ramas pendientes."]
    return [f"NO recorre el árbol de decisiones. Construye rutas por tamaño (1, 2, ... {MAX_TIENDAS} tiendas)",
            f"y guarda cada subproblema (conjunto de tiendas + última tienda) para no recalcularlo.",
            f"Coste: O(T^(M+1)) de tiempo y O(T^M) de memoria: guardó {nodos} ESTADOS (no son 'nodos' del árbol,",
            f"por eso no se comparan con los demás). Cambia memoria por tiempo."]

def linea_solucion(sol):
    por_tienda = tiendas_de_la_compra(sol["compra"])
    compra = " | ".join(f"{t}: {', '.join(p)}" for t, p in por_tienda.items())
    return [f"Compra: {compra}",
            f"Ruta: {' -> '.join(sol['ruta'])}",
            f"{sol['euros']:.2f} € + {sol['minutos']} min  =  coste total {sol['total']:.2f}"]

def comparar(grafo, precios):
    lista = pedir_lista(precios)
    if not lista:
        print("Lista vacía.")
        return
    peso = pedir_peso()
    T = len({t for p in lista for t in precios[p]})       # tiendas candidatas
    P = len(lista)

    # (nombre, tipo según S18, función que devuelve (solución, nodos explorados))
    metodos = [
        ("Voraz",               "heurístico", lambda: _voraz(lista, grafo, precios, peso)),
        ("Fuerza bruta",        "exacto",     lambda: resolver_optimo(lista, grafo, precios, poda=False, peso=peso)),
        ("Backtracking + poda", "exacto",     lambda: resolver_optimo(lista, grafo, precios, poda=True, peso=peso)),
        ("Branch and Bound",    "exacto",     lambda: branch_and_bound(lista, grafo, precios, peso=peso)),
        ("Prog. dinámica",      "exacto",     lambda: programacion_dinamica(lista, grafo, precios, peso=peso)),
    ]
    resultados = []
    for nombre, tipo, f in metodos:
        t0 = time.perf_counter()
        sol, nodos = f()                                  # ejecutamos el método
        ms = (time.perf_counter() - t0) * 1000            # y medimos cuánto tarda
        resultados.append((nombre, tipo, sol, nodos, ms))

    # 1) Tabla resumen (cada método en su fila; la última columna lleva su propia unidad)
    print(f"\n{'Método':<21}{'Tipo':<12}{'Gasto':>9}{'Minutos':>9}{'Coste total':>13}{'Tiempo':>11}  Trabajo realizado")
    for nombre, tipo, sol, nodos, ms in resultados:
        if nodos is None:
            trabajo = "1 decisión por producto"
        elif nombre == "Prog. dinámica":
            trabajo = f"{nodos} estados guardados"
        else:
            trabajo = f"{nodos} nodos del árbol"
        print(f"{nombre:<21}{tipo:<12}{sol['euros']:>7.2f} €{sol['minutos']:>9}{sol['total']:>13.2f}{ms:>8.2f} ms  {trabajo}")

    # 2) Cada método por separado: qué hace, cuánto cuesta y qué solución encuentra
    k_voraz = len(set(resultados[0][2]["compra"].values()))
    for nombre, tipo, sol, nodos, ms in resultados:
        print(f"\n=== {nombre.upper()} ({tipo}) ===")
        for linea in explicar(nombre, T, P, nodos, k_voraz) + linea_solucion(sol):
            print("  " + linea)

    # 3) Veredicto: ¿quién consigue el mejor coste? (el voraz no siempre pierde)
    voraz = resultados[0][2]
    exacto = resultados[2][2]
    totales = {round(sol["total"], 2) for _, tipo, sol, _, _ in resultados if tipo == "exacto"}
    print("\n=== VEREDICTO ===")
    if len(totales) == 1:
        print(f"Los 4 métodos exactos coinciden: coste total {totales.pop():.2f}")
    else:
        print("¡Atención! Los métodos exactos no coinciden:", totales)
    diferencia = voraz["total"] - exacto["total"]
    if diferencia <= 0.005 and k_voraz <= MAX_TIENDAS:
        print("Aquí el voraz ya consigue el mejor coste: no hace falta nada más complejo.")
    elif diferencia <= 0.005:
        print(f"El voraz sale igual o mejor, pero usa {k_voraz} tiendas (más del límite de {MAX_TIENDAS}).")
    else:
        print(f"Los exactos ganan: te ahorran {diferencia:.2f} de coste total frente al voraz.")

    if input("\n¿Dibujar las rutas en un gráfico? (s/n): ").strip().lower() == "s":
        from dibujo import dibujar_rutas   # import aquí para no exigir matplotlib si no se usa
        dibujar_rutas(grafo, [("Voraz", voraz), ("Exacto", exacto)])

# Listas de ejemplo para ver CUÁNDO gana cada método
LISTAS_EJEMPLO = {
    "Básicos (leche, pan, pasta)":  ["leche", "pan", "pasta"],
    "Leche y yogures":              ["leche", "yogures"],
    "Pollo y aceite":               ["pollo", "aceite"],
    "Compra semanal (6 productos)": ["leche", "pan", "huevos", "pollo", "manzanas", "aceite"],
}

def escenarios(grafo, precios):
    """Compara voraz y exacto para varias listas y para cada franja horaria."""
    pesos = [(0.0, "Tiempo gratis")] + [(f[2], f[0]) for f in reversed(FRANJAS)]
    print("\nCelda = cuánto AHORRA el óptimo frente al voraz (en coste total). 'voraz basta' = empatan.")
    print(f"\n{'Lista':<31}" + "".join(f"{n + ' ' + format(p, '.2f'):>22}" for p, n in pesos))
    for nombre, lista in LISTAS_EJEMPLO.items():
        fila = f"{nombre:<31}"
        for peso, _ in pesos:
            _, _, e, m, _ = resolver_voraz(lista, grafo, precios, peso)
            sol, _ = resolver_optimo(lista, grafo, precios, peso=peso)
            dif = (e + peso * m) - sol["total"]
            fila += f"{('voraz basta' if dif <= 0.005 else format(dif, '.2f')):>22}"
        print(fila)
    print("\nMoraleja: si lo que necesitas está barato en la tienda cercana, o tu tiempo no cuesta,")
    print("el voraz basta. Cuando las tiendas baratas están lejos y tu tiempo vale, ganan los exactos.")

def main():
    init_db()                       # recrea la base de datos desde datos.sql
    grafo = cargar_grafo()          # mapa en memoria (lista de adyacencia)
    precios = cargar_precios()      # {producto: {tienda: euros}}
    opciones = {
        "1": ("Ver productos y precios", lambda: [print(p, precios[p]) for p in sorted(precios)]),
        "2": ("Planificar mi compra (compara todos los métodos)", lambda: comparar(grafo, precios)),
        "3": ("¿Cuándo gana el voraz? (escenarios)", lambda: escenarios(grafo, precios)),
    }
    while True:
        print("\n=== Optimizador de la compra ===")
        for k, (texto, _) in opciones.items():
            print(k, texto)
        eleccion = input("Opción (q para salir): ")
        if eleccion == "q":
            break
        opciones.get(eleccion, ("", lambda: print("No existe")))[1]()

if __name__ == "__main__":
    main()