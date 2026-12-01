-- ==========================================================
-- SEGURIDAD, ROLES Y PRIVILEGIOS MÍNIMOS (POSTGRESQL)
-- ==========================================================

-- 1. Crear roles de acceso remoto con contraseña propia
DO $$
BEGIN
    IF NOT EXISTS (SELECT FROM pg_catalog.pg_roles WHERE rolname = 'tg_consulta') THEN
        CREATE ROLE tg_consulta WITH LOGIN PASSWORD 'Consulta_TravelGraph_2026!';
    END IF;
    IF NOT EXISTS (SELECT FROM pg_catalog.pg_roles WHERE rolname = 'tg_admin') THEN
        CREATE ROLE tg_admin WITH LOGIN PASSWORD 'Admin_TravelGraph_2026!';
    END IF;
END
$$;

-- 2. Permisos de conexión y uso del esquema público
GRANT CONNECT ON DATABASE travelgraph-pro TO tg_consulta, tg_admin;
GRANT USAGE ON SCHEMA public TO tg_consulta, tg_admin;

-- 3. Privilegios mínimos para rol de solo lectura (tg_consulta)
REVOKE ALL ON ALL TABLES IN SCHEMA public FROM tg_consulta;
GRANT SELECT ON ALL TABLES IN SCHEMA public TO tg_consulta;

-- 4. Privilegios de operación para rol administrador (tg_admin)
GRANT SELECT, INSERT, UPDATE, DELETE ON ALL TABLES IN SCHEMA public TO tg_admin;
GRANT USAGE, SELECT ON ALL SEQUENCES IN SCHEMA public TO tg_admin;

-- 5. Privilegios por defecto para objetos futuros
ALTER DEFAULT PRIVILEGES IN SCHEMA public GRANT SELECT ON TABLES TO tg_consulta;
ALTER DEFAULT PRIVILEGES IN SCHEMA public GRANT SELECT, INSERT, UPDATE, DELETE ON TABLES TO tg_admin;
ALTER DEFAULT PRIVILEGES IN SCHEMA public GRANT USAGE, SELECT ON SEQUENCES TO tg_admin;