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

def mostrar(titulo, compra, ruta, euros, minutos, total):
    print(f"\n--- {titulo} ---")
    for tienda, productos in tiendas_de_la_compra(compra).items():
        print(f"  {tienda}: {', '.join(productos)}")
    print("  Ruta:", " -> ".join(ruta))
    print(f"  Gasto: {euros:.2f} € | Tiempo: {minutos} min | Coste total: {total:.2f}")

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

def comparar(grafo, precios):
    lista = pedir_lista(precios)
    if not lista:
        print("Lista vacía.")
        return
    peso = pedir_peso()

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

    print(f"\n{'Método':<21}{'Tipo':<12}{'Gasto':>9}{'Minutos':>9}{'Coste total':>13}{'Tiempo':>11}{'Nodos/estados':>15}")
    for nombre, tipo, sol, nodos, ms in resultados:
        n = "-" if nodos is None else nodos
        print(f"{nombre:<21}{tipo:<12}{sol['euros']:>7.2f} €{sol['minutos']:>9}{sol['total']:>13.2f}{ms:>8.2f} ms{n:>15}")

    voraz = resultados[0][2]
    optimo = resultados[2][2]
    mostrar("VORAZ (cada producto donde es más barato)", voraz["compra"], voraz["ruta"],
            voraz["euros"], voraz["minutos"], voraz["total"])
    mostrar("ÓPTIMO", optimo["compra"], optimo["ruta"],
            optimo["euros"], optimo["minutos"], optimo["total"])

    # Los 4 métodos exactos deben dar el mismo coste total: si no, hay un error
    totales = {round(sol["total"], 2) for _, tipo, sol, _, _ in resultados if tipo == "exacto"}
    if len(totales) == 1:
        print(f"\nLos 4 métodos exactos coinciden: coste total {totales.pop():.2f}")
    else:
        print("\n¡Atención! Los métodos exactos no coinciden:", totales)
    ahorro = voraz["total"] - optimo["total"]
    if ahorro > 0.005:
        print(f"El óptimo te ahorra {ahorro:.2f} de coste total frente al voraz.")
    else:
        print("En este caso el voraz ya era óptimo (o mejor, si se salta el límite de 4 tiendas).")
    if input("\n¿Dibujar las rutas en un gráfico? (s/n): ").strip().lower() == "s":
        from dibujo import dibujar_rutas
        dibujar_rutas(grafo, [("Voraz", voraz), ("Óptimo", optimo)])

def main():
    init_db()                       # recrea la base de datos desde datos.sql
    grafo = cargar_grafo()          # mapa en memoria (lista de adyacencia)
    precios = cargar_precios()      # {producto: {tienda: euros}}
    opciones = {
        "1": ("Ver productos y precios", lambda: [print(p, precios[p]) for p in sorted(precios)]),
        "2": ("Planificar mi compra (compara todos los métodos)", lambda: comparar(grafo, precios)),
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