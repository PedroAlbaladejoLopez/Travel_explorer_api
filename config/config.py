import os
import secrets
import sqlite3
import hashlib
import hmac
from pathlib import Path
from contextlib import contextmanager
from fastapi import HTTPException
from .config_security import JWT_SECRET as SECRET

ROOT_DIR = Path(__file__).resolve().parent.parent
DB = Path(os.getenv('TRAVEL_DB', str(ROOT_DIR / 'bbdd' / 'travel.sqlite3')))
IMAGES_DIR = ROOT_DIR / 'images'
CORS_ORIGINS = os.getenv(
    'CORS_ORIGINS',
    'http://localhost:5173,http://127.0.0.1:5173,http://localhost:3000'
).split(',')

SCHEMA = '''
CREATE TABLE IF NOT EXISTS roles(id INTEGER PRIMARY KEY, name TEXT UNIQUE NOT NULL CHECK(name IN ('ADMIN','USER')));
CREATE TABLE IF NOT EXISTS users(id INTEGER PRIMARY KEY, username TEXT UNIQUE NOT NULL, email TEXT UNIQUE NOT NULL,password_hash TEXT NOT NULL,role_id INTEGER NOT NOT NULL REFERENCES roles(id));
CREATE TABLE IF NOT EXISTS destinations(id INTEGER PRIMARY KEY,name TEXT NOT NULL,city TEXT NOT NULL,country TEXT NOT NULL,continent TEXT NOT NULL,description TEXT NOT NULL,image TEXT NOT NULL,latitude REAL NOT NULL,longitude REAL NOT NULL,isBorrado INTEGER NOT NULL DEFAULT FALSE CHECK(isBorrado IN (FALSE,TRUE)));
CREATE TABLE IF NOT EXISTS activities(id INTEGER PRIMARY KEY,destination_id INTEGER NOT NULL REFERENCES destinations(id) ON DELETE CASCADE,name TEXT NOT NULL,description TEXT NOT NULL,duration_minutes INTEGER NOT NULL CHECK(duration_minutes>0),price REAL NOT NULL CHECK(price>=0),image TEXT NOT NULL,isBorrado INTEGER NOT NULL DEFAULT FALSE CHECK(isBorrado IN (FALSE,TRUE)));
CREATE TABLE IF NOT EXISTS trips(id INTEGER PRIMARY KEY,user_id INTEGER NOT NULL REFERENCES users(id) ON DELETE CASCADE,name TEXT NOT NULL,description TEXT NOT NULL,start_date TEXT,hours_per_day INTEGER NOT NULL CHECK(hours_per_day BETWEEN 1 AND 24));
CREATE TABLE IF NOT EXISTS trip_destinations(id INTEGER PRIMARY KEY,trip_id INTEGER NOT NULL REFERENCES trips(id) ON DELETE CASCADE,destination_id INTEGER NOT NULL REFERENCES destinations(id) ON DELETE RESTRICT,visit_order INTEGER NOT NULL,extra_minutes INTEGER NOT NULL CHECK(extra_minutes>=0),UNIQUE(trip_id,destination_id));
CREATE TABLE IF NOT EXISTS trip_activities(id INTEGER PRIMARY KEY,trip_destination_id INTEGER NOT NULL REFERENCES trip_destinations(id) ON DELETE CASCADE,activity_id INTEGER NOT NULL REFERENCES activities(id) ON DELETE RESTRICT,participants INTEGER NOT NULL DEFAULT 1 CHECK(typeof(participants)='integer' AND participants>=1),UNIQUE(trip_destination_id,activity_id));
CREATE TABLE IF NOT EXISTS favorites(id INTEGER PRIMARY KEY,user_id INTEGER NOT NULL REFERENCES users(id) ON DELETE CASCADE,destination_id INTEGER NOT NULL REFERENCES destinations(id) ON DELETE CASCADE,UNIQUE(user_id,destination_id));
CREATE TABLE IF NOT EXISTS seed_marker(id INTEGER PRIMARY KEY);
'''.replace('role_id INTEGER NOT NOT NULL', 'role_id INTEGER NOT NULL')


def get_db_path():
    """Devuelve la ruta de base de datos configurada para la aplicación."""
    import sys
    main_module = sys.modules.get('main')
    if main_module is not None and hasattr(main_module, 'DB'):
        return Path(main_module.DB)
    return DB


@contextmanager
def database():
    """Abre una conexión SQLite con transacciones y claves foráneas activas."""
    db_path = get_db_path()
    connection = sqlite3.connect(db_path, timeout=10)
    connection.row_factory = sqlite3.Row
    connection.execute('PRAGMA foreign_keys=ON')
    try:
        
        yield connection
        connection.commit()
    except sqlite3.IntegrityError as exc:
        connection.rollback()
        raise HTTPException(409, 'Conflicto de integridad: ' + str(exc))
    finally:
        connection.close()


def rows(sql, args=()):
    """Ejecuta una consulta y devuelve sus filas como diccionarios."""
    with database() as connection:
        return [dict(row) for row in connection.execute(sql, args)]


def one(sql, args=()):
    """Devuelve la primera fila de una consulta o responde con 404."""
    result = rows(sql, args)
    if not result:
        raise HTTPException(404, 'Recurso no encontrado')
    return result[0]


def write(sql, args=()):
    """Ejecuta una instrucción SQL y devuelve el ID insertado."""
    with database() as connection:
        return connection.execute(sql, args).lastrowid


def password_hash(password):
    """Crea un hash scrypt con sal aleatoria para una contraseña."""
    salt = secrets.token_hex(16)
    digest = hashlib.scrypt(password.encode(), salt=bytes.fromhex(salt), n=16384, r=8, p=1).hex()
    return salt + ':' + digest


def verify_password(password, stored_hash):
    """Compara una contraseña con su hash scrypt almacenado."""
    salt, digest = stored_hash.split(':')
    expected = hashlib.scrypt(password.encode(), salt=bytes.fromhex(salt), n=16384, r=8, p=1).hex()
    return hmac.compare_digest(digest, expected)


def migrate_destination_city(connection):
    """Añade la ciudad a bases antiguas sin inventar ciudades desconocidas."""
    columns = {row['name'] for row in connection.execute('PRAGMA table_info(destinations)')}
    if 'city' not in columns:
        from bbdd.seed import DATA
        if not connection.in_transaction:
            connection.execute('BEGIN')
        connection.execute("ALTER TABLE destinations ADD COLUMN city TEXT NOT NULL DEFAULT ''")
        connection.executemany(
            'UPDATE destinations SET city=? WHERE name=? AND country=? AND latitude=? AND longitude=?',
            [(name, name, country, lat, lon) for name, country, _, lat, lon, _ in DATA],
        )


def init_database():
    """Crea el esquema, aplica migraciones y carga el seed una sola vez."""
    from bbdd.seed import seed
    db_path = get_db_path()
    globals()['DB'] = db_path
    with database() as connection:
        connection.executescript(SCHEMA)
        migrate_destination_city(connection)
        columns = {row['name'] for row in connection.execute('PRAGMA table_info(destinations)')}
        if 'isBorrado' not in columns:
            connection.execute(
                'ALTER TABLE destinations ADD COLUMN isBorrado INTEGER NOT NULL DEFAULT FALSE '
                'CHECK(isBorrado IN (FALSE,TRUE))'
            )
        columns = {row['name'] for row in connection.execute('PRAGMA table_info(activities)')}
        if 'isBorrado' not in columns:
            connection.execute(
                'ALTER TABLE activities ADD COLUMN isBorrado INTEGER NOT NULL DEFAULT FALSE '
                'CHECK(isBorrado IN (FALSE,TRUE))'
            )
        columns = {row['name'] for row in connection.execute('PRAGMA table_info(trip_activities)')}
        if 'participants' not in columns:
            connection.execute(
                "ALTER TABLE trip_activities ADD COLUMN participants INTEGER NOT NULL DEFAULT 1 "
                "CHECK(typeof(participants)='integer' AND participants>=1)"
            )
        if not connection.execute('SELECT 1 FROM seed_marker').fetchone():
            seed(connection, password_hash)
            connection.execute('INSERT INTO seed_marker VALUES(1)')
