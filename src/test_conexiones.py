import psycopg
from neo4j import GraphDatabase
from config import PG_CONFIG, NEO4J_URI, NEO4J_USER, NEO4J_PASSWORD, NEO4J_DATABASE

def probar_postgres():
    try:
        with psycopg.connect(**PG_CONFIG, connect_timeout=10) as conn:
            with conn.cursor() as cur:
                cur.execute("SELECT version();")
                version = cur.fetchone()[0]
                print(f" PostgreSQL (Neon) conectado: {version.split(',')[0]}")
    except Exception as e:
        print(f"Error en PostgreSQL: {e}")

def probar_neo4j():
    try:
        with GraphDatabase.driver(NEO4J_URI, auth=(NEO4J_USER, NEO4J_PASSWORD)) as driver:
            driver.verify_connectivity()
            records, _, _ = driver.execute_query(
                "RETURN 'OK' AS estado", database_=NEO4J_DATABASE
            )
            print(f"Neo4j AuraDB conectado: estado {records[0]['estado']}")
    except Exception as e:
        print(f"Error en Neo4j: {e}")

if __name__ == "__main__":
    print("--- PROBANDO CONEXIONES REMOTAS ---")
    probar_postgres()
    probar_neo4j()