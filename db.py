import sqlite3
import os
from contextlib import closing

DB_PATH = "compra.db"

def get_conn():
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA foreign_keys = ON")
    return conn

def init_db():
    """Crea la base de datos leyendo datos.sql. Borra el fichero antes para empezar limpio.
    Tiempo: O(filas del script)   Espacio: O(tamaño de datos.sql), se lee entero en memoria."""
    if os.path.exists(DB_PATH):
        os.remove(DB_PATH)
    with closing(get_conn()) as conn, conn:
        with open("datos.sql", encoding="utf-8") as f:
            conn.executescript(f.read())

def cargar_grafo():
    """Convierte la tabla tramo en una lista de adyacencia: {nodo: {vecino: minutos}}.
    Tiempo: O(E)   (cada fila se lee una vez y se hacen 2 inserciones en diccionario, O(1))
    Espacio: O(V + E)   (lista de adyacencia: un diccionario por nodo y 2 entradas por tramo)
    Por qué lista y no matriz: la matriz ocuparía O(V^2) y el mapa es ralo (E mucho menor que V^2)."""
    grafo = {}
    with closing(get_conn()) as conn:
        for t in conn.execute("SELECT origen, destino, minutos FROM tramo"):
            grafo.setdefault(t["origen"], {})[t["destino"]] = t["minutos"]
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