// ==========================================================
// SEGURIDAD Y CONTROL DE ACCESO (NEO4J AURADB FREE)
// ==========================================================
// NOTA TÉCNICA DE ARQUITECTURA:
// En el plan gratuito de Neo4j AuraDB Free, la administración de identidad
// provee un único usuario administrador por instancia ('neo4j') mediante TLS,
// y los comandos CREATE USER / CREATE ROLE están restringidos a ediciones
// Enterprise o despliegues locales autoalojados.
//
// Por ello, la segregación de privilegios sobre el grafo (rol 'admin' vs
// rol 'consulta') se valida mediante la sesión autenticada en PostgreSQL
// y se aplica estrictamente en la capa de servicios de Python (sync_service.py),
// bloqueando cualquier transacción de escritura en Neo4j para usuarios de lectura.
//
// Referencia equivalente en Neo4j Enterprise / Self-Hosted:
// CREATE USER tg_consulta SET PASSWORD 'Consulta_TravelGraph_2026!' CHANGE NOT REQUIRED;
// GRANT ROLE reader TO tg_consulta;
// CREATE USER tg_admin SET PASSWORD 'Admin_TravelGraph_2026!' CHANGE NOT REQUIRED;
// GRANT ROLE editor TO tg_admin;

// Consulta de verificación de sesión activa:
SHOW CURRENT USER;