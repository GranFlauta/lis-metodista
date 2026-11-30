# Plan inmediato de auditoría, correcciones y desacoplamiento del LIS

Fecha: 25 de noviembre de 2026, America/La_Paz.

Estado actualizado el 26 de noviembre de 2026: plan en ejecución. I-01, la corrección I-04 y el despliegue controlado de `0022`/`0023` están documentados en [PASO1 AUDITORIA.md](<AVANCE/PASO1 AUDITORIA.md>). I-02 es la siguiente iteración y todavía no se ha iniciado.

## 1. Decisión ejecutiva: qué necesita este proyecto ahora

El primer cambio técnico debe ser aislar las pruebas del entorno activo y proteger los scripts que preparan o restauran bases. Después se obtiene una línea base reproducible y se corrigen los contratos y el despliegue. La reorganización extensa de carpetas y CSS viene detrás de esas protecciones.

Esta prioridad nace del código existente: `backend/tests/base.py` borra datos entre pruebas y cambia temporalmente `session_replication_role`; `scripts/crear_bd_test.sh` utiliza el servicio `db` del Compose principal y toma una contraseña del archivo `.env` de la raíz. El sufijo `_test` es una protección existente, pero no separa instancias, credenciales, red ni almacenamiento.

No se ha comprobado que se hayan borrado datos de la base activa. El hallazgo es un riesgo concreto de ejecutar esas herramientas contra un destino equivocado.

### Orden de ejecución inmediato

| Orden | Trabajo | Prioridad | Dependencia | Resultado verificable |
|---|---|---|---|---|
| I-00 | Reconocimiento y registro de evidencia del estado actual | Alta | Ninguna | Mapa de entradas, dependencias y estado de código/configuración; separar evidencia estática de estado desplegado |
| I-01 | Instancia PostgreSQL y ejecutor exclusivos de pruebas; guardas comunes | Crítica antes de integración | I-00 | La suite y sus herramientas rechazan cualquier destino no autorizado antes de abrir conexiones |
| I-02 | Protección de restauración y separación de privilegios | Alta antes de utilizar esos scripts | I-01 para sus pruebas | Preparación y restauración no aceptan un destino implícito ni credenciales de producción |
| I-03 | Línea base de cálculo, API, permisos, concurrencia e informes | Crítica antes de refactorizar | I-01 | Resultados reproducibles, fallos clasificados y evidencia sin datos reales |
| I-04 | Resolver TS2882 cargando los tipos de Vite | Media; corrección pequeña e independiente | I-00 | El editor reconoce el import CSS y compila TypeScript sin ocultar errores |
| I-05 | Validar `0022` y corregir el desfase de despliegue de Hepatograma | Alta por referencias clínicas | I-03 y recuperación comprobada | Catálogo/BD/API coherentes en 40 inclusivo; snapshots anteriores intactos |
| I-06 | Contratos de captura tipados y metadatos coherentes | Alta | I-03 | Backend y TypeScript describen los mismos datos para los 13 estudios |
| I-07 | Comprobaciones y métricas de seguridad y operación | Alta | Guardas primero; integración después de I-03 | Permisos verificables, mediciones agregadas y ausencia de secretos en evidencias |
| I-08 | Extraer casos de uso y estado de captura por partes | Media | I-03 e I-06 | Mismos resultados, permisos y transacciones después de cada extracción |
| I-09 | Separar y consolidar CSS manteniendo el diseño actual | Media | I-03 e I-04 | Mismos estados y distribución, con estilos cuya responsabilidad sea clara |
| I-10 | Completar el documento de conocimiento y mantenimiento | Alta, progresiva | Todas las entregas | El propietario puede explicar, probar y mantener los recorridos auditados |

La documentación, la corrección de tipos CSS y el diseño del entorno de pruebas pueden prepararse de forma independiente. La ejecución de pruebas de integración queda bloqueada hasta aprobar I-01. Un fallo de permisos o integridad descubierto en I-03 pasa delante de las mejoras estructurales.

No es necesario terminar toda la refactorización para corregir Hepatograma. I-05 debe ser una entrega pequeña y separada del cambio de arquitectura.

## 2. Alcance y relación con AUDITORIA PLAN.md

Documento de entrada: [AUDITORIA PLAN.md](<../AUDITORIA PLAN.md>).

Se conserva su requisito de comenzar por reconocimiento, inventario tecnológico y mapa general. Las fases posteriores se documentan aquí para ordenar el trabajo; este plan no las presenta como auditorías ya completadas.

| Apartados del documento de entrada | Trabajo necesario en este repositorio |
|---|---|
| 2 y 3: tecnologías y arquitectura | Identificar versiones declaradas, dependencias utilizadas y configuración desplegada; describir capas y acoplamientos reales |
| 4 y 5: PostgreSQL y API | Modelo, restricciones, conexiones, permisos y contratos; inventario de métodos/rutas con función, tablas y errores |
| 6: frontend | Estado, formularios, sesión, navegación, componentes y propiedad de estilos |
| 7: estudios | Matriz completa de los 13 estudios, dependencias y compatibilidad entre versiones; prioridad clínica |
| 8: PDF | Un recorrido común de evaluación, snapshot y plantilla; comprobar su conservación |
| 9: seguridad | Revisión con criterios OWASP ASVS/Top 10 y pruebas de acceso; registrar la versión de las referencias usada al realizarla |
| 10 y 11: pruebas e infraestructura | Aislamiento verificable, regresión, recuperación, salud del servicio y despliegue reproducible |
| 12: conocimiento del sistema | Quince apartados completados por entregas, con evidencia, límites y guía de mantenimiento |

Una revisión basada en OWASP no equivale a una certificación. RLS, cambiar identificadores a UUID, añadir repositorios o actualizar todas las dependencias no son implementaciones automáticas de este plan: primero se identifica su necesidad y su efecto.

## 3. Evidencia comprobada y límites de lo leído

### Hallazgos que justifican acciones inmediatas

| ID | Evidencia en archivos existentes | Hallazgo | Acción |
|---|---|---|---|
| H-01 | [tests/base.py](../backend/tests/base.py), función `validar_database_url_test` | Se exige `_test`, pero no se verifica una instancia exclusiva | I-01 |
| H-02 | [crear_bd_test.sh](../scripts/crear_bd_test.sh) | Usa `compose exec db`, admite `TEST_POSTGRES_DB` sin la guarda de Python y lo interpola en SQL que termina conexiones, elimina y crea bases | I-01; no utilizar ese flujo sin corregirlo |
| H-03 | [tests/base.py](../backend/tests/base.py), `IntegrationTestCase.setUp` | La limpieza desactiva temporalmente triggers de replicación y elimina informes, folios, eventos, usuarios y pacientes de prueba | Confinar esa capacidad al entorno aislado; separar conexión de limpieza y conexión de API |
| H-04 | [config.py](../backend/app/core/config.py), [database.py](../backend/app/core/database.py), [tests/base.py](../backend/tests/base.py) | La aplicación carga configuración desde archivos `.env` y construye su motor global; el test sustituye `get_db` por otra sesión | Verificar todas las vías de conexión; un override no es una barrera de infraestructura |
| H-05 | [tests/base.py](../backend/tests/base.py) | Algunos errores incluyen la URL completa de conexión | Redactar credenciales y probar que nunca aparezcan en reportes |
| H-06 | [restaurar.sh](../scripts/restaurar.sh) | Usa Docker fijo, destino por defecto y `pg_restore --clean` | Exigir destino explícito, comprobarlo y probar la restauración en un entorno de recuperación separado |
| H-07 | [Dockerfile](../backend/Dockerfile), [alembic/env.py](../backend/alembic/env.py) | El arranque ejecuta `alembic upgrade head`; Alembic usa `DATABASE_URL` o los settings | Alinear imagen, revisión y configuración antes de arrancar; no confundir URL de test con URL de la aplicación |
| H-08 | [schemas/resultado.py](../backend/app/schemas/resultado.py), [api/resultados.py](../backend/app/api/resultados.py), [resultados.ts](../frontend/src/api/resultados.ts) | Los endpoints de captura devuelven diccionarios abiertos y sus tipos TS se mantienen a mano | I-06, preservando todos los campos actuales |
| H-09 | [definitions.py](../backend/app/catalog/definitions.py), [resultados.ts](../frontend/src/api/resultados.ts) | Backend utiliza `RECUENTO_MICROSCOPICO`; la unión TS declara `RECUENTO` | Corregir el contrato y cubrir ese recorrido de EGO |
| H-10 | [App.tsx](../frontend/src/App.tsx), [tsconfig.json](../frontend/tsconfig.json) | Import CSS existente y diagnóstico TS2882 reportado; faltan declaraciones locales que carguen `vite/client` | I-04 |
| H-11 | [index.css](../frontend/src/index.css) | Hoja de 3.015 líneas con reglas de captura repetidas y sobrescrituras posteriores | I-09; extraer conservando primero la cascada efectiva |
| H-12 | [0022](../backend/alembic/versions/0022_referencias_hepatograma.py), [test_hepatograma.py](../backend/tests/test_hepatograma.py) | Existe corrección de referencias y pruebas específicas de conservación; el downgrade está deshabilitado | Probar en instancia aislada antes del cambio activo |

En una consulta de una etapa anterior de esta conversación se observó BD en `0021` e imagen backend con revisiones hasta `0020`. Ese dato es histórico del 25/11/2026: no se volvió a consultar la BD para crear este documento y debe verificarse antes de un despliegue.

La limpieza previa de plantillas TS y memoria residual continúa como cambios locales anteriores; la creación de este plan no los vuelve a ejecutar ni los publica.

### Qué sigue pendiente de verificación

- Privilegios reales de los roles PostgreSQL y configuración efectiva de la instancia activa.
- Versión real del servidor, ubicación del volumen en el host y revisiones desplegadas actuales.
- Resultado actual de la suite completa y de los recorridos de navegador.
- Configuración efectiva de red, certificados, copias externas y restauración.
- RLS en el servidor: no se encontraron declaraciones de políticas/RLS en el DDL y migraciones rastreados; eso no demuestra qué está activado en una instancia concreta.
- Vulnerabilidades de dependencias: requieren contraste con una fuente actualizada; una lista de versiones no es un resultado de análisis de vulnerabilidades.

No se afirman como hallazgos reproducidos los fallos antiguos documentados de EGO o expectativas de nombres. Deben volver a clasificarse al obtener la línea base.

## 4. ¿Es necesario leer todo el repositorio antes de actuar?

No es necesario leer indiscriminadamente todos los archivos para aislar los tests o resolver TS2882. Para cada corrección sí es necesario leer su recorrido completo: entrada, validación, servicio, persistencia, respuesta, consumidor y pruebas.

Para declarar completa la auditoría integral se deben cubrir todos los módulos de código propio relevantes, sus endpoints y las protecciones de datos. La lectura por dependencias ordena esa cobertura; no la reemplaza.

| Recorrido | Archivos que se revisan juntos |
|---|---|
| Arranque y configuración | `frontend/src/main.tsx`, `App.tsx`, `backend/app/main.py`, `core/config.py`, Dockerfiles, Compose y Caddy |
| Seguridad de tests | `backend/tests/base.py`, `test_base.py`, `scripts/crear_bd_test.sh`, `core/database.py`, `alembic/env.py` |
| Registro de resultados | `api/resultados.py` → `schemas/resultado.py` → `evaluacion_service.py` → servicios de estudio → modelos → cliente TS y captura |
| Fórmulas y catálogo | `definitions.py` → generador/seed → migraciones relevantes → `engine.py` y sus pruebas |
| Publicación e informes | `api/ordenes.py`, `api/informes.py`, `informes_service.py`, modelos/DDL de informes y folios, plantilla/PDF, cliente y visor |
| Acceso y sesiones | `api/auth.py`, `api/deps.py`, `core/security.py`, `session_policy.py`, `AuthProvider.tsx` y sus tests |
| Recuperación | `scripts/backup.sh`, `scripts/restaurar.sh`, Compose, roles y pruebas de restauración aislada |

No se revisarán completos `node_modules`, entornos virtuales, archivos compilados o imágenes para encontrar reglas de negocio. Los recursos institucionales sí se comprobarán donde intervienen en PDF y presentación. Una duda concreta sobre una biblioteca puede requerir consultar su implementación o documentación.

## 5. I-00: reconocimiento y arquitectura de partida

### Inventario que ya puede documentarse desde archivos

| Tecnología | Declaración de versión | Fuente y uso observado | Límite |
|---|---|---|---|
| Python | Imagen `3.14-slim` | `backend/Dockerfile` y código backend | La imagen del archivo no demuestra la versión desplegada |
| FastAPI / Uvicorn | `0.143.0` / `0.54.0` | `backend/requirements.txt`, `app/main.py`, Dockerfile | Registrar versiones instaladas en la entrega reproducible |
| SQLAlchemy / psycopg | `2.1.4` / `3.3.6` | Requirements y `core/database.py` | Confirmar permisos y configuración de conexión |
| PostgreSQL | `16-alpine` | `docker-compose.yml` | Versión real pendiente de comprobar |
| Alembic | `1.20.0` | Requirements, `backend/alembic/` y arranque | Revisión de archivos y revisión aplicada son datos distintos |
| React / React Router | Rangos `^18.3.1` / `^7.18.4` | `frontend/package.json`, `main.tsx` y `App.tsx` | El lockfile determina las resoluciones del frontend |
| TypeScript / Vite | Rangos `^5.5.4` / `^5.4.0` | Package, tsconfig y Vite config | Verificar también la versión utilizada por el editor |
| Jinja2 / WeasyPrint / PDFium | `3.1.6` / `70.0` / `5.15.2` | Requirements y `app/reports/pdf.py` | PDF e imágenes de consulta comparten el recorrido backend |
| pwdlib / Argon2 / PyJWT | `0.3.1` / `25.1.0` / `2.15.1` | Requirements y `core/security.py` | Hash Argon2id y JWT no sustituyen autorización por registro |
| unittest / httpx / node:test | unittest; httpx `0.28.1` | `backend/tests`, requirements-dev y `frontend/tests` | No se ejecutaron para este documento |
| Caddy / Compose | Imagen `caddy:2-alpine`; herramienta a verificar | Frontend Dockerfile, Caddyfile y Compose | Podman/Docker efectivos se registran sin suponer equivalencia de nombres de contenedor |

### Mapa general

~~~mermaid
flowchart LR
    B[Navegador React] --> H[Cliente HTTP]
    H --> P[Caddy o proxy Vite]
    P --> A[FastAPI: autenticación y routers]
    A --> S[Servicios de aplicación]
    A --> M[Modelos SQLAlchemy]
    S --> M
    M --> DB[(PostgreSQL)]
    C[definitions.py] --> G[Seed y migraciones]
    G --> DB
    S --> E[Motor Decimal]
    S --> SNAP[Snapshot al publicar]
    SNAP --> R[Presentación y plantilla Jinja]
    R --> PDF[WeasyPrint: PDF]
    PDF --> IMG[PDFium: páginas de consulta]
~~~

El enlace directo de API a modelos representa consultas que hoy viven en routers. No existe una separación uniforme de casos de uso y persistencia en todos los módulos; no se etiqueta el sistema como Clean Architecture o hexagonal.

**Entrega de I-00:** inventario, mapa por dominio, índice de endpoints, tabla de evidencia y lista de lecturas siguientes. No requiere modificar tablas ni mover carpetas.

## 6. I-01: separar la BD de pruebas de la de producción

### 6.1. Diseño necesario

Usar otra base dentro del mismo servicio `db` conserva riesgos operativos y de privilegios. Para este proyecto se propone otra instancia PostgreSQL, en otro proyecto Compose, con red, almacenamiento y credenciales propios. Puede compartir el servidor Linux; no se afirma independencia frente a una falla del host.

| Propiedad | Entorno activo | Entorno de pruebas propuesto |
|---|---|---|
| Archivo Compose | `docker-compose.yml`, elegido explícitamente | `compose.test.yml` independiente; no extender el principal |
| Proyecto | Nombre del despliegue activo, a registrar | `lis-audit-test` |
| Servicio PostgreSQL | `db` | `db_test` |
| Base | Nombre real a verificar | `lis_test` |
| Usuario/clave | Exclusivos del despliegue activo | Exclusivos del servidor test; no reutilizados |
| Red | Red del entorno activo | Red test interna, sin unir el ejecutor a la red activa |
| Datos | Volumen `pgdata` del entorno activo | Volumen `pgdata_test` propio del proyecto, o almacenamiento temporal expresamente configurado |
| Archivos de entorno | Configuración activa | `.env.test` local e ignorado por Git |
| Puertos | Sin publicar PostgreSQL en producción | Preferentemente ninguno; el ejecutor accede por la red interna |
| Datos de prueba | No aplica | Sólo fixtures ficticios; no copiar informes reales |
| Credenciales disponibles al ejecutor | Ninguna | Sólo las de test y un secreto JWT distinto |

No montar el socket de Podman/Docker, `.env` de producción, backups reales ni el volumen activo dentro del ejecutor de pruebas. El bootstrap puede operarse desde el host con el proyecto seleccionado; el ejecutor de la suite no necesita administrar el motor de contenedores.

El Dockerfile actual no copia `backend/tests` ni instala `requirements-dev.txt`. El ejecutor necesita una imagen/etapa de pruebas específica, con las bibliotecas PDF necesarias y copias selectivas de código, tests, migraciones y SQL. No debe copiar indiscriminadamente toda la raíz con sus secretos.

### 6.2. Archivos a implementar después de aprobar este plan

| Archivo | Cambio propuesto |
|---|---|
| `compose.test.yml`, nuevo | Sólo servidor y herramientas de prueba; proyectos, red y almacenamiento propios |
| `backend/Dockerfile.test`, nuevo, o etapa test explícita | Entorno reproducible con requirements y requirements-dev; sin configuración productiva |
| `.env.test.example`, nuevo | Nombres y placeholders test; ningún secreto real |
| `.gitignore` | Ignorar `.env.test` y artefactos locales de prueba; permitir la plantilla |
| `scripts/test_db_safety.py`, nuevo | Guarda pura reutilizable sin importar FastAPI ni abrir conexiones |
| `scripts/crear_bd_test.sh` | Proyecto/Compose test explícitos, validación previa, SQL con identificadores seguros y parada ante errores |
| `backend/tests/base.py` | Ejecutar la guarda antes de crear motores; separar limpieza de sesiones de aplicación |
| `backend/app/core/config.py` | Seleccionar explícitamente entorno test y evitar el fallback a los `.env` activos |
| `backend/app/core/database.py` | Impedir una conexión alternativa no validada en modo test |
| `backend/alembic/env.py` | Asegurar que en el flujo test la URL sea la misma que la ya autorizada |
| `backend/tests/test_base.py` | Extender los casos negativos de la guarda y probar la redacción de errores |

`LIS_ENV=test` sería un marcador nuevo propuesto. `MODO_PRODUCCION=false` controla políticas de sesión y cookies; no demuestra que una base sea de pruebas.

Ejemplo conceptual de variables, todavía no implementado:

~~~dotenv
LIS_ENV=test
TEST_POSTGRES_DB=lis_test
TEST_POSTGRES_USER=lis_test_admin
TEST_POSTGRES_PASSWORD=<CLAVE_ADMIN_EXCLUSIVA_TEST>
DATABASE_URL=postgresql+psycopg://lis_test_app:<CLAVE_APP_URL_TEST>@db_test:5432/lis_test
TEST_DATABASE_URL=postgresql+psycopg://lis_test_app:<CLAVE_APP_URL_TEST>@db_test:5432/lis_test
TEST_ADMIN_DATABASE_URL=postgresql+psycopg://lis_test_admin:<CLAVE_ADMIN_URL_TEST>@db_test:5432/lis_test
JWT_SECRET=<SECRETO_TEST_ALEATORIO_DE_AL_MENOS_32_CARACTERES>
MODO_PRODUCCION=false
COOKIE_SECURE=false
ENABLE_DOCS=false
~~~

Los placeholders se sustituyen localmente; las claves incluidas en una URL requieren codificación apropiada. La configuración del proceso de pruebas debe proporcionar todos los valores necesarios antes de importar `settings` o la aplicación. En ese modo, no se deben leer los archivos `.env` activos como respaldo.

El bootstrap crea `lis_test_app` con los permisos requeridos para atender la API. `TEST_ADMIN_DATABASE_URL` es otra variable nueva propuesta, destinada al bootstrap y la limpieza de fixtures. Se valida por separado contra la misma instancia y base test; no se asigna a `get_db` ni se incluye en el entorno de la aplicación productiva. Compose debe pasar variables seleccionadas a cada servicio, en lugar de entregar todo el archivo de entorno a todos los contenedores.

### 6.3. Guarda obligatoria antes de conectar

1. Exigir el marcador explícito de entorno test.
2. Exigir ambas URLs, sin valores por defecto.
3. Comprobar esquema/controlador, host y base mediante un parser de URL; no por búsqueda de subcadenas.
4. Exigir base `lis_test` en este flujo y mantener la condición general `_test` de D35-04.
5. Exigir host `db_test` para el ejecutor interno. Un modo de ejecución desde host, si se incorpora después, tendrá configuración y lista de destinos propias.
6. Verificar que `DATABASE_URL` y `TEST_DATABASE_URL` designan la misma conexión de aplicación autorizada; validar aparte la conexión administrativa de test contra el mismo host/base y su rol esperado. Tratar y comparar los datos en memoria sin imprimir secretos.
7. Verificar estáticamente que el proyecto test no referencia redes o volúmenes activos ni monta la configuración productiva.
8. Sólo después conectar al destino autorizado y comprobar `current_database()` y `current_user`.
9. Revalidar la autorización en toda operación de preparación, migración, limpieza o restauración de test.

Una URL distinta rechazada no se prueba conectándose a producción. Se utilizan cadenas ficticias y dobles de prueba que comprueban que `create_engine/connect` no fueron llamados.

### 6.4. Cómo demostrar la separación

| Prueba nueva propuesta | Ejecución futura | Respuesta esperada |
|---|---|---|
| `test_reject_missing_test_marker` | Variables ficticias sin `LIS_ENV=test` | Error previo a conexión |
| `test_reject_active_db_name` | URL ficticia terminada en `/lis` | Rechazo; ninguna llamada de conexión |
| `test_reject_test_suffix_on_wrong_host` | URL `/lis_test` con host ajeno a `db_test` | Rechazo; el sufijo por sí solo no autoriza |
| `test_reject_different_application_url` | URL test correcta y `DATABASE_URL` distinta | Rechazo antes de importar/usar la aplicación |
| `test_reject_unsafe_database_identifier` | Nombre manipulado en argumentos del bootstrap | Rechazo sin ejecutar SQL |
| `test_no_credentials_in_guard_errors` | URL inválida con una clave ficticia reconocible | La clave no aparece en error, salida ni reporte |
| `test_test_runtime_has_no_production_mounts` | Inspección dirigida de red, montajes y archivos seleccionados | No hay socket de contenedores, red, volumen o secretos activos |
| `test_fixture_and_api_use_only_test_target` | Instrumentación del ejecutor test | Todos los motores autorizados apuntan al servidor de pruebas |
| `test_destructive_setup_rejected_before_sql` | Script con destino ficticio inválido | Código de salida distinto de cero; ninguna llamada a psql |
| `test_reset_preserves_other_database` | Dos bases ficticias en la instancia test, una como centinela | Preparar `lis_test` no cambia el centinela |
| `test_runtime_role_cannot_disable_triggers` | Conexión API con rol restringido, dentro del servidor test | No puede cambiar `session_replication_role` ni administrar otras bases |

La prueba del centinela demuestra el alcance de la herramienta, no reemplaza el aislamiento de red/volumen ni verifica producción. Para comprobar credenciales sin tocar el servidor real puede usarse un destino señuelo adicional, también ficticio, con credenciales diferentes.

**Criterio de salida I-01:** pasan todos los rechazos previos a conexión y la comprobación de infraestructura; se puede crear, migrar, usar y reiniciar la base ficticia sin contacto con el entorno activo.

### 6.5. Preparación reproducible, sólo después de implementar las guardas

El bootstrap test debe esperar disponibilidad del servidor y cargar `db/init/001_schema.sql`, `db/init/002_seed_catalogo.sql` y las migraciones Alembic en ese orden. `0001_baseline` no crea esas tablas por sí sola. No sustituirlo por `Base.metadata.create_all`.

Toda carga SQL debe parar ante el primer error, no anunciar éxito tras una carga parcial y registrar únicamente metadatos del entorno test.

Interfaz de comandos propuesta para las herramientas futuras; no funciona todavía porque `compose.test.yml` y sus servicios no existen:

~~~bash
podman compose -p lis-audit-test --env-file .env.test -f compose.test.yml up -d db_test
podman compose -p lis-audit-test --env-file .env.test -f compose.test.yml run --rm bootstrap_test
podman compose -p lis-audit-test --env-file .env.test -f compose.test.yml run --rm tests
podman compose -p lis-audit-test --env-file .env.test -f compose.test.yml down
~~~

`bootstrap_test` y `tests` deben realizar el preflight por sí mismos; ejecutar uno no autoriza automáticamente al otro. La limpieza del volumen test será una acción explícita sobre ese mismo proyecto después de comprobar sus recursos.

No utilizar el comando actual del README que levanta el `db` principal para preparar esta separación. El archivo `docker-compose.override.yml` publica un puerto de desarrollo: el despliegue productivo y el test deben elegir expresamente sus archivos Compose.

## 7. I-02: privilegios, respaldo y restauración

### Cambios concretos

- El bootstrap/limpiador sólo puede tener privilegios administrativos dentro de la instancia test.
- La sesión que atiende peticiones API debe probarse con un rol restringido; no heredar los permisos de limpieza. Esto requiere separar conexiones en `tests/base.py`.
- Comprobar los privilegios reales del rol activo antes de proponer cambios de permisos productivos. No se infieren a partir del nombre `lis_app`.
- Refactorizar `restaurar.sh` para recibir entorno, proyecto y base de destino explícitos; adaptar Podman/Docker y rechazar un destino implícito.
- Un procedimiento de recuperación de producción será distinto del ejecutor test. La credencial test no tendrá capacidad para invocarlo contra el entorno activo.
- Antes de `pg_restore --clean`, comprobar el destino; usar parada ante errores y no declarar éxito ante una restauración parcial.
- No introducir un bypass genérico del tipo «forzar» que desactive las guardas de test.

### Pruebas de recuperación

1. Crear fixtures ficticios con paciente, orden, resultados y un informe publicado en la instancia test.
2. Generar un dump lógico con `scripts/backup.sh` adaptado al entorno autorizado.
3. Restaurarlo en un destino ficticio separado y vacío de recuperación, no sobre la base fuente.
4. Comparar recuentos previstos de fixtures, relaciones, restricciones, eventos, folios y `snapshot_sha256`.
5. Verificar que el informe conserva datos y presentación esperados; validar los triggers con escrituras negativas sobre datos ficticios.
6. Ensayar archivo inválido y error intermedio: la herramienta debe fallar de forma visible, sin marcar la copia como recuperable.
7. Registrar fecha, duración y resultado de restauración, sin contenido clínico ni credenciales.

El mecanismo existente es un respaldo lógico mediante `pg_dump`. Una copia de archivos de un volumen PostgreSQL en uso no se calificará como respaldo físico válido sin un procedimiento consistente comprobado.

Los dumps reales no se convierten en fixtures de pruebas. La comprobación operativa de una copia real pertenece a un entorno de recuperación restringido y a un alcance específico.

## 8. I-03: línea base que debe comprobarse

### Suites existentes que se deben reutilizar

| Área | Archivos de pruebas | Aserciones esenciales |
|---|---|---|
| Guarda de tests | [test_base.py](../backend/tests/test_base.py) | Conservar casos existentes y añadir los negativos de I-01 |
| Motor y catálogo | [test_calculo_y_catalogo.py](../backend/tests/test_calculo_y_catalogo.py), [test_entrada_numerica.py](../backend/tests/test_entrada_numerica.py) | Motor seguro, Decimal, precisión de captura, ausencia de valores inventados |
| Evaluación común | [test_evaluacion.py](../backend/tests/test_evaluacion.py) | `test_15_calcular_no_escribe_y_coincide_con_guardar`; derivados, reglas, sexo/edad y división por cero |
| Resultados/API | [test_resultados_api.py](../backend/tests/test_resultados_api.py) | Tipos, campos permitidos, null, accesos, bloqueo/publicación y PUT simultáneos |
| Orden y concurrencia | [test_ordenes.py](../backend/tests/test_ordenes.py) | Paciente+orden atómicos, versión congelada, 404 ajeno, 403 admin al escribir y conflicto `fila_version` |
| Publicación/inmutabilidad | [test_fase_4_informes.py](../backend/tests/test_fase_4_informes.py) | Folio, snapshot, eventos, triggers, versiones y permisos de PDF |
| PDF | [test_pdf_report.py](../backend/tests/test_pdf_report.py) | Vacíos/cero/No calculable, Carta, membretes, firma, paginación y presentación histórica |
| Autenticación | [test_login.py](../backend/tests/test_login.py), [test_password.py](../backend/tests/test_password.py) | Argon2id, mensajes de login, bloqueo configurado, cookies, secreto y ausencia de contraseñas en eventos |
| Sesión | [test_sesion.py](../backend/tests/test_sesion.py) | Actividad humana, refresh, expiración, logout y usuario inactivo |
| Usuarios/pacientes/estadísticas | [test_usuarios.py](../backend/tests/test_usuarios.py), [test_pacientes.py](../backend/tests/test_pacientes.py), [test_estadisticas_api.py](../backend/tests/test_estadisticas_api.py) | Roles, alcance y agregados sin resultados clínicos |
| Entrada numérica frontend | [formatoNumerico.test.mjs](../frontend/tests/formatoNumerico.test.mjs) | Coma/punto, agrupación, cero, vacío y precisión sin aritmética clínica binaria |

La suite de sesión se compara contra la política vigente de `docs/DECISIONES.md` y `session_policy.py`. Una expectativa antigua no debe «arreglarse» sin aclarar primero qué regla corresponde.

### Respuestas API esperadas en los recorridos críticos

| Caso con fixtures ficticios | Resultado esperado |
|---|---|
| Petición protegida sin sesión válida | `401`; respuesta controlada sin secretos |
| Bioquímico consulta orden ajena | `404`, sin revelar resultados ni existencia por una respuesta detallada |
| ADMIN intenta escribir resultados/órdenes | `403` |
| Valor numérico o clave de entrada inválidos | `400 VALIDACION` según contrato existente |
| Orden publicada/bloqueada recibe un guardado | `409` |
| `fila_version` antigua al editar cabecera | `409 CONFLICTO_VERSION` |
| `POST /calcular` válido | `200`; ninguna persistencia de resultados |
| Guardar y volver a abrir | `200`; valores y referencias canónicos equivalentes |
| Publicar un borrador válido | `201`; folio único, snapshot/hash y evento en una transacción |
| Solicitar PDF de informe no vigente | `403` |
| Consultar páginas de una versión no vigente autorizada | Consulta permitida según endpoint; sin habilitar PDF ni crear emisión |

También se debe probar que un error no deja escrituras parciales, que la vista previa no permite «aprobar» desde el payload y que un cambio de versión/folio en frontend no mezcla documentos.

### Matriz mínima por estudio

Todos comparten las APIs de captura, cálculo, guardado y vista previa y las tablas de orden, catálogo y resultados. Se revisa la especialización, no se copian esos mecanismos por estudio.

| Estudio | Presentación/servicio que requiere atención | Pruebas existentes y comprobación a completar |
|---|---|---|
| Hemograma | Captura genérica y diferencial; motor | `test_evaluacion.py` y `test_entrada_numerica.py`: estimados, porcentaje/absoluto y suma backend |
| Coagulograma y Grupo sanguíneo | `coagulacion_service.py`, `grupo_sanguineo_service.py`, sección específica | `test_coagulacion.py` y `test_grupo_sanguineo.py`: seis unidades editables; Grupo/RH sin Unidad y datos antiguos legibles |
| Química | Captura genérica y catálogo | `test_catalogo_ampliado.py` y `test_resultados_api.py`: opciones/rangos por versión y captura decimal |
| Electrolitos | Captura genérica | `test_resultados_api.py`: valores usados, campos vacíos y bandera |
| Perfil lipídico | Motor y evaluación | `test_evaluacion.py`: Friedewald, entradas ausentes, No calculable y orden de presentación |
| Hepatograma | Evaluación, referencias y `0022` | `test_hepatograma.py`: 40 inclusivo, overrides, valores y snapshots conservados |
| Proteinograma | Motor y evaluación | `test_evaluacion.py`: derivados y división por cero |
| EGO | Captura común con presentación particular | `test_serologia.py` y `test_resultados_api.py`: orden de filas, opciones vigentes, texto y `RECUENTO_MICROSCOPICO` |
| Inmunoserología | `serologia_service.py` y sección específica | `test_serologia.py` y `test_resultados_api.py`: PCR/FR/ASTO, Widal, VDRL, sensibilidad propia y negativos |
| Perfil cardíaco | Tabla numérica y selección simple | `test_catalogo_ampliado.py` y `test_pdf_report.py`: Troponina cualitativa separada y numéricos |
| Perfil pancreático | Tabla común y catálogo | `test_catalogo_ampliado.py`: nombres, orden, unidades y referencias autorizadas |
| Parasitología | Listas y muestras seriadas | `test_parasitologia_moco_fecal.py`, `test_coproparasitologicos.py` y API: texto, sugerencias no guardadas automáticamente y muestras parciales |
| Curva de tolerancia | `curva_service.py` y `CurvaToleranciaCaptura.tsx` | `test_curva_service.py`, API y PDF: horas reales, huecos, fechas, escala visual, arrastre y restauración |

Que exista una prueba en un archivo no acredita cobertura completa del estudio. Añadir sólo los casos de negocio o de contrato que falten; no pruebas que simplemente repitan la implementación.

### Recorrido futuro de pruebas

Dentro del ejecutor aislado, con la configuración I-01 validada antes de importar la aplicación:

~~~bash
python -m unittest tests.test_base -v
python -m unittest tests.test_hepatograma -v
python -m unittest tests.test_evaluacion tests.test_resultados_api tests.test_ordenes -v
python -m unittest tests.test_fase_4_informes tests.test_pdf_report -v
python -m unittest tests.test_login tests.test_sesion tests.test_usuarios -v
python -m unittest discover -s tests -v
~~~

La secuencia representa una primera línea base. En cambios posteriores se ejecutan las pruebas afectadas y los controles obligatorios; se amplía cuando el cambio, un fallo o una duda sin resolver lo justifique.

Para frontend se conservarán `npm run test:numeros` y `npm run build`. Se añadirá una herramienta de pruebas de componentes/navegador sólo al concretar los casos faltantes; el repositorio no ofrece todavía esa cobertura completa.

**Criterio de salida I-03:** registrar ejecutadas/aprobadas/fallidas/no verificadas; reproducir y clasificar fallos previos; ningún fallo crítico de acceso, aislamiento o inmutabilidad queda oculto como «preexistente».

## 9. I-04 e I-06: correcciones de tipado y contrato

### TS2882

Archivo actual: [App.tsx](../frontend/src/App.tsx), import `./index.css`. La hoja existe; el diagnóstico reportado es «Cannot find module or type declarations for side-effect import».

Corrección a implementar: añadir `frontend/src/vite-env.d.ts` con:

~~~ts
/// <reference types="vite/client" />
~~~

Después verificar TypeScript del workspace, diagnóstico del editor y build. No ocultar el error con `@ts-ignore`, un `declare module '*'` general o desactivando comprobaciones. Mover estilos globales a `main.tsx` es una decisión posterior de organización, no la solución del tipado.

### Contrato de captura

1. Modelar en `backend/app/schemas/resultado.py` la respuesta completa de orden, estudios, secciones, parámetros, referencias, completitud y presentaciones específicas.
2. Aplicar el mismo contrato a captura, cálculo y guardado, preservando la semántica diferente de escritura.
3. Mantener los decimales clínicos como texto canónico en la API y `None/null` para ausentes. No convertir a `float` para serializar.
4. Incluir `RECUENTO_MICROSCOPICO` y todos los campos actuales de serología, curva, muestras, unidades y etiquetas. No perderlos por filtrado del modelo de respuesta.
5. Generar los tipos TS desde un OpenAPI completo producido localmente; no es necesario publicar `/docs` u `/openapi.json` en producción.
6. Mantener los helpers de transporte escritos a mano donde corresponda y sustituir los DTO duplicados por los tipos generados.
7. Tratar compatibilidad de VDRL/Parasitología y fallback de serología como reglas explícitas con pruebas antes de retirar excepciones frontend.

**Pruebas:** misma forma de respuesta en los tres endpoints; fixtures de los 13 estudios; rechazo de entradas inválidas; ausencia de redondeo; equivalencia con contratos anteriores salvo diferencias documentadas. El chequeo de generación debe detectar un tipo TS desactualizado.

**Criterio de salida:** backend describe y valida lo que React recibe, con pruebas que detectan divergencias; las pantallas no incorporan nuevos rangos ni fórmulas.

## 10. I-05: Hepatograma y coherencia de migraciones

Fuente autorizada: `docs/DECISIONES.md`, D3-14; ambos parámetros usan «VR: Hasta 40» UI/L, inclusivo.

### Ensayo obligatorio en test

1. Crear una base ficticia con catálogo antiguo 37/45 y revisión coherente `0021`.
2. Preparar borradores con valores capturados, referencias personalizadas y un informe ficticio publicado antes del cambio.
3. Conservar los valores y hashes esperados de esos fixtures.
4. Aplicar `0022` solamente en ese entorno.
5. Verificar `GOT_AST` y `GPT_ALT`: superior 40, inclusivo, texto correcto y sin `requiere_validacion`.
6. Verificar API: 40 Normal, 40.000001 Alto, vacío sin resultado inventado.
7. Verificar que overrides y valores anteriores no se reescriben y que snapshot/hash publicados siguen iguales.
8. Probar versiones históricas del catálogo y rama de inserción si falta referencia genérica.
9. Comprobar que las referencias específicas por sexo/edad no se pisan; GGT no forma parte de este cambio.

El test existente `test_migracion_conserva_valores_overrides_y_snapshot_anterior` ya aporta una parte importante del ensayo. Debe complementarse, no sustituirse por otro equivalente.

### Aplicación al entorno activo, como entrega separada

- Volver a verificar la revisión real y la imagen que se va a arrancar.
- Asegurar que esa imagen contiene la cadena `0021 → 0022`.
- Disponer de respaldo y procedimiento de recuperación probados.
- Elegir expresamente los archivos Compose de producción, sin cargar el override de desarrollo.
- Planificar la ventana de cambio: el arranque actual migra antes de servir y no ofrece por sí solo actualización sin interrupción.
- Verificar después la revisión, referencias y salud con consultas de metadatos/catálogo y el recorrido autorizado.

No modificar manualmente `alembic_version` para encubrir una imagen antigua. `0022` importa el catálogo Python y no implementa downgrade: revisar su reproducibilidad y el procedimiento de recuperación antes de distribuirlo; una migración histórica aplicada no se reescribe para cambios posteriores.

## 11. I-07: seguridad con métricas comprobables

### 11.1. Qué revisar y corregir primero

| Control | Fuente principal | Verificación |
|---|---|---|
| Contraseñas y secreto | `core/security.py` y `core/config.py` | Argon2id, secreto rechazado cuando es inseguro, ninguna contraseña/token en salida |
| Autorización por registro | `api/deps.py` y endpoints de órdenes/resultados/informes | Acceso ajeno rechazado en backend, incluidas llamadas directas sin botones |
| Sesiones | `api/auth.py` y `session_policy.py` | Actividad humana, refresh, logout, revocación y cookies configuradas |
| API/entradas | Schemas, evaluación y manejo de errores | Claves permitidas, Decimal, consultas parametrizadas y errores sin datos sensibles |
| Informes y archivos | `api/informes.py`, servicio, plantilla y triggers | PDF según estado, trazabilidad e inmutabilidad |
| Proxy y superficie | Dockerfile, Caddy, Compose y Vite | Orígenes de cabeceras proxy, puertos, docs desactivadas y TLS verificado |
| Secretos de herramientas | Tests y scripts de BD | No imprimir DSN completos ni reutilizar secretos activos |
| Recuperación | Scripts y almacenamiento | Copia externa efectiva y restauración comprobada |
| Auditoría de pacientes | `docs/DECISIONES.md` D2-11 y `api/pacientes.py` | Definir con el responsable la trazabilidad pendiente antes de añadir eventos o esquema |

La tabla `log_seguridad` y sus acciones ya existen. Revisar sus restricciones antes de agregar acciones nuevas; un contador de telemetría no autoriza escribir nuevos eventos en informes.

### 11.2. Métricas iniciales propuestas

No introducir de entrada una plataforma completa de monitorización. Comenzar por un reporte de verificaciones de cada entrega y contadores operativos agregados que puedan consumirse con las herramientas del entorno local.

| Métrica | Origen/implementación propuesta | Resultado esperado |
|---|---|---|
| `test_target_rejection_total` | Guarda común, sin URL completa | Cada rechazo controlado incrementa una vez y no abre conexión |
| `access_denied_total` | Manejador/middleware con ruta normalizada y motivo controlado | Contabiliza 401/403 y 404 de denegación identificada internamente; no considera todo 404 como ataque |
| `auth_failure_total` y `account_lock_total` | Eventos existentes de autenticación; clasificar sin cambiar mensajes públicos | Coinciden con escenarios ficticios; no duplicar eventos por reintentos internos |
| `session_expiration_total` | Política central; razones normalizadas | Se distinguen expiración por actividad, tope o revocación sin token ni identificadores |
| `concurrency_conflict_total` | Errores 409 clasificados | Diferenciar concurrencia, bloqueo y otros conflictos; no marcar todo 409 como vulnerabilidad |
| `unexpected_error_total` | Errores no controlados | Capturar clase/código seguro, sin body, SQL parametrizado ni datos clínicos |
| `migration_revision_match` | Comprobación interna de revisión esperada y aplicada | Coincidencia antes de declarar lista una entrega |
| `backup_last_success` y `restore_last_verified` | Herramientas de respaldo/recuperación | Fecha y resultado reales, distinguiendo copia generada de copia restaurada |
| `security_checks_passed/required` | Reporte de pruebas de la entrega | Todos los controles críticos requeridos pasan; «no ejecutado» no cuenta como aprobado |

En el estado actual solo existe `/api/health`; no comprueba conexión ni revisión Alembic. `/health` y readiness real siguen pendientes. Una respuesta HTTP viva no demuestra por sí sola que el esquema esté listo.

### 11.3. Contrato de privacidad y acceso a las métricas

- Etiquetas permitidas: plantilla de ruta, método, estado/categoría controlados y entorno; evitar cardinalidad ilimitada.
- Nunca usar nombres, CI, id de paciente, folio, valores, snapshots, URLs con identificadores, contraseñas, JWT, cookies o DSN como etiquetas.
- Los eventos de seguridad existentes conservan su responsabilidad de auditoría; la telemetría agregada no los reemplaza ni borra.
- Informar qué contadores se reinician con el proceso. Un contador en memoria no es una serie histórica duradera.
- Si se incorpora un endpoint, debe tener acceso restringido o transporte interno; no exponer un tablero público.
- El código de métricas debe ejecutarse una sola vez por evento, sin cambiar el resultado clínico ni los límites transaccionales.
- Definir alertas después de medir una línea base; no inventar umbrales de incidentes ni un porcentaje global de «seguridad».

### Pruebas nuevas de instrumentación

Provocar denegaciones, expiraciones, bloqueo y conflictos con fixtures; verificar incremento exacto, independencia entre solicitudes y ausencia de duplicados. Inyectar texto ficticio reconocible en credenciales y resultados: no debe aparecer en métricas ni reportes. Verificar que un usuario sin permiso no puede consultar el recurso de métricas.

El análisis de dependencias debe registrar fecha, fuente y resultado de vulnerabilidades; no confundir la instalación de un analizador con ausencia de vulnerabilidades.

## 12. I-08 e I-09: desacoplamiento y frontend

### Backend: extraer responsabilidades, conservando garantías

Empezar por `api/ordenes.py` y `services/evaluacion_service.py`, siguiendo sus consumidores y pruebas. Extraer un caso de uso por vez: crear orden, modificar estudios, guardar resultados y publicar. Las dependencias compartidas deben tener una dirección clara.

Mantener inicialmente el registro de modelos, sus nombres de tabla, URLs y el motor `app/calculation/engine.py`. No mover modelos y cambiar esquema en la misma entrega. Una capa de repositorios se incorpora sólo para consultas cuyo aislamiento y reutilización lo justifiquen.

**Pruebas por extracción:** mismos contratos, valores, permisos, bloqueos y atomicidad; regresión de publicación/concurrencia cuando se toque ese recorrido.

### Frontend: objetivo propuesto

~~~text
frontend/src/
  app/                       App, rutas y proveedores
  shared/
    api/                     transporte y tipos generados
    ui/                      controles reutilizables
    styles/                  tokens.css y base.css
  features/
    auth/
    pacientes/
    catalogo/
    ordenes/
    captura/
      components/            tabla, fila, referencia, bandera
      hooks/                 carga, cálculo, guardado, publicación
      estudios/              sólo interacciones/presentaciones específicas
    informes/
    estadisticas/
~~~

No crear trece copias de la misma tabla. Hemograma diferencial, Inmunoserología, Grupo sanguíneo, Curva y muestras tienen necesidades particulares; los otros estudios pueden continuar en componentes comunes alimentados por API.

Eliminar estados duplicados sólo después de probar la sincronización entre entradas locales, respuesta calculada y cambios pendientes. En particular, estudiar `captura.estudios` frente a `estudiosAsignados` y proteger cambios nuevos frente a respuestas antiguas.

**Casos de navegador a añadir antes de modificar el autoguardado:** respuestas de cálculo fuera de orden; error de guardado; publicar con cambios pendientes; cambiar estudio durante una petición; restaurar referencias/unidades; permisos de ADMIN; cancelación al cambiar folio/versión.

### CSS: extracción sin rediseño simultáneo

1. Registrar apariencia actual con datos ficticios, ambos temas y 1366×768/1920×1080.
2. Inventariar selectores, clases dinámicas, media queries, impresión y sobrescrituras.
3. Mantener tokens de tema y estados semánticos en un único archivo.
4. Extraer primero los bloques efectivos conservando clases, prioridad y orden de importación.
5. Consolidar duplicaciones con comparaciones visuales, en lugar de trasladar todas las sobrescrituras a más archivos.
6. Introducir CSS Modules junto a componentes aislados, comprobando las relaciones con clases globales heredadas.
7. Conservar la plantilla y estilos del documento en backend; separar sus pruebas de las del visor React.

La regla común `.lis-captura-tabla td` aparece con alturas diferentes en `index.css`. Cambiar el orden de carga durante la separación puede alterar la interfaz aunque no cambie ninguna regla clínica.

**Criterio de salida:** sin pérdidas de datos/decimales, sin cambios en contratos, navegación por teclado conservada, temas legibles, filas/columnas y área de firma verificadas. El CSS no contiene fórmulas, límites de referencia ni resultados de catálogo.

## 13. Matriz de dependencia y retiro hipotético de un estudio

La auditoría de estudios debe distinguir tres operaciones:

| Operación | Tratamiento |
|---|---|
| Dejar de ofrecer un estudio nuevo | Analizar desactivación del catálogo y de perfiles/selecciones, conservando órdenes y versiones existentes |
| Cambiar fórmula/rango/configuración | Cambio autorizado en `definitions.py`, seed generado y migración correspondiente; preservar contratos y snapshots |
| Eliminar historia clínica | No forma parte de depurar código; los informes con folio, folios y eventos conservan su inmutabilidad |

Para el caso hipotético de Hepatograma, rastrear su código en catálogo, versiones, parámetros/rangos, perfiles, selección, órdenes, resultados, evaluación, presentación y tests. La tabla genérica de captura y la plantilla común de PDF tienen otros consumidores y no se eliminan por retirar un estudio.

**Entrega:** matriz con todas las dependencias y casos de desactivación; ningún DELETE real ni eliminación de migraciones históricas forma parte de este ejercicio.

## 14. Entregables y comprobación de cada cambio

Cada entrega debe contener:

1. Problema concreto y archivos afectados.
2. Hechos comprobados, hipótesis y verificaciones pendientes.
3. Comportamiento esperado, casos de prueba y estado real de ejecución.
4. Evidencia técnica sin datos reales: revisión de código, resultados de pruebas y, cuando corresponda, comparación visual.
5. Procedimiento de reversión del código y recuperación de datos aplicable a esa entrega; sin prometer downgrade donde no existe.
6. Actualización de la documentación pertinente cuando cambie un comportamiento o procedimiento.

Formato sugerido de control:

| Caso | Entorno/destino autorizado | Esperado | Resultado real | Evidencia | Estado |
|---|---|---|---|---|---|
| Rechazo de base activa | URLs ficticias; sin conexión | Falla antes de SQL | Pendiente | Pendiente | No ejecutado |
| Regresión Hepatograma | Instancia test independiente | 40 inclusivo; conservación | Pendiente | Pendiente | No ejecutado |
| Acceso a orden ajena | Fixtures test | 404 y sin exposición | Pendiente | Pendiente | No ejecutado |
| Inmutabilidad | Informe ficticio publicado | UPDATE/DELETE rechazados | Pendiente | Pendiente | No ejecutado |
| Restauración | Instancia de recuperación ficticia | Integridad y hashes conservados | Pendiente | Pendiente | No ejecutado |

No fijar una cobertura porcentual arbitraria como garantía clínica. Priorizar cobertura de reglas, ramas de error, permisos y transacciones; medir porcentaje sólo con una configuración explícita y acompañarlo de esos casos.

## 15. Qué no se debe hacer en el primer lote

- Reorganizar todo el árbol y actualizar dependencias simultáneamente.
- Ejecutar la suite contra el `db` activo porque el nombre de la base termina en `_test`.
- Usar las credenciales productivas como respaldo de configuración.
- Utilizar una restauración real como fixture de integración.
- Relajar asserts de negocio para conseguir una suite verde.
- Retirar compatibilidad de catálogos antiguos sólo por parecer repetitiva.
- Activar RLS o cambiar IDs a UUID sin modelar acceso y probar el contexto de sesión/conexión.
- Agregar microservicios o una plataforma de métricas como requisito previo a esta separación.
- Cambiar fórmulas, valores clínicos, folios o snapshots durante el reordenamiento.
- Desplegar automáticamente un cambio de datos clínicos como consecuencia indirecta de ordenar CSS.

## 16. Primera entrega técnica recomendada y respuesta esperada

La primera entrega ejecutable debe cubrir I-01 y las guardas de I-02: nuevo entorno test, preflight común, separación de credenciales y herramientas, y pruebas negativas sin conexiones reales. I-04 puede resolverse como cambio pequeño independiente.

Después de esa entrega, la respuesta verificable debe ser:

> El ejecutor utiliza exclusivamente la instancia test. Un destino incorrecto se rechaza antes de conectar o ejecutar SQL. El servidor activo, sus credenciales, su red y su volumen no están disponibles al ejecutor. El esquema y catálogo se cargan mediante sus mecanismos oficiales y la API de pruebas utiliza el mismo destino validado.

Sólo entonces ejecutar I-03, resolver los fallos con evidencia y preparar I-05/I-06. Los hooks, carpetas y CSS se reorganizan después de disponer de pruebas para demostrar que el comportamiento se conserva.

Este documento no marca ninguna de esas acciones como realizada: especifica qué debe implementarse, en qué archivos, cómo se comprobará y qué evidencia permite avanzar.
