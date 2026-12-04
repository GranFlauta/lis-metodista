# Fase 4 — Preparación de staging (Render + Supabase)

> **Este documento no declara luz verde.** Describe cambios de código y
> evidencia local. No sustituye el despliegue real, la validación con datos
> ficticios ni la aceptación clínica/operativa.

## 1. Base y alcance

- Repo/worktree: `/home/taurus/Documentos/lis-fase4`
- Rama: `fase4-staging`
- Base: tag local `fase3-verde` = `15b57124bbd9a96ca01153fc7c3f83b333e2dfbb`
- No se crearon migraciones ni se cambió el esquema.
- No se añadieron dependencias.
- No se tocaron `backend/app/calculation/`, `backend/app/catalog/`,
  `db/init/`, `reports/`, `backend/alembic/versions/`, `backups/` ni `.env*`.
- No se usó `localStorage`, `sessionStorage`, cookies propias ni `indexedDB`.

## 2. Línea base y cierre

Línea base registrada antes de editar (worktree, BD `db_test` aislada):

```text
Ran 364 tests in 144.110s
OK
```

```text
# tests 43
# pass 43
# fail 0
```

Cierre: el árbol queda limpio después de los commits y de retirar el symlink
local `frontend/node_modules` (no versionado).

```text
$ git status --porcelain
(vacío)

$ git log --oneline -6
728dc78 Fase 4: pruebas de staging S1-S8
a3deca0 Fase 4: despliegue Render/Supabase sin migrar al arrancar
75588f9 Fase 4: release, inicialización cloud, respaldo y smoke staging
a0d6847 Fase 4: base de API configurable y CSP para PDF blob
5c0a1e7 Fase 4: proxy, CORS, SSL y readiness configurables
15b5712 Fase 3: pruebas de endurecimiento y contrato de cabeceras
```

## 3. Archivos tocados y motivo

### Commit `5c0a1e7` — backend de plataforma

| Archivo | Motivo |
|---|---|
| `backend/app/core/config.py` | `TRUSTED_PROXY_HOPS`, lista CORS explícita sin `*`, `DB_SSLMODE`, `DB_SEARCH_PATH` y validaciones. |
| `backend/app/api/deps.py` | Toma la IP real desde el extremo derecho de `X-Forwarded-For` según los saltos de proxy propios. |
| `backend/app/core/database.py` | Aplica `sslmode` y `search_path` configurables; conserva el modo local. |
| `backend/app/core/provision_runtime.py` | Permite PostgreSQL gestionado manteniendo runtime y migración en el mismo host/base/parámetros y con identidades distintas. |
| `backend/app/main.py` | CORS para frontend separado, frontera de origen que acepta sólo orígenes exactos y `GET /api/health/ready` con `SELECT 1`. |

### Commit `a0d6847` — frontend

| Archivo | Motivo |
|---|---|
| `frontend/src/api/urlApi.ts` | Composición pura del endpoint con `VITE_API_BASE_URL`; vacío conserva el mismo origen. |
| `frontend/src/api/client.ts` | Usa el compositor en el único `fetch` del cliente. |
| `frontend/Caddyfile` | Añade `frame-src 'self' blob:` y `object-src 'self' blob:` a la CSP **Report-Only** para el visor PDF. |
| `frontend/tests/apiBaseUrl.test.mjs` | S9: base de API, barras, URL absoluta y uso de la variable de Vite. |
| `frontend/tests/authRenovacionRetry.test.mjs` | Enlaza el nuevo módulo puro en la carga por `data:` URL. |
| `frontend/tests/sesionPorPestana.test.mjs` | Mismo enlace del módulo puro; no cambia el contrato probado. |

### Commit `75588f9` — scripts operativos

| Archivo | Motivo |
|---|---|
| `scripts/release.sh` | Paso explícito de despliegue: `alembic upgrade head` y provisión del rol; el arranque de Uvicorn ya no migra. |
| `scripts/init_db_cloud.sh` | Carga desde cero (`001_schema.sql`, seed, Alembic) contra `DATABASE_URL`, con confirmación exacta, rechazo de destinos locales y `--recrear`. |
| `scripts/backup.sh` | `BACKUP_DATABASE_URL` externo, `--dry-run` sin conexión/escritura, rotación y sin imprimir la URL. |
| `scripts/smoke_staging.sh` | Comprobación HTTP de API, frontend estático opcional, cabeceras y preflight CORS; `--dry-run` sin red. |

### Commit `a3deca0` — despliegue

| Archivo | Motivo |
|---|---|
| `backend/Dockerfile` | CMD sólo ejecuta Uvicorn; `WEB_CONCURRENCY=1` por defecto y `FORWARDED_ALLOW_IPS` configurable (sin `*` fijo). |
| `backend/Dockerfile.test` | Incluye los scripts nuevos, el Dockerfile raíz y `render.yaml` para las pruebas. |
| `docker-compose.yml` | Servicio `release` de una sola ejecución, contexto de build raíz y variables de proxy/CORS; el backend espera el release. |
| `render.yaml` | Blueprint de API Docker + frontend estático, salud en `/api/health/ready`, `preDeployCommand` y SSL. |
| `docs/DEPLOY_RENDER_SUPABASE.md` | Runbook de staging, variables, orden de despliegue, respaldos y limitaciones. |

### Commit `728dc78` — pruebas

| Archivo | Motivo |
|---|---|
| `backend/tests/test_staging.py` | S1 proxy/Uvicorn, S2 origen/CORS, S3 PostgreSQL gestionado, S4 init cloud, S5 backup, S6 readiness, S7 frames/CSP y S8 smoke/Render. |

## 4. Comandos y salidas reales

### 4.1 Inicialización cloud contra la BD aislada (`db_test`)

```text
$ podman run --rm --network lis-audit-test_test_only --add-host db_test:$IP \
    --env-file .env.test --entrypoint sh \
    -e LIS_ENV=test -e JWT_SECRET=... -e DATABASE_URL=<admin db_test> \
    -e TEST_ADMIN_DATABASE_URL=<admin db_test> -e TEST_DATABASE_URL=<app db_test> \
    -e CONFIRMAR_INIT_CLOUD=lis_test localhost/lis-audit-tests:local \
    -c 'sh scripts/init_db_cloud.sh --recrear'
INFO  [alembic.runtime.migration] Running upgrade 0014_titulos_perfil_pancreatico -> 0015_ldh_quimica_perfil_cardiaco, Añade LDH a Química y Perfil Cardíaco y separa la captura cualitativa de Troponina.
INFO  [alembic.runtime.migration] Running upgrade 0015_ldh_quimica_perfil_cardiaco -> 0016_inmuno_parasito, Mueve H. pylori en suero y copia las pruebas cualitativas a Inmunoserología.
INFO  [alembic.runtime.migration] Running upgrade 0016_inmuno_parasito -> 0017_orden_lipidico, Muestra LDL-COL antes de VLDL-COL en Perfil Lipídico.
INFO  [alembic.runtime.migration] Running upgrade 0017_orden_lipidico -> 0018_ego_quimica_opciones, Opciones semicuantitativas enriquecidas para química de EGO.
INFO  [alembic.runtime.migration] Running upgrade 0018_ego_quimica_opciones -> 0019_serologia_muestra_metodo, Añade muestra y método a las pruebas cualitativas de Inmunoserología.
INFO  [alembic.runtime.migration] Running upgrade 0019_serologia_muestra_metodo -> 0020_inmunoserologia_chagas_asto, Añade CHAGAS y sensibilidad propia al catálogo de Inmunoserología.
INFO  [alembic.runtime.migration] Running upgrade 0020_inmunoserologia_chagas_asto -> 0021_unidades_coagulacion, Separa la unidad personalizada del resultado numérico en borradores.
INFO  [alembic.runtime.migration] Running upgrade 0021_unidades_coagulacion -> 0022_referencias_hepatograma, Sincroniza las referencias predeterminadas de GOT/AST y GPT/ALT.
INFO  [alembic.runtime.migration] Running upgrade 0022_referencias_hepatograma -> 0023_roles_clinicos, Cuatro roles y auditoría de supervisión/consulta, sin modificar historia clínica.
INFO  [alembic.runtime.migration] Running upgrade 0023_roles_clinicos -> 0024_precision_hemoglobina, Conserva dos decimales en la Hemoglobina estimada del Hemograma.
INFO  [alembic.runtime.migration] Running upgrade 0024_precision_hemoglobina -> 0025_presentacion_ego, Mueve OTROS de EGO a observaciones y activa su presentación especializada.
INFO  [alembic.runtime.migration] Running upgrade 0025_presentacion_ego -> 0026_serologia_toxicologica, Añade Serología con el Perfil Toxicológico cualitativo en orina.
INFO  [alembic.runtime.migration] Running upgrade 0026_serologia_toxicologica -> 0027_edicion_informe_papelera, Vincula ediciones con sus informes publicados y limita la unicidad a vigentes.
INFO  [alembic.runtime.migration] Running upgrade 0027_edicion_informe_papelera -> 0028_acceso_escritura_usuarios, Separa el acceso a la cuenta del permiso temporal de escritura clínica.
[init-db] INIT_CLOUD_OK tablas=26 version=0028_acceso_escritura_usuarios
```

### 4.2 Bootstrap de la BD aislada

```text
$ podman-compose -p lis-audit-test --env-file .env.test -f compose.test.yml \
    run --rm -T bootstrap_test
INFO  [alembic.runtime.migration] Running upgrade 0014_titulos_perfil_pancreatico -> 0015_ldh_quimica_perfil_cardiaco, Añade LDH a Química y Perfil Cardíaco y separa la captura cualitativa de Troponina.
INFO  [alembic.runtime.migration] Running upgrade 0015_ldh_quimica_perfil_cardiaco -> 0016_inmuno_parasito, Mueve H. pylori en suero y copia las pruebas cualitativas a Inmunoserología.
INFO  [alembic.runtime.migration] Running upgrade 0016_inmuno_parasito -> 0017_orden_lipidico, Muestra LDL-COL antes de VLDL-COL en Perfil Lipídico.
INFO  [alembic.runtime.migration] Running upgrade 0017_orden_lipidico -> 0018_ego_quimica_opciones, Opciones semicuantitativas enriquecidas para química de EGO.
INFO  [alembic.runtime.migration] Running upgrade 0018_ego_quimica_opciones -> 0019_serologia_muestra_metodo, Añade muestra y método a las pruebas cualitativas de Inmunoserología.
INFO  [alembic.runtime.migration] Running upgrade 0019_serologia_muestra_metodo -> 0020_inmunoserologia_chagas_asto, Añade CHAGAS y sensibilidad propia al catálogo de Inmunoserología.
INFO  [alembic.runtime.migration] Running upgrade 0020_inmunoserologia_chagas_asto -> 0021_unidades_coagulacion, Separa la unidad personalizada del resultado numérico en borradores.
INFO  [alembic.runtime.migration] Running upgrade 0021_unidades_coagulacion -> 0022_referencias_hepatograma, Sincroniza las referencias predeterminadas de GOT/AST y GPT/ALT.
INFO  [alembic.runtime.migration] Running upgrade 0022_referencias_hepatograma -> 0023_roles_clinicos, Cuatro roles y auditoría de supervisión/consulta, sin modificar historia clínica.
INFO  [alembic.runtime.migration] Running upgrade 0023_roles_clinicos -> 0024_precision_hemoglobina, Conserva dos decimales en la Hemoglobina estimada del Hemograma.
INFO  [alembic.runtime.migration] Running upgrade 0024_precision_hemoglobina -> 0025_presentacion_ego, Mueve OTROS de EGO a observaciones y activa su presentación especializada.
INFO  [alembic.runtime.migration] Running upgrade 0025_presentacion_ego -> 0026_serologia_toxicologica, Añade Serología con el Perfil Toxicológico cualitativo en orina.
INFO  [alembic.runtime.migration] Running upgrade 0026_serologia_toxicologica -> 0027_edicion_informe_papelera, Vincula ediciones con sus informes publicados y limita la unicidad a vigentes.
INFO  [alembic.runtime.migration] Running upgrade 0027_edicion_informe_papelera -> 0028_acceso_escritura_usuarios, Separa el acceso a la cuenta del permiso temporal de escritura clínica.
TEST_BOOTSTRAP_OK: esquema y migraciones en db_test/lis_test; API sin privilegios administrativos.
```

### 4.3 Suite backend completa

```text
$ podman-compose -p lis-audit-test --env-file .env.test -f compose.test.yml \
    run --rm -T tests
test_24_no_existe_ruta_delete_usuarios (test_usuarios.TestGestionUsuarios.test_24_no_existe_ruta_delete_usuarios)
24. No existe ruta DELETE /api/usuarios/{id} (responde 405 o 404). ... ok
test_25_reset_password_genera_temporal_y_revoca_sesiones (test_usuarios.TestGestionUsuarios.test_25_reset_password_genera_temporal_y_revoca_sesiones)
25. Reset de contraseña: nueva temporal, flag activo, sesiones revocadas, evento registrado. ... ok
test_26_ninguna_respuesta_api_contiene_hash_password_ni_refresh_hash (test_usuarios.TestGestionUsuarios.test_26_ninguna_respuesta_api_contiene_hash_password_ni_refresh_hash)
26. Ninguna respuesta de la API contiene hash_password ni refresh_hash. ... ok

----------------------------------------------------------------------
Ran 379 tests in 147.031s

OK
/usr/local/lib/python3.14/site-packages/psycopg/_connection_base.py:153: ResourceWarning: <psycopg.Connection object at 0x7f26aaa3b610> was deleted while still open. Please use 'with' or '.close()' to close the connection properly
/usr/local/lib/python3.14/site-packages/psycopg/_connection_base.py:153: ResourceWarning: <psycopg.Connection object at 0x7f26aa5d5f30> was deleted while still open. Please use 'with' or '.close()' to close the connection properly
/usr/local/lib/python3.14/site-packages/psycopg/_connection_base.py:153: ResourceWarning: <psycopg.Connection object at 0x7f26aad62f90> was deleted while still open. Please use 'with' or '.close()' to close the connection properly
/usr/local/lib/python3.14/site-packages/psycopg/_connection_base.py:153: ResourceWarning: <psycopg.Connection object at 0x7f26a958c910> was deleted while still open. Please use 'with' or '.close()' to close the connection properly
```

### 4.4 Pruebas S1–S8 de staging

```text
$ podman-compose -p lis-audit-test --env-file .env.test -f compose.test.yml \
    run --rm -T tests -v tests.test_staging
test_ssl_y_search_path_configurables (tests.test_staging.TestS3PostgresGestionado.test_ssl_y_search_path_configurables) ... ok
test_exige_confirmacion_exacta_sin_conectar (tests.test_staging.TestS4InitCloud.test_exige_confirmacion_exacta_sin_conectar) ... ok
test_rechaza_destinos_locales (tests.test_staging.TestS4InitCloud.test_rechaza_destinos_locales) ... ok
test_dry_run_no_conecta_ni_filtra_la_url (tests.test_staging.TestS5Backup.test_dry_run_no_conecta_ni_filtra_la_url) ... ok
test_sin_fuente_falla_antes_de_tocar_disco (tests.test_staging.TestS5Backup.test_sin_fuente_falla_antes_de_tocar_disco) ... ok
test_ready_consulta_la_base_y_no_filtra_errores (tests.test_staging.TestS6HealthReady.test_ready_consulta_la_base_y_no_filtra_errores) ... ok
test_csp_report_only_permite_blob_del_visor (tests.test_staging.TestS7FramesCsp.test_csp_report_only_permite_blob_del_visor) ... ok
test_render_yaml_declara_salud_release_y_ssl (tests.test_staging.TestS8SmokeYRender.test_render_yaml_declara_salud_release_y_ssl) ... ok
test_smoke_dry_run_no_usa_red (tests.test_staging.TestS8SmokeYRender.test_smoke_dry_run_no_usa_red) ... ok

----------------------------------------------------------------------
Ran 15 tests in 2.178s

OK
/usr/local/lib/python3.14/site-packages/psycopg/_connection_base.py:153: ResourceWarning: <psycopg.Connection object at 0x7f1c20442120> was deleted while still open. Please use 'with' or '.close()' to close the connection properly
```

### 4.5 Frontend: tests y build

```text
$ cd frontend && npm run test:frontend
  ...
# Subtest: Q4: logout envía el Bearer capturado en segundo plano y nunca propaga errores
ok 45 - Q4: logout envía el Bearer capturado en segundo plano y nunca propaga errores
  ---
  duration_ms: 3.751898
  ...
1..45
# tests 45
# suites 0
# pass 45
# fail 0
# cancelled 0
# skipped 0
# todo 0
# duration_ms 2021.195
```

```text
$ cd frontend && npm run build
vite v6.4.6 building for production...
transforming...
✓ 102 modules transformed.
rendering chunks...
computing gzip size...
dist/index.html                   0.67 kB │ gzip:   0.37 kB
dist/assets/index-CrCEvAyj.css  130.33 kB │ gzip:  21.06 kB
dist/assets/index-BaA2CUTt.js   521.42 kB │ gzip: 148.88 kB

(!) Some chunks are larger than 500 kB after minification. Consider:
- Using dynamic import() to code-split the application
- Use build.rollupOptions.output.manualChunks to improve chunking: https://rollupjs.org/configuration-options/#output-manualchunks
- Adjust chunk size limit for this warning via build.chunkSizeWarningLimit.
✓ built in 1.92s
```

### 4.6 Imagen del backend (Dockerfile nuevo)

```text
$ podman build -t localhost/lis-api-fase4:check -f backend/Dockerfile .
STEP 10/14: COPY scripts/release.sh ./scripts/release.sh
--> 02d843148eac
STEP 11/14: RUN useradd -r -u 10001 lis     && chmod +x ./scripts/release.sh     && chown -R lis /srv
useradd warning: lis's uid 10001 is greater than SYS_UID_MAX 999
--> 59c7c90b636a
STEP 12/14: USER lis
--> dc5852ca1d8a
STEP 13/14: EXPOSE 8000
--> 4e60c3e0fc52
STEP 14/14: CMD ["sh", "-c", "exec uvicorn app.main:app --host 0.0.0.0 --port \"${PORT:-8000}\" --proxy-headers --forwarded-allow-ips \"${FORWARDED_ALLOW_IPS:-127.0.0.1}\" --workers \"${WEB_CONCURRENCY:-1}\""]
COMMIT localhost/lis-api-fase4:check
--> 8ac10d571436
Successfully tagged localhost/lis-api-fase4:check
8ac10d571436943de95c8880dc04b2f13f3c20dea41c6cfbae24a4ad877964a6
```

### 4.7 Compose válido con servicio `release`

```text
$ podman-compose -f docker-compose.yml config | grep -nE \
    "^  release:|scripts/release.sh|FORWARDED_ALLOW_IPS|service_completed_successfully"
10:        condition: service_completed_successfully
18:      FORWARDED_ALLOW_IPS: ${FORWARDED_ALLOW_IPS:-*}
67:  release:
73:    - scripts/release.sh
```

### 4.8 Grep de almacenamiento (requisito)

```text
$ grep -RInE "localStorage|sessionStorage|document\.cookie|indexedDB" \
    frontend/src frontend/index.html frontend/public
(vacío)

coincidencias=0
```

### 4.9 Guardas de init cloud, backup y smoke (sin red)

```text
$ podman run --rm --entrypoint sh localhost/lis-audit-tests:local -c \
    'DATABASE_URL="postgresql://admin:secreto_ficticio@cloud.example.com:5432/lis_staging?sslmode=require" \
     sh scripts/init_db_cloud.sh'
[init-db] Falta confirmación: use CONFIRMAR_INIT_CLOUD=<nombre de la base> o --confirmar=<nombre>.
secretos_en_salida=0
```

```text
$ BACKUP_DIR=/tmp/opencode/backup-simulado BACKUP_RETENTION_DAYS=7 \
    BACKUP_DATABASE_URL='postgresql://respaldo:clave_ficticia@cloud.example.com:5432/postgres?sslmode=require' \
    sh scripts/backup.sh --dry-run
[backup] DRY-RUN modo=url-externa destino=/tmp/opencode/backup-simulado archivo=/tmp/opencode/backup-simulado/lis_20261204_005710.dump retencion=7d
[backup] DRY-RUN sin conexión ni escritura.
```

```text
$ STAGING_BASE_URL=https://lis-api-staging.onrender.com \
    STAGING_WEB_URL=https://lis-web-staging.onrender.com \
    STAGING_ORIGIN=https://lis-web-staging.onrender.com \
    sh scripts/smoke_staging.sh --dry-run
[smoke] DRY-RUN api=https://lis-api-staging.onrender.com web=https://lis-web-staging.onrender.com
[smoke] DRY-RUN comprobaría GET /api/health, GET /api/health/ready y cabeceras de /api/health.
[smoke] DRY-RUN comprobaría GET https://lis-web-staging.onrender.com/ con el index estático.
[smoke] DRY-RUN comprobaría preflight CORS desde https://lis-web-staging.onrender.com.
[smoke] DRY-RUN sin red.
```

### 4.10 Sintaxis de scripts y Python

```text
$ sh -n scripts/release.sh && sh -n scripts/init_db_cloud.sh \
    && sh -n scripts/backup.sh && sh -n scripts/smoke_staging.sh \
    && python3 -m py_compile backend/app/core/config.py backend/app/core/database.py \
       backend/app/core/provision_runtime.py backend/app/api/deps.py backend/app/main.py \
       backend/tests/test_staging.py
SINTAXIS_OK
```

## 5. Qué NO se probó

- No se desplegó realmente en Render ni se creó un proyecto Supabase.
- `init_db_cloud.sh` se validó contra la BD aislada `db_test/lis_test`, no
  contra Supabase. No se probó el pooler de Supabase ni su SSL real.
- `release.sh` no se ejecutó contra un PostgreSQL gestionado; sólo se revisó y
  se probó la suite con la BD aislada.
- `backup.sh` sólo se ejecutó con `--dry-run`. No se ejecutó `pg_dump` contra
  la nube ni se probó una restauración.
- No se probó el preflight CORS desde un navegador real ni el frontend
  desplegado en un dominio distinto.
- `render.yaml` no fue validado por Render; no se comprobó que el plan
  contratado admita `preDeployCommand`.
- No se probó Caddy sirviendo el visor PDF real; la CSP se verificó de forma
  estática y el visor con blob ya existía.
- `/api/health/ready` se probó con la BD aislada y con un fallo simulado, no
  con caídas reales de red.
- No se hicieron pruebas de carga, concurrencia, memoria ni escalado
  horizontal. El limitador de login sigue siendo por proceso.
- No se ejecutó la imagen del backend con un `DATABASE_URL` real de Supabase.

## 6. Riesgos y pendientes antes de declarar staging operativo

1. Validar `init_db_cloud.sh` y `release.sh` contra Supabase staging real.
2. Ejecutar `backup.sh` real y probar restauración en un entorno desechable.
3. Verificar en Render que `preDeployCommand` corre antes del arranque y que
   el health check usa `/api/health/ready`.
4. Confirmar que el frontend estático usa la URL exacta del API en
   `VITE_API_BASE_URL` y que CORS sólo admite ese origen.
5. Revisar logs y cabeceras en el dominio real, incluida la CSP Report-Only.
6. Probar con datos ficticios el flujo completo de orden, publicación, PDF y
   visor antes de cualquier uso clínico.
