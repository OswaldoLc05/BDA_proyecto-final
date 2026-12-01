import os
from dotenv import load_dotenv

load_dotenv()

# Conexión principal (owner de Neon, usada para autenticación y respaldos)
PG_CONFIG = {
    "host": os.getenv("PG_HOST"),
    "port": os.getenv("PG_PORT", "5432"),
    "dbname": os.getenv("PG_DATABASE"),
    "user": os.getenv("PG_USER"),
    "password": os.getenv("PG_PASSWORD"),
    "sslmode": os.getenv("PG_SSLMODE", "require"),
}

# Credenciales de los roles creados en sql/02_seguridad_postgres.sql
PG_ROLES = {
    "admin": {
        "user": os.getenv("PG_ADMIN_USER", "tg_admin"),
        "password": os.getenv("PG_ADMIN_PASSWORD", "Admin_TravelGraph_2026!"),
    },
    "consulta": {
        "user": os.getenv("PG_CONSULTA_USER", "tg_consulta"),
        "password": os.getenv("PG_CONSULTA_PASSWORD", "Consulta_TravelGraph_2026!"),
    },
}

def obtener_pg_config_por_rol(rol: str) -> dict:
    """Devuelve la configuración de conexión usando el rol de PostgreSQL correspondiente."""
    credenciales = PG_ROLES.get(rol, PG_ROLES["consulta"])
    config = PG_CONFIG.copy()
    config["user"] = credenciales["user"]
    config["password"] = credenciales["password"]
    return config

# Configuración Neo4j AuraDB
NEO4J_URI = os.getenv("NEO4J_URI")
NEO4J_USER = os.getenv("NEO4J_USER")
NEO4J_PASSWORD = os.getenv("NEO4J_PASSWORD")
NEO4J_DATABASE = os.getenv("NEO4J_DATABASE", "neo4j")