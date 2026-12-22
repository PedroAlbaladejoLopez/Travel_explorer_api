import shutil

import pytest
from fastapi.testclient import TestClient

from config import config
import main
from services import image_service


@pytest.fixture(scope='module')
def client(tmp_path_factory):
    """Crea un cliente con base de datos e imágenes temporales."""
    directory = tmp_path_factory.mktemp('api')
    images = directory / 'images'
    images.mkdir()
    shutil.copyfile(config.IMAGES_DIR / 'destination-1.svg', images / 'destination-1.svg')
    static_images = next(route.app for route in main.app.routes if route.name == 'images')
    with pytest.MonkeyPatch.context() as patch:
        patch.setattr(main, 'DB', directory / 'test.sqlite3')
        patch.setattr(config, 'DB', directory / 'test.sqlite3')
        patch.setattr(image_service, 'IMAGES_DIR', images)
        patch.setattr(static_images, 'all_directories', [str(images)])
        with TestClient(main.app) as test_client:
            yield test_client


@pytest.fixture
def auth():
    """Devuelve una función para iniciar sesión y obtener el token Bearer."""
    def authenticate(client, name='user', password='User123!'):
        response = client.post('/api/auth/login', json={'username': name, 'password': password})
        assert response.status_code == 200
        return {'Authorization': 'Bearer ' + response.json()['access_token']}
    return authenticate
