# app.py
# Menú de la aplicación: lo único que habla con el usuario.
# No sabe SQL ni Dijkstra: llama a los demás módulos (como en S13).
import time
from datetime import datetime
from math import comb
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
        return ["Decide en un solo paso: cada producto, a su tienda más barata. No explora alternativas.",
                f"Coste: O(P·T) = {P}·{T} = {P * T} comparaciones (+ Dijkstra). Es el más rápido.",
                f"Pero NO mira el tiempo al elegir y no respeta el máximo de {MAX_TIENDAS} tiendas (usa {k_voraz})."]
    if nombre == "Fuerza bruta":
        return [f"Prueba TODAS las combinaciones: cada tienda se visita o no, así que hay 2^T = 2^{T} = {2 ** T} combinaciones.",
                f"Coste: O(2^T). Visita los {completo} nodos del árbol (2^{T + 1} - 1). Cada tienda nueva DUPLICA el trabajo:",
                "con 30 tiendas serían " + format(2 ** 30, ",").replace(",", ".") + " combinaciones. Es exacto, pero muy costoso."]
    if nombre == "Backtracking + poda":
        return ["Recorre el mismo árbol de decisiones SÍ/NO, pero corta las ramas que ya no pueden ganar.",
                f"Peor caso igual que la fuerza bruta, O(2^T); aquí visitó {nodos} de los {completo} nodos ({100 * nodos // completo} %).",
                "Memoria pequeña: solo guarda la rama que está explorando."]
    if nombre == "Branch and Bound":
        return ["Como el backtracking, pero con cola de prioridad: abre siempre la rama de menor cota",
                f"y arranca con la solución del voraz como mejor conocida. Visitó {nodos} de los {completo} nodos ({100 * nodos // completo} %).",
                "Gasta más memoria que el backtracking porque guarda la cola de ramas pendientes."]
    partes = [comb(T, k) * k for k in range(1, min(MAX_TIENDAS, T) + 1)]
    return [f"NO recorre el árbol de decisiones. Construye rutas por tamaño (1, 2, ... {MAX_TIENDAS} tiendas)",
            "y guarda cada subproblema (conjunto de tiendas + última tienda) para no recalcularlo.",
            f"Estados guardados: {' + '.join(map(str, partes))} = {nodos}  (para cada tamaño k: C({T},k)·k).",
            "Coste: O(T^(M+1)) de tiempo y O(T^M) de memoria. Cambia memoria por tiempo;",
            "sus 'estados' no son 'nodos' del árbol, por eso no se comparan con los demás."]

def linea_solucion(sol):
    por_tienda = tiendas_de_la_compra(sol["compra"])
    compra = " | ".join(f"{t}: {', '.join(p)}" for t, p in por_tienda.items())
    return ["-> Solución encontrada:",
            f"   Compra: {compra}",
            f"   Ruta: {' -> '.join(sol['ruta'])}",
            f"   {sol['euros']:.2f} € + {sol['minutos']} min  =  coste total {sol['total']:.2f}"]

def comparar(grafo, precios):
    lista = pedir_lista(precios)
    if not lista:
        print("Lista vacía.")
        return
    peso = pedir_peso()
    T = len({t for p in lista for t in precios[p]})       # tiendas candidatas
    P = len(lista)
    completo = 2 ** (T + 1) - 1

    print("\n" + "=" * 78)
    print("CÓMO LEER LOS NÚMEROS")
    print(f"Hay T = {T} tiendas candidatas. Cada una se puede visitar (SÍ) o no (NO): eso forma un")
    print("ÁRBOL DE DECISIONES. Un 'nodo' es una decisión parcial (p. ej. 'Mercadona sí, Dia no...').")
    print(f"El árbol completo tiene 2^(T+1) - 1 = {completo} nodos. Los métodos se distinguen por")
    print(f"cuántos de esos {completo} nodos necesitan visitar (la programación dinámica funciona distinto).")
    print("=" * 78)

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

    # 1) Cada método por separado: qué hace, cuánto cuesta y qué solución encuentra
    k_voraz = len(set(resultados[0][2]["compra"].values()))
    for nombre, tipo, sol, nodos, ms in resultados:
        print(f"\n=== {nombre.upper()} ({tipo}) ===")
        for linea in explicar(nombre, T, P, nodos, k_voraz) + linea_solucion(sol):
            print("  " + linea)

    # 2) Resumen final en una tabla
    mejor = min(sol["total"] for _, _, sol, _, _ in resultados)
    print("\n" + "=" * 78)
    print("RESUMEN")
    print(f"{'Método':<21}{'Tipo':<12}{'Coste total':>12}{'Frente al mejor':>17}{'Tiempo':>10}   Trabajo realizado")
    for nombre, tipo, sol, nodos, ms in resultados:
        if nodos is None:
            trabajo = f"{P * T} comparaciones"
        elif nombre == "Prog. dinámica":
            trabajo = f"{nodos} estados guardados"
        else:
            trabajo = f"{nodos} de {completo} nodos"
        dif = sol["total"] - mejor
        print(f"{nombre:<21}{tipo:<12}{sol['total']:>12.2f}{('MEJOR' if dif <= 0.005 else '+' + format(dif, '.2f')):>17}{ms:>7.2f} ms   {trabajo}")

    # 3) Veredicto: ¿quién consigue el mejor coste? (el voraz no siempre pierde)
    voraz = resultados[0][2]
    exacto = resultados[2][2]
    totales = {round(sol["total"], 2) for _, tipo, sol, _, _ in resultados if tipo == "exacto"}
    print()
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

    if input("\n¿Dibujar el árbol de decisiones (cómo visita y poda cada método)? (s/n): ").strip().lower() == "s":
        from dibujo import dibujar_arboles     # import aquí para no exigir matplotlib si no se usa
        from arbol import trazar_backtracking, trazar_bb
        dibujar_arboles([("Backtracking + poda", trazar_backtracking(lista, grafo, precios, peso, MAX_TIENDAS)),
                         ("Branch and Bound", trazar_bb(lista, grafo, precios, peso, MAX_TIENDAS))], completo)
    if input("¿Dibujar las rutas en el mapa? (s/n): ").strip().lower() == "s":
        from dibujo import dibujar_rutas
        dibujar_rutas(grafo, [("Voraz", voraz), ("Exacto", exacto)])

# Listas de ejemplo para ver CUÁNDO gana cada método
LISTAS_EJEMPLO = {
    "Básicos":              ["leche", "pan", "pasta"],
    "Leche y yogures":      ["leche", "yogures"],
    "Pollo y aceite":       ["pollo", "aceite"],
    "Compra semanal":       ["leche", "pan", "huevos", "pollo", "manzanas", "aceite"],
}

def escenarios(grafo, precios):
    """Voraz contra exacto, para varias listas y para distintos valores del tiempo."""
    pesos = [("Tiempo gratis", 0.0)] + [(f[0], f[2]) for f in reversed(FRANJAS)]
    print("\nPara cada lista y cada valor de tu minuto: qué tiendas y minutos usa cada método,")
    print("y cuál gana. 'EMPATE' = el voraz ya es tan bueno como el exacto.")
    curvas = {}
    for nombre, lista in LISTAS_EJEMPLO.items():
        print(f"\n>>> {nombre}: {', '.join(lista)}")
        print(f"    {'Franja':<17}{'€/min':>5}  |  {'VORAZ':<24}|  {'EXACTO':<24}|  Resultado")
        for franja, peso in pesos:
            _, _, e, m, _ = resolver_voraz(lista, grafo, precios, peso)
            sol, _ = resolver_optimo(lista, grafo, precios, peso=peso)
            kv = len(set(resolver_voraz(lista, grafo, precios, peso)[0].values()))
            ke = len(set(sol["compra"].values()))
            tv, to = e + peso * m, sol["total"]
            res = "EMPATE: el voraz basta" if tv - to <= 0.005 else f"el exacto ahorra {tv - to:.2f}"
            print(f"    {franja:<17}{peso:>5.2f}  |  {kv} tienda(s) {m:>3} min {tv:>6.2f} |  "
                  f"{ke} tienda(s) {sol['minutos']:>3} min {to:>6.2f} |  {res}")
        # curva completa (0 a 0.35) para el gráfico
        xs = [i / 100 for i in range(0, 36)]
        cv, co = [], []
        for p in xs:
            _, _, e, m, _ = resolver_voraz(lista, grafo, precios, p)
            cv.append(e + p * m)
            co.append(resolver_optimo(lista, grafo, precios, peso=p)[0]["total"])
        curvas[f"{nombre} ({', '.join(lista)})"] = (xs, cv, co)
    print("\nCómo leerlo: el voraz siempre elige las MISMAS tiendas (las más baratas), así que")
    print("tarda siempre lo mismo. El exacto se adapta: cuanto más vale tu minuto, menos tiendas")
    print("y menos minutos. Donde los costes coinciden, el voraz basta.")
    print("(Con 'Tiempo gratis' los minutos no cuentan, así que a igualdad de coste cada método")
    print("puede acabar en una solución distinta: no es un error.)")
    if input("\n¿Dibujar la gráfica de cuándo gana cada uno? (s/n): ").strip().lower() == "s":
        from dibujo import dibujar_escenarios
        dibujar_escenarios(curvas, [(f[0], f[2]) for f in FRANJAS])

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