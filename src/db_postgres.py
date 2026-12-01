import hashlib
import psycopg
from psycopg.rows import dict_row
from config import PG_CONFIG


class ConcurrenciaError(Exception):
    """Se lanza cuando otro usuario modificó el registro antes de guardar."""
    pass


def hash_password(password: str) -> str:
    return hashlib.sha256(password.encode("utf-8")).hexdigest()


def autenticar_usuario(username: str, password: str) -> dict | None:
    """Valida credenciales en usuarios_app y devuelve los datos del usuario."""
    pwd_hash = hash_password(password)
    sql = """
        SELECT usuario_id, username, rol
        FROM usuarios_app
        WHERE username = %s AND password_hash = %s;
    """
    with psycopg.connect(**PG_CONFIG, row_factory=dict_row, connect_timeout=10) as conn:
        with conn.cursor() as cur:
            cur.execute(sql, (username, pwd_hash))
            return cur.fetchone()


def listar_destinos(pg_conf: dict) -> list[dict]:
    sql = """
        SELECT destino_id, nombre, pais, categoria,
               costo_promedio_dia, cupo_disponible, estado, version
        FROM destinos
        ORDER BY destino_id;
    """
    with psycopg.connect(**pg_conf, row_factory=dict_row, connect_timeout=10) as conn:
        with conn.cursor() as cur:
            cur.execute(sql)
            return cur.fetchall()


def obtener_destinos_por_ids(pg_conf: dict, ids: list[int]) -> dict[int, dict]:
    """Consulta eficiente por lote usando índice primario (= ANY)."""
    if not ids:
        return {}
    sql = """
        SELECT destino_id, nombre, pais, categoria,
               costo_promedio_dia, cupo_disponible, estado, version
        FROM destinos
        WHERE destino_id = ANY(%s);
    """
    with psycopg.connect(**pg_conf, row_factory=dict_row, connect_timeout=10) as conn:
        with conn.cursor() as cur:
            cur.execute(sql, (ids,))
            filas = cur.fetchall()
            return {fila["destino_id"]: fila for fila in filas}


def insertar_destino_en_tx(conn, nombre: str, pais: str, categoria: str,
                           costo: float, cupo: int, estado: str) -> int:
    """
    Inserta un destino dentro de una conexión abierta sin hacer commit aún,
    permitiendo revertir (ROLLBACK) si falla la sincronización con Neo4j.
    """
    sql_insert = """
        INSERT INTO destinos (nombre, pais, categoria, costo_promedio_dia, cupo_disponible, estado)
        VALUES (%s, %s, %s, %s, %s, %s)
        RETURNING destino_id;
    """
    sql_log = """
        INSERT INTO bitacora_auditoria (usuario_bd, accion, tabla_afectada, detalle)
        VALUES (current_user, 'INSERT', 'destinos', %s);
    """
    with conn.cursor() as cur:
        cur.execute(sql_insert, (nombre, pais, categoria, costo, cupo, estado))
        nuevo_id = cur.fetchone()[0]
        cur.execute(sql_log, (f"Destino creado ID={nuevo_id}: {nombre}",))
        return nuevo_id


def actualizar_destino_optimista(pg_conf: dict, destino_id: int, nuevo_costo: float,
                                 nuevo_cupo: int, nuevo_estado: str, version_esperada: int) -> int:
    """
    Actualiza un destino verificando su número de versión (Control de Concurrencia Optimista).
    """
    sql_update = """
        UPDATE destinos
        SET costo_promedio_dia = %s,
            cupo_disponible = %s,
            estado = %s,
            version = version + 1,
            actualizado_en = CURRENT_TIMESTAMP
        WHERE destino_id = %s AND version = %s
        RETURNING version;
    """
    sql_log = """
        INSERT INTO bitacora_auditoria (usuario_bd, accion, tabla_afectada, detalle)
        VALUES (current_user, 'UPDATE', 'destinos', %s);
    """
    with psycopg.connect(**pg_conf, connect_timeout=10) as conn:
        try:
            with conn.cursor() as cur:
                cur.execute(
                    sql_update,
                    (nuevo_costo, nuevo_cupo, nuevo_estado, destino_id, version_esperada),
                )
                fila = cur.fetchone()
                if fila is None:
                    conn.rollback()
                    raise ConcurrenciaError(
                        f"Conflicto de concurrencia: el destino ID={destino_id} fue modificado por otra sesión."
                    )
                nueva_version = fila[0]
                cur.execute(
                    sql_log,
                    (f"Destino ID={destino_id} actualizado a v{nueva_version}",),
                )
            conn.commit()
            return nueva_version
        except Exception:
            conn.rollback()
            raise


def eliminar_destino_en_tx(conn, destino_id: int) -> bool:
    """Elimina un destino dentro de una transacción coordinada."""
    sql_delete = "DELETE FROM destinos WHERE destino_id = %s RETURNING nombre;"
    sql_log = """
        INSERT INTO bitacora_auditoria (usuario_bd, accion, tabla_afectada, detalle)
        VALUES (current_user, 'DELETE', 'destinos', %s);
    """
    with conn.cursor() as cur:
        cur.execute(sql_delete, (destino_id,))
        fila = cur.fetchone()
        if not fila:
            return False
        cur.execute(sql_log, (f"Destino eliminado ID={destino_id}: {fila[0]}",))
        return True


def reservar_itinerario_transaccional(pg_conf: dict, usuario_id: int, titulo: str,
                                    destino_id: int, dias: int, personas: int) -> int:
    """
    Transacción ACID multi-tabla con bloqueo pesimista (FOR UPDATE):
    1. Bloquea la fila del destino para evitar sobreventa simultánea.
    2. Valida cupo disponible.
    3. Crea cabecera en 'itinerarios', detalle en 'itinerario_destinos',
       descuenta cupo en 'destinos' y registra en 'bitacora_auditoria'.
    """
    with psycopg.connect(**pg_conf, connect_timeout=10) as conn:
        try:
            with conn.cursor() as cur:
                # 1. Bloqueo exclusivo de fila mientras dura la transacción
                cur.execute(
                    """
                    SELECT nombre, costo_promedio_dia, cupo_disponible
                    FROM destinos
                    WHERE destino_id = %s
                    FOR UPDATE;
                    """,
                    (destino_id,),
                )
                destino = cur.fetchone()
                if not destino:
                    raise ValueError("El destino seleccionado no existe.")

                nombre_dest, costo_dia, cupo_actual = destino
                if cupo_actual < personas:
                    raise ValueError(
                        f"Cupo insuficiente en {nombre_dest} (disponible: {cupo_actual}, solicitado: {personas})."
                    )

                subtotal = float(costo_dia) * dias * personas

                # 2. Insertar cabecera de itinerario
                cur.execute(
                    """
                    INSERT INTO itinerarios (usuario_id, titulo, presupuesto_total)
                    VALUES (%s, %s, %s)
                    RETURNING itinerario_id;
                    """,
                    (usuario_id, titulo, subtotal),
                )
                itinerario_id = cur.fetchone()[0]

                # 3. Insertar detalle
                cur.execute(
                    """
                    INSERT INTO itinerario_destinos (itinerario_id, destino_id, dias_estancia, personas, subtotal)
                    VALUES (%s, %s, %s, %s, %s);
                    """,
                    (itinerario_id, destino_id, dias, personas, subtotal),
                )

                # 4. Descontar cupo e incrementar versión
                cur.execute(
                    """
                    UPDATE destinos
                    SET cupo_disponible = cupo_disponible - %s,
                        version = version + 1,
                        actualizado_en = CURRENT_TIMESTAMP
                    WHERE destino_id = %s;
                    """,
                    (personas, destino_id),
                )

                # 5. Bitácora
                cur.execute(
                    """
                    INSERT INTO bitacora_auditoria (usuario_bd, accion, tabla_afectada, detalle)
                    VALUES (current_user, 'TX_RESERVA', 'itinerarios/destinos', %s);
                    """,
                    (f"Itinerario ID={itinerario_id} creado para {nombre_dest} ({personas} pers.)",),
                )

            conn.commit()
            return itinerario_id
        except Exception:
            conn.rollback()
            raise


def listar_itinerarios(pg_conf: dict) -> list[dict]:
    sql = """
        SELECT i.itinerario_id, u.username AS viajero, i.titulo,
               d.nombre AS destino, idet.dias_estancia, idet.personas, i.presupuesto_total
        FROM itinerarios i
        JOIN usuarios_app u ON i.usuario_id = u.usuario_id
        JOIN itinerario_destinos idet ON i.itinerario_id = idet.itinerario_id
        JOIN destinos d ON idet.destino_id = d.destino_id
        ORDER BY i.itinerario_id DESC;
    """
    with psycopg.connect(**pg_conf, row_factory=dict_row, connect_timeout=10) as conn:
        with conn.cursor() as cur:
            cur.execute(sql)
            return cur.fetchall()


def listar_bitacora(pg_conf: dict, limite: int = 10) -> list[dict]:
    sql = """
        SELECT log_id, usuario_bd, accion, tabla_afectada, detalle,
               to_char(fecha, 'YYYY-MM-DD HH24:MI:SS') AS fecha
        FROM bitacora_auditoria
        ORDER BY log_id DESC
        LIMIT %s;
    """
    with psycopg.connect(**pg_conf, row_factory=dict_row, connect_timeout=10) as conn:
        with conn.cursor() as cur:
            cur.execute(sql, (limite,))
            return cur.fetchall()