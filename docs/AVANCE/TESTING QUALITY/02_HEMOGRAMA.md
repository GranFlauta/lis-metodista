# Testing Quality 02 — Hemoglobina estimada en Hemograma

## Novedad implementada

`HEMOGRAMA/HEMOGLOBINA` conserva dos decimales. La fórmula autorizada continúa siendo:

```text
0.32 × Hematocrito
```

Caso de aceptación principal: Hematocrito `39` produce `12.48 g/dL`. Glóbulos Blancos `5000` puede formar parte de la captura, pero no participa en la fórmula.

## Archivos relacionados

### Catálogo, cálculo y migración

- `backend/app/catalog/definitions.py`
- `backend/app/calculation/engine.py`
- `backend/app/services/evaluacion_service.py`
- `backend/alembic/versions/0024_precision_hemoglobina.py`
- `db/init/002_seed_catalogo.sql`

### API, presentación e informe

- `backend/app/api/resultados.py`
- `backend/app/services/informes_service.py`
- `backend/app/reports/presentation.py`
- `backend/app/reports/pdf.py`
- `frontend/src/utils/formatoNumerico.ts`
- `frontend/src/features/ordenes/CapturaResultadosPage.tsx`

### Pruebas existentes

- `backend/tests/test_hemograma_precision.py`
- `backend/tests/test_calculo_y_catalogo.py`
- `backend/tests/test_evaluacion.py`
- `backend/tests/test_resultados_api.py`
- `frontend/tests/formatoNumerico.test.mjs`

### Decisiones y avance

- `docs/DECISIONES.md`, D3-15
- `docs/AVANCE/PASO7 HEMOGRAMA.md`

## Mapa completo de conexiones

### Recorrido de cálculo y presentación

```text
definitions.py (fórmula + decimales)
  -> scripts/generar_seed_sql.py -> db/init/002_seed_catalogo.sql
  -> parametros.formula_expresion / parametros.decimales
  -> calculation/engine.py (Decimal)
  -> evaluacion_service.py
  -> CapturaOrdenResponse / OpenAPI / captura.ts generado
  -> resultados.ts -> CapturaResultadosPage.tsx
  -> formatoNumerico.ts (sólo representación)
  -> informes_service.py -> snapshot_json
  -> presentation.py -> pdf.py -> informe.html
```

`backend/alembic/versions/0024_precision_hemoglobina.py` alinea bases ya
existentes con `decimales=2`; el seed cubre instalaciones nuevas. Ninguno de
los dos sustituye a `definitions.py` como fuente clínica versionada.

### Contratos que no deben romperse

| Frontera | Contrato relevante | Invariantes de Hemoglobina |
|---|---|---|
| Catálogo → motor | `Parametro.formula_expresion`, `Parametro.decimales` | Fórmula `0.32 * HEMATOCRITO`, precisión 2, evaluación con `Decimal` |
| Motor → evaluación | resultado o motivo no calculable | Falta de Hematocrito produce `None`/«No calculable», nunca `0` |
| Evaluación → HTTP | `ParametroCaptura` en `schemas/resultado.py` | `valor` es string decimal, `es_calculado=true`, `calculable`, `motivo_no_calculable` y `decimales=2` coherentes |
| OpenAPI → TypeScript | `generar_tipos_captura.py` → `api/generated/captura.ts` | El frontend consume el resultado; nunca envía `HEMOGLOBINA` en `valores` |
| TypeScript → pantalla | `formatearResultadoClinico` | Cambia sólo separador/representación; no recalcula ni redondea clínicamente |
| Publicación → PDF | `snapshot_json` → `presentation.py`/`pdf.py` | `12.48` permanece en snapshot y sólo puede visualizarse `12,48` según configuración |

Un cambio Pydantic exige regenerar el contrato y comprobar
`backend/tests/test_contrato_openapi.py`. Una modificación de fórmula o
decimales exige editar `definitions.py`, regenerar seed y crear una migración
nueva para bases existentes; no se modifica `0024` después de aplicarla.

### APIs incluidas y efecto

| Método y ruta | Cliente frontend | Relación con el cálculo |
|---|---|---|
| `GET /api/configuracion/laboratorio` | `getConfiguracionLaboratorioApi` | Obtiene separador decimal; no altera el valor clínico |
| `GET /api/ordenes/{id}` | `obtenerOrdenApi` | Cabecera y estado de trabajo |
| `GET /api/ordenes/{id}/captura` | `getCapturaOrdenApi` | Evalúa el borrador persistido y devuelve Hemoglobina calculada |
| `POST /api/ordenes/{id}/calcular` | `calcularResultadosApi` | Simula con el Hematocrito actual sin persistir |
| `PUT /api/ordenes/{id}/resultados` | `guardarResultadosApi` | Persiste entradas y calculados en una transacción de guardado |
| `POST /api/ordenes/{id}/resultados/confirmar-defectos` | `confirmarDefectosApi` | Sólo aplica a valores virtuales; no convierte Hemoglobina en entrada |
| `POST /api/ordenes/{id}/vista-previa` | `generarVistaPreviaApi` | Render preliminar con valores locales evaluados, sin folio |
| `POST /api/ordenes/{id}/publicar` | `publicarOrden` | Congela el resultado evaluado en informe oficial |
| `GET /api/informes/{folio}/vista-previa` y `/pdf` | `api/informes.ts` | Lee la precisión congelada; no recalcula con `0024` ni catálogo actual |

`backend/app/api/resultados.py` valida que un cliente no modifique un
`tipo_campo=CALCULADO`. `backend/app/api/ordenes.py` delega la publicación a
`backend/app/services/informes_service.py`.

### Persistencia y relaciones

| Archivo/modelo | Tablas/campos | Comprobación esencial |
|---|---|---|
| `backend/app/models/catalog.py` | `estudios`, `estudio_versiones`, `parametros`, `rangos_referencia` | La orden referencia una versión; `decimales` y fórmula proceden del catálogo |
| `backend/app/models/order.py` | `ordenes`, `orden_estudios` | `id_estudio_version` conserva la definición asignada |
| `backend/app/models/result.py` | `resultados_borrador.valor_numerico`, `es_calculado`, `calculable` | PostgreSQL `Numeric`, sin conversión a `float`; `12.48` persiste exactamente |
| `backend/app/services/evaluacion_service.py` | evaluación, normalización y persistencia | Recalcula dependencias y limpia calculados cuando falta la entrada |
| `backend/app/models/report.py` | `folios`, `informes.snapshot_json`, `snapshot_sha256`, `informe_eventos` | Informes anteriores a `0024` quedan intactos |

### Archivos vecinos que pueden verse afectados

- `frontend/src/features/ordenes/captura/estadoCaptura.ts` debe ignorar
  calculados como entradas editables y preservar el cero válido.
- `frontend/src/features/ordenes/captura/controlSolicitudes.ts` protege el
  orden de respuestas al cambiar Hematocrito rápidamente.
- `frontend/src/features/ordenes/CapturaResultadosPage.tsx` arma payloads sólo
  con códigos admitidos por backend y muestra la salida como sólo lectura.
- `backend/tests/test_evaluacion.py` y `test_resultados_api.py` cubren el motor
  común y concurrencia; una regresión aquí puede afectar todos los estudios
  calculados, no sólo Hemograma.

Glóbulos Blancos participa en otros cálculos del diferencial, pero no en la
fórmula de Hemoglobina. La prueba con `5000` sirve para verificar aislamiento,
no para agregar una dependencia.

## Precondiciones especiales

- Confirmar que `definitions.py` declara `HEMOGLOBINA` con `decimales=2`.
- Confirmar que el seed generado también contiene `decimales=2`.
- No aceptar `1` ni `6`: ambos contradicen D3-15.
- Preparar la base test desde cero para comprobar la cadena seed → Alembic.

## Pruebas automatizadas a ejecutar

### HQ-A01 — motor Decimal y fuente de verdad

```bash
podman compose -p lis-audit-test --env-file .env.test -f compose.test.yml run --rm tests \
  tests.test_hemograma_precision.PrecisionHemoglobinaTests \
  tests.test_calculo_y_catalogo.TestFormulas.test_hemograma_estimados \
  -v
```

Resultados esperados:

| Hematocrito | Hemoglobina esperada |
|---:|---:|
| 39 | `12.48` |
| 40 | `12.80` |
| 45 | `14.40` |

- se usa `Decimal`, nunca `float`;
- no cambia la fórmula;
- Glóbulos Blancos no afecta Hemoglobina;
- sin Hematocrito no se inventa cero.

### HQ-A02 — API, persistencia, snapshot y PDF

```bash
podman compose -p lis-audit-test --env-file .env.test -f compose.test.yml run --rm tests \
  tests.test_hemograma_precision.PrecisionHemoglobinaApiTests.test_api_y_persistencia_conservan_12_48 \
  -v
```

Resultados esperados:

- API devuelve `valor="12.48"` y `decimales=2`;
- PostgreSQL conserva `Decimal("12.48")`;
- el snapshot publicado contiene `12.48`;
- con separador coma, el PDF imprime `12,48`;
- el valor no aparece como `12.5`, `12.480000` ni un número binario aproximado.

### HQ-A03 — bases existentes e inmutabilidad

```bash
podman compose -p lis-audit-test --env-file .env.test -f compose.test.yml run --rm tests \
  tests.test_hemograma_precision.PrecisionHemoglobinaApiTests.test_migracion_preserva_filas_y_snapshot_y_recalcula_el_borrador_al_usarlo \
  -v
```

Resultados esperados:

- `0024` puede ejecutarse dos veces sin divergencia;
- la migración cambia sólo la precisión del catálogo;
- una fila borrador histórica `12.5` no se reescribe durante la migración;
- al reabrir se evalúa `12.48` y el siguiente guardado lo persiste;
- `snapshot_json` y `snapshot_sha256` oficiales permanecen idénticos.

### HQ-A04 — concurrencia y recálculo

```bash
podman compose -p lis-audit-test --env-file .env.test -f compose.test.yml run --rm tests \
  tests.test_evaluacion.TestEvaluacionServicio.test_10_hemograma_calculados_y_recalculo \
  tests.test_resultados_api.TestResultadosAPI.test_24_concurrencia_dos_put_simultaneos \
  -v
```

Resultados esperados:

- cambiar Hematocrito recalcula GR y Hb coherentemente;
- borrar Hematocrito elimina los calculados dependientes;
- dos PUT concurrentes terminan sin error 500;
- el resultado final de Hemoglobina mantiene dos decimales.

### HQ-A05 — formato frontend

```bash
cd frontend
node --test tests/formatoNumerico.test.mjs
```

Resultados esperados:

- `12.48` se presenta `12,48` con coma;
- `12.48` permanece `12.48` con punto;
- no hay redondeo adicional en TypeScript.

## Pruebas manuales

### HQ-M01 — captura principal

1. Crear una orden ficticia con Hemograma.
2. Capturar Glóbulos Blancos `5000`.
3. Capturar Hematocrito `39`.
4. Esperar cálculo y guardado.
5. Recargar la pantalla.

Resultado esperado: Hemoglobina estimada muestra `12,48` o `12.48` según configuración, sigue siendo sólo lectura y reaparece igual tras recargar.

### HQ-M02 — ausencia de entrada

Borrar Hematocrito y conservar Glóbulos Blancos.

Resultado esperado: Hemoglobina no se calcula con GB; aparece esperando datos o se omite del informe, nunca `0`.

### HQ-M03 — informe histórico

Consultar un informe ficticio publicado antes del cambio y uno posterior.

Resultado esperado: el anterior conserva exactamente su presentación congelada; el nuevo usa dos decimales. Ninguna consulta modifica hash ni versión.

## Criterios de rechazo

- `float`, `eval` o fórmula duplicada en frontend;
- cambio de la fórmula o de rangos sin autorización clínica;
- seis decimales visibles o redondeo a uno;
- reescritura masiva de borradores durante Alembic;
- cambio en un snapshot con folio;
- migración aplicada fuera de una base `_test` durante QA.

## Resultado final esperado

La misma entrada produce el mismo Decimal en motor, API, BD, captura, snapshot y PDF; los informes históricos permanecen inmutables.
