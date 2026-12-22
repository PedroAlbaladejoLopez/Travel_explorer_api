import secrets
import subprocess
import sys
import time
from types import SimpleNamespace

import jwt

from config import config, config_security
from repositories import user_repository
from services import auth_service


def test_change_password(auth, client, monkeypatch):
    """Verifica credenciales, reglas y acceso tras el cambio de contraseña."""
    now=int(time.time())
    monkeypatch.setattr(auth_service,'time',SimpleNamespace(time=lambda: now))
    username='cambioclave'
    old_password='ClaveAnterior123'
    new_password='ClaveNueva123'
    created=client.post('/api/auth/register',json={'username':username,'email':'cambioclave@example.test','password':old_password})
    assert created.status_code==201
    headers=auth(client,username,old_password)
    body={'username':username,'old_password':old_password,'new_password':new_password}
    old_hash=user_repository.find_user_by_username(username)[0]['password_hash']
    assert client.post('/api/auth/change-password',json=body).status_code==401
    assert client.post('/api/auth/change-password',headers=headers,json=body | {'old_password':'incorrecta'}).status_code==401
    assert client.post('/api/auth/change-password',headers=headers,json=body | {'username':'admin'}).status_code==401
    assert client.post('/api/auth/change-password',headers=auth(client,'admin','Admin123!'),json=body).status_code==401
    for invalid in ('corta','x'*129):
        assert client.post('/api/auth/change-password',headers=headers,json=body | {'new_password':invalid}).status_code==422
    assert client.post('/api/auth/login',json={'username':username,'password':old_password}).status_code==200
    response=client.post('/api/auth/change-password',headers=headers,json=body)
    assert response.status_code==200
    result=response.json()
    assert result['message']=='Contraseña actualizada'
    assert result['token_type']=='bearer'
    assert result['access_token']!=headers['Authorization'].removeprefix('Bearer ')
    new_headers={'Authorization':'Bearer '+result['access_token']}
    assert client.get('/api/auth/me',headers=new_headers).json()['username']==username
    assert client.post('/api/auth/login',json={'username':username,'password':old_password}).status_code==401
    assert client.post('/api/auth/login',json={'username':username,'password':new_password}).status_code==200
    assert client.get('/api/auth/me',headers=headers).status_code==200
    assert not user_repository.update_password(created.json()['id'],old_hash,config.password_hash('OtraClave123'))
    assert client.post('/api/auth/login',json={'username':username,'password':new_password}).status_code==200


def test_token_duration_configuration(client, monkeypatch):
    """La configuración se aplica al token emitido y validado."""
    now=int(time.time())
    monkeypatch.setattr(auth_service,'time',SimpleNamespace(time=lambda: now))
    monkeypatch.setattr(config_security,'ACCESS_TOKEN_EXPIRE_SECONDS',120)
    monkeypatch.setattr(config_security,'JWT_ALGORITHM','HS384')
    monkeypatch.setattr(config_security,'JWT_SECRET',secrets.token_hex(32))
    login=client.post('/api/auth/login',json={'username':'user','password':'User123!'})
    assert login.status_code==200
    token=login.json()['access_token']
    assert jwt.get_unverified_header(token)['alg']==config_security.JWT_ALGORITHM
    payload=jwt.decode(token,config_security.JWT_SECRET,algorithms=[config_security.JWT_ALGORITHM])
    assert payload['exp']==now+120
    assert client.get('/api/auth/me',headers={'Authorization':'Bearer '+token}).status_code==200


def test_token_secret_is_stable_across_processes():
    """Un token puede verificarse en otro proceso con la configuración local."""
    token=auth_service.create_access_token(2)
    code=(
        "import sys, jwt; from config import config_security; "
        "payload=jwt.decode(sys.stdin.read(), config_security.JWT_SECRET, "
        "algorithms=[config_security.JWT_ALGORITHM]); "
        "print(payload['sub'])"
    )
    result=subprocess.run([sys.executable,'-c',code],input=token,text=True,capture_output=True,check=True)
    assert result.stdout.strip()=='2'
