# 🌍 Travel Explorer API

![Python](https://img.shields.io/badge/Python-3.10+-3776AB?logo=python&logoColor=white)
![FastAPI](https://img.shields.io/badge/FastAPI-0.115+-009688?logo=fastapi&logoColor=white)
![SQLite](https://img.shields.io/badge/SQLite-3-003B57?logo=sqlite&logoColor=white)
![JWT](https://img.shields.io/badge/JWT-HS256-000000)

API docente construida con **FastAPI**, **SQLite** y autenticación **JWT HS256**.

Incluye gestión de usuarios, roles, destinos, actividades, viajes, favoritos y estadísticas, junto con permisos diferenciados para `ADMIN` y `USER`.

> [!NOTE]
> Proyecto destinado a aprendizaje y desarrollo local. No está preparado para exposición pública sin añadir endurecimiento de seguridad.

## 📑 Contenido

- [Inicio rápido](#-inicio-rápido)
- [Cuentas de prueba](#-cuentas-de-prueba)
- [Datos iniciales](#-datos-iniciales)
- [API REST](#-api-rest)
- [Subida de imágenes](#-subida-de-imágenes)
- [Reinicio de la base de datos](#-reinicio-de-la-base-de-datos)
- [Integridad y configuración](#-integridad-y-configuración)
- [Pruebas](#-pruebas)
- [Diagramas](#-diagramas)

## 🚀 Inicio rápido

### Configuración de seguridad

Antes de arrancar la API, crea `config_security.py` dentro de la carpeta `config` del proyecto:

```python
JWT_SECRET = 'a36c2e7914d6b8f03a524ce691efc780a46e28b38d10f9975c6e4a0182c134bd'
JWT_ALGORITHM = 'HS256'
ACCESS_TOKEN_EXPIRE_SECONDS = 3600
```

La clave mostrada es solo un ejemplo público: **no la uses**. Genera una distinta y sustitúyela en tu archivo:

```powershell
py -c "import secrets; print(secrets.token_hex(32))"
```

En Linux o macOS utiliza `python3` en lugar de `py`. Conserva la clave de forma privada y estable para que los tokens sigan siendo válidos tras reiniciar. El archivo está excluido de Git.

### Windows — PowerShell

```powershell
py -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
.\.venv\Scripts\python.exe -m uvicorn main:app --reload --port 8000
```

### Linux y macOS

```bash
python3 -m venv .venv
.venv/bin/python -m pip install -r requirements.txt
.venv/bin/python -m uvicorn main:app --reload --port 8000
```

### Direcciones principales

| Recurso | URL |
|---|---|
| API | http://localhost:8000 |
| Swagger UI | http://localhost:8000/docs |
| OpenAPI JSON | http://localhost:8000/openapi.json |

## 👤 Cuentas de prueba

| Usuario | Contraseña | Rol |
|---|---|:---:|
| `admin` | `Admin123!` | 👑 ADMIN |
| `user` | `User123!` | 🔑 USER |
| `ana` | `User123!` | 🔑 USER |

> [!WARNING]
> Estas cuentas están pensadas exclusivamente para desarrollo local.

Ejemplo de inicio de sesión:

```http
POST /api/auth/login
Content-Type: application/json

{
  "username": "user",
  "password": "User123!"
}
```

Copia el `access_token` recibido y úsalo en Swagger con el botón **Authorize**. En React utiliza:

```http
Authorization: Bearer <access_token>
```

## 📦 Datos iniciales

| Dato | Cantidad |
|---|---:|
| Destinos | 20 |
| Actividades | 100 |
| Usuarios | 11 |
| Roles | 2 |
| Favoritos | Iniciales según semilla |
| Viaje de ejemplo | 1 |

Las imágenes de datos iniciales son SVG locales ilustrativos, no fotografías.

- Los precios y duraciones son ficticios.
- Las rutas de imagen son relativas al backend.
- Las imágenes públicas se consultan como `http://localhost:8000/images/<archivo>`.
- Eliminar `travel.sqlite3` de la carpeta `bbdd` con el servidor parado reinicia los datos al siguiente arranque, salvo que se configure otra ruta con `TRAVEL_DB`.
- Los borrados individuales son lógicos; el reinicio restaura los datos iniciales activos.

## 🔌 API REST

> [!NOTE]
> Todos los endpoints salvo raíz, login, registro, documentación e imágenes requieren JWT.
>
> **ADMIN:** gestión global del catálogo y usuarios.  
> **USER:** gestión de sus propios viajes y favoritos; lectura del catálogo y estadísticas.

### 🔐 Autenticación

| Método | Endpoint | Acceso | Descripción |
|:---:|---|:---:|---|
| `POST` | `/api/auth/login` | 🌐 Público | Inicia sesión y devuelve el `access_token`. |
| `POST` | `/api/auth/register` | 🌐 Público | Crea una cuenta con rol `USER`. |
| `POST` | `/api/auth/change-password` | 🔑 Autenticado | Cambia la contraseña y devuelve un nuevo token. |
| `GET` | `/api/auth/me` | 🔑 Autenticado | Devuelve el usuario identificado por el token. |

Para cambiar la contraseña, envía el token de la cuenta y sus credenciales actuales:

```http
POST /api/auth/change-password
Authorization: Bearer <access_token>
Content-Type: application/json

{
  "username": "user",
  "old_password": "User123!",
  "new_password": "NuevaClave123!"
}
```

La respuesta incluye `message`, `access_token` y `token_type`. Usa el nuevo `access_token` en las siguientes peticiones. La nueva contraseña debe tener entre 8 y 128 caracteres. Las credenciales incorrectas devuelven `401`; el token debe pertenecer al usuario indicado. Los tokens ya emitidos siguen siendo válidos hasta que caduquen. El reinicio de la base restaura las contraseñas iniciales.

### 🗂️ Roles y usuarios

| Método | Endpoint | Acceso | Descripción |
|:---:|---|:---:|---|
| `GET` | `/api/roles` | 👑 ADMIN | Lista los roles. |
| `GET` | `/api/roles/{id}` | 👑 ADMIN | Obtiene un rol por ID. |
| `POST` | `/api/roles` | 👑 ADMIN | Reservado: los roles fijos generan `409`. |
| `PUT` | `/api/roles/{id}` | 👑 ADMIN | Solo permite conservar el nombre fijo. |
| `DELETE` | `/api/roles/{id}` | 👑 ADMIN | Reservado: devuelve `409`. |
| `GET` | `/api/users` | 👑 ADMIN | Lista todos los usuarios. |
| `GET` | `/api/users/{id}` | 👑 ADMIN | Obtiene un usuario por ID. |
| `POST` | `/api/users` | 👑 ADMIN | Crea una cuenta con un rol. |
| `PUT` | `/api/users/{id}` | 👑 ADMIN | Actualiza una cuenta. |
| `DELETE` | `/api/users/{id}` | 👑 ADMIN | Elimina una cuenta; no permite eliminarse a sí mismo. |

### 🌍 Destinos

| Método | Endpoint | Acceso | Descripción |
|:---:|---|:---:|---|
| `GET` | `/api/destinations` | 🔑 Autenticado | Lista destinos no borrados ordenados por `id ASC`. Admite `name`, `city`, `country` y `continent`. |
| `GET` | `/api/destinations/{id}` | 🔑 Autenticado | Obtiene un destino, su estado `isBorrado` y sus actividades disponibles. |
| `POST` | `/api/destinations` | 👑 ADMIN | Crea un destino. |
| `PUT` | `/api/destinations/{id}` | 👑 ADMIN | Actualiza un destino o lo reactiva con `isBorrado: false`. |
| `DELETE` | `/api/destinations/{id}` | 👑 ADMIN | Marca el destino como borrado, conservando sus relaciones e imagen. |
| `GET` | `/api/destinations/{id}/activities` | 🔑 Autenticado | Lista solo las actividades disponibles del destino. |

`city` es obligatorio al crear o actualizar un destino y admite entre 1 y 100 caracteres. Las respuestas de destinos, favoritos y el ranking incluyen la ciudad. Al actualizar una base existente, se reconocen los destinos originales; en los demás, `city` queda vacío hasta que un administrador lo actualice.

### 🎯 Actividades

| Método | Endpoint | Acceso | Descripción |
|:---:|---|:---:|---|
| `GET` | `/api/activities` | 🔑 Autenticado | Lista actividades no borradas. Admite `destination_id`. |
| `GET` | `/api/activities/{id}` | 🔑 Autenticado | Obtiene una actividad y su estado `isBorrado`. |
| `POST` | `/api/activities` | 👑 ADMIN | Crea una actividad. |
| `PUT` | `/api/activities/{id}` | 👑 ADMIN | Actualiza una actividad o la reactiva con `isBorrado: false`. |
| `DELETE` | `/api/activities/{id}` | 👑 ADMIN | Marca `isBorrado: true`; no elimina físicamente el registro. |

> [!TIP]
> Los destinos y actividades borrados siguen visibles dentro de los viajes existentes, con `isBorrado: true`, y conservan sus imágenes. No aparecen en sus listados generales.

### 🧳 Viajes

| Método | Endpoint | Acceso | Descripción |
|:---:|---|:---:|---|
| `GET` | `/api/trips` | 🔑 Autenticado | USER ve sus viajes; ADMIN puede ver todos. |
| `POST` | `/api/trips` | 🔑 Autenticado | Crea un viaje para el usuario autenticado. |
| `GET` | `/api/trips/{id}` | Propietario / 👑 ADMIN | Obtiene el viaje con destinos, actividades y totales. |
| `PUT` | `/api/trips/{id}` | Propietario / 👑 ADMIN | Actualiza un viaje. |
| `DELETE` | `/api/trips/{id}` | Propietario / 👑 ADMIN | Elimina el viaje y sus selecciones. |
| `GET` | `/api/trips/{id}/summary` | Propietario / 👑 ADMIN | Resumen de actividades, minutos, días y coste. |

### 📍 Destinos dentro de un viaje

| Método | Endpoint | Acceso | Descripción |
|:---:|---|:---:|---|
| `GET` | `/api/trips/{id}/destinations` | Propietario / 👑 ADMIN | Lista los destinos seleccionados. |
| `POST` | `/api/trips/{id}/destinations` | Propietario / 👑 ADMIN | Añade un destino usando `destination_id`. |
| `GET` | `/api/trips/{id}/destinations/{tdId}` | Propietario / 👑 ADMIN | Obtiene una selección de destino. |
| `PUT` | `/api/trips/{id}/destinations/{tdId}` | Propietario / 👑 ADMIN | Actualiza una selección de destino. |
| `DELETE` | `/api/trips/{id}/destinations/{tdId}` | Propietario / 👑 ADMIN | Elimina una selección de destino. |

### 🗺️ Actividades dentro de un destino del viaje

| Método | Endpoint | Acceso | Descripción |
|:---:|---|:---:|---|
| `GET` | `/api/trips/{id}/destinations/{tdId}/activities` | Propietario / 👑 ADMIN | Lista las actividades seleccionadas. |
| `POST` | `/api/trips/{id}/destinations/{tdId}/activities` | Propietario / 👑 ADMIN | Selecciona una actividad disponible del mismo destino. |
| `GET` | `/api/trips/{id}/destinations/{tdId}/activities/{taId}` | Propietario / 👑 ADMIN | Obtiene una selección de actividad. |
| `PUT` | `/api/trips/{id}/destinations/{tdId}/activities/{taId}` | Propietario / 👑 ADMIN | Cambia la actividad seleccionada o sus participantes. |
| `PATCH` | `/api/trips/{id}/destinations/{tdId}/activities/{taId}/participants` | Propietario / 👑 ADMIN | Aumenta o disminuye los participantes en uno. |
| `DELETE` | `/api/trips/{id}/destinations/{tdId}/activities/{taId}` | Propietario / 👑 ADMIN | Elimina una actividad de la selección. |

Cada selección admite `participants`, un entero mayor o igual que 1 (por defecto, 1). Las respuestas incluyen `total_price`, calculado como el precio unitario actual de la actividad por el número de participantes. Los totales del destino y del viaje suman estos importes. Las selecciones existentes se migran automáticamente con un participante.

Para modificar los participantes sin enviar un cuerpo, utiliza `PATCH` con el parámetro obligatorio `accion=aumentar` o `accion=disminuir`. Al disminuir desde 1, se mantiene en 1. La respuesta devuelve la selección actualizada con su `total_price`.

```http
PATCH /api/trips/{id}/destinations/{tdId}/activities/{taId}/participants?accion=aumentar
```

### ⭐ Favoritos y estadísticas

| Método | Endpoint | Acceso | Descripción |
|:---:|---|:---:|---|
| `GET` | `/api/favorites` | 🔑 Autenticado | USER obtiene sus favoritos; ADMIN puede consultar todos. |
| `POST` | `/api/favorites` | 🔑 Autenticado | Crea un favorito para el usuario autenticado. |
| `GET` | `/api/favorites/{id}` | Propietario / 👑 ADMIN | Obtiene un favorito por ID. |
| `PUT` | `/api/favorites/{id}` | Propietario / 👑 ADMIN | Actualiza un favorito. |
| `DELETE` | `/api/favorites/{id}` | Propietario / 👑 ADMIN | Elimina un favorito. |
| `PUT` | `/api/destinations/{id}/favorite` | 🔑 Autenticado | Marca un destino como favorito de forma idempotente. |
| `DELETE` | `/api/destinations/{id}/favorite` | 🔑 Autenticado | Desmarca un destino como favorito de forma idempotente. |
| `GET` | `/api/statistics/top-destinations` | 🔑 Autenticado | Devuelve hasta diez destinos por número de favoritos. |

### 🖼️ Imágenes y administración

| Método | Endpoint | Acceso | Descripción |
|:---:|---|:---:|---|
| `POST` | `/api/images/upload` | 👑 ADMIN | Sube una imagen como `multipart/form-data` y devuelve su URL pública. |
| `POST` | `/api/uploads/image` | 👑 ADMIN | Alias compatible del endpoint de subida. |
| `POST` | `/api/database/reset` | 👑 ADMIN | Recrea la base con los datos iniciales y elimina las imágenes no iniciales. |

### 🧭 Ejemplo de flujo de viaje

```http
POST /api/trips
{"name":"Italia","hours_per_day":8}

POST /api/trips/{tripId}/destinations
{"destination_id":1,"visit_order":1,"extra_minutes":60}

POST /api/trips/{tripId}/destinations/{tdId}/activities
{"activity_id":1,"participants":2}

GET /api/trips/{tripId}/summary
```

> [!IMPORTANT]
> `tdId` es el ID de la selección de destino dentro del viaje y `taId` es el ID de la selección de actividad. No son necesariamente los IDs del catálogo.

## 🖼️ Subida de imágenes

Solo `ADMIN` puede subir imágenes.

```http
POST /api/images/upload
Authorization: Bearer <token>
Content-Type: multipart/form-data
```

En Postman:

1. Selecciona **Body**.
2. Elige **form-data**.
3. Agrega la clave `file`.
4. Cambia el tipo de `Text` a `File`.
5. Selecciona la imagen.

| Restricción | Valor |
|---|---|
| Tamaño máximo | 10 MB |
| Tipos admitidos | PNG, JPEG, WebP, GIF y SVG |

Respuesta:

```json
{
  "url": "/images/<nombre-unico>.png",
  "filename": "<nombre-unico>.png"
}
```

Usa `url` en el campo `image` de `POST /api/destinations`:

```json
{
  "name": "Destino test",
  "city": "Madrid",
  "country": "España",
  "continent": "Europa",
  "description": "Descripción del destino",
  "image": "/images/nombre-unico.png",
  "latitude": 40.4168,
  "longitude": -3.7038
}
```

## ♻️ Reinicio de la base de datos

Solo `ADMIN` puede ejecutar:

```http
POST /api/database/reset
Authorization: Bearer <token-admin>
```

El endpoint elimina el archivo SQLite configurado mediante `TRAVEL_DB` o, por defecto, `travel.sqlite3` dentro de `bbdd`, y vuelve a crear las tablas y los datos iniciales activos desde `seed.py` en esa misma carpeta. Esto restaura los usuarios iniciales y sus contraseñas originales y elimina los usuarios añadidos. También elimina de `images` las imágenes que no están referenciadas por los datos iniciales, incluidas las subidas mediante la API. Conserva los demás archivos.

La API también ejecuta el reinicio automáticamente a las **10:00 y 22:00, hora de Madrid**, y al superar cualquiera de los límites de `config_limits.py` en la carpeta `config`: 200 archivos en `images` (incluidos subdirectorios), 50 destinos, 150 actividades, 50 viajes, 100 destinos de viaje, 200 actividades de viaje, 50 usuarios, 1000 favoritos o 2 roles. Los roles son fijos y no pueden crearse desde la API. Los registros borrados lógicamente cuentan para el límite. La creación que supera el límite responde `409`: el recurso creado se elimina durante el reinicio.

El mismo archivo configura las longitudes máximas de los campos de texto. Superarlas produce una respuesta `422` sin reiniciar la base; los cambios en estos límites requieren reiniciar la API. Estos límites se aplican tras recibir la petición y no sustituyen un límite de tamaño del cuerpo en el servidor o proxy.

Al arrancar se comprueban los límites y, si la API estuvo apagada durante un horario programado, se reinicia una vez. En el primer arranque sin historial se establece el horario actual como punto de partida. El historial se guarda junto a la base como `<base>.reset-schedule`; consérvalo en almacenamiento persistente y exclúyelo de Git. Los archivos que no son imágenes se conservan incluso si mantienen superado el límite de archivos; en ese caso se registra un error y deben retirarse manualmente.

Esta programación requiere **una única instancia y un único proceso** que tenga acceso exclusivo a la base y a `images`. Las peticiones se procesan de forma secuencial para evitar que coincidan con un reinicio; si hay una petición en curso al llegar la hora, el reinicio espera a que termine.

> [!CAUTION]
> Esta operación elimina todos los viajes, usuarios añadidos, favoritos, destinos e imágenes no iniciales.

## 🔒 Integridad y configuración

| Configuración | Comportamiento |
|---|---|
| `config_security.py` | Archivo local obligatorio dentro de `config` que configura `JWT_SECRET`, el algoritmo JWT y la duración del token en segundos (3600 por defecto). No debe subirse a Git. |
| `TRAVEL_DB` | Permite seleccionar otro fichero SQLite. |
| `CORS_ORIGINS` | Lista de orígenes separados por comas. |
| Integridad referencial | El borrado lógico conserva los destinos y actividades utilizados por viajes. |

> [!IMPORTANT]
> Los destinos y actividades pueden eliminarse con borrado lógico mediante `isBorrado`. Las selecciones existentes siguen conservadas en los viajes.

No se permite:

- Seleccionar una actividad de otro destino.
- Crear favoritos duplicados.
- Acceder a viajes ajenos como `USER`.
- Eliminar el propio usuario `ADMIN`.
- Cambiar el rol fijo del propio usuario `ADMIN`.
- Eliminar físicamente una actividad utilizada por un viaje.

Los roles se consultan en la base de datos en cada petición.

> [!WARNING]
> No se recomienda exponer este entorno docente a Internet sin HTTPS, secretos seguros, protección de cuentas, limitación de intentos, auditoría y revisión de concurrencia.

## 🧪 Pruebas

Ejecuta la suite desde el entorno virtual:

```powershell
.\.venv\Scripts\python.exe -m pytest -q test
```

Las pruebas, organizadas por funcionalidad en `test`, cubren:

- Catálogo y permisos.
- Viajes y destinos anidados.
- Actividades y borrado lógico.
- Favoritos y estadísticas.
- Administración y reinicio.
- Subida de imágenes.

> [!NOTE]
> No es una auditoría de seguridad ni garantiza una cobertura exhaustiva.

## 🧩 Diagramas

El archivo `plantuml.jar` se encuentra en la carpeta `diagrams`.

### 🗃️ Modelo de dominio

<details open>
<summary>Ver diagrama de clases del dominio</summary>

![Modelo de dominio](diagrams/Travel%20Explorer%20-%20Modelo%20de%20dominio.svg)

Código fuente: [`travel-explorer-domain.puml`](diagrams/travel-explorer-domain.puml)

</details>

### 👥 Casos de uso

<details open>
<summary>Ver diagrama de casos de uso</summary>

![Casos de uso](diagrams/Travel%20Explorer%20-%20Casos%20de%20uso.svg)

Código fuente: [`travel-explorer-use-cases.puml`](diagrams/travel-explorer-use-cases.puml)

</details>
