# LIS — Sistema de Información de Laboratorio Clínico

Servidor local (on-premise): **PostgreSQL 16 + FastAPI + React/Vite + Caddy (HTTPS)** con Podman / Docker Compose.
Para retomar trabajo, lee primero **[docs/CONTEXTO_PROYECTO.md](docs/CONTEXTO_PROYECTO.md)**, luego [AGENTS.md](AGENTS.md) y [docs/DECISIONES.md](docs/DECISIONES.md). Antes de cambios frontend, consulta [docs/UX_GUIDE.md](docs/UX_GUIDE.md).

## Estado

El proyecto ya incluye autenticación y roles, pacientes, órdenes, captura y cálculo clínico, catálogo versionado, informes oficiales y vista previa PDF, perfiles, curva de tolerancia, coproparasitología y estadísticas. Los documentos de fases conservan el historial; **no uses sus etiquetas de fase como estado actual**.

Último estado reportado el 24/11/2026: la base activa estaba en Alembic `0019`; `0020_inmunoserologia_chagas_asto.py` está creada y pendiente de autorización/aplicación. Verifica la base antes de ejecutar migraciones. El mapa de módulos y cambios pendientes está en [docs/CONTEXTO_PROYECTO.md](docs/CONTEXTO_PROYECTO.md).

## Estructura del Proyecto

```
db/init/001_schema.sql          Esquema (tablas, índices, triggers de inmutabilidad, folios)
db/init/002_seed_catalogo.sql   GENERADO desde definitions.py — no editar a mano
backend/alembic/                Migraciones Alembic (0001_baseline.py = línea base)
backend/app/api/                Endpoints: auth, usuarios, pacientes, ordenes, catalogo, resultados
backend/app/services/           evaluacion_service.py (cálculo, banderas, reglas, completitud)
backend/app/calculation/        Motor de fórmulas (sin eval, Decimal)
backend/app/catalog/            definitions.py = fuente única del catálogo
backend/app/reports/            Presentación, plantilla HTML Jinja, generación de vista previa/PDF y assets
backend/app/core/               clock.py (reloj determinista), errors.py, security.py, config.py
backend/app/cli.py              CLI para crear administrador inicial
backend/tests/                  Pruebas unitarias e integración (esta última requiere PostgreSQL _test)
frontend/src/api/               Cliente HTTP con Bearer en memoria y reintento de refresh
frontend/src/features/          auth, admin, home, pacientes, ordenes, informes, catalogo, estadisticas
backend/app/reports/templates/informe.html  Plantilla real compartida por vista previa y PDF oficial
frontend/index.html             Carcasa de Vite; monta la aplicación React
scripts/                        crear_bd_test.sh, backup.sh, restaurar.sh, generar_seed_sql.py
docs/                           DECISIONES, SUPUESTOS, UX_GUIDE, CONTEXTO_PROYECTO
docs/historial/                 Prompts, evaluaciones y evidencias de fases cerradas
docker-compose.yml  .env.example
```

## Puesta en marcha local con Docker (Linux y Windows)

El Compose local ejecuta PostgreSQL, FastAPI y el frontend compilado servido
por Caddy. No necesitas instalar Python, Node.js ni PostgreSQL en el equipo.
Esta configuración es para desarrollo/práctica con datos ficticios; no es el
staging de Render/Supabase ni una certificación de seguridad para datos reales.

### 0. Requisitos y clonado

Necesitas Git y Docker Compose v2.

- **Linux:** Docker Engine con el complemento Compose y Git instalados.
- **Windows 11:** Docker Desktop iniciado (con WSL 2 habilitado) y Git for
  Windows para clonar desde PowerShell. VS Code es opcional para editar. Si no
  instalas Git, descarga el ZIP del repositorio desde GitHub; para hacer `push`
  luego sí necesitarás Git.

En Linux o PowerShell, sustituye la URL por la URL HTTPS o SSH de tu repositorio:

```text
git clone <URL_DEL_REPOSITORIO>
cd lis-metodista
```

En VS Code, abre la carpeta clonada (`code .` o **Archivo → Abrir carpeta**).
Los siguientes comandos se ejecutan desde la raíz, donde están
`docker-compose.yml` y `.env.example`.

### 1. Crear los archivos locales de entorno

Linux:

```bash
cp -n .env.example .env
cp -n .env.runtime.example .env.runtime
```

Windows PowerShell (si no existen todavía):

```powershell
if (!(Test-Path .env)) { Copy-Item .env.example .env }
if (!(Test-Path .env.runtime)) { Copy-Item .env.runtime.example .env.runtime }
```

Abre `.env` y `.env.runtime` en VS Code. No crees ni edites `backend/.env` para
este flujo Compose. Cambia los valores de ejemplo por valores aleatorios y
distintos: `POSTGRES_PASSWORD`, el secreto `JWT_SECRET` y la clave de
`lis_runtime` que aparece dentro de `DATABASE_URL`. Mantén el mismo nombre de
base en `POSTGRES_DB` y al final de `DATABASE_URL`, y deja el host de esa URL
como `db`.

Genera cada secreto por separado. En Linux puedes usar `openssl rand -hex 32`.
En PowerShell puedes generar un valor hexadecimal aleatorio así; ejecuta el
bloque por separado para cada secreto:

```powershell
$bytes = New-Object byte[] 32
$rng = [System.Security.Cryptography.RandomNumberGenerator]::Create()
$rng.GetBytes($bytes)
-join ($bytes | ForEach-Object { $_.ToString("x2") })
$rng.Dispose()
```

Pega cada resultado en su variable correspondiente, no lo publiques ni lo
compartas. `POSTGRES_USER` es el usuario de migración, `lis_runtime` es la
identidad limitada de la API y el usuario `ADMIN` de la interfaz se crea más
adelante; son cuentas diferentes.

Para un solo equipo, configura `LIS_HOST=localhost` y abre
`https://localhost:8444`. Así no necesitas tocar el archivo `hosts`. Si eliges
`LIS_HOST=lis.local`, debes hacer que ese nombre resuelva a `127.0.0.1` en cada
equipo cliente:

- Linux: añade `127.0.0.1 lis.local` a `/etc/hosts`.
- Windows: abre el Bloc de notas como administrador y añade
  `127.0.0.1 lis.local` a
  `C:\Windows\System32\drivers\etc\hosts`.

Usa en el navegador el mismo nombre configurado en `LIS_HOST`.

### 2. Validar y arrancar

Usa explícitamente el Compose principal. Así no se combina el override que
publica PostgreSQL en el puerto local 5432.

Los comandos son iguales en Linux y PowerShell:

```bash
docker info
docker compose -p lis-fase4 -f docker-compose.yml config --quiet
docker compose -p lis-fase4 -f docker-compose.yml up -d --build
docker compose -p lis-fase4 -f docker-compose.yml ps -a
```

Docker Desktop debe estar iniciado en Windows. Espera a que `db` figure como
`healthy` y `backend`, `web` y `backup` como `Up`. `release` debe terminar como
`Exited (0)`: ejecuta migraciones y aprovisionamiento una vez, no es un servidor
que deba quedar activo.

La publicación actual de Caddy es `127.0.0.1:8444` hacia el puerto HTTPS
interno 443. Si el puerto 8444 está ocupado en ese equipo, cambia solo el
puerto de host (el número de la izquierda) en `docker-compose.yml` y usa ese
mismo puerto en la URL. La aplicación no publica PostgreSQL ni el puerto 8000
del backend al host.

### 3. Crear el administrador y abrir la aplicación

Solo en el primer arranque, crea el administrador desde la raíz:

```bash
docker compose -p lis-fase4 -f docker-compose.yml exec backend python -m app.cli crear-admin
```

Guarda la contraseña temporal que imprime el comando. No es ninguna de las
contraseñas de PostgreSQL, runtime o JWT. Abre `https://localhost:8444` en el
navegador; no escribas la URL como si fuera un comando de terminal.

Caddy usa `tls internal`: el certificado HTTPS se genera localmente y no es
un certificado público de Internet. El puerto está ligado a `127.0.0.1`, así
que este Compose está pensado para acceder desde el mismo equipo. En Windows,
el navegador puede advertir que no confía en la autoridad local; Docker no
instala automáticamente esa autoridad en Windows. Para confiar en ella,
exporta el certificado raíz público mientras `web` esté iniciado.

Linux (Debian/Ubuntu):

```bash
docker compose -p lis-fase4 -f docker-compose.yml cp \
  web:/data/caddy/pki/authorities/local/root.crt "$HOME/lis-caddy-root.crt"
sudo install -m 0644 "$HOME/lis-caddy-root.crt" \
  /usr/local/share/ca-certificates/lis-caddy-root.crt
sudo update-ca-certificates
rm "$HOME/lis-caddy-root.crt"
```

Windows PowerShell:

```powershell
docker compose -p lis-fase4 -f docker-compose.yml cp web:/data/caddy/pki/authorities/local/root.crt "$env:USERPROFILE\Downloads\lis-caddy-root.crt"
certmgr.msc
```

En **Entidades de certificación raíz de confianza → Certificados**, importa el
`lis-caddy-root.crt` de Descargas. Firefox puede requerir importarlo también
en su propio administrador de certificados. No exportes, instales ni compartas
la clave privada `root.key`. Si borras el volumen `caddy_data`, Caddy puede
generar otra CA y tendrás que repetir la instalación.

Confía únicamente en el certificado raíz extraído de tu propio contenedor
Caddy. HTTPS local cifra la conexión, pero no es una auditoría de seguridad.
Hasta verificar el certificado, usa datos ficticios y no ignores advertencias
para introducir datos reales. Para más detalles y diagnóstico, consulta
[docs/GUIA_ARRANQUE_LOCAL.md](docs/GUIA_ARRANQUE_LOCAL.md).

### 4. Cambios en el código y reinicios

El Compose no monta `frontend/src` ni `backend/app` como carpetas editables:
los cambios **no aparecen automáticamente** en los contenedores. Después de
editar frontend o backend, desde la raíz reconstruye y actualiza:

```bash
docker compose -p lis-fase4 -f docker-compose.yml up -d --build
```

Esto conserva los volúmenes y la base de datos. No hace falta borrar ni
recrear todo el proyecto para reflejar cambios. Si cambias solo el frontend,
puedes reconstruir `web`; si cambias la API, reconstruye `backend`. Cuando
añadas una migración de base de datos, usa el comando completo anterior para
que también se ejecute `release`. **No uses `down --volumes`** salvo que
realmente quieras borrar la base y las cuentas.

Para los detalles de diagnóstico, Podman Compose, exportación e instalación de
la CA local y limpieza, consulta
[docs/GUIA_ARRANQUE_LOCAL.md](docs/GUIA_ARRANQUE_LOCAL.md). Para staging en
Render y Supabase, consulta
[docs/DEPLOY_RENDER_SUPABASE.md](docs/DEPLOY_RENDER_SUPABASE.md).

## Ejecución de Tests

La cantidad de pruebas cambia al ampliar el catálogo. Las pruebas de integración usan una base PostgreSQL exclusiva cuyo nombre termina en `_test`; no apuntes la suite a la base activa.

En ejecución local (`MODO_PRODUCCION=false`), Swagger está disponible en
`http://127.0.0.1:8000/docs` y el esquema OpenAPI en
`http://127.0.0.1:8000/openapi.json`. En producción la documentación permanece
desactivada por defecto; `ENABLE_DOCS=true` la habilita explícitamente.

```bash
# A) Tests unitarios (sin base de datos)
cd backend
./venv/bin/python -m unittest tests/test_calculo_y_catalogo.py tests/test_password.py -v

# B) Suite completa con PostgreSQL real (desde la raíz del repo):
# 1. Levantar la base de datos
podman compose up -d db

# 2. Recrear lis_test con esquema y catálogo (borra y crea la BD de pruebas)
CONTAINER_CLI=podman ./scripts/crear_bd_test.sh

# 3. Ejecutar la suite (el nombre de la BD debe terminar en _test)
cd backend
TEST_DATABASE_URL="postgresql+psycopg://lis_app:<POSTGRES_PASSWORD>@127.0.0.1:5432/lis_test" \
./venv/bin/python -m unittest discover -s tests -v
```

## Reglas de Desarrollo

Consultar [`AGENTS.md`](AGENTS.md) y [`docs/DECISIONES.md`](docs/DECISIONES.md).

