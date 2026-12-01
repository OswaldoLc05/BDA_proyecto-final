// ==========================================================
// DATOS INICIALES DEL GRAFO (SEED) - NEO4J
// ==========================================================

// 1. Crear nodos Destino, Pais, Categoria y sus relaciones
UNWIND [
  {id: 1, nombre: 'Cancún', pais: 'México', cat: 'Playa'},
  {id: 2, nombre: 'Roatán', pais: 'Honduras', cat: 'Playa'},
  {id: 3, nombre: 'Mérida', pais: 'México', cat: 'Ciudad'},
  {id: 4, nombre: 'Antigua Guatemala', pais: 'Guatemala', cat: 'Ciudad'},
  {id: 5, nombre: 'Copán Ruinas', pais: 'Honduras', cat: 'Cultura'},
  {id: 6, nombre: 'Tikal', pais: 'Guatemala', cat: 'Cultura'},
  {id: 7, nombre: 'Orlando', pais: 'Estados Unidos', cat: 'Entretenimiento'},
  {id: 8, nombre: 'Las Vegas', pais: 'Estados Unidos', cat: 'Entretenimiento'},
  {id: 9, nombre: 'Monteverde', pais: 'Costa Rica', cat: 'Naturaleza'},
  {id: 10, nombre: 'La Fortuna', pais: 'Costa Rica', cat: 'Naturaleza'},
  {id: 11, nombre: 'Machu Picchu', pais: 'Perú', cat: 'Aventura'},
  {id: 12, nombre: 'San Gil', pais: 'Colombia', cat: 'Aventura'}
] AS item
MERGE (d:Destino {destino_id: item.id})
ON CREATE SET d.nombre = item.nombre
MERGE (p:Pais {nombre: item.pais})
MERGE (c:Categoria {nombre: item.cat})
MERGE (d)-[:UBICADO_EN]->(p)
MERGE (d)-[:TIENE_CATEGORIA]->(c);

// 2. Crear red de conexiones con propiedades reales y control de versión
UNWIND [
  {origen: 1, destino: 3, dist: 309, tiempo: 3.5, costo: 45.0},
  {origen: 3, destino: 1, dist: 309, tiempo: 3.5, costo: 45.0},
  {origen: 1, destino: 7, dist: 1010, tiempo: 1.8, costo: 190.0},
  {origen: 7, destino: 8, dist: 3270, tiempo: 4.5, costo: 230.0},
  {origen: 3, destino: 6, dist: 560, tiempo: 7.5, costo: 85.0},
  {origen: 6, destino: 4, dist: 480, tiempo: 8.0, costo: 70.0},
  {origen: 4, destino: 5, dist: 245, tiempo: 4.5, costo: 55.0},
  {origen: 5, destino: 2, dist: 410, tiempo: 6.5, costo: 95.0},
  {origen: 2, destino: 10, dist: 890, tiempo: 2.0, costo: 175.0},
  {origen: 10, destino: 9, dist: 115, tiempo: 3.0, costo: 40.0},
  {origen: 9, destino: 12, dist: 1320, tiempo: 2.5, costo: 210.0},
  {origen: 12, destino: 11, dist: 2150, tiempo: 4.0, costo: 280.0}
] AS ruta
MATCH (o:Destino {destino_id: ruta.origen})
MATCH (d:Destino {destino_id: ruta.destino})
MERGE (o)-[r:CONECTA_CON]->(d)
SET r.distancia_km = ruta.dist,
    r.tiempo_hrs = ruta.tiempo,
    r.costo_transporte = ruta.costo,
    r.version = 1;