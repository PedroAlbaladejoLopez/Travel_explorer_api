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
- Eliminar `travel.sqlite3` con el servidor parado reinicia los datos al siguiente arranque.
- Una vez borrados, los registros no semillados no se vuelven a crear automáticamente.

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
| `GET` | `/api/auth/me` | 🔑 Autenticado | Devuelve el usuario identificado por el token. |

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
| `GET` | `/api/destinations` | 🔑 Autenticado | Lista destinos ordenados por `id ASC`. Admite `name`, `country` y `continent`. |
| `GET` | `/api/destinations/{id}` | 🔑 Autenticado | Obtiene un destino y sus actividades disponibles. |
| `POST` | `/api/destinations` | 👑 ADMIN | Crea un destino. |
| `PUT` | `/api/destinations/{id}` | 👑 ADMIN | Actualiza un destino. |
| `DELETE` | `/api/destinations/{id}` | 👑 ADMIN | Elimina un destino si no está utilizado por un viaje. |
| `GET` | `/api/destinations/{id}/activities` | 🔑 Autenticado | Lista solo las actividades disponibles del destino. |

### 🎯 Actividades

| Método | Endpoint | Acceso | Descripción |
|:---:|---|:---:|---|
| `GET` | `/api/activities` | 🔑 Autenticado | Lista todas las actividades, disponibles y borradas. Admite `destination_id`. |
| `GET` | `/api/activities/{id}` | 🔑 Autenticado | Obtiene una actividad y su estado `isBorrado`. |
| `POST` | `/api/activities` | 👑 ADMIN | Crea una actividad. |
| `PUT` | `/api/activities/{id}` | 👑 ADMIN | Actualiza una actividad o la reactiva con `isBorrado: false`. |
| `DELETE` | `/api/activities/{id}` | 👑 ADMIN | Marca `isBorrado: true`; no elimina físicamente el registro. |

> [!TIP]
> Las actividades borradas siguen visibles en las consultas generales y dentro de los viajes existentes. No aparecen en el catálogo de actividades disponibles de un destino.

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
| `POST` | `/api/database/reset` | 👑 ADMIN | Elimina y recrea la base SQLite con los datos iniciales. |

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

El endpoint elimina el archivo SQLite configurado mediante `TRAVEL_DB` o `travel.sqlite3` y vuelve a crear las tablas y los datos iniciales.

> [!CAUTION]
> Esta operación elimina todos los viajes, usuarios añadidos, favoritos y destinos creados durante la sesión. No elimina los archivos almacenados en la carpeta `images`.

## 🔒 Integridad y configuración

| Configuración | Comportamiento |
|---|---|
| `JWT_SECRET` | Debe configurarse en producción para conservar sesiones tras reiniciar. Si falta, se genera una clave aleatoria por proceso. |
| `TRAVEL_DB` | Permite seleccionar otro fichero SQLite. |
| `CORS_ORIGINS` | Lista de orígenes separados por comas. |
| Integridad referencial | Los destinos y actividades utilizados por viajes no se eliminan físicamente. |

> [!IMPORTANT]
> Las actividades pueden eliminarse con borrado lógico mediante `isBorrado`. Las selecciones existentes siguen conservadas en los viajes.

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
.\.venv\Scripts\python.exe -m pytest -q
```

Las cuatro pruebas de integración cubren:

- Catálogo y permisos.
- Viajes y destinos anidados.
- Actividades y borrado lógico.
- Favoritos y estadísticas.
- Administración y reinicio.
- Subida de imágenes.

> [!NOTE]
> No es una auditoría de seguridad ni garantiza una cobertura exhaustiva.

## 🧩 Diagramas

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
