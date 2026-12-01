-- ==========================================================
-- TRAVELGRAPH PRO - ESQUEMA RELACIONAL (POSTGRESQL / NEON)
-- ==========================================================

-- 1. Usuarios de la aplicación (autenticación en consola)
CREATE TABLE IF NOT EXISTS usuarios_app (
    usuario_id SERIAL PRIMARY KEY,
    username VARCHAR(50) UNIQUE NOT NULL,
    password_hash VARCHAR(64) NOT NULL,
    rol VARCHAR(20) NOT NULL CHECK (rol IN ('admin', 'consulta')),
    creado_en TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

-- 2. Catálogo maestro de destinos (Fuente única de verdad financiera y de cupo)
CREATE TABLE IF NOT EXISTS destinos (
    destino_id SERIAL PRIMARY KEY,
    nombre VARCHAR(100) UNIQUE NOT NULL,
    pais VARCHAR(80) NOT NULL,
    categoria VARCHAR(50) NOT NULL,
    costo_promedio_dia NUMERIC(10, 2) NOT NULL CHECK (costo_promedio_dia >= 0),
    cupo_disponible INT NOT NULL CHECK (cupo_disponible >= 0),
    estado VARCHAR(20) NOT NULL DEFAULT 'Pendiente' CHECK (estado IN ('Pendiente', 'Visitado')),
    version INT NOT NULL DEFAULT 1, -- Control de concurrencia optimista
    actualizado_en TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

-- 3. Itinerarios de viaje (para demostrar transacciones multi-tabla)
CREATE TABLE IF NOT EXISTS itinerarios (
    itinerario_id SERIAL PRIMARY KEY,
    usuario_id INT NOT NULL REFERENCES usuarios_app(usuario_id) ON DELETE CASCADE,
    titulo VARCHAR(120) NOT NULL,
    presupuesto_total NUMERIC(10, 2) NOT NULL DEFAULT 0 CHECK (presupuesto_total >= 0),
    creado_en TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

-- 4. Detalle de destinos reservados por itinerario
CREATE TABLE IF NOT EXISTS itinerario_destinos (
    itinerario_id INT NOT NULL REFERENCES itinerarios(itinerario_id) ON DELETE CASCADE,
    destino_id INT NOT NULL REFERENCES destinos(destino_id) ON DELETE RESTRICT,
    dias_estancia INT NOT NULL CHECK (dias_estancia > 0),
    personas INT NOT NULL DEFAULT 1 CHECK (personas > 0),
    subtotal NUMERIC(10, 2) NOT NULL CHECK (subtotal >= 0),
    PRIMARY KEY (itinerario_id, destino_id)
);

-- 5. Bitácora de auditoría de operaciones
CREATE TABLE IF NOT EXISTS bitacora_auditoria (
    log_id SERIAL PRIMARY KEY,
    usuario_bd VARCHAR(60) NOT NULL,
    accion VARCHAR(50) NOT NULL,
    tabla_afectada VARCHAR(50) NOT NULL,
    detalle TEXT,
    fecha TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

-- Índices para optimizar búsquedas frecuentes
CREATE INDEX IF NOT EXISTS idx_destinos_pais ON destinos(pais);
CREATE INDEX IF NOT EXISTS idx_destinos_categoria ON destinos(categoria);
CREATE INDEX IF NOT EXISTS idx_itinerarios_usuario ON itinerarios(usuario_id);