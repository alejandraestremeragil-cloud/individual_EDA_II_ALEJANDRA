# db.py  (conexión + cargar datos + cargar el grafo + cargar precios)
#
# NOTACIÓN (la usamos en todos los archivos):
#   V = nodos del mapa (Casa + tiendas)     E = tramos (aristas)
#   T = tiendas que venden algo de la lista  P = productos de la lista de la compra
#   R = filas de la tabla precio             k = tiendas elegidas en una solución
#   M = máximo de tiendas permitido (max_tiendas = 4)
import sqlite3
import os
from contextlib import closing   # cierra la conexión automáticamente

DB_PATH = "compra.db"            # el fichero donde SQLite guarda todo

def get_conn():
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row            # permite fila["nombre"] en vez de fila[1]
    conn.execute("PRAGMA foreign_keys = ON")  # activa las claves foráneas (integridad)
    return conn

def init_db():
    """Crea la base de datos leyendo datos.sql. Borra el fichero antes para empezar limpio.
    Tiempo: O(filas del script)   Espacio: O(tamaño de datos.sql), se lee entero en memoria."""
    if os.path.exists(DB_PATH):
        os.remove(DB_PATH)                    # evita errores de 'tabla ya existe'
    with closing(get_conn()) as conn, conn:   # 'with conn' hace commit al terminar
        with open("datos.sql", encoding="utf-8") as f:
            conn.executescript(f.read())      # ejecuta todo el script de una vez

def cargar_grafo():
    """Convierte la tabla tramo en una lista de adyacencia: {nodo: {vecino: minutos}}.
    Tiempo: O(E)   (cada fila se lee una vez y se hacen 2 inserciones en diccionario, O(1))
    Espacio: O(V + E)   (lista de adyacencia: un diccionario por nodo y 2 entradas por tramo)
    Por qué lista y no matriz: la matriz ocuparía O(V^2) y el mapa es ralo (E mucho menor que V^2)."""
    grafo = {}
    with closing(get_conn()) as conn:
        for t in conn.execute("SELECT origen, destino, minutos FROM tramo"):
            # setdefault crea el diccionario interno si el nodo aún no existe
            grafo.setdefault(t["origen"], {})[t["destino"]] = t["minutos"]
            # la tabla solo guarda una dirección, así que añadimos la vuelta
            grafo.setdefault(t["destino"], {})[t["origen"]] = t["minutos"]
    return grafo

def cargar_precios():
    """Devuelve {producto: {tienda: euros}} a partir de las tablas precio, producto y tienda.
    Tiempo: O(R)   (el JOIN lo resuelve SQLite y recorremos cada fila una vez)
    Espacio: O(R)  (una entrada por cada precio)
    Después, consultar el precio de un producto en una tienda es O(1) (diccionario)."""
    precios = {}
    with closing(get_conn()) as conn:
        # JOIN: unimos precio con producto y tienda para tener los NOMBRES, no los ids
        filas = conn.execute("""
            SELECT p.nombre AS producto, t.nombre AS tienda, pr.euros
            FROM precio pr
            JOIN producto p ON p.id = pr.producto_id
            JOIN tienda   t ON t.id = pr.tienda_id
        """)
        for f in filas:
            # si el producto aún no está en el diccionario, creamos su diccionario interno
            precios.setdefault(f["producto"], {})[f["tienda"]] = f["euros"]
    return precios

if __name__ == "__main__":
    init_db()
    print(cargar_grafo()["Casa"])

    # comprobación rápida: cuenta las filas de cada tabla
    with closing(get_conn()) as conn:
        for tabla in ("tienda", "producto", "precio", "tramo"):
            n = conn.execute(f"SELECT COUNT(*) FROM {tabla}").fetchone()[0]
            print(tabla, n)