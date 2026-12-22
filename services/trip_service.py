from fastapi import HTTPException
from config.config import rows
from repositories.destination_repository import get_destination, get_active_destination
from repositories.activity_repository import get_active_activity, activity_public
from repositories.trip_repository import (
    get_trip, list_trips, insert_trip, update_trip, delete_trip,
    list_trip_destinations, get_trip_destination, insert_trip_destination,
    update_trip_destination, get_trip_destination_row, delete_trip_destination,
    list_trip_activities, get_trip_activity, insert_trip_activity,
    update_trip_activity, change_trip_activity_participants, get_trip_activity_row, delete_trip_activity,
)
from services.auth_service import owner
from services.maintenance_service import check_limit


def check_trip(trip_id, user):
    """Carga un viaje y verifica que el usuario pueda acceder a él."""
    trip = get_trip(trip_id)
    owner(user, trip['user_id'])
    return trip


def check_td(trip_id, destination_selection_id, user):
    """Verifica el acceso al viaje y resuelve una selección de destino."""
    check_trip(trip_id, user)
    return get_trip_destination(trip_id, destination_selection_id)


def check_ta(trip_id, destination_selection_id, activity_selection_id, user):
    """Valida la propiedad del viaje y obtiene una selección de actividad."""
    check_td(trip_id, destination_selection_id, user)
    return get_trip_activity(destination_selection_id, activity_selection_id)


def trip_activity_public(selection):
    """Combina la selección con los datos públicos de su actividad."""
    activity = activity_public(get_activity_from_repository(selection['activity_id']))
    return with_activity_total(selection | {key: value for key, value in activity.items() if key != 'id'})


def with_activity_total(activity):
    """Calcula el coste de la actividad seleccionada para sus participantes."""
    return activity | {'total_price': round(activity['price'] * activity['participants'], 2)}


def get_activity_from_repository(activity_id):
    """Obtiene una actividad del catálogo por su ID."""
    from repositories.activity_repository import get_activity
    return get_activity(activity_id)


def summary(trip_id, user):
    """Calcula actividades, minutos, días y coste del itinerario."""
    trip = check_trip(trip_id, user)
    destination_selections = list_trip_destinations(trip_id)
    for selection in destination_selections:
        selection['destination'] = get_destination(selection['destination_id'])
        selection['activities'] = [
            with_activity_total(activity_public(activity)) for activity in rows(
                'SELECT ta.id selection_id,ta.participants,a.* FROM trip_activities ta JOIN activities a ON a.id=ta.activity_id WHERE ta.trip_destination_id=?',
                (selection['id'],)
            )
        ]
        selection['total_minutes'] = selection['extra_minutes'] + sum(activity['duration_minutes'] for activity in selection['activities'])
        selection['estimated_days'] = max(1, (selection['total_minutes'] + trip['hours_per_day'] * 60 - 1) // (trip['hours_per_day'] * 60))
        selection['total_price'] = round(sum(activity['total_price'] for activity in selection['activities']), 2)
    return trip | {
        'destinations': destination_selections,
        'total_minutes': sum(selection['total_minutes'] for selection in destination_selections),
        'estimated_days': sum(selection['estimated_days'] for selection in destination_selections),
        'total_price': round(sum(selection['total_price'] for selection in destination_selections), 2),
    }


def list_all(user):
    """Lista los viajes propios o todos los viajes para ADMIN."""
    return list_trips(user['id'], user['role_name'])


def create(body, user):
    """Crea un viaje propiedad del usuario autenticado."""
    trip = insert_trip(body.model_dump() | {'user_id': user['id']})
    check_limit('trips')
    return trip


def get(trip_id, user):
    """Devuelve el detalle calculado del viaje autorizado."""
    return summary(trip_id, user)


def update(trip_id, body, user):
    """Actualiza los datos principales de un viaje autorizado."""
    check_trip(trip_id, user)
    return update_trip(trip_id, body.model_dump())


def delete(trip_id, user):
    """Elimina un viaje autorizado junto con sus selecciones."""
    check_trip(trip_id, user)
    return delete_trip(trip_id)


def destination_list(trip_id, user):
    """Lista destinos y cálculos asociados al viaje."""
    return summary(trip_id, user)['destinations']


def destination_create(trip_id, body, user):
    """Añade al viaje un destino del catálogo."""
    check_trip(trip_id, user)
    get_active_destination(body.destination_id)
    destination = insert_trip_destination(body.model_dump() | {'trip_id': trip_id})
    check_limit('trip_destinations')
    return destination


def destination_get(trip_id, destination_selection_id, user):
    """Obtiene una selección de destino con sus actividades y totales."""
    check_td(trip_id, destination_selection_id, user)
    return next(destination for destination in summary(trip_id, user)['destinations'] if destination['id'] == destination_selection_id)


def destination_update(trip_id, destination_selection_id, body, user):
    """Actualiza una selección si no invalida actividades asociadas."""
    old = check_td(trip_id, destination_selection_id, user)
    if old['destination_id'] != body.destination_id and rows('SELECT id FROM trip_activities WHERE trip_destination_id=?', (destination_selection_id,)):
        raise HTTPException(409, 'Elimina primero las actividades seleccionadas')
    if old['destination_id'] != body.destination_id:
        get_active_destination(body.destination_id)
    return update_trip_destination(destination_selection_id, body.model_dump())


def destination_delete(trip_id, destination_selection_id, user):
    """Elimina un destino seleccionado después de validar el acceso."""
    check_td(trip_id, destination_selection_id, user)
    return delete_trip_destination(destination_selection_id)


def valid_activity(trip_destination, activity_id):
    """Exige que la actividad esté activa y pertenezca al destino elegido."""
    get_active_destination(trip_destination['destination_id'])
    activity = get_active_activity(activity_id)
    if activity['destination_id'] != trip_destination['destination_id']:
        raise HTTPException(422, 'La actividad no pertenece al destino')


def activity_list(trip_id, destination_selection_id, user):
    """Lista actividades seleccionadas con sus datos de catálogo."""
    check_td(trip_id, destination_selection_id, user)
    return [trip_activity_public(selection) for selection in list_trip_activities(destination_selection_id)]


def activity_create(trip_id, destination_selection_id, body, user):
    """Añade una actividad válida al destino del itinerario."""
    trip_destination = check_td(trip_id, destination_selection_id, user)
    valid_activity(trip_destination, body.activity_id)
    activity = insert_trip_activity(body.model_dump() | {'trip_destination_id': destination_selection_id})
    check_limit('trip_activities')
    return trip_activity_public(activity)


def activity_get(trip_id, destination_selection_id, activity_selection_id, user):
    """Obtiene una selección de actividad con datos públicos del catálogo."""
    return trip_activity_public(check_ta(trip_id, destination_selection_id, activity_selection_id, user))


def activity_update(trip_id, destination_selection_id, activity_selection_id, body, user):
    """Sustituye la actividad de una selección después de validarla."""
    check_ta(trip_id, destination_selection_id, activity_selection_id, user)
    valid_activity(check_td(trip_id, destination_selection_id, user), body.activity_id)
    return trip_activity_public(update_trip_activity(activity_selection_id, body.model_dump()))


def activity_change_participants(trip_id, destination_selection_id, activity_selection_id, action, user):
    """Ajusta los participantes de una actividad seleccionada y autorizada."""
    check_ta(trip_id, destination_selection_id, activity_selection_id, user)
    change = {'aumentar': 1, 'disminuir': -1}[action]
    selection = change_trip_activity_participants(destination_selection_id, activity_selection_id, change)
    return trip_activity_public(selection)


def activity_delete(trip_id, destination_selection_id, activity_selection_id, user):
    """Quita una actividad de la selección del itinerario."""
    check_ta(trip_id, destination_selection_id, activity_selection_id, user)
    return delete_trip_activity(activity_selection_id)
