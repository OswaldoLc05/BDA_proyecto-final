// ==========================================================
// TRAVELGRAPH PRO - ESQUEMA Y RESTRICCIONES (NEO4J)
// ==========================================================

CREATE CONSTRAINT destino_id_unique IF NOT EXISTS
FOR (d:Destino) REQUIRE d.destino_id IS UNIQUE;

CREATE CONSTRAINT destino_nombre_unique IF NOT EXISTS
FOR (d:Destino) REQUIRE d.nombre IS UNIQUE;

CREATE CONSTRAINT pais_nombre_unique IF NOT EXISTS
FOR (p:Pais) REQUIRE p.nombre IS UNIQUE;

CREATE CONSTRAINT categoria_nombre_unique IF NOT EXISTS
FOR (c:Categoria) REQUIRE c.nombre IS UNIQUE;

CREATE INDEX idx_conecta_distancia IF NOT EXISTS
FOR ()-[r:CONECTA_CON]-() ON (r.distancia_km);