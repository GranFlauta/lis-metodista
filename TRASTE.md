# Registro de cambios de la asistencia

Este archivo documenta las modificaciones realizadas por la asistencia durante
la solicitud de rendimiento, autenticación e impresión de informes. El árbol de
trabajo ya contenía cambios locales y archivos sin seguimiento antes de esas
modificaciones. El rollback conserva esos cambios previos y no restaura archivos
completos desde Git.

## Cambios realizados

- Autenticación: se añadió comprobación global de `Origin`, comparación con
  `X-Forwarded-Host`/`X-Forwarded-Proto`, excepción de `refresh`/`logout` y, al
  final, headers reenviados por el proxy Vite. La comprobación global bloqueó
  peticiones legítimas de login y heartbeat con `403`.
- Salud y medición: se añadió `/health`, readiness de BD/Alembic y tiempos
  `Server-Timing` sin cuerpos ni datos de pacientes.
- Sesión y permisos: se modificaron claims JWT, bloqueo del login, locking del
  heartbeat, acceso de solo lectura y reglas para cálculo/vista previa.
- Captura: se intentó optimizar la consulta del guardado y reutilizar la
  evaluación para evitar consultas y cálculos repetidos.
- Informes: se habilitó el PDF de `RECICLAJE` con marca `NO OFICIAL / NO
  APROBADO`, con auditoría y cambios asociados de presentación.
- Operación y documentación: se añadieron CSP, timeout de conexión, permisos
  restrictivos para respaldos y cambios de README/decisiones.
- Pruebas: se añadieron o ampliaron pruebas de roles, health, origen, guardado y
  PDF.

## Dependencias

- Se cambió `backend/requirements.txt` de `opentelemetry-api==1.45.1` a
  `1.45.2`; ese cambio se revierte como parte de esta solicitud.
- Durante la auditoría de dependencias anterior se elevó Vite de `^5.4.0` a
  `^6.4.6` y esbuild del lockfile de `0.21.5` a `0.25.12`. Fue un cambio de
  frontend no relacionado con los fallos del backend; el rollback anterior lo
  omitió por error. Sigue pendiente decidir/revertir ese bump de dependencias.
- No se instalaron paquetes del sistema operativo ni se aplicaron migraciones.
  La compilación del frontend posterior al rollback pasó. La prueba PDF no pudo
  iniciar porque el Python disponible no tiene instalado `Pillow` (`PIL`); no
  se instalaron dependencias.

## Archivos tocados por esta asistencia

- `backend/app/api/auth.py`
- `backend/app/api/deps.py`
- `backend/app/api/informes.py`
- `backend/app/core/database.py`
- `backend/app/core/security.py`
- `backend/app/main.py`
- `backend/app/reports/assets/marca-agua-no-aprobado.svg`
- `backend/app/reports/pdf.py`
- `backend/app/reports/templates/informe.html`
- `backend/app/services/evaluacion_service.py`
- `backend/requirements.txt`
- `backend/tests/test_fase_4_informes.py`
- `backend/tests/test_health.py`
- `backend/tests/test_pdf_report.py`
- `backend/tests/test_roles_clinicos.py`
- `docs/AVANCE/PASO3 AUDITORIA.md`
- `docs/AVANCE/TESTING QUALITY/09_RENDIMIENTO_CONCURRENCIA_AUTENTICACION.md`
- `docs/DECISIONES.md`
- `docs/PLAN_EJECUCION_AUDITORIA_LIS.md`
- `frontend/Caddyfile`
- `frontend/src/features/informes/InformeDetallePage.tsx`
- `frontend/src/features/ordenes/CapturaResultadosPage.tsx`
- `frontend/vite.config.ts`
- `README.md`
- `scripts/backup.sh`

La prueba temporal `backend/tests/test_health.py` y el informe de avance de
rendimiento fueron creados y retirados durante el rollback. Otros archivos
eliminados o sin seguimiento antes de esta tarea se preservan.

## Rollback selectivo completado

- Se retiraron el middleware global de origen/timing, la readiness `/health` y
  los cambios adicionales de JWT, login y heartbeat atribuibles a esta
  asistencia.
- Se retiró la optimización del servicio de evaluación, conservando el soporte
  previo de `id_edicion` y V2/V3.
- Se retiró la impresión PDF de `RECICLAJE` en el endpoint y la interfaz. La
  plantilla preliminar conserva la marca existente `NO APROBADO`; el SVG volvió
  a su contenido anterior.
- Se retiraron las pruebas añadidas para imprimir Reciclaje y la prueba temporal
  de health (`backend/tests/test_health.py`, creada y luego retirada).
- Se restauraron CSP, timeout, permisos de backup, README y dependencias
  modificadas por esta asistencia, sin restaurar archivos completos desde Git.
- Se eliminó el informe de avance de rendimiento creado durante esta asistencia.
  [PASO3 AUDITORIA.md](docs/AVANCE/PASO3%20AUDITORIA.md) queda marcado como
  evidencia histórica, no como estado actual.
- Se conservaron los cambios previos al inicio de esta tarea, incluidos el
  flujo de ediciones V2/V3, la migración `0028` y los artefactos locales de
  auditoría. No se puede atribuir ni revertir con seguridad el estado amplio del
  árbol completo.

El `400` de guardado/cálculo/vista previa y el `detail: "Not Found"` reportados
no llegaron a diagnosticarse ni a recibir un cambio de código específico. No se
ejecutaron migraciones, bootstrap ni pruebas contra una base de datos.
