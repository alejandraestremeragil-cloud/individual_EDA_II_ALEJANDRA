-- crear base de datos

-- Tabla de tiendas: cada súper es un nodo del grafo
CREATE TABLE tienda (
    id     INTEGER PRIMARY KEY,
    nombre TEXT NOT NULL
);

-- Tabla de productos
CREATE TABLE producto (
    id     INTEGER PRIMARY KEY,
    nombre TEXT NOT NULL
);

-- Precios: relación N:N entre tienda y producto
CREATE TABLE precio (
    tienda_id   INTEGER NOT NULL REFERENCES tienda(id),
    producto_id INTEGER NOT NULL REFERENCES producto(id),
    euros       REAL    NOT NULL CHECK (euros > 0),
    PRIMARY KEY (tienda_id, producto_id)
);

-- ===== TABLA DE ARISTAS: el mapa en minutos =====
-- Cada fila es un tramo entre dos nodos. 'Casa' también es un nodo.
-- Usamos nombres (TEXT) y no ids, como hizo el profe con los barrios en S13
CREATE TABLE tramo (
    origen  TEXT    NOT NULL,
    destino TEXT    NOT NULL,
    minutos INTEGER NOT NULL CHECK (minutos > 0),  -- Dijkstra exige pesos >= 0
    PRIMARY KEY (origen, destino)
);

-- ===== DATOS =====
INSERT INTO tienda VALUES
  (1, 'Mercadona'), (2, 'Lidl'), (3, 'Carrefour'), (4, 'Dia'), (5, 'Alcampo');

INSERT INTO producto VALUES
  (1, 'leche'), (2, 'pan'), (3, 'huevos'), (4, 'pasta'),
  (5, 'aceite'), (6, 'pollo'), (7, 'manzanas'), (8, 'yogures');

-- Precios inventados. Ninguna tienda es la más barata en todo:
-- Dia no vende pollo y Alcampo no vende manzanas (así hay productos
-- que obligan a visitar ciertas tiendas, y eso sirve luego para la poda)
INSERT INTO precio (tienda_id, producto_id, euros) VALUES
  -- Mercadona
  (1,1,0.89),(1,2,0.75),(1,3,2.35),(1,4,0.95),(1,5,8.50),(1,6,5.20),(1,7,1.90),(1,8,1.80),
  -- Lidl
  (2,1,0.85),(2,2,0.60),(2,3,2.50),(2,4,0.80),(2,5,9.20),(2,6,4.80),(2,7,1.60),(2,8,1.95),
  -- Carrefour
  (3,1,0.99),(3,2,0.95),(3,3,2.20),(3,4,1.10),(3,5,7.90),(3,6,5.50),(3,7,2.10),(3,8,1.70),
  -- Dia (sin pollo)
  (4,1,0.80),(4,2,0.85),(4,3,2.60),(4,4,0.85),(4,5,8.90),(4,7,1.75),(4,8,1.50),
  -- Alcampo (sin manzanas)
  (5,1,0.92),(5,2,0.80),(5,3,2.10),(5,4,1.00),(5,5,7.50),(5,6,5.00),(5,8,1.85);

-- Mapa (grafo NO dirigido: en el código añadiremos la vuelta).
-- Lidl y Alcampo quedan lejos de casa a propósito: las más baratas
-- son las más lejanas, y de ahí sale el dilema precio vs tiempo
INSERT INTO tramo VALUES
  ('Casa','Mercadona',5),  ('Casa','Dia',7),         ('Casa','Carrefour',12),
  ('Mercadona','Dia',4),   ('Mercadona','Carrefour',8), ('Dia','Carrefour',6),
  ('Carrefour','Lidl',7),  ('Carrefour','Alcampo',10),  ('Lidl','Alcampo',9);

-- Ajuste de realismo: en el súper de al lado (Mercadona) los básicos salen baratos
UPDATE precio SET euros = 0.78 WHERE tienda_id = 1 AND producto_id = 1;  -- leche
UPDATE precio SET euros = 0.58 WHERE tienda_id = 1 AND producto_id = 2;  -- pan
UPDATE precio SET euros = 0.78 WHERE tienda_id = 1 AND producto_id = 4;  -- pasta