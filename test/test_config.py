import os
import sqlite3
import subprocess
import sys
from pathlib import Path

import pytest

import main
from config import config
from repositories import database_repository


def test_project_paths_remain_at_root():
    """La carpeta de configuración no cambia las rutas de datos."""
    root = Path(__file__).resolve().parent.parent
    assert config.ROOT_DIR == root
    assert config.IMAGES_DIR == root / 'images'


def test_database_environment_override(tmp_path):
    """La ruta personalizada sigue aplicándose al importar la configuración."""
    database = tmp_path / 'custom.sqlite3'
    environment = os.environ.copy()
    environment['TRAVEL_DB'] = str(database)
    result = subprocess.run(
        [sys.executable, '-c', 'from config.config import get_db_path; print(get_db_path())'],
        env=environment, text=True, capture_output=True, check=True,
    )
    assert Path(result.stdout.strip()) == database


def test_default_database_is_in_bbdd():
    """La base predeterminada se encuentra junto a la semilla."""
    environment = os.environ.copy()
    environment.pop('TRAVEL_DB', None)
    result = subprocess.run(
        [sys.executable, '-c', 'from config.config import get_db_path; print(get_db_path())'],
        env=environment, text=True, capture_output=True, check=True,
    )
    assert Path(result.stdout.strip()) == config.ROOT_DIR / 'bbdd' / 'travel.sqlite3'


@pytest.mark.parametrize('initialize', [config.init_database, database_repository.init_database])
def test_database_initialization_loads_seed(tmp_path, monkeypatch, initialize):
    """Ambas rutas de inicialización cargan los datos iniciales trasladados."""
    database = tmp_path / 'seed.sqlite3'
    monkeypatch.setattr(main, 'DB', database)
    monkeypatch.setattr(config, 'DB', database)
    initialize()
    with sqlite3.connect(database) as connection:
        assert connection.execute('SELECT COUNT(*) FROM users').fetchone()[0] == 11
        assert connection.execute('SELECT COUNT(*) FROM destinations').fetchone()[0] == 20
        assert connection.execute('SELECT COUNT(*) FROM activities').fetchone()[0] == 100
