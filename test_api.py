import os,sqlite3,tempfile
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
import pytest
from fastapi.testclient import TestClient
import main
import config
from repositories import database_repository
@pytest.fixture(scope='module')
def client():
    """Crea un cliente de pruebas con una base SQLite temporal."""
    with tempfile.TemporaryDirectory() as d:
        main.DB=Path(d)/'test.sqlite3'
        with TestClient(main.app) as c: yield c

def auth(c,name='user',password='User123!'):
    """Inicia sesión y devuelve el encabezado Bearer para las pruebas."""
    r=c.post('/api/auth/login',json={'username':name,'password':password}); assert r.status_code==200
    return {'Authorization':'Bearer '+r.json()['access_token']}
def test_catalog(client):
    """Comprueba catálogo, orden de destinos y protección de rutas."""
    h=auth(client); destinations=client.get('/api/destinations',headers=h).json()
    assert len(destinations)==20
    assert [d['id'] for d in destinations]==sorted(d['id'] for d in destinations)
    assert len(client.get('/api/activities',headers=h).json())==100
    assert client.get('/api/destinations').status_code==401
    assert client.delete('/api/destinations/1',headers=h).status_code==403
    assert client.get('/images/destination-1.svg').status_code==200

def test_trip(client):
    """Valida permisos, selecciones y borrado lógico en viajes."""
    h=auth(client); t=client.post('/api/trips',headers=h,json={'name':'Test'}).json()['id']; base=f'/api/trips/{t}'
    d=client.post(base+'/destinations',headers=h,json={'destination_id':1}).json()['id']; p=base+f'/destinations/{d}/activities'
    assert client.post(p,headers=h,json={'activity_id':6}).status_code==422
    a=client.post(p,headers=h,json={'activity_id':1}); assert a.status_code==201
    assert client.post(p,headers=h,json={'activity_id':1}).status_code==409
    assert client.get(base,headers=h).json()['total_minutes']==180
    assert client.get(base,headers=auth(client,'ana')).status_code==403
    assert client.put(p+'/'+str(a.json()['id']),headers=h,json={'activity_id':2}).status_code==200
    assert client.get(base,headers=h).json()['total_minutes']==120
    admin_headers=auth(client,'admin','Admin123!')
    assert client.delete('/api/activities/2',headers=admin_headers).status_code==200
    assert next(x for x in client.get('/api/activities?destination_id=1',headers=h).json() if x['id']==2)['isBorrado'] is True
    assert client.get('/api/activities/2',headers=h).json()['isBorrado'] is True
    assert 2 not in [x['id'] for x in client.get('/api/destinations/1/activities',headers=h).json()]
    selected=client.get(p,headers=h).json()
    assert selected[0]['activity_id']==2 and selected[0]['isBorrado'] is True
    assert selected[0]['name']
    assert client.get(p+'/'+str(a.json()['id']),headers=h).json()['isBorrado'] is True
    assert client.get(base,headers=h).json()['destinations'][0]['activities'][0]['isBorrado'] is True
    activity=client.get('/api/activities/2',headers=h).json()
    activity['isBorrado']=False
    reactivated=client.put('/api/activities/2',headers=admin_headers,json=activity)
    assert reactivated.status_code==200 and reactivated.json()['isBorrado'] is False
    assert 2 in [x['id'] for x in client.get('/api/destinations/1/activities',headers=h).json()]
    assert client.get(p,headers=h).json()[0]['isBorrado'] is False
    assert client.delete('/api/activities/2',headers=admin_headers).status_code==200
    assert client.delete(base,headers=h).status_code==200

def test_trip_activity_participants(client):
    """Comprueba participantes y costes en las respuestas y el resumen."""
    h=auth(client)
    trip=client.post('/api/trips',headers=h,json={'name':'Participantes'}).json()['id']
    base=f'/api/trips/{trip}'
    destination=client.post(base+'/destinations',headers=h,json={'destination_id':1}).json()['id']
    activities=base+f'/destinations/{destination}/activities'
    first=client.post(activities,headers=h,json={'activity_id':1})
    assert first.status_code==201
    assert first.json()['participants']==1 and first.json()['total_price']==25
    first_url=activities+'/'+str(first.json()['id'])
    for invalid in (0,-1,1.5,True):
        assert client.put(first_url,headers=h,json={'activity_id':1,'participants':invalid}).status_code==422
        assert client.post(activities,headers=h,json={'activity_id':3,'participants':invalid}).status_code==422
    updated=client.put(first_url,headers=h,json={'activity_id':1,'participants':3})
    assert updated.status_code==200 and updated.json()['total_price']==75
    second=client.post(activities,headers=h,json={'activity_id':3,'participants':2})
    assert second.status_code==201 and second.json()['total_price']==80
    assert client.get(first_url,headers=h).json()['participants']==3
    assert [item['total_price'] for item in client.get(activities,headers=h).json()]==[75,80]
    for url in (base,base+'/summary',base+f'/destinations/{destination}'):
        result=client.get(url,headers=h).json()
        selected=result['destinations'][0] if 'destinations' in result else result
        assert selected['total_price']==155
        assert [item['participants'] for item in selected['activities']]==[3,2]
        assert [item['total_price'] for item in selected['activities']]==[75,80]
        if 'destinations' in result:
            assert result['total_price']==155
    admin=auth(client,'admin','Admin123!')
    activity=client.get('/api/activities/1',headers=h).json()
    changed=activity | {'price':30}
    assert client.put('/api/activities/1',headers=admin,json=changed).status_code==200
    assert client.get(first_url,headers=h).json()['total_price']==90
    assert client.get(base+'/summary',headers=h).json()['total_price']==170
    assert client.put('/api/activities/1',headers=admin,json=activity).status_code==200
    assert client.delete(base,headers=h).status_code==200


def test_change_trip_activity_participants(client):
    """Ajusta participantes, respeta permisos y mantiene el mínimo."""
    h=auth(client)
    trip=client.post('/api/trips',headers=h,json={'name':'Ajuste'}).json()['id']
    base=f'/api/trips/{trip}'
    destination=client.post(base+'/destinations',headers=h,json={'destination_id':1}).json()['id']
    activities=base+f'/destinations/{destination}/activities'
    selected=client.post(activities,headers=h,json={'activity_id':1}).json()
    url=activities+f"/{selected['id']}/participants"
    assert client.patch(url+'?accion=disminuir',headers=h).json()['participants']==1
    result=client.patch(url+'?accion=aumentar',headers=h)
    assert result.status_code==200
    assert result.json()['participants']==2 and result.json()['total_price']==50
    assert client.get(base+'/summary',headers=h).json()['total_price']==50
    assert client.patch(url+'?accion=disminuir',headers=h).json()['participants']==1
    assert client.patch(url+'?accion=disminuir',headers=h).json()['participants']==1
    assert client.patch(url,headers=h).status_code==422
    assert client.patch(url+'?accion=otro',headers=h).status_code==422
    assert client.patch(url+'?accion=aumentar').status_code==401
    assert client.patch(url+'?accion=aumentar',headers=auth(client,'ana')).status_code==403
    assert client.patch(activities+'/999999/participants?accion=aumentar',headers=h).status_code==404
    other=client.post(base+'/destinations',headers=h,json={'destination_id':2}).json()['id']
    assert client.patch(base+f"/destinations/{other}/activities/{selected['id']}/participants?accion=aumentar",headers=h).status_code==404
    assert client.get(activities+'/'+str(selected['id']),headers=h).json()['participants']==1
    with ThreadPoolExecutor(max_workers=5) as executor:
        results=list(executor.map(lambda _: client.patch(url+'?accion=aumentar',headers=h), range(10)))
    assert all(result.status_code==200 for result in results)
    assert client.get(url.removesuffix('/participants'),headers=h).json()['participants']==11
    assert client.delete(base,headers=h).status_code==200


@pytest.mark.parametrize('initialize', [config.init_database, database_repository.init_database])
def test_trip_activity_participants_migration(tmp_path, monkeypatch, initialize):
    """Migra selecciones antiguas sin reiniciar ni perder sus datos."""
    path=tmp_path/'legacy.sqlite3'
    monkeypatch.setattr(main,'DB',path)
    old_column="participants INTEGER NOT NULL DEFAULT 1 CHECK(typeof(participants)='integer' AND participants>=1),"
    with sqlite3.connect(path) as connection:
        connection.executescript(config.SCHEMA.replace(old_column,''))
        connection.execute('INSERT INTO seed_marker VALUES (1)')
        connection.execute('INSERT INTO trip_activities VALUES (7,8,9)')
    initialize()
    initialize()
    with sqlite3.connect(path) as connection:
        assert connection.execute('SELECT id,trip_destination_id,activity_id,participants FROM trip_activities').fetchall()==[(7,8,9,1)]

def test_favorites(client):
    """Verifica operaciones idempotentes y ranking de favoritos."""
    h=auth(client); p='/api/destinations/20/favorite'
    assert client.put(p,headers=h).status_code==200
    assert client.put(p,headers=h).status_code==200
    assert len([f for f in client.get('/api/favorites',headers=h).json() if f['destination_id']==20])==1
    assert len(client.get('/api/statistics/top-destinations',headers=h).json())==10
    assert client.delete(p,headers=h).status_code==200

def test_admin(client):
    """Comprueba administración, carga de imágenes y reinicio de datos."""
    h=auth(client,'admin','Admin123!'); assert len(client.get('/api/roles',headers=h).json())==2
    upload=client.post('/api/images/upload',headers=h,files={'file':('test.png',b'\x89PNG\r\n\x1a\ntest','image/png')})
    assert upload.status_code==201
    image_url=upload.json()['url']
    r=client.post('/api/destinations',headers=h,json={'name':'Test','country':'Test','continent':'Europa','latitude':0,'longitude':0,'image':image_url}); assert r.status_code==201
    i=r.json()['id']; assert client.delete(f'/api/destinations/{i}',headers=h).status_code==200
    assert client.get(image_url).status_code==200
    assert 'password_hash' not in client.get('/api/users',headers=h).json()[0]
    assert client.post('/api/auth/register',json={'username':'evil','email':'e@x.test','password':'Password123','role_id':1}).status_code==422

    reset_user=auth(client,'user','User123!')
    assert client.post('/api/database/reset',headers=reset_user).status_code==403

    reset=client.post('/api/database/reset',headers=h)
    assert reset.status_code==200
    assert reset.json()['reset'] is True
    assert reset.json()['counts']=={'roles':2,'users':11,'destinations':20,'activities':100,'trips':1}
