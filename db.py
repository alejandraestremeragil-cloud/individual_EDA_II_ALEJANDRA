# db.py #conexión + cargar datos + cargar el grafo
import sqlite3
from contextlib import closing   # cierra la conexión automáticamente

DB_PATH = "compra.db"            # el fichero donde SQLite guarda todo

def get_conn():
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row            # permite fila["nombre"] en vez de fila[1]
    conn.execute("PRAGMA foreign_keys = ON")  # activa las claves foráneas (integridad)
    return conn

def init_db():
    """Crea la base de datos leyendo datos.sql. Borra el fichero antes para empezar limpio."""
    import os
    if os.path.exists(DB_PATH):
        os.remove(DB_PATH)                    # evita errores de 'tabla ya existe'
    with closing(get_conn()) as conn, conn:   # 'with conn' hace commit al terminar
        with open("datos.sql", encoding="utf-8") as f:
            conn.executescript(f.read())      # ejecuta todo el script de una vez

def cargar_grafo():
    """Convierte la tabla tramo en una lista de adyacencia: {nodo: {vecino: minutos}}."""
    grafo = {}
    with closing(get_conn()) as conn:
        for t in conn.execute("SELECT origen, destino, minutos FROM tramo"):
            # setdefault crea el diccionario interno si el nodo aún no existe
            grafo.setdefault(t["origen"], {})[t["destino"]] = t["minutos"]
            # la tabla solo guarda una dirección, así que añadimos la vuelta
            grafo.setdefault(t["destino"], {})[t["origen"]] = t["minutos"]
    return grafo

if __name__ == "__main__":
    init_db()
    print(cargar_grafo()["Casa"])