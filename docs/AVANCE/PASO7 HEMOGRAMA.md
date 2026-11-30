# Paso 7 — precisión de Hemoglobina estimada en Hemograma

Fecha de cierre: 27 de noviembre de 2026 (America/La_Paz).

Estado: **completado para el estudio HEMOGRAMA COMPLETO**. EGO no fue modificado en esta entrega.

## Caso y causa confirmada

Para Hematocrito `39`, la fórmula autorizada `0.32 × Hematocrito` produce `12.48 g/dL`. Glóbulos Blancos `5000` forma parte del caso informado, pero no es una entrada de esta fórmula.

La pérdida de precisión ocurría en backend antes de llegar al frontend: `HEMOGLOBINA` estaba declarada con `decimales=1` en `backend/app/catalog/definitions.py`. El motor Decimal cuantizaba y persistía `12.5`; por ello el frontend no podía recuperar el segundo decimal mediante formato visual.

## Implementación

- `definitions.py` conserva la misma fórmula y cambia exclusivamente la precisión de Hemoglobina estimada a dos decimales.
- `db/init/002_seed_catalogo.sql` fue regenerado mediante `python3 scripts/generar_seed_sql.py`; no se editó como fuente independiente.
- Alembic `0024_precision_hemoglobina` actualiza `decimales = 2` para `HEMOGRAMA/HEMOGLOBINA` en las versiones existentes del catálogo.
- La migración es idempotente y falla de forma visible si no encuentra el parámetro esperado.
- No se cambiaron rangos, obligatoriedad, otras fórmulas ni otros parámetros del Hemograma.
- Se registró la decisión clínica/técnica como D3-15 en `docs/DECISIONES.md`.

## Bases existentes e inmutabilidad

La migración modifica sólo la precisión del catálogo. No ejecuta `UPDATE` sobre resultados borrador y no toca `informes`, `folios`, `informe_eventos`, `snapshot_json` ni `snapshot_sha256`.

Un borrador previamente persistido como `12.5` conserva inicialmente esa fila. Al abrirlo, la evaluación vigente presenta `12.48` a partir de Hematocrito `39`; su siguiente guardado recalcula y persiste `12.48`. Un informe ya publicado mantiene exactamente su snapshot y hash históricos.

La migración se aplicó y comprobó sólo en `lis-audit-test/db_test/lis_test`. **No se aplicó a la base activa o de producción**; esa promoción requiere la ventana controlada P-11, respaldo verificado y ejecución de `alembic upgrade head` en el entorno autorizado.

## Pruebas incorporadas

`backend/tests/test_hemograma_precision.py` cubre:

- definición, fórmula y motor Decimal: `39 → 12.48`;
- contrato API y persistencia exacta en `valor_numerico`;
- migración ejecutada dos veces;
- ausencia de reescritura inmediata del borrador histórico;
- recálculo al reabrir y guardar;
- inmutabilidad byte a byte del snapshot y del hash de un informe oficial.

También se actualizaron las expectativas existentes de Hemograma a dos decimales y se añadió la comprobación frontend `12.48 → 12,48` o `12.48`, según el separador configurado.

## Verificación final

| Control | Resultado |
|---|---|
| Alembic desde una base test reconstruida hasta `0024` | Aprobado |
| Pruebas focalizadas de Hemograma | 5/5 aprobadas |
| Prueba concurrente afectada por la precisión | 1/1 aprobada |
| Regresión backend completa | 303/303 aprobadas |
| Pruebas frontend | 4 archivos aprobados |
| TypeScript + Vite | Build correcto, 93 módulos |
| `git diff --check` | Aprobado |

Los avisos de Fontconfig, deprecaciones de Starlette/Pydantic y `ResourceWarning` de conexiones del entorno test son preexistentes y no alteraron el resultado; continúan como deuda técnica no bloqueante.

## Reversión y despliegue

El `downgrade()` no reduce automáticamente la precisión clínica: hacerlo volvería a introducir la pérdida de información. Cualquier corrección futura debe ser una migración explícita, con decisión documentada y pruebas de historia clínica.

## Siguiente estudio autorizado

El siguiente estudio registrado es EGO, limitado a su presentación Físico/Químico/Microscópico y al comportamiento de «OTRO:». Su alcance permanece en P-15 y debe ejecutarse como una entrega independiente.
