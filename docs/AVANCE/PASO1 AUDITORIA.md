# Paso 1 — decisión ejecutiva, aislamiento de pruebas y roles definitivos

Fecha de cierre: 26 de noviembre de 2026 (America/La_Paz).

Estado: **completado con luz verde para iniciar el Paso 2**. La luz verde corresponde al aislamiento de pruebas, la migración de roles y el despliegue comprobado; no significa que toda la auditoría integral ni toda la suite heredada estén cerradas.

Documento rector: [PLAN_EJECUCION_AUDITORIA_LIS.md](../PLAN_EJECUCION_AUDITORIA_LIS.md).

## 1. Decisión aplicada

Se ejecutó primero I-01, porque las pruebas de integración eliminan datos ficticios y desactivan temporalmente triggers. Esa capacidad ya no comparte instancia, volumen, red ni credenciales con la base activa. El cambio de roles solicitado se implementó y probó sobre ese entorno antes de migrar la base activa.

No se inició el reordenamiento masivo de carpetas, servicios o CSS. Esos cambios continúan detrás de la línea base y de la protección de restauración indicada en el Paso 2.

## 2. Base de pruebas separada de la activa

### Implementación

- `compose.test.yml` crea el proyecto independiente `lis-audit-test`, el servicio `db_test`, la base exacta `lis_test`, el volumen `pgdata_test` y una red interna `test_only` sin puertos publicados.
- `.env.test.example` documenta tres secretos exclusivos. El archivo local `.env.test` fue creado con modo `0600`, está ignorado por Git y sus valores no se imprimieron.
- `backend/Dockerfile.test` y `scripts/test_runtime.py` preparan y ejecutan el entorno sin usar la imagen activa.
- `backend/app/core/test_safety.py` exige simultáneamente:
  - `LIS_ENV=test`;
  - host exacto `db_test`;
  - puerto 5432;
  - base exacta `lis_test`;
  - usuario de aplicación `lis_test_app`;
  - usuario administrativo de fixtures `lis_test_admin` sólo durante bootstrap/limpieza;
  - igualdad entre `DATABASE_URL` y `TEST_DATABASE_URL` para la aplicación;
  - ausencia de query string o fragmento en los DSN.
- `backend/app/core/config.py` no carga `.env` ni `backend/.env` cuando `LIS_ENV=test`.
- `backend/tests/base.py` usa `lis_test_admin` sólo para preparar fixtures y `lis_test_app` para todas las solicitudes FastAPI.
- `scripts/crear_bd_test.sh` sólo admite el Compose aislado y dejó de operar sobre el servicio `db` activo.
- `.dockerignore` evita incorporar `.env`, respaldos y artefactos locales en el contexto de pruebas.

### Pruebas de seguridad realizadas

`backend/tests/test_test_safety.py`: **5/5 aprobadas**.

- acepta únicamente el destino aislado explícito;
- rechaza host, puerto, base, rol, query string o marcador incorrectos antes de conectar;
- impide usar el rol administrativo como conexión de aplicación;
- redacta credenciales de mensajes de error.

`backend/tests/test_roles_clinicos.py` también comprobó que `lis_test_app` se conecta realmente como `lis_test_app` a `lis_test` y no puede ejecutar `SET session_replication_role = 'replica'`.

El bootstrap completo de Alembic **0001 → 0023** se ejecutó correctamente dentro de `db_test/lis_test`.

## 3. Matriz definitiva de cuatro roles

| Rol | Trabajo clínico | Lectura/supervisión | Administración técnica |
|---|---|---|---|
| `ADMIN` | No crea órdenes, no modifica resultados y no publica | Lectura clínica completa y trazabilidad | Gestiona usuarios y configuración de sesión |
| `BIOQUIMICO` | Crea y trabaja sus órdenes; conserva las reglas existentes de colaboración/urgencia | Sus propios recorridos | Sin usuarios ni configuración técnica |
| `JEFE_BIOQUIMICO` | Trabaja como bioquímico en sus propias órdenes | Lee órdenes/resultados ajenos en modo auditado y consulta trazabilidad | Sin usuarios y sin configuración de sesión/latidos |
| `VISITANTE` | Ninguno | Sólo informes oficiales en estado `VIGENTE`, mediante el canal de consulta | Ninguno |

Los permisos se aplican en FastAPI, no sólo ocultando botones React.

### Backend

- `backend/app/core/roles.py` concentra nombres y capacidades de roles de aplicación.
- `backend/app/api/deps.py` incorpora dependencias clínicas, de trabajo y supervisión.
- Los routers clínicos rechazan `VISITANTE` incluso ante llamadas API directas.
- `backend/app/api/consulta.py` expone únicamente listado y páginas rasterizadas de informes `VIGENTE`; no devuelve snapshots, hashes ni PDF.
- `backend/app/api/trazabilidad.py` entrega actividad registrada sin valores clínicos, credenciales ni el detalle libre de los eventos.
- Cada apertura de un informe por el canal de consulta registra `CONSULTA_INFORME`.
- La supervisión de jefatura registra `SUPERVISION_CLINICA`; ADMIN conserva `ADMIN_VE_PRIVADO`.
- La jefatura no puede guardar, publicar ni alterar una orden ajena.
- ADMIN conserva lectura clínica, pero sigue sin poder crear órdenes, guardar resultados o publicar.
- `backend/alembic/versions/0023_roles_clinicos.py` crea/actualiza los cuatro roles, restringe nombres nuevos y amplía de forma conservadora las acciones admitidas en `log_seguridad`. No reasigna usuarios ni borra historia.

### Frontend

- `frontend/src/utils/roles.ts` es la única unión TypeScript de roles y capacidades visuales.
- Administración permite crear y asignar los cuatro roles.
- La jefatura dispone de trabajo propio, columna de autores, supervisión en solo lectura y trazabilidad.
- El visor se redirige a `/consulta-informes` y no recibe menús clínicos heredados.
- La consulta tiene filtros por paciente/C.I./folio, código de estudio y fechas, paginación y apertura como imágenes.
- No se muestran controles de descarga ni impresión y la vista se oculta en CSS de impresión.
- `backend/app/reports/templates/informe.html` incorpora en esas imágenes una marca visible con usuario y fecha/hora de consulta; el PDF oficial normal no recibe esa marca.

### Límite técnico expresamente documentado

Un navegador no puede impedir de forma fiable una captura hecha por el sistema operativo, una cámara u otro dispositivo. La solución implementada reduce la extracción casual —sin PDF, sin botón de descarga/impresión, imágenes sin interacción y `Cache-Control: no-store`— y aporta disuasión/trazabilidad mediante marca de agua y eventos. No se presenta como una protección absoluta contra capturas.

## 4. Error TS2882

Se añadió `frontend/src/vite-env.d.ts` con la referencia oficial a `vite/client`. Esto declara los imports de recursos de Vite y corrige el diagnóstico:

> Cannot find module or type declarations for side-effect import of './index.css'. ts(2882)

La compilación de producción `npm run build` terminó correctamente: 89 módulos transformados.

## 5. Hepatograma y despliegue activo

### Evidencia previa

La instancia activa estaba en:

- Alembic: `0021_unidades_coagulacion`;
- GOT/AST genérico: límite superior `37.0000`;
- GPT/ALT genérico: límite superior `45.0000`;
- backend en reinicio continuo porque la imagen desplegada no contenía la revisión que la BD reportaba.

### Protección y aplicación

Antes del cambio se creó y validó el respaldo:

- archivo: `backups/lis_20261126_153859.dump`;
- formato comprobado mediante `pg_restore -l`;
- SHA-256: `cfc6502a64ba88480acf2c6f74d1500d521174f859624599900fc11d2defd080`.

Se construyeron imágenes nuevas de backend y frontend. El backend ejecutó en orden:

1. `0021_unidades_coagulacion → 0022_referencias_hepatograma`;
2. `0022_referencias_hepatograma → 0023_roles_clinicos`.

### Estado comprobado posterior

- Alembic: `0023_roles_clinicos`.
- Roles: `ADMIN`, `BIOQUIMICO`, `JEFE_BIOQUIMICO`, `VISITANTE`.
- GOT/AST genérico: `40.0000`.
- GPT/ALT genérico: `40.0000`.
- Backend: `running`, contador de reinicios `0`.
- `/api/health` interno: `{"status":"ok"}`.
- Asignaciones existentes no alteradas: 1 ADMIN, 3 BIOQUIMICOS, 0 JEFE_BIOQUIMICO, 0 VISITANTE.

La creación o reasignación de personas concretas queda a la administración del sistema; la migración no adivinó quién debe ocupar cada función.

## 6. Resultados de pruebas

| Conjunto | Resultado | Interpretación |
|---|---:|---|
| Guardas puras de destino test | 5/5 | Aprobado |
| Roles, autorización, visor, marca y privilegios PostgreSQL | 12/12 | Aprobado |
| Frontend TypeScript/Vite | Build aprobado | Aprobado |
| Regresión sensible existente | 103/106 | Tres fallos de línea base clasificados |
| Hepatograma | 5/5 dentro de la regresión | 40 inclusivo y conservación aprobados |

### Tres fallos heredados que no se ocultaron

1. `test_resultados_api.test_06_validaciones_cualitativas` espera que `NITRITOS="Invalido"` sea rechazado, pero el código versionado trata los campos químicos de EGO como texto semicuantitativo de hasta 500 caracteres. La prueba y la regla actual se contradicen; no se cambió ninguna de las dos sin decisión clínica.
2. `test_sesion.test_10_sesion_expira_por_60_minutos_sin_actividad` observa una instancia ORM ya cargada sin forzar su refresco después de que otra sesión registra la revocación. La petición sí responde 401; falta alinear el fixture/consulta de comprobación.
3. `test_sesion.test_t5_02d_access_expirado_se_renueva_mientras_sesion_vigente` crea un JWT con reloj simulado futuro. `decode_access_token` desactiva `exp` de PyJWT para usar el reloj central, pero no desactiva la validación automática de `iat`, produciendo 401 antes de la validación manual.

Estos tres fallos ya están presentes en el código de referencia (`HEAD`) y no fueron introducidos por los roles. Deben corregirse como parte de la línea base I-03, con una decisión clínica para EGO y una corrección acotada del reloj de sesión; no bloquean el inicio de la protección de restauración I-02.

## 7. Problemas encontrados y abordados

| Problema | Tratamiento en este paso |
|---|---|
| Tests capaces de limpiar datos usando el Compose principal | Instancia, credenciales, red y volumen separados; guardas previas a conexión |
| Credenciales completas en algunos errores | Redacción de DSN |
| Aplicación de test podía usar rol con capacidad de fixtures | Separación `lis_test_app` / `lis_test_admin` y prueba negativa de elevación |
| Imagen backend no contenía la revisión activa | Rebuild y despliegue conjunto de código/migraciones |
| GOT/GPT divergentes | `0022` aplicada y comprobada en 40/40 |
| Sólo dos roles tipados y autorizados | Matriz de cuatro roles en BD, backend, frontend y pruebas |
| Visor podía confundirse con acceso clínico completo | Canal exclusivo `VIGENTE`, sin PDF/snapshot/versiones |
| TS2882 del import CSS | Referencia `vite/client` y build aprobado |
| Hoja global `index.css` sobrecargada | No se refactorizó todavía; se añadió sólo un módulo CSS aislado para la pantalla nueva |

## 8. Métricas y seguridad: alcance real de este paso

Se implementaron controles comprobables y sus pruebas, pero **no** se declaró terminada I-07 ni se instaló una plataforma de métricas. En este paso son evidencias medibles: rechazos del preflight, revisión Alembic, salud, reinicios, resultados de autorización y conteos agregados por rol. Los contadores operativos persistentes propuestos en el plan se evaluarán después de cerrar la línea base, sin etiquetas con pacientes, folios, valores, tokens o DSN.

## 9. Luz verde para el Paso 2

**Sí, hay luz verde para iniciar Paso 2 (I-02: protección de restauración y privilegios).**

Condiciones cumplidas:

- destino de integración independiente y comprobado;
- migraciones 0001–0023 reproducidas en test;
- respaldo previo de la base activa creado y estructuralmente legible;
- permisos de aplicación separados de permisos de fixtures;
- cuatro roles probados en backend y frontend;
- despliegue activo estable y revisión/rangos verificados.

Condiciones que siguen abiertas y no deben confundirse con bloqueo del Paso 2:

- probar una restauración completa en una tercera instancia de recuperación;
- corregir `scripts/restaurar.sh`, que todavía usa Docker, destino implícito y `--clean`;
- cerrar los tres fallos de línea base antes de una refactorización arquitectónica amplia;
- inventariar endpoints, estudios y CSS para los pasos posteriores.
