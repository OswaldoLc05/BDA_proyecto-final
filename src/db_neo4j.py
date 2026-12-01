from neo4j import GraphDatabase
from config import NEO4J_URI, NEO4J_USER, NEO4J_PASSWORD, NEO4J_DATABASE


class Neo4jConcurrenciaError(Exception):
    """Se lanza cuando la ruta fue modificada concurrentemente por otra sesión."""
    pass


class Neo4jManager:
    def __init__(self):
        self.driver = GraphDatabase.driver(
            NEO4J_URI,
            auth=(NEO4J_USER, NEO4J_PASSWORD),
            connection_timeout=10,
        )

    def close(self):
        self.driver.close()

    # --- ESCRITURAS TRANSACCIONALES ---

    def crear_destino(self, destino_id: int, nombre: str, pais: str, categoria: str):
        def _tx(tx):
            tx.run(
                """
                MERGE (d:Destino {destino_id: $destino_id})
                SET d.nombre = $nombre
                MERGE (p:Pais {nombre: $pais})
                MERGE (c:Categoria {nombre: $categoria})
                MERGE (d)-[:UBICADO_EN]->(p)
                MERGE (d)-[:TIENE_CATEGORIA]->(c)
                """,
                destino_id=destino_id,
                nombre=nombre,
                pais=pais,
                categoria=categoria,
            )

        with self.driver.session(database=NEO4J_DATABASE) as session:
            session.execute_write(_tx)

    def eliminar_destino(self, destino_id: int):
        def _tx(tx):
            tx.run(
                "MATCH (d:Destino {destino_id: $destino_id}) DETACH DELETE d",
                destino_id=destino_id,
            )

        with self.driver.session(database=NEO4J_DATABASE) as session:
            session.execute_write(_tx)

    def crear_o_actualizar_conexion(
        self,
        origen_id: int,
        destino_id: int,
        distancia_km: float,
        tiempo_hrs: float,
        costo_transporte: float,
        version_esperada: int | None = None,
    ) -> int:
        """
        Crea una ruta CONECTA_CON o la actualiza verificando su versión (concurrencia optimista).
        """
        def _tx(tx):
            # Verificar si ya existe la relación
            existente = tx.run(
                """
                MATCH (o:Destino {destino_id: $origen_id})-[r:CONECTA_CON]->(d:Destino {destino_id: $destino_id})
                RETURN r.version AS version
                """,
                origen_id=origen_id,
                destino_id=destino_id,
            ).single()

            if existente is None:
                res = tx.run(
                    """
                    MATCH (o:Destino {destino_id: $origen_id})
                    MATCH (d:Destino {destino_id: $destino_id})
                    CREATE (o)-[r:CONECTA_CON {
                        distancia_km: $distancia_km,
                        tiempo_hrs: $tiempo_hrs,
                        costo_transporte: $costo_transporte,
                        version: 1
                    }]->(d)
                    RETURN r.version AS nueva_version
                    """,
                    origen_id=origen_id,
                    destino_id=destino_id,
                    distancia_km=distancia_km,
                    tiempo_hrs=tiempo_hrs,
                    costo_transporte=costo_transporte,
                ).single()
                if res is None:
                    raise ValueError("Uno o ambos destinos no existen en el grafo.")
                return res["nueva_version"]

            # Si ya existe, validar versión si se proporcionó
            version_actual = existente["version"] or 1
            if version_esperada is not None and version_actual != version_esperada:
                raise Neo4jConcurrenciaError(
                    f"Conflicto en Neo4j: la ruta fue modificada por otro usuario (versión actual: {version_actual})."
                )

            res = tx.run(
                """
                MATCH (o:Destino {destino_id: $origen_id})-[r:CONECTA_CON]->(d:Destino {destino_id: $destino_id})
                SET r.distancia_km = $distancia_km,
                    r.tiempo_hrs = $tiempo_hrs,
                    r.costo_transporte = $costo_transporte,
                    r.version = $nueva_version
                RETURN r.version AS nueva_version
                """,
                origen_id=origen_id,
                destino_id=destino_id,
                distancia_km=distancia_km,
                tiempo_hrs=tiempo_hrs,
                costo_transporte=costo_transporte,
                nueva_version=version_actual + 1,
            ).single()
            return res["nueva_version"]

        with self.driver.session(database=NEO4J_DATABASE) as session:
            return session.execute_write(_tx)

    def eliminar_conexion(self, origen_id: int, destino_id: int) -> bool:
        def _tx(tx):
            res = tx.run(
                """
                MATCH (o:Destino {destino_id: $origen_id})-[r:CONECTA_CON]->(d:Destino {destino_id: $destino_id})
                DELETE r
                RETURN count(r) AS eliminadas
                """,
                origen_id=origen_id,
                destino_id=destino_id,
            ).single()
            return res["eliminadas"] > 0

        with self.driver.session(database=NEO4J_DATABASE) as session:
            return session.execute_write(_tx)

    # --- CONSULTAS EFICIENTES DE GRAFO ---

    def listar_conexiones(self) -> list[dict]:
        query = """
        MATCH (o:Destino)-[r:CONECTA_CON]->(d:Destino)
        RETURN o.destino_id AS origen_id, o.nombre AS origen,
               d.destino_id AS destino_id, d.nombre AS destino,
               r.distancia_km AS distancia_km, r.tiempo_hrs AS tiempo_hrs,
               r.costo_transporte AS costo_transporte, coalesce(r.version, 1) AS version
        ORDER BY o.destino_id, d.destino_id
        """
        with self.driver.session(database=NEO4J_DATABASE) as session:
            return [record.data() for record in session.run(query)]

    def buscar_destinos_similares(self, nombre_destino: str) -> list[dict]:
        """Traversal: encuentra destinos que comparten categoría."""
        query = """
        MATCH (d:Destino)-[:TIENE_CATEGORIA]->(c:Categoria)<-[:TIENE_CATEGORIA]-(similar:Destino)
        WHERE toLower(d.nombre) = toLower($nombre) AND d <> similar
        MATCH (similar)-[:UBICADO_EN]->(p:Pais)
        RETURN similar.destino_id AS destino_id, similar.nombre AS nombre,
               p.nombre AS pais, c.nombre AS categoria
        ORDER BY similar.nombre
        """
        with self.driver.session(database=NEO4J_DATABASE) as session:
            return [record.data() for record in session.run(query, nombre=nombre_destino)]

    def camino_mas_corto(self, origen_nombre: str, destino_nombre: str) -> dict | None:
        """Shortest Path: calcula ruta con menos saltos y suma distancia, tiempo y costo."""
        query = """
        MATCH (inicio:Destino), (fin:Destino)
        WHERE toLower(inicio.nombre) = toLower($origen) AND toLower(fin.nombre) = toLower($destino)
        MATCH camino = shortestPath((inicio)-[:CONECTA_CON*..10]->(fin))
        RETURN [n IN nodes(camino) | {id: n.destino_id, nombre: n.nombre}] AS escala_nodos,
               length(camino) AS saltos,
               reduce(km = 0.0, r IN relationships(camino) | km + coalesce(r.distancia_km, 0)) AS total_km,
               reduce(hrs = 0.0, r IN relationships(camino) | hrs + coalesce(r.tiempo_hrs, 0)) AS total_hrs,
               reduce(usd = 0.0, r IN relationships(camino) | usd + coalesce(r.costo_transporte, 0)) AS total_costo
        """
        with self.driver.session(database=NEO4J_DATABASE) as session:
            record = session.run(query, origen=origen_nombre, destino=destino_nombre).single()
            return record.data() if record else None