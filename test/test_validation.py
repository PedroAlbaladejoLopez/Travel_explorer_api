import pytest
from pydantic import ValidationError

from config import config_limits
import models


@pytest.mark.parametrize(('model','body','field','maximum'), [
    (models.Login,{'username':'user','password':'Password123'},'username',config_limits.MAX_USERNAME_LENGTH),
    (models.Login,{'username':'user','password':'Password123'},'password',config_limits.MAX_PASSWORD_LENGTH),
    (models.Register,{'username':'user','password':'Password123','email':'u@example.test'},'username',config_limits.MAX_USERNAME_LENGTH),
    (models.Register,{'username':'user','password':'Password123','email':'u@example.test'},'password',config_limits.MAX_PASSWORD_LENGTH),
    (models.Register,{'username':'user','password':'Password123','email':'u@example.test'},'email',config_limits.MAX_EMAIL_LENGTH),
    (models.PasswordChange,{'username':'user','old_password':'Password123','new_password':'Password456'},'username',config_limits.MAX_USERNAME_LENGTH),
    (models.PasswordChange,{'username':'user','old_password':'Password123','new_password':'Password456'},'old_password',config_limits.MAX_PASSWORD_LENGTH),
    (models.PasswordChange,{'username':'user','old_password':'Password123','new_password':'Password456'},'new_password',config_limits.MAX_PASSWORD_LENGTH),
    (models.Role,{'name':'ADMIN'},'name',config_limits.MAX_ROLE_NAME_LENGTH),
    (models.Destination,{'name':'Destino','city':'Madrid','country':'España','continent':'Europa','latitude':0,'longitude':0},'name',config_limits.MAX_DESTINATION_NAME_LENGTH),
    (models.Destination,{'name':'Destino','city':'Madrid','country':'España','continent':'Europa','latitude':0,'longitude':0},'city',config_limits.MAX_DESTINATION_CITY_LENGTH),
    (models.Destination,{'name':'Destino','city':'Madrid','country':'España','continent':'Europa','latitude':0,'longitude':0},'country',config_limits.MAX_DESTINATION_COUNTRY_LENGTH),
    (models.Destination,{'name':'Destino','city':'Madrid','country':'España','continent':'Europa','latitude':0,'longitude':0},'continent',config_limits.MAX_DESTINATION_CONTINENT_LENGTH),
    (models.Destination,{'name':'Destino','city':'Madrid','country':'España','continent':'Europa','latitude':0,'longitude':0},'description',config_limits.MAX_DESTINATION_DESCRIPTION_LENGTH),
    (models.Destination,{'name':'Destino','city':'Madrid','country':'España','continent':'Europa','latitude':0,'longitude':0},'image',config_limits.MAX_DESTINATION_IMAGE_LENGTH),
    (models.Activity,{'destination_id':1,'name':'Actividad','duration_minutes':60,'price':1},'name',config_limits.MAX_ACTIVITY_NAME_LENGTH),
    (models.Activity,{'destination_id':1,'name':'Actividad','duration_minutes':60,'price':1},'description',config_limits.MAX_ACTIVITY_DESCRIPTION_LENGTH),
    (models.Activity,{'destination_id':1,'name':'Actividad','duration_minutes':60,'price':1},'image',config_limits.MAX_ACTIVITY_IMAGE_LENGTH),
    (models.Trip,{'name':'Viaje'},'name',config_limits.MAX_TRIP_NAME_LENGTH),
    (models.Trip,{'name':'Viaje'},'description',config_limits.MAX_TRIP_DESCRIPTION_LENGTH),
    (models.Trip,{'name':'Viaje'},'start_date',config_limits.MAX_TRIP_START_DATE_LENGTH),
])
def test_text_field_maximum_lengths(model, body, field, maximum):
    """Acepta el máximo configurado y rechaza un carácter adicional."""
    assert getattr(model.model_validate(body | {field:'á'*maximum}),field)=='á'*maximum
    with pytest.raises(ValidationError):
        model.model_validate(body | {field:'á'*(maximum+1)})


def test_text_limit_api_response(auth, client):
    """Un campo demasiado largo devuelve 422 sin reiniciar los datos."""
    admin=auth(client,'admin','Admin123!')
    body={'name':'x'*(config_limits.MAX_DESTINATION_NAME_LENGTH+1),'city':'Madrid','country':'España','continent':'Europa','latitude':0,'longitude':0}
    assert client.post('/api/destinations',headers=admin,json=body).status_code==422
    assert client.get('/api/destinations',headers=admin).status_code==200
