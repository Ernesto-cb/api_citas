import os
import psycopg2
from dotenv import load_dotenv
from flask import Flask, request, jsonify

# Cargar variables de entorno desde el archivo .env
load_dotenv()

app = Flask(__name__)

# Función para obtener la conexión a la base de datos
def get_db_connection():
    conn = psycopg2.connect(os.environ['DATABASE_URL'])
    return conn

# Función para inicializar la base de datos (crear tabla si no existe)
def init_db():
    conn = get_db_connection()
    cur = conn.cursor()
    cur.execute("""
        CREATE TABLE IF NOT EXISTS citas (
            id SERIAL PRIMARY KEY,
            texto TEXT NOT NULL,
            autor VARCHAR(255) NOT NULL,
            fecha DATE NULL,
            fuente TEXT NULL
        );
    """)
    conn.commit()
    cur.close()
    conn.close()

def row_to_dict(row, columns):
    """Convierte una fila de la BD en un diccionario."""
    return {col: value for col, value in zip(columns, row)}

# Ruta raíz para comprobar que la API está viva
@app.route('/', methods=['GET'])
def root():
    return jsonify({"message": "API de citas funcionando"}), 200

# -------------------
# ENDPOINTS DE LA API
# -------------------

# GET /api/citas -> listar todas las citas
@app.route('/api/citas', methods=['GET'])
def get_citas():
    conn = get_db_connection()
    cur = conn.cursor()
    cur.execute('SELECT id, texto, autor, fecha, fuente FROM citas ORDER BY id DESC;')
    rows = cur.fetchall()
    columns = [desc[0] for desc in cur.description]
    citas = [row_to_dict(row, columns) for row in rows]
    cur.close()
    conn.close()
    return jsonify(citas), 200

# GET /api/citas/<id> -> obtener una sola cita por id
@app.route('/api/citas/<int:id>', methods=['GET'])
def get_cita(id):
    conn = get_db_connection()
    cur = conn.cursor()
    cur.execute('SELECT id, texto, autor, fecha, fuente FROM citas WHERE id = %s;', (id,))
    row = cur.fetchone()
    columns = [desc[0] for desc in cur.description] if cur.description else []
    cur.close()
    conn.close()

    if row is None:
        return jsonify({"error": "Cita no encontrada"}), 404

    cita = row_to_dict(row, columns)
    return jsonify(cita), 200

# POST /api/citas -> crear una nueva cita
@app.route('/api/citas', methods=['POST'])
def create_cita():
    data = request.get_json()

    if not data:
        return jsonify({"error": "Se requiere un cuerpo JSON."}), 400

    texto = data.get('texto')
    autor = data.get('autor')
    fecha = data.get('fecha') or None  # "YYYY-MM-DD" o null
    fuente = data.get('fuente') or None

    if not texto or not autor:
        return jsonify({"error": "Los campos 'texto' y 'autor' son obligatorios."}), 400

    conn = get_db_connection()
    cur = conn.cursor()
    cur.execute(
        '''
        INSERT INTO citas (texto, autor, fecha, fuente)
        VALUES (%s, %s, %s, %s)
        RETURNING id, texto, autor, fecha, fuente;
        ''',
        (texto, autor, fecha, fuente)
    )
    row = cur.fetchone()
    columns = [desc[0] for desc in cur.description]
    conn.commit()
    cur.close()
    conn.close()

    nueva_cita = row_to_dict(row, columns)
    return jsonify(nueva_cita), 201  # 201 Created

# PUT/PATCH /api/citas/<id> -> actualizar una cita existente
@app.route('/api/citas/<int:id>', methods=['PUT', 'PATCH'])
def update_cita(id):
    data = request.get_json()

    if not data:
        return jsonify({"error": "Se requiere un cuerpo JSON."}), 400

    texto = data.get('texto')
    autor = data.get('autor')
    fecha = data.get('fecha') or None
    fuente = data.get('fuente') or None

    if not texto or not autor:
        return jsonify({"error": "Los campos 'texto' y 'autor' son obligatorios."}), 400

    conn = get_db_connection()
    cur = conn.cursor()

    # Verificar que la cita existe
    cur.execute('SELECT id FROM citas WHERE id = %s;', (id,))
    exists = cur.fetchone()
    if not exists:
        cur.close()
        conn.close()
        return jsonify({"error": "Cita no encontrada"}), 404

    # Actualizar la cita
    cur.execute(
        '''
        UPDATE citas
        SET texto = %s, autor = %s, fecha = %s, fuente = %s
        WHERE id = %s
        RETURNING id, texto, autor, fecha, fuente;
        ''',
        (texto, autor, fecha, fuente, id)
    )
    row = cur.fetchone()
    columns = [desc[0] for desc in cur.description]
    conn.commit()
    cur.close()
    conn.close()

    cita_actualizada = row_to_dict(row, columns)
    return jsonify(cita_actualizada), 200

# DELETE /api/citas/<id> -> eliminar una cita
@app.route('/api/citas/<int:id>', methods=['DELETE'])
def delete_cita(id):
    conn = get_db_connection()
    cur = conn.cursor()

    # Eliminamos y comprobamos cuántas filas se afectaron
    cur.execute('DELETE FROM citas WHERE id = %s RETURNING id;', (id,))
    row = cur.fetchone()
    conn.commit()
    cur.close()
    conn.close()

    if row is None:
        return jsonify({"error": "Cita no encontrada"}), 404

    return jsonify({"message": f"Cita con id {id} eliminada correctamente."}), 200

if __name__ == '__main__':
    # Crear tabla si no existe antes de arrancar la app
    init_db()
    # Ejecutar la app
    app.run(debug=True)
