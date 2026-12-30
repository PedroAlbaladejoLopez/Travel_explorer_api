from pathlib import Path
from config.config import SCHEMA, password_hash, migrate_destination_city
from config.config import database, get_db_path, rows, one


def init_database():
    """Crea tablas, migra actividades y carga datos iniciales si faltan."""
    from bbdd.seed import seed
    db_path = get_db_path()
    from config import config
    config.DB = db_path
    with database() as connection:
        connection.executescript(SCHEMA)
        migrate_destination_city(connection)
        columns = {row['name'] for row in connection.execute('PRAGMA table_info(destinations)')}
        if 'isBorrado' not in columns:
            connection.execute("ALTER TABLE destinations ADD COLUMN isBorrado INTEGER NOT NULL DEFAULT FALSE CHECK(isBorrado IN (FALSE,TRUE))")
        columns = {row['name'] for row in connection.execute('PRAGMA table_info(activities)')}
        if 'isBorrado' not in columns:
            connection.execute("ALTER TABLE activities ADD COLUMN isBorrado INTEGER NOT NULL DEFAULT FALSE CHECK(isBorrado IN (FALSE,TRUE))")
        columns = {row['name'] for row in connection.execute('PRAGMA table_info(trip_activities)')}
        if 'participants' not in columns:
            connection.execute(
                "ALTER TABLE trip_activities ADD COLUMN participants INTEGER NOT NULL DEFAULT 1 "
                "CHECK(typeof(participants)='integer' AND participants>=1)"
            )
        if not connection.execute('SELECT 1 FROM seed_marker').fetchone():
            seed(connection, password_hash)
            connection.execute('INSERT INTO seed_marker VALUES(1)')


def reset_database():
    """Recrea la base SQLite y devuelve el recuento de datos semilla."""
    db_path = get_db_path()
    for path in (db_path, Path(str(db_path) + '-journal'), Path(str(db_path) + '-wal'), Path(str(db_path) + '-shm')):
        if path.exists():
            path.unlink()
    init_database()
    counts = {
        'roles': one('SELECT count(*) AS count FROM roles')['count'],
        'users': one('SELECT count(*) AS count FROM users')['count'],
        'destinations': one('SELECT count(*) AS count FROM destinations')['count'],
        'activities': one('SELECT count(*) AS count FROM activities')['count'],
        'trips': one('SELECT count(*) AS count FROM trips')['count'],
    }
    return {'reset': True, 'database': str(db_path), 'counts': counts}
