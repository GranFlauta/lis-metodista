# Despliegue staging: Render + Supabase

Este documento describe el despliegue de **staging**. No sustituye una prueba
clínica ni autoriza producción. El sistema sigue siendo responsable de validar
resultados, copias y accesos antes de declarar el entorno operativo.

## 1. Arquitectura

- **Supabase** aloja PostgreSQL (esquema `laboratorio`).
- **Render** ejecuta dos servicios definidos en `render.yaml`:
  - `lis-api-staging`: imagen Docker del backend, salud en `/api/health/ready`.
  - `lis-web-staging`: frontend estático compilado con Vite.
- El API no migra ni provisiona al arrancar. `scripts/release.sh` es el paso
  explícito de despliegue (`preDeployCommand`). El contenedor sólo ejecuta
  Uvicorn con un worker por defecto.

## 2. Supabase

1. Crear un proyecto de staging y guardar la contraseña del usuario
   administrador.
2. Usar la conexión **directa** o el pooler en modo sesión para la carga
   inicial y para `release.sh`; el pooler transaccional no admite todas las
   operaciones DDL.
3. Elegir dos identidades distintas:
   - administradora/migradora: `MIGRATION_DATABASE_URL`;
   - de ejecución: `DATABASE_URL`, siempre con usuario `lis_runtime`.
4. Las URLs deben incluir `?sslmode=require` (o configurar `DB_SSLMODE=require`).
   No versionar ninguna URL con contraseña.

La inicialización desde cero se hace una sola vez y exige confirmación exacta
del nombre de la base:

```sh
export DATABASE_URL='postgresql://postgres:CLAVE@HOST:5432/postgres?sslmode=require'
CONFIRMAR_INIT_CLOUD=postgres sh scripts/init_db_cloud.sh
```

El script aplica `db/init/001_schema.sql`, `db/init/002_seed_catalogo.sql` y
`alembic upgrade head` (el mismo procedimiento que la base aislada de test),
aborta si el esquema ya tiene tablas y rechaza destinos locales. Para repetir
la carga en un entorno desechable: `--recrear` (elimina el esquema
`laboratorio`).

Alembic importa la configuración de la aplicación y exige un `JWT_SECRET`
válido aunque la migración no lo use. Si no está definido, el script genera uno
efímero sólo para ese proceso; no se guarda. El `JWT_SECRET` real se configura
después en Render. También puede exportarlo antes de inicializar.

Después, el rol de ejecución se provisiona con `scripts/release.sh`:

```sh
export DATABASE_URL='postgresql+psycopg://lis_runtime:CLAVE_RUNTIME@HOST:5432/postgres?sslmode=require'
export MIGRATION_DATABASE_URL='postgresql+psycopg://postgres:CLAVE_ADMIN@HOST:5432/postgres?sslmode=require'
sh scripts/release.sh
```

`RELEASE_SKIP_PROVISION=1` sólo se usa si el proveedor ya gestiona el rol
`lis_runtime`; las migraciones nunca se omiten.

## 3. Variables de Render

| Variable | Servicio | Valor staging |
|---|---|---|
| `DATABASE_URL` | API | URL con `lis_runtime` y `sslmode=require` |
| `MIGRATION_DATABASE_URL` | API / release | URL administradora del mismo host y base |
| `JWT_SECRET` | API | generado por Render o `openssl rand -hex 32` |
| `MODO_PRODUCCION` | API | `true` |
| `COOKIE_SECURE` | API | `true` (obligatorio con producción) |
| `ENABLE_DOCS` | API | `false` |
| `FORWARDED_ALLOW_IPS` | API | `*` sólo porque Render es el único proxy |
| `TRUST_PROXY_HEADERS` | API | `true` |
| `TRUSTED_PROXY_HOPS` | API | `1` |
| `WEB_CONCURRENCY` | API | `1` (limitador en memoria) |
| `DB_SSLMODE` | API | `require` |
| `DB_SEARCH_PATH` | API | `laboratorio,public` |
| `CORS_ALLOWED_ORIGINS` | API | URL exacta del frontend, sin `/` final |
| `VITE_API_BASE_URL` | Web | URL exacta del API, sin `/` final |
| `NODE_VERSION` | Web | `20` |

`CORS_ALLOWED_ORIGINS` no admite `*`: si el frontend y el API comparten
dominio, puede quedar vacío. `VITE_API_BASE_URL` vacío conserva las llamadas
relativas on-premise.

## 4. Orden de despliegue

1. Inicializar la base con `init_db_cloud.sh` (una vez).
2. Crear/actualizar el Blueprint de Render con `render.yaml`.
3. Cargar secretos y URLs en Render (`sync: false`).
4. Verificar que `preDeployCommand` ejecutó `RELEASE_OK` antes del arranque.
5. Comprobar salud y disponibilidad:

```sh
STAGING_BASE_URL=https://lis-api-staging.onrender.com \
STAGING_WEB_URL=https://lis-web-staging.onrender.com \
STAGING_ORIGIN=https://lis-web-staging.onrender.com \
sh scripts/smoke_staging.sh
```

`STAGING_BASE_URL` apunta al API; el script no supone que el API sirva el
index. `STAGING_WEB_URL` es opcional y comprueba el frontend estático.

6. Revisar logs sin datos clínicos ni contraseñas.

## 5. Respaldos

`scripts/backup.sh` acepta una URL externa y no necesita variables `PG*`:

```sh
BACKUP_DATABASE_URL='postgresql://usuario:clave@HOST:5432/postgres?sslmode=require' \
BACKUP_DIR=/ruta/externa sh scripts/backup.sh
sh scripts/backup.sh --dry-run   # describe el plan sin conectar
```

La rotación usa `BACKUP_RETENTION_DAYS` (30 por defecto). Programar el respaldo
en un ejecutor externo y copiar el resultado fuera del proveedor. Un respaldo
en el mismo proyecto no protege contra borrado o compromiso de la cuenta.

## 6. Limitaciones conocidas

- El limitador de autenticación es por proceso; por eso staging usa un worker.
  Escalar horizontalmente exige un almacén compartido (fuera de esta fase).
- `TRUSTED_PROXY_HOPS` debe ser `1` con el proxy de Render. Añadir CDN/proxies
  exige ajustar el número y `FORWARDED_ALLOW_IPS`.
- El pooler transaccional de Supabase puede rechazar `search_path` u opciones
  de sesión; usar conexión directa/sesión para la API en staging.
- El frontend y el API en dominios distintos requieren CORS explícito y HTTPS.
- Este documento no declara el entorno listo: faltan pruebas con datos
  ficticios, revisión de copias y aceptación funcional.
