# Paso 4 — I-06: contrato de captura tipado y metadatos coherentes

Fecha de cierre: 27 de noviembre de 2026 (America/La_Paz).

Estado: **completado**. I-07 se trasladó al registro de pendientes por decisión del propietario; la ejecución activa continúa con I-08.

Dependencias:

- [PASO1 AUDITORIA.md](<PASO1 AUDITORIA.md>) aisló la base de pruebas y cerró I-04/I-05.
- [PASO2 AUDITORIA.md](<PASO2 AUDITORIA.md>) protegió la restauración y separó privilegios.
- [PASO3 AUDITORIA.md](<PASO3 AUDITORIA.md>) estableció la línea base de 297 pruebas.
- Este paso atiende H-08 y H-09 de `PLAN_EJECUCION_AUDITORIA_LIS.md`, sección 9, iteración I-06.

Los trabajos prorrogados se registran en [PENDIENTES_AUDITORIA_LIS.md](<PENDIENTES_AUDITORIA_LIS.md>), sin modificar el plan maestro.

## Objetivo alcanzado

FastAPI describe y valida ahora la respuesta común que consumen captura, cálculo, guardado y confirmación de defectos. React dejó de mantener una copia manual de ese DTO: utiliza tipos generados desde el OpenAPI local.

La generación no necesita habilitar `/docs` ni `/openapi.json` en producción. El proceso importa la aplicación local, toma el esquema en memoria y genera sólo el grafo de tipos alcanzable desde `CapturaOrdenResponse`.

## Cambios realizados

### Contrato backend

`backend/app/schemas/resultado.py` incorpora modelos estrictos para:

- orden, paciente y modo sólo lectura;
- estudios, secciones, columnas y parámetros;
- referencias y banderas;
- serología estructurada, reactivos y presentación final;
- muestras seriadas y su estado de completitud;
- curva de tolerancia, filas, instantes e intervalos;
- sumas, validaciones y completitud global.

Los tipos clínicos canónicos son `NUMERICO`, `SELECCION`, `TEXTO_LIBRE`, `RECUENTO_MICROSCOPICO`, `FECHA` y `CALCULADO`. Valores, límites, sumas e intervalos decimales continúan como texto; la ausencia continúa como `null`. No se introdujo `float` ni aritmética clínica frontend.

`backend/app/api/resultados.py` aplica `CapturaOrdenResponse` a:

- `GET /api/ordenes/{id}/captura`;
- `POST /api/ordenes/{id}/calcular`;
- `PUT /api/ordenes/{id}/resultados`;
- `POST /api/ordenes/{id}/resultados/confirmar-defectos`.

Los cuatro recorridos conservan sus permisos y efectos diferentes. El modelo sólo unifica la forma de salida. `evaluar_captura_orden` declara `solo_lectura=false` y el GET lo reemplaza según autor/rol, por lo que la propiedad ya no aparece únicamente en una de las respuestas.

### Generación TypeScript reproducible

`scripts/generar_tipos_captura.py`:

- obtiene OpenAPI directamente de la aplicación local;
- sigue referencias desde `CapturaOrdenResponse`;
- produce `frontend/src/api/generated/captura.ts` con una huella SHA-256 del esquema relevante;
- ofrece `--check`, que devuelve error si el archivo versionado está ausente o desactualizado;
- no consulta red ni imprime secretos o contenido clínico.

`frontend/src/api/resultados.ts` conserva los helpers de transporte escritos a mano y reexporta el DTO generado. Se eliminaron las interfaces duplicadas de respuesta.

### Alineación de controles de selección

La captura genérica ya no ofrece un campo de texto libre junto al selector de un parámetro `SELECCION`. Presenta únicamente las opciones entregadas por la API y la opción vacía «Sin usar».

Si una base existente contiene un texto histórico que ya no está entre las opciones de su versión, se muestra como «valor histórico» para no ocultarlo. No se incorpora como una opción nueva ni se reescribe automáticamente. Si el operador decide modificarlo, el backend exige una opción vigente.

El estado visual `PUBLICADA` dejó de introducirse artificialmente en `CapturaOrdenResponse`: pertenece al detalle de la orden y a la respuesta de publicación. Esta separación fue descubierta por el tipo generado.

## Compatibilidad con bases existentes

I-06 **no agrega migración Alembic, no cambia tablas y no actualiza filas**. La base activa comprobada anteriormente en `0023_roles_clinicos` no necesita transformación de datos para este contrato.

Se conservan las reglas de lectura histórica ya existentes:

- serología admite textos de borradores anteriores y deriva una presentación sin reescribirlos;
- VDRL conserva la normalización `No reactivo/Reactivo` hacia las opciones vigentes cuando corresponde;
- Grupo/RH antiguos conservan la selección y omiten la unidad histórica en capturas nuevas;
- Parasitología seriada muestra el resultado anterior sin inventar fechas;
- informes publicados conservan su snapshot y nunca se regeneran desde el catálogo actual.

El despliegue futuro debe promover backend y frontend juntos porque el consumidor generado representa el contrato de esa misma imagen. No se debe aplicar Alembic sólo para I-06.

## Pruebas y resultados

| Control | Resultado |
|---|---:|
| Contrato común con los 13 estudios en captura/cálculo/guardado | Aprobado |
| Validación Pydantic estricta de especializaciones | Aprobado |
| Detección de TypeScript desactualizado | 2/2 |
| Suite backend completa | **300/300** |
| Prueba frontend de formato numérico | **1/1** |
| TypeScript + Vite | Build correcto, 89 módulos |
| `git diff --check` | Correcto |

La suite backend terminó en 81,235 segundos en el entorno aislado `lis-audit-test`. Ninguna prueba utilizó la base activa ni datos clínicos reales.

El fixture contractual incluye los trece estudios y todos los grupos de Inmunoserología. Comprueba explícitamente `RECUENTO_MICROSCOPICO`, serología, muestras seriadas, curva, unidad editable y que los decimales de respuesta sigan siendo texto o `null`.

## Problemas encontrados y abordados

1. **DTO abierto en backend y duplicado en frontend.** Se reemplazó por modelo Pydantic estricto y tipo generado.
2. **`RECUENTO`/`TEXTO` no coincidían con la API.** El consumidor usa ahora `RECUENTO_MICROSCOPICO`/`TEXTO_LIBRE`.
3. **El DTO manual omitía estado de muestras seriadas.** El generado incluye `utilizado`, `completo` y `resultado`.
4. **Selecciones permitían escribir valores que el backend rechazaba.** El control visual quedó limitado a opciones de catálogo sin relajar la validación.
5. **La UI mezclaba el estado de publicación con la respuesta de captura.** Se conservó en `OrdenDetalle`, su fuente correspondiente.

## Avisos no bloqueantes

Persisten los avisos ya registrados en Paso 3: `.dict()` de Pydantic, deprecaciones Starlette/httpx, conexiones psycopg detectadas abiertas al finalizar algunas pruebas y caché Fontconfig no escribible. No alteraron el resultado funcional y quedan detallados para su tratamiento futuro en `PENDIENTES_AUDITORIA_LIS.md`.

## Reversión y protección de datos

La reversión de I-06 es exclusivamente de código. No requiere downgrade ni restauración porque no hubo cambio de esquema o datos. Backend y frontend deben revertirse como una misma entrega para no recuperar los DTO manuales incompatibles.

La instancia test se detiene al finalizar la documentación y conserva su volumen aislado para la siguiente iteración. La base activa no fue consultada, migrada ni reiniciada durante I-06.

## Decisión de cierre

**I-06 queda cerrado. H-08 y H-09 están resueltos en código y cubiertos por pruebas.** I-07 y los trabajos off-site de Paso 2 permanecen deliberadamente prorrogados y centralizados en `PENDIENTES_AUDITORIA_LIS.md`. La siguiente ejecución activa es I-08, comenzando por proteger el estado asíncrono antes de extraer módulos.
