# Paso 2 — protección de restauración y separación de privilegios

Fecha de cierre: 26 de noviembre de 2026 (America/La_Paz).

Estado: **completado, con luz verde para iniciar el Paso 3 (I-03)**.

Dependencia: [PASO1 AUDITORIA.md](<PASO1 AUDITORIA.md>) cerró I-01 y autorizó avanzar a I-02.

## Objetivo alcanzado

El respaldo y la restauración dejaron de depender de un destino implícito. La recuperación se ejecuta en una tercera instancia PostgreSQL, separada tanto de la base activa como de `db_test`, y la identidad cotidiana de la aplicación ya no utiliza la cuenta administrativa de migración.

No se imprimieron contraseñas, cadenas de conexión, pacientes, resultados ni snapshots durante las verificaciones.

## Implementación realizada

### Entorno de recuperación

- `compose.recovery.yml` define `db_recovery`, una red interna y un volumen exclusivos, sin publicar puertos al host.
- `backend/Dockerfile.recovery` construye la herramienta de restauración con PostgreSQL 16 y Python.
- `backend/app/core/recovery_safety.py` exige exactamente el entorno, host, puerto, base y usuario de recuperación, además de la confirmación `RESTORE_LIS_RECOVERY`.
- `scripts/recovery_runtime.py` vuelve a validar la identidad de la base conectada antes de ejecutar `pg_restore` y usa una sola transacción, `--exit-on-error`, sin propietarios ni privilegios del origen.
- `scripts/restaurar.sh` exige `--archive`, `--target lis_recovery` y `--confirm RESTORE_LIS_RECOVERY`; sólo admite un archivo regular, no simbólico, no vacío y con nombre `lis_YYYYMMDD_HHMMSS.dump` dentro de `backups/`.
- `.env.recovery.example` documenta las variables permitidas. La credencial real queda en `.env.recovery`, ignorada por Git y con modo `0600`.

Ejemplo de uso seguro:

```bash
./scripts/restaurar.sh \
  --archive backups/lis_YYYYMMDD_HHMMSS.dump \
  --target lis_recovery \
  --confirm RESTORE_LIS_RECOVERY
```

Un destino `lis`, `lis_test`, una ruta fuera de `backups/`, un enlace simbólico, un archivo vacío o una confirmación distinta se rechazan antes de levantar Compose o ejecutar `pg_restore`.

### Separación de la identidad de ejecución

La revisión encontró que la identidad histórica `lis_app` era superusuario y también podía crear bases, roles, replicar y omitir RLS. Esa cuenta se conserva exclusivamente para migraciones y aprovisionamiento; ya no es la conexión cotidiana del backend.

- `backend/app/core/provision_runtime.py` crea o ajusta `lis_runtime` con `NOSUPERUSER`, `NOCREATEDB`, `NOCREATEROLE`, `NOREPLICATION` y `NOBYPASSRLS`.
- La identidad de ejecución recibe `CONNECT`, uso del esquema, DML sobre las tablas, uso/lectura de secuencias y ejecución de funciones; no recibe propiedad de objetos ni facultades administrativas.
- `backend/alembic/env.py` prefiere `MIGRATION_DATABASE_URL` para Alembic.
- `backend/Dockerfile` migra con la identidad administrativa, aprovisiona `lis_runtime`, elimina del entorno del proceso las variables administrativas y luego inicia Uvicorn.
- `docker-compose.yml` carga la configuración cotidiana desde `.env.runtime` y entrega por separado la URL de migración durante el arranque.
- `.env.runtime.example` y `backend/.env.example` documentan la separación. El archivo `.env.runtime` real está ignorado por Git y tiene modo `0600`.

La aplicación arrancó correctamente con esta separación. Se comprobó desde el entorno del proceso principal que `MIGRATION_DATABASE_URL` y `POSTGRES_PASSWORD` no permanecen disponibles para Uvicorn.

## Restauraciones ejecutadas

### Prueba de respaldo histórico

Se restauró el respaldo anterior `backups/lis_20261126_153859.dump` en la instancia aislada. `pg_restore` terminó correctamente en 0,749 segundos y Alembic reportó `0021_unidades_coagulacion`, que era la revisión contenida en esa copia. Esto confirmó que una copia histórica no se confunde con el estado actual.

### Prueba de respaldo actual

Se generó y validó la copia:

- Archivo: `backups/lis_20261127_021356.dump`.
- Hora local de creación: 26 de noviembre de 2026, 22:13:57 (UTC-4); el nombre del contenedor usa UTC.
- Tamaño: 146339 bytes.
- SHA-256: `36ea78bed5330d683ed8243b812c278f817ea04415697e693c8a8deed2a37e1f`.
- Lectura previa con `pg_restore --list`: correcta.
- Restauración completa: correcta, en 1,278 segundos.
- Revisión restaurada: `0023_roles_clinicos (head)`.

La duración anterior mide el `pg_restore` de esta copia y este equipo; todavía no constituye un RTO contractual. El RPO observado corresponde al instante de esa copia, no a una política formal de retención.

## Verificaciones posteriores a la restauración

| Verificación | Resultado |
|---|---|
| Identidad exacta del host, base y usuario de recuperación | Correcta |
| Alembic en `0023_roles_clinicos (head)` | Correcto |
| Cuatro roles definitivos y `ck_roles_definitivos` | Presentes |
| Trigger `trg_proteger_informe` | Presente |
| Relaciones lógicas críticas sin huérfanos en la muestra agregada | Correcto |
| Conteos agregados de tablas críticas entre origen y copia | Coinciden |
| Hashes canónicos recalculados dentro de recuperación | Coinciden |
| Intento de modificar el snapshot protegido | Rechazado y revertido |
| Intento de eliminar un informe | Rechazado y revertido |
| `lis_runtime` intenta `CREATE DATABASE` | Rechazado |
| `lis_runtime` intenta `CREATE ROLE` | Rechazado |
| `lis_runtime` intenta desactivar triggers por `session_replication_role` | Rechazado |
| Reinicios inesperados del backend tras el cambio | Ninguno |

Después de comprobar la recuperación, el proyecto Compose de recuperación se desmontó con su red y volumen. Los archivos de respaldo permanecen; la base temporal restaurada no.

## Pruebas automatizadas y comprobaciones estáticas

Se añadieron y ejecutaron:

- `backend/tests/test_recovery_safety.py`: cuatro casos de guardas de recuperación.
- `backend/tests/test_runtime_role.py`: tres casos para separar URL administrativa y URL cotidiana.
- `backend/tests/test_test_safety.py`: cinco casos de aislamiento de pruebas, reejecutados como regresión.

Resultado conjunto: **12 de 12 pruebas correctas**.

También finalizaron correctamente la validación de sintaxis de `scripts/restaurar.sh`, la compilación de los módulos Python modificados y `git diff --check`.

## Problemas encontrados y abordados

1. **La cuenta activa tenía privilegios administrativos.** Se separaron migración y ejecución, se probaron denegaciones reales y se conservó el DML requerido por la aplicación.
2. **La restauración aceptaba un destino implícito y un motor fijo.** Ahora requiere destino, confirmación y archivo exactos, y selecciona de forma controlada Podman o Docker.
3. **Inspeccionar o desmontar el Compose exigía variables de restauración.** El Compose admite valores inertes para tareas de inspección; el ejecutor vuelve a rechazarlos antes de restaurar.
4. **Un respaldo legible podía confundirse con uno recuperable.** El cierre exige restauración real, revisión Alembic, integridad, hashes y controles de inmutabilidad.

## Pendientes que no bloquean el Paso 3

- Definir y probar copia externa/off-site, cifrado, rotación y retención de respaldos.
- Acordar RPO y RTO del laboratorio y medirlos con un volumen representativo.
- Integrar una prueba periódica de recuperación en operación, sin utilizar información clínica real en evidencias o capturas.
- Resolver durante I-03 los tres fallos de línea base heredados ya clasificados en Paso 1: semántica de `NITRITOS`, estado ORM de una fixture y validación temporal de JWT. No fueron causados por este cambio.

## Decisión de cierre

**Luz verde para Paso 3 / I-03.** Existe una restauración actual ejecutada en un entorno separado, los destinos peligrosos fallan antes de `pg_restore`, la cuenta cotidiana carece de facultades administrativas y las reglas de roles e inmutabilidad sobrevivieron a la restauración.

La siguiente iteración debe construir la línea base reproducible de cálculo, contratos API, permisos, concurrencia e informes. No corresponde todavía iniciar la reorganización extensa de carpetas o CSS.
