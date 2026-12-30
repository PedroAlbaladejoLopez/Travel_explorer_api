import pytest

from config import config
from services import database_service, image_service, maintenance_service


def test_favorites(auth, client):
    """Verifica operaciones idempotentes y ranking de favoritos."""
    h=auth(client); p='/api/destinations/20/favorite'
    assert client.put(p,headers=h).status_code==200
    assert client.put(p,headers=h).status_code==200
    assert len([f for f in client.get('/api/favorites',headers=h).json() if f['destination_id']==20])==1
    assert len(client.get('/api/statistics/top-destinations',headers=h).json())==10
    assert client.delete(p,headers=h).status_code==200


@pytest.mark.parametrize('first_method', ['post','put'])
def test_favorite_limit_both_creation_routes(auth, client, tmp_path, monkeypatch, first_method):
    """Ambas rutas cuentan favoritos y la ruta PUT conserva su idempotencia."""
    monkeypatch.setattr(image_service,'IMAGES_DIR',tmp_path)
    database_service.reset()
    user=auth(client)
    with config.database() as db:
        seed_hash=db.execute('SELECT password_hash FROM users WHERE id=2').fetchone()[0]
        for i in range(39):
            db.execute('INSERT INTO users(username,email,password_hash,role_id) VALUES (?,?,?,2)', (f'temporal{i}',f'temporal{i}@example.test',seed_hash))
        for i in range(10):
            db.execute("INSERT INTO destinations(name,city,country,continent,description,image,latitude,longitude) VALUES (?,'Madrid','España','Europa','','',0,0)", (f'Destino extra {i}',))
        db.execute('DELETE FROM favorites WHERE user_id=2 AND destination_id IN (19,20)')
        count=db.execute('SELECT COUNT(*) FROM favorites').fetchone()[0]
        for user_id in range(1,51):
            for destination_id in range(1,31):
                if user_id==2 and destination_id in (19,20):
                    continue
                result=db.execute('INSERT OR IGNORE INTO favorites(user_id,destination_id) VALUES (?,?)', (user_id,destination_id))
                count+=result.rowcount
                if count==999:
                    break
            if count==999:
                break
    assert maintenance_service.count_resource('favorites')==999
    if first_method=='post':
        first=client.post('/api/favorites',headers=user,json={'destination_id':20})
        assert first.status_code==201
    else:
        first=client.put('/api/destinations/20/favorite',headers=user)
        assert first.status_code==200
    assert maintenance_service.count_resource('favorites')==1000
    assert client.put('/api/destinations/20/favorite',headers=user).status_code==200
    assert maintenance_service.count_resource('favorites')==1000
    if first_method=='post':
        response=client.put('/api/destinations/19/favorite',headers=user)
    else:
        response=client.post('/api/favorites',headers=user,json={'destination_id':19})
    assert response.status_code==409 and 'no se conservó' in response.json()['detail']
    assert maintenance_service.count_resource('favorites')==110
