# app.py
# Menú de la aplicación: lo único que habla con el usuario.
# No sabe SQL ni Dijkstra: llama a los demás módulos (como en S13).
from db import init_db, cargar_grafo, cargar_precios
from voraz import resolver_voraz
from optimo import resolver_optimo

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

def pedir_peso():
    """Cuántos euros vale un minuto de tu tiempo. Si escribe algo raro, usamos 0.10."""
    try:
        peso = float(input("¿Cuántos € vale un minuto de tu tiempo? (ej. 0.10): ").replace(",", "."))
        return peso if peso >= 0 else 0.10
    except ValueError:
        return 0.10

def comparar(grafo, precios):
    lista = pedir_lista(precios)
    if not lista:
        print("Lista vacía.")
        return
    peso = pedir_peso()

    # Voraz: devuelve (compra, ruta, euros, minutos, total)
    c, r, e, m, t = resolver_voraz(lista, grafo, precios, peso)
    mostrar("VORAZ (cada producto donde es más barato)", c, r, e, m, t)

    # Óptimo: devuelve (diccionario con la mejor solución, nodos explorados)
    sol, nodos = resolver_optimo(lista, grafo, precios, peso=peso)
    mostrar("ÓPTIMO (backtracking con poda)", sol["compra"], sol["ruta"],
            sol["euros"], sol["minutos"], sol["total"])
    print(f"\nNodos explorados por el óptimo: {nodos}")
    # ahorro = diferencia entre el coste del voraz y el del óptimo
    ahorro = t - sol["total"]
    if ahorro > 0.005:
        print(f"El óptimo te ahorra {ahorro:.2f} en coste total.")
    else:
        print("En este caso el voraz ya era óptimo (o mejor, si se salta el límite de 4 tiendas).")

def main():
    init_db()                       # recrea la base de datos desde datos.sql
    grafo = cargar_grafo()          # mapa en memoria (lista de adyacencia)
    precios = cargar_precios()      # {producto: {tienda: euros}}
    opciones = {
        "1": ("Ver productos y precios", lambda: [print(p, precios[p]) for p in sorted(precios)]),
        "2": ("Planificar mi compra (voraz vs óptimo)", lambda: comparar(grafo, precios)),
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