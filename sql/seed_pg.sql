-- ==========================================================
-- DATOS INICIALES (SEED) - POSTGRESQL
-- ==========================================================

-- Usuarios de consola:
-- admin_isaac (clave: admin123) | admin_oswaldo (clave: admin123456) | viajero_consulta (clave: consulta123)
INSERT INTO usuarios_app (username, password_hash, rol) VALUES
('admin_isaac', encode(sha256('admin123'::bytea), 'hex'), 'admin'),
('admin_oswaldo', encode(sha256('admin123456'::bytea), 'hex'), 'admin'),
('viajero_consulta', encode(sha256('consulta123'::bytea), 'hex'), 'consulta')
ON CONFLICT (username) DO NOTHING;

-- 12 Destinos turísticos base
INSERT INTO destinos (destino_id, nombre, pais, categoria, costo_promedio_dia, cupo_disponible, estado) VALUES
(1, 'Cancún', 'México', 'Playa', 180.00, 25, 'Visitado'),
(2, 'Roatán', 'Honduras', 'Playa', 150.00, 20, 'Pendiente'),
(3, 'Mérida', 'México', 'Ciudad', 110.00, 30, 'Visitado'),
(4, 'Antigua Guatemala', 'Guatemala', 'Ciudad', 105.00, 18, 'Pendiente'),
(5, 'Copán Ruinas', 'Honduras', 'Cultura', 95.00, 15, 'Pendiente'),
(6, 'Tikal', 'Guatemala', 'Cultura', 120.00, 20, 'Pendiente'),
(7, 'Orlando', 'Estados Unidos', 'Entretenimiento', 260.00, 40, 'Visitado'),
(8, 'Las Vegas', 'Estados Unidos', 'Entretenimiento', 240.00, 35, 'Pendiente'),
(9, 'Monteverde', 'Costa Rica', 'Naturaleza', 140.00, 16, 'Pendiente'),
(10, 'La Fortuna', 'Costa Rica', 'Naturaleza', 155.00, 18, 'Pendiente'),
(11, 'Machu Picchu', 'Perú', 'Aventura', 190.00, 12, 'Pendiente'),
(12, 'San Gil', 'Colombia', 'Aventura', 85.00, 22, 'Pendiente')
ON CONFLICT (destino_id) DO NOTHING;

-- Sincronizar el contador automático (SERIAL) al último ID insertado
SELECT setval('destinos_destino_id_seq', (SELECT MAX(destino_id) FROM destinos));