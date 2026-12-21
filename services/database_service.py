from repositories.database_repository import reset_database


def reset():
    """Reinicia la base y devuelve un resumen de los datos semilla."""
    return reset_database()
