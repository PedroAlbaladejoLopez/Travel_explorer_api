import asyncio
from concurrent.futures import ThreadPoolExecutor
from datetime import datetime, timedelta, timezone
from types import SimpleNamespace

import pytest
from fastapi import FastAPI
from fastapi.testclient import TestClient

from config import config
import main
from repositories import database_repository, user_repository
from services import database_service, image_service, maintenance_service


def test_startup_recovers_missed_reset(tmp_path, monkeypatch):
    """Un horario perdido reinicia la base al arrancar la API."""
    path=tmp_path/'startup.sqlite3'
    images=tmp_path/'images'
    images.mkdir()
    monkeypatch.setattr(main,'DB',path)
    monkeypatch.setattr(config,'DB',path)
    monkeypatch.setattr(image_service,'IMAGES_DIR',images)
    database_repository.init_database()
    with config.database() as db:
        seed_hash=db.execute('SELECT password_hash FROM users WHERE id=2').fetchone()[0]
        db.execute("INSERT INTO users(username,email,password_hash,role_id) VALUES ('temporal','temporal@example.test',?,2)", (seed_hash,))
    latest,_=maintenance_service.scheduled_slots(datetime.now(timezone.utc))
    marker=maintenance_service.schedule_path()
    marker.write_text((latest-timedelta(seconds=1)).isoformat(),encoding='utf-8')
    with TestClient(FastAPI(lifespan=main.lifespan)):
        assert not user_repository.find_user_by_username('temporal')
        assert datetime.fromisoformat(marker.read_text(encoding='utf-8'))==latest


def test_reset_restores_users_and_passwords(auth, client, tmp_path, monkeypatch):
    """Restaura cuentas y contraseñas iniciales y elimina usuarios añadidos."""
    monkeypatch.setattr(image_service,'IMAGES_DIR',tmp_path)
    admin=auth(client,'admin','Admin123!')
    user=auth(client)
    for username,old_password,headers in (('admin','Admin123!',admin),('user','User123!',user)):
        response=client.post('/api/auth/change-password',headers=headers,json={
            'username':username,'old_password':old_password,'new_password':'NuevaClave123',
        })
        assert response.status_code==200
        assert client.post('/api/auth/login',json={'username':username,'password':old_password}).status_code==401
        assert client.post('/api/auth/login',json={'username':username,'password':'NuevaClave123'}).status_code==200
    assert client.delete('/api/users/3',headers=admin).status_code==200
    assert client.post('/api/auth/login',json={'username':'ana','password':'User123!'}).status_code==401
    assert client.post('/api/auth/register',json={
        'username':'temporal','email':'temporal@example.test','password':'Temporal123',
    }).status_code==201
    reset=client.post('/api/database/reset',headers=admin)
    assert reset.status_code==200 and reset.json()['counts']['users']==11
    for username,password in (('admin','Admin123!'),('user','User123!'),('ana','User123!')):
        assert client.post('/api/auth/login',json={'username':username,'password':password}).status_code==200
    for username in ('admin','user'):
        assert client.post('/api/auth/login',json={'username':username,'password':'NuevaClave123'}).status_code==401
    assert client.post('/api/auth/login',json={'username':'temporal','password':'Temporal123'}).status_code==401


def test_admin(auth, client, tmp_path, monkeypatch):
    """Comprueba administración, carga de imágenes y reinicio de datos."""
    monkeypatch.setattr(image_service,'IMAGES_DIR',tmp_path)
    static_images=next(route.app for route in main.app.routes if route.name=='images')
    monkeypatch.setattr(static_images,'all_directories',[str(tmp_path)])
    for name in ('destination-1.svg','activity-1.jpg','activity-101.jpg','extra.JPG','creditos.txt'):
        (tmp_path/name).write_bytes(b'test')
    nested=tmp_path/'nested'
    nested.mkdir()
    (nested/'extra.png').write_bytes(b'test')
    h=auth(client,'admin','Admin123!'); assert len(client.get('/api/roles',headers=h).json())==2
    upload=client.post('/api/images/upload',headers=h,files={'file':('test.png',b'\x89PNG\r\n\x1a\ntest','image/png')})
    assert upload.status_code==201
    image_url=upload.json()['url']
    r=client.post('/api/destinations',headers=h,json={'name':'Test','city':'Test','country':'Test','continent':'Europa','latitude':0,'longitude':0,'image':image_url}); assert r.status_code==201
    i=r.json()['id']; assert client.delete(f'/api/destinations/{i}',headers=h).status_code==200
    assert client.get(image_url).status_code==200
    assert 'password_hash' not in client.get('/api/users',headers=h).json()[0]
    assert client.post('/api/auth/register',json={'username':'evil','email':'e@x.test','password':'Password123','role_id':1}).status_code==422

    reset_user=auth(client,'user','User123!')
    assert client.post('/api/database/reset',headers=reset_user).status_code==403
    assert (tmp_path/upload.json()['filename']).exists()

    reset=client.post('/api/database/reset',headers=h)
    assert reset.status_code==200
    assert reset.json()['reset'] is True
    assert reset.json()['counts']=={'roles':2,'users':11,'destinations':20,'activities':100,'trips':1}
    assert client.get(image_url).status_code==404
    assert (tmp_path/'destination-1.svg').read_bytes()==b'test'
    assert (tmp_path/'activity-1.jpg').read_bytes()==b'test'
    assert (tmp_path/'creditos.txt').read_bytes()==b'test'
    assert not (tmp_path/'activity-101.jpg').exists()
    assert not (tmp_path/'extra.JPG').exists()
    assert not (nested/'extra.png').exists()
    assert client.post('/api/database/reset',headers=h).status_code==200


@pytest.mark.parametrize('resource', [
    'images','destinations','activities','trips','trip_destinations','trip_activities','users',
])
def test_automatic_reset_limits(auth, client, tmp_path, monkeypatch, resource):
    """Respeta el límite exacto y reinicia al añadir el siguiente recurso."""
    monkeypatch.setattr(image_service,'IMAGES_DIR',tmp_path)
    database_service.reset()
    admin=auth(client,'admin','Admin123!')
    user=auth(client)
    with config.database() as db:
        if resource=='images':
            for i in range(199):
                (tmp_path/f'extra-{i}.jpg').write_bytes(b'image')
        elif resource=='destinations':
            for i in range(29):
                db.execute("INSERT INTO destinations(name,city,country,continent,description,image,latitude,longitude,isBorrado) VALUES (?,?,?,?,?,?,?,?,?)", (f'Destino {i}','Madrid','España','Europa','','',0,0,i==0))
        elif resource=='activities':
            for i in range(49):
                db.execute("INSERT INTO activities(destination_id,name,description,duration_minutes,price,image,isBorrado) VALUES (1,?,'',60,1,'',?)", (f'Actividad {i}',i==0))
        elif resource=='trips':
            for i in range(48):
                db.execute("INSERT INTO trips(user_id,name,description,hours_per_day) VALUES (2,?,'',8)", (f'Viaje {i}',))
        elif resource=='trip_destinations':
            for i in range(5):
                db.execute("INSERT INTO trips(user_id,name,description,hours_per_day) VALUES (2,?,'',8)", (f'Viaje {i}',))
            pairs=[(trip,destination) for trip in range(2,7) for destination in range(1,21)][:97]
            db.executemany('INSERT INTO trip_destinations(trip_id,destination_id,visit_order,extra_minutes) VALUES (?,?,1,0)', pairs)
        elif resource=='trip_activities':
            for i in range(40):
                trip=db.execute("INSERT INTO trips(user_id,name,description,hours_per_day) VALUES (2,?,'',8)", (f'Viaje {i}',)).lastrowid
                selection=db.execute('INSERT INTO trip_destinations(trip_id,destination_id,visit_order,extra_minutes) VALUES (?,1,1,0)', (trip,)).lastrowid
                for activity in range(1,6):
                    if db.execute('SELECT COUNT(*) FROM trip_activities').fetchone()[0] < 199:
                        db.execute('INSERT INTO trip_activities(trip_destination_id,activity_id) VALUES (?,?)', (selection,activity))
        else:
            seed_hash=db.execute('SELECT password_hash FROM users WHERE id=2').fetchone()[0]
            for i in range(38):
                db.execute('INSERT INTO users(username,email,password_hash,role_id) VALUES (?,?,?,2)', (f'temporal{i}',f'temporal{i}@example.test',seed_hash))

    def create(index):
        if resource=='images':
            return client.post('/api/images/upload',headers=admin,files={'file':('test.jpg',b'image','image/jpeg')})
        if resource=='destinations':
            return client.post('/api/destinations',headers=admin,json={'name':f'Nuevo {index}','city':'Madrid','country':'España','continent':'Europa','latitude':0,'longitude':0})
        if resource=='activities':
            return client.post('/api/activities',headers=admin,json={'destination_id':1,'name':f'Nueva {index}','duration_minutes':60,'price':1})
        if resource=='trips':
            return client.post('/api/trips',headers=user,json={'name':f'Nuevo {index}'})
        if resource=='trip_destinations':
            return client.post('/api/trips/1/destinations',headers=user,json={'destination_id':index+2})
        if resource=='trip_activities':
            return client.post('/api/trips/1/destinations/1/activities',headers=user,json={'activity_id':index+2})
        return client.post('/api/auth/register',json={'username':f'nuevo{index}','email':f'nuevo{index}@example.test','password':'Password123'})

    assert maintenance_service.count_resource(resource)==maintenance_service.limits()[resource]-1
    assert create(1).status_code==201
    assert maintenance_service.count_resource(resource)==maintenance_service.limits()[resource]
    response=create(2)
    assert response.status_code==409
    assert 'no se conservó' in response.json()['detail']
    assert maintenance_service.count_resource(resource)<maintenance_service.limits()[resource]
    assert client.get('/api/activities',headers=user).status_code==200


@pytest.mark.parametrize(('now','latest','next_slot'), [
    ('2026-03-29T07:59:00+00:00','2026-03-28T21:00:00+00:00','2026-03-29T08:00:00+00:00'),
    ('2026-03-29T08:00:00+00:00','2026-03-29T08:00:00+00:00','2026-03-29T20:00:00+00:00'),
    ('2026-10-25T08:59:00+00:00','2026-10-24T20:00:00+00:00','2026-10-25T09:00:00+00:00'),
    ('2026-10-25T09:00:00+00:00','2026-10-25T09:00:00+00:00','2026-10-25T21:00:00+00:00'),
])
def test_scheduled_slots_madrid_dst(now, latest, next_slot):
    """Calcula los horarios locales durante ambos cambios de hora."""
    assert maintenance_service.scheduled_slots(datetime.fromisoformat(now))==(
        datetime.fromisoformat(latest),datetime.fromisoformat(next_slot),
    )


def test_scheduled_reset_after_downtime(tmp_path, monkeypatch):
    """Persiste el horario y recupera una ejecución perdida una sola vez."""
    path=tmp_path/'schedule'
    calls=[]
    monkeypatch.setattr(maintenance_service,'schedule_path',lambda: path)
    monkeypatch.setattr(maintenance_service,'reset',lambda: calls.append('reset'))
    assert not maintenance_service.check_scheduled_reset(datetime(2026,1,1,8,0,tzinfo=timezone.utc))
    assert not maintenance_service.check_scheduled_reset(datetime(2026,1,1,8,59,tzinfo=timezone.utc))
    assert maintenance_service.check_scheduled_reset(datetime(2026,1,1,9,0,tzinfo=timezone.utc))
    assert calls==['reset']
    assert maintenance_service.check_scheduled_reset(datetime(2026,1,1,21,0,tzinfo=timezone.utc))
    assert calls==['reset','reset']
    assert maintenance_service.check_scheduled_reset(datetime(2026,1,3,10,0,tzinfo=timezone.utc))
    assert calls==['reset','reset','reset']
    assert not maintenance_service.check_scheduled_reset(datetime(2026,1,3,10,1,tzinfo=timezone.utc))


def test_scheduler_executes_due_reset(tmp_path, monkeypatch):
    """La tarea programada ejecuta un reinicio al llegar el horario."""
    class FixedDateTime(datetime):
        @classmethod
        def now(cls, tz=None):
            return cls(2026,1,1,9,0,tzinfo=timezone.utc).astimezone(tz)
    async def stop_after_check(delay):
        raise asyncio.CancelledError()
    path=tmp_path/'schedule'
    path.write_text('2025-12-31T21:00:00+00:00',encoding='utf-8')
    calls=[]
    monkeypatch.setattr(maintenance_service,'datetime',FixedDateTime)
    monkeypatch.setattr(maintenance_service,'asyncio',SimpleNamespace(sleep=stop_after_check))
    monkeypatch.setattr(maintenance_service,'schedule_path',lambda: path)
    monkeypatch.setattr(maintenance_service,'reset',lambda: calls.append('reset'))
    async def run():
        with pytest.raises(asyncio.CancelledError):
            await maintenance_service.run_scheduler(asyncio.Lock())
    asyncio.run(run())
    assert calls==['reset']
    assert path.read_text(encoding='utf-8')=='2026-01-01T09:00:00+00:00'


def test_startup_checks_existing_file_limit(client, tmp_path, monkeypatch):
    """Comprueba archivos existentes aunque no haya una nueva subida."""
    monkeypatch.setattr(image_service,'IMAGES_DIR',tmp_path)
    for i in range(201):
        (tmp_path/f'extra-{i}.jpg').write_bytes(b'image')
    maintenance_service.check_initial_limits()
    assert maintenance_service.count_resource('images')==0


def test_concurrent_creations_during_reset(client, tmp_path, monkeypatch):
    """Una petición posterior al reinicio conserva su recurso."""
    monkeypatch.setattr(image_service,'IMAGES_DIR',tmp_path)
    database_service.reset()
    with config.database() as db:
        seed_hash=db.execute('SELECT password_hash FROM users WHERE id=2').fetchone()[0]
        for i in range(39):
            db.execute('INSERT INTO users(username,email,password_hash,role_id) VALUES (?,?,?,2)', (f'temporal{i}',f'temporal{i}@example.test',seed_hash))
    def create(i):
        return client.post('/api/auth/register',json={'username':f'concurrente{i}','email':f'concurrente{i}@example.test','password':'Password123'})
    with ThreadPoolExecutor(max_workers=2) as executor:
        results=list(executor.map(create,range(2)))
    assert sorted(result.status_code for result in results)==[201,409]
    saved=next(result.json()['username'] for result in results if result.status_code==201)
    assert user_repository.find_user_by_username(saved)
    assert maintenance_service.count_resource('users')==12
