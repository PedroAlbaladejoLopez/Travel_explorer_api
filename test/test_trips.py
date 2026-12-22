import sqlite3
from concurrent.futures import ThreadPoolExecutor

import pytest

from config import config
import main
from repositories import database_repository


def test_trip(auth, client):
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
    assert 2 not in [x['id'] for x in client.get('/api/activities?destination_id=1',headers=h).json()]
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


def test_trip_activity_participants(auth, client):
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


def test_change_trip_activity_participants(auth, client):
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
    monkeypatch.setattr(config,'DB',path)
    old_column="participants INTEGER NOT NULL DEFAULT 1 CHECK(typeof(participants)='integer' AND participants>=1),"
    with sqlite3.connect(path) as connection:
        connection.executescript(config.SCHEMA.replace(old_column,''))
        connection.execute('INSERT INTO seed_marker VALUES (1)')
        connection.execute('INSERT INTO trip_activities VALUES (7,8,9)')
    initialize()
    initialize()
    with sqlite3.connect(path) as connection:
        assert connection.execute('SELECT id,trip_destination_id,activity_id,participants FROM trip_activities').fetchall()==[(7,8,9,1)]
