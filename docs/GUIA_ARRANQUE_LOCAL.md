# Guía de arranque local con Docker Compose o Podman Compose

Esta guía cubre el entorno local de desarrollo/práctica. No es una autorización
para usar datos clínicos reales ni sustituye la configuración de staging de
[DEPLOY_RENDER_SUPABASE.md](./DEPLOY_RENDER_SUPABASE.md).

## 1. Qué inicia Compose

El Compose principal crea estos servicios:

- `db`: PostgreSQL local. Su volumen conserva la base entre reinicios.
- `release`: servicio de una sola ejecución que aplica migraciones y prepara el
  rol de base de datos `lis_runtime`. Que termine como `Exited (0)` es normal.
- `backend`: API FastAPI en el puerto interno `8000`.
- `web`: Caddy, que sirve el frontend compilado y reenvía `/api` al backend.
- `backup`: proceso de respaldos local.

El flujo del navegador es:

```text
navegador -> Caddy (web) -> frontend estático
                       \-> /api -> backend:8000 -> db:5432
```

El backend y PostgreSQL no necesitan puertos publicados en la computadora para
que la aplicación funcione. `EXPOSE 8000` en el Dockerfile del backend es
metadato de imagen, no una publicación del puerto al host.

## 2. Requisitos

- Docker Engine activo en Linux, o Docker Desktop activo en Windows.
- Docker Compose v2 (`docker compose`, con espacio). En Podman, `podman compose`
  requiere que haya un proveedor Compose instalado y configurado.
- Git para clonar mediante Git/VS Code. En Windows, instala Git for Windows o
  descarga el ZIP desde GitHub; VS Code por sí solo no proporciona Git. No se
  necesita instalar Python, Node.js ni PostgreSQL en el host: las imágenes los
  proporcionan.

### Clonar el repositorio

Instala e inicia Docker Desktop en Windows (con WSL 2 habilitado), o inicia
Docker Engine en Linux. Clona el repositorio y abre su carpeta en VS Code:

```text
git clone <URL_DEL_REPOSITORIO>
cd lis-metodista
```

Usa la URL real de tu repositorio en lugar del marcador. Ejecuta el resto de
los comandos desde esa carpeta raíz.

Los comandos de esta guía usan Docker. Si usas Podman con un proveedor Compose
configurado, sustituye el prefijo `docker compose` por `podman compose` y
conserva las mismas opciones y archivos. En TAURUS se verificó Docker; la
variante Podman no se validó en esa máquina.

Comprueba que Docker tiene un servidor activo:

```bash
docker info
```

Debe aparecer una sección `Server`. Si el cliente responde que no puede
conectarse al daemon, inicia Docker Engine o Docker Desktop antes de continuar.

## 3. Crear y configurar los archivos de entorno

Ejecuta estos pasos desde la raíz del repositorio, donde están
`.env.example` y `.env.runtime.example`:

```bash
cp -n .env.example .env
cp -n .env.runtime.example .env.runtime
```

En PowerShell, desde la raíz, usa:

```powershell
if (!(Test-Path .env)) { Copy-Item .env.example .env }
if (!(Test-Path .env.runtime)) { Copy-Item .env.runtime.example .env.runtime }
```

`-n` evita sobrescribir archivos existentes. Si el comando se ejecuta desde
`backend/`, buscará plantillas distintas o inexistentes; vuelve primero a la
raíz del repositorio.

Edita los archivos reales de la raíz:

- `.env`: `POSTGRES_DB`, `POSTGRES_USER`, `POSTGRES_PASSWORD`, `JWT_SECRET`,
  `LIS_HOST` y las demás variables de Compose.
- `.env.runtime`: `DATABASE_URL`, con el usuario `lis_runtime`.

Ejemplo coherente, usando nombres ilustrativos:

```text
# .env
POSTGRES_DB=lis
POSTGRES_USER=lis_app
POSTGRES_PASSWORD=<clave-administrativa-aleatoria>
JWT_SECRET=<secreto-aleatorio-de-al-menos-32-caracteres>
LIS_HOST=localhost
```

```text
# .env.runtime
DATABASE_URL=postgresql+psycopg://lis_runtime:<clave-runtime>@db:5432/lis
```

Las contraseñas de PostgreSQL, runtime y JWT deben ser distintas. Para generar un valor aleatorio hexadecimal en Debian/Ubuntu:

```bash
openssl rand -hex 32
```

En Windows PowerShell, ejecuta este bloque por separado para cada secreto:

```powershell
$bytes = New-Object byte[] 32
$rng = [System.Security.Cryptography.RandomNumberGenerator]::Create()
$rng.GetBytes($bytes)
-join ($bytes | ForEach-Object { $_.ToString("x2") })
$rng.Dispose()
```

Pega cada valor en la variable correspondiente. No reutilices el mismo valor
para los tres secretos ni lo compartas en chats, capturas o el repositorio. Si
eliges otro nombre de base en `POSTGRES_DB`, usa exactamente ese mismo nombre
al final de `DATABASE_URL`. En local, el host de la URL runtime es `db`, no
`localhost`: dentro del contenedor, `localhost` se refiere a ese mismo
contenedor.

`POSTGRES_USER` es la identidad administrativa/migradora inicial de
PostgreSQL. Debe ser distinta de `lis_runtime`; no cambies `POSTGRES_USER` a
`lis_runtime`. `release` usa la identidad administrativa para migrar y crea o
actualiza el rol limitado `lis_runtime` a partir de `.env.runtime`. El usuario
`ADMIN` que inicia sesión en la aplicación es otra cuenta y se crea después
con el CLI.

`LIS_HOST` es el nombre de host del sitio Caddy, no un contenedor ni una
subred. Para uso solo en ese equipo, se recomienda `LIS_HOST=localhost`: no
requiere editar `hosts` y se abre como `https://localhost:<puerto-host>`. Si
usas `LIS_HOST=lis.local`, añade `127.0.0.1 lis.local` a `/etc/hosts` en Linux,
o a `C:\Windows\System32\drivers\etc\hosts` en Windows (abre el editor como
administrador). Abre `https://lis.local:<puerto-host>`. El nombre del navegador
debe coincidir con `LIS_HOST`.

### HTTPS y confianza del certificado local

Caddy está configurado con `tls internal`: crea una CA y certificados locales,
no solicita un certificado público. El Compose enlaza el puerto a
`127.0.0.1`, por lo que la web solo queda publicada en la computadora local.
La conexión navegador-Caddy usa TLS, pero el sistema operativo no confía
automáticamente en la CA que vive dentro del contenedor. No confundas el icono
HTTPS con una auditoría de seguridad ni uses datos de pacientes reales en este
entorno de práctica.

Si quieres que el navegador confíe en el certificado, primero exporta solo el
certificado raíz público mientras `web` está iniciado. En Debian/Ubuntu:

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

En el administrador de certificados del usuario de Windows, importa
`lis-caddy-root.crt` en **Entidades de certificación raíz de confianza >
Certificados**. Firefox puede requerir importar la CA mediante su propio
administrador de certificados, según su configuración. Si reinstalas el
volumen `caddy_data`, Caddy puede generar otra CA y será necesario repetir la
instalación.

Solo importa el `root.crt` que extrajiste del contenedor de tu propio proyecto.
No exportes, instales, subas a Git ni compartas
`/data/caddy/pki/authorities/local/root.key`: es la clave privada de la CA.
El certificado raíz tampoco debe añadirse al repositorio.

Los `.dockerignore` excluyen archivos de los contextos de construcción; no
impiden que Compose lea `.env` ni el `env_file: .env.runtime` declarado en el
Compose principal. `backend/.env` no se carga desde el Compose raíz y no es
necesario para este flujo. Los archivos reales de entorno no se deben subir a
Git.

## 4. Puertos: base de datos, frontend y backend

Hay dos publicaciones distintas:

- El override [docker-compose.override.yml](../docker-compose.override.yml)
  publica PostgreSQL como `127.0.0.1:5432:5432`. Compose lo combina
  automáticamente al invocarse con sus nombres predeterminados. Puede fallar
  si otro proceso ocupa el puerto 5432; la aplicación no necesita esa
  publicación.
- En [docker-compose.yml](../docker-compose.yml), `web` publica actualmente
  `127.0.0.1:8444:443`: el puerto host `8444` hacia el HTTPS interno de Caddy
  `443`, solo accesible desde la computadora local. Si el host `8444` ya está
  ocupado, cambia solo el número de la izquierda por
  uno libre. Para acceso solo desde esa computadora, por ejemplo:

  ```yaml
  ports:
    - "127.0.0.1:8444:443"
  ```

  En ese caso abre `https://localhost:8444`. No elimines el prefijo
  `127.0.0.1:` para exponer el servicio a la red sin antes diseñar y proteger
  el acceso remoto.

No cambies el puerto interno del backend por un conflicto del host. El backend
no publica `8000`; Caddy lo alcanza por el nombre interno `backend:8000`.
`FORWARDED_ALLOW_IPS` es un ajuste independiente para confiar en cabeceras de
proxy, no un puerto. No lo sustituyas por una subred Docker elegida al azar:
una subred puede incluir otros contenedores además de Caddy.

Para evitar publicar PostgreSQL y evitar el puerto 5432 del override, usa
explícitamente el Compose principal en todos los comandos:

```bash
docker compose -p lis-fase4 -f docker-compose.yml ...
```

## 5. Primer arranque

Antes de iniciar, confirma que el puerto de host que elegiste para la web está
libre. El Compose actual usa 8444:

```bash
ss -ltn | grep -E ':(5432|8444)([[:space:]]|$)'
```

Una línea para 5432 no impide usar la aplicación con el Compose principal
explícito, porque este no publica ese puerto. Si aparece el puerto web elegido,
escoge otro número libre y actualiza el lado izquierdo del mapeo `ports`.
En Windows puedes comprobar el puerto con:

```powershell
Get-NetTCPConnection -LocalPort 8444 -State Listen -ErrorAction SilentlyContinue
```

Valida la configuración y arranca desde la raíz:

```bash
docker compose -p lis-fase4 -f docker-compose.yml config --quiet
docker compose -p lis-fase4 -f docker-compose.yml up -d --build
docker compose -p lis-fase4 -f docker-compose.yml ps -a
```

Estado esperado:

- `db`: `Up` y `(healthy)`.
- `release`: `Exited (0)`. Es un trabajo de una sola ejecución, no un servidor
  que deba permanecer activo.
- `backend`, `web` y `backup`: `Up`.

La primera inicialización de PostgreSQL ejecuta los SQL de
[`db/init/`](../db/init/). Solo ocurre al crear un volumen de base vacío.
Después, `release` aplica Alembic y prepara `lis_runtime`.

Una vez que `backend` está `Up`, crea el administrador de la aplicación:

```bash
docker compose -p lis-fase4 -f docker-compose.yml exec backend \
  python -m app.cli crear-admin
```

Guarda la contraseña temporal que imprime el CLI. No es la contraseña de
PostgreSQL ni la de `lis_runtime`.

Abre la URL en un navegador, no como comando de Bash. Usa el nombre de
`LIS_HOST` y el puerto host elegido; por ejemplo, `https://localhost:8444`.

## 6. Reflejar cambios de código

El Compose no monta los fuentes del frontend ni backend como volúmenes. Por
tanto, guardar cambios en el editor no actualiza automáticamente los
contenedores. Reconstruye y recrea los servicios desde la raíz:

```bash
docker compose -p lis-fase4 -f docker-compose.yml up -d --build
```

Para cambios solo de frontend se puede reconstruir `web`; para cambios de API,
`backend`. Si agregas o modificas una migración, usa el comando completo para
reconstruir también `release` y aplicar Alembic. Estos comandos conservan los
volúmenes de PostgreSQL y Caddy; no uses `down --volumes` para actualizar código.

## 7. Diagnóstico

Consulta el estado:

```bash
docker compose -p lis-fase4 -f docker-compose.yml ps -a
```

Consulta solo los registros necesarios:

```bash
docker compose -p lis-fase4 -f docker-compose.yml logs --no-color --tail=80 release backend web
```

Interpretación habitual:

- `release` no termina en `Exited (0)`: revisa sus registros antes de intentar
  crear el administrador.
- `backend` queda en `Created`: normalmente está esperando que `release`
  termine correctamente.
- `web` queda en `Created` y aparece `bind: address already in use`: el puerto
  de host del mapeo web está ocupado. Cambia el lado izquierdo; no cambies
  `backend:8000`.
- `db` falla al publicar `127.0.0.1:5432`: se incluyó el override y el puerto
  5432 está ocupado. Usa explícitamente `-f docker-compose.yml` si no necesitas
  conectarte a PostgreSQL desde el host.
- `docker compose config --quiet` valida la sintaxis/configuración Compose,
  pero no comprueba que los puertos estén libres ni que el navegador resuelva
  `LIS_HOST`.

No compartas registros sin revisar que no incluyan URLs con credenciales,
tokens ni datos de pacientes.

## 8. Detener o reiniciar desde cero

Detener los contenedores sin borrar la base:

```bash
docker compose -p lis-fase4 -f docker-compose.yml down
```

Empezar desde una base vacía es destructivo: borra el volumen PostgreSQL, las
migraciones y las cuentas creadas. Solo si se quiere perder esos datos:

```bash
docker compose -p lis-fase4 -f docker-compose.yml down \
  --rmi local --volumes --remove-orphans
```

Esto está limitado al proyecto Compose `lis-fase4`; no uses
`docker system prune` para limpiar un proyecto, porque puede afectar otros
contenedores e imágenes. El comando de limpieza no borra los `.env` ni los
archivos de respaldo del host.

## 9. Diagnóstico registrado en TAURUS

En la comprobación de esta máquina, los archivos raíz tenían como destino
`LABMET`, el usuario de migración `LABMET_APP`, y `.env.runtime` apuntaba a
`db:5432/LABMET` con el usuario `lis_runtime`; esos campos coincidían. No se
registraron secretos en esta guía.

Docker mostró `db` saludable, `release` en `Exited (0)` y `backend` en `Up`.
`web` no pudo arrancar porque el host ya tenía ocupado `0.0.0.0:8443`. Por
tanto, la causa observada fue el puerto web publicado, no la URL runtime ni
la ausencia de `backend/.env`. En otra máquina se debe comprobar de nuevo el
puerto: el proceso que lo ocupa puede ser distinto.
