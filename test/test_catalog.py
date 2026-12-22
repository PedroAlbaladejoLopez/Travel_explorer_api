import sqlite3

import pytest

from config import config
import main
from repositories import database_repository
from services import image_service


def test_catalog(auth, client):
    """Comprueba catálogo, orden de destinos y protección de rutas."""
    h=auth(client); destinations=client.get('/api/destinations',headers=h).json()
    assert len(destinations)==20
    assert [d['id'] for d in destinations]==sorted(d['id'] for d in destinations)
    assert len(client.get('/api/activities',headers=h).json())==100
    assert client.get('/api/destinations').status_code==401
    assert client.delete('/api/destinations/1',headers=h).status_code==403
    assert client.get('/images/destination-1.svg').status_code==200


@pytest.mark.parametrize('initialize', [config.init_database, database_repository.init_database])
def test_destination_soft_delete_migration(tmp_path, monkeypatch, initialize):
    """Migra destinos existentes sin perder sus datos."""
    path=tmp_path/'legacy.sqlite3'
    monkeypatch.setattr(main,'DB',path)
    monkeypatch.setattr(config,'DB',path)
    column=',isBorrado INTEGER NOT NULL DEFAULT FALSE CHECK(isBorrado IN (FALSE,TRUE))'
    with sqlite3.connect(path) as connection:
        connection.executescript(config.SCHEMA.replace(column,'',1))
        connection.execute('INSERT INTO seed_marker VALUES (1)')
        connection.execute("INSERT INTO destinations VALUES (1,'Destino','País','Europa','','',0,0)")
    initialize()
    initialize()
    with sqlite3.connect(path) as connection:
        assert connection.execute('SELECT name,isBorrado FROM destinations').fetchall()==[('Destino',0)]


def test_soft_deleted_catalog_items_remain_in_trips(auth, client, tmp_path, monkeypatch):
    """Conserva imágenes y selecciones al borrar lógicamente y las restaura al reiniciar."""
    monkeypatch.setattr(image_service,'IMAGES_DIR',tmp_path)
    for name in ('destination-20.svg','activity-100.jpg'):
        (tmp_path/name).write_bytes(b'seed')
    admin=auth(client,'admin','Admin123!')
    user=auth(client)
    image=client.post('/api/images/upload',headers=admin,files={'file':('test.png',b'image','image/png')}).json()
    destination_data={'name':'Destino nuevo','country':'España','continent':'Europa','latitude':0,'longitude':0,'image':image['url']}
    destination=client.post('/api/destinations',headers=admin,json=destination_data).json()
    destination_id=destination['id']
    activity_data={'destination_id':destination_id,'name':'Actividad nueva','duration_minutes':60,'price':10,'image':image['url']}
    activity=client.post('/api/activities',headers=admin,json=activity_data).json()
    activity_id=activity['id']
    trip=client.post('/api/trips',headers=user,json={'name':'Viaje nuevo'}).json()['id']
    base=f'/api/trips/{trip}'
    selection=client.post(base+'/destinations',headers=user,json={'destination_id':destination_id}).json()['id']
    assert client.post(base+f'/destinations/{selection}/activities',headers=user,json={'activity_id':activity_id}).status_code==201
    assert client.put(f'/api/destinations/{destination_id}/favorite',headers=user).status_code==200
    assert client.delete(f'/api/activities/{activity_id}',headers=admin).status_code==200
    assert activity_id not in [item['id'] for item in client.get('/api/activities',headers=user).json()]
    assert client.delete(f'/api/destinations/{destination_id}',headers=admin).status_code==200
    assert destination_id not in [item['id'] for item in client.get('/api/destinations',headers=user).json()]
    selected=client.get(base,headers=user).json()['destinations'][0]
    assert selected['destination']['isBorrado'] is True
    assert selected['activities'][0]['isBorrado'] is True
    assert (tmp_path/image['filename']).read_bytes()==b'image'
    assert client.post(base+'/destinations',headers=user,json={'destination_id':destination_id}).status_code==404
    assert client.post('/api/activities',headers=admin,json=activity_data).status_code==404
    assert client.put(f'/api/destinations/{destination_id}/favorite',headers=user).status_code==404
    assert destination_id not in [item['destination_id'] for item in client.get('/api/favorites',headers=user).json()]
    assert client.put(f'/api/destinations/{destination_id}',headers=admin,json=destination_data | {'isBorrado':False}).json()['isBorrado'] is False
    assert destination_id in [item['destination_id'] for item in client.get('/api/favorites',headers=user).json()]
    assert client.put(f'/api/activities/{activity_id}',headers=admin,json=activity_data | {'isBorrado':False}).json()['isBorrado'] is False
    assert client.delete('/api/destinations/20',headers=admin).status_code==200
    assert client.delete('/api/activities/100',headers=admin).status_code==200
    assert client.post('/api/database/reset',headers=admin).status_code==200
    assert not (tmp_path/image['filename']).exists()
    assert (tmp_path/'destination-20.svg').read_bytes()==b'seed'
    assert (tmp_path/'activity-100.jpg').read_bytes()==b'seed'
    assert client.get('/api/destinations/20',headers=user).json()['isBorrado'] is False
    assert client.get('/api/activities/100',headers=user).json()['isBorrado'] is False
    assert client.get(base,headers=user).status_code==404
    assert client.get(f'/api/destinations/{destination_id}',headers=user).status_code==404
    assert client.get(f'/api/activities/{activity_id}',headers=user).status_code==404
    assert len(client.get('/api/activities',headers=user).json())==100
