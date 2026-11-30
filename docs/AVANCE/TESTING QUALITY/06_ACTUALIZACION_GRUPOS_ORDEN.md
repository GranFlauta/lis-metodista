# Testing Quality 06 — Actualización de grupos de un estudio

Fecha de implementación y validación: 28 de noviembre de 2026
(America/La_Paz).

Estado: **aprobado en `lis-audit-test/db_test/lis_test` para la matriz ejecutada**.

## Novedad implementada

El segundo caso de uso backend extraído de `api/ordenes.py` corresponde a:

```text
PUT /api/ordenes/{id}/estudios/{id_estudio}/grupos
```

La ruta conserva FastAPI, Pydantic y serialización. El servicio
`actualizar_grupos_estudio_borrador` concentra permisos, validación de orden,
reemplazo de grupos y commit.

No cambia contrato, URL, códigos HTTP, catálogo, esquema ni frontend.

## Mapa completo de conexiones

```text
ModalSeleccionarInmunosero / CapturaResultadosPage
  -> actualizarGruposEstudioApi
  -> PUT /api/ordenes/{id}/estudios/{id_estudio}/grupos
  -> OrdenEstudioGruposUpdateRequest
  -> api/ordenes.py::actualizar_grupos_estudio_orden
  -> orden_estudios_service.py::actualizar_grupos_estudio_borrador
  -> ordenes + orden_estudios + orden_estudio_grupos
  -> DELETE grupos anteriores + INSERT grupos nuevos + COMMIT
  -> OrdenResponse / OrdenDetalle
  -> GET /api/ordenes/{id}/captura
  -> evaluacion_service.py::obtener_parametros_alcance_orden
  -> CapturaOrdenResponse generado
  -> estadoCaptura.ts + recálculo visual
```

## Archivos relacionados

### Backend directo

- `backend/app/api/ordenes.py`
- `backend/app/services/orden_estudios_service.py`
- `backend/app/schemas/orden.py`
- `backend/app/models/order.py`
- `backend/app/models/catalog.py`
- `backend/app/core/errors.py`
- `backend/app/core/database.py`
- `backend/tests/test_fase_3_8.py`

### Backend consumidor

- `backend/app/services/evaluacion_service.py`: filtra parámetros por los grupos
  guardados y construye `grupos_seleccionados`.
- `backend/app/api/resultados.py`: captura, cálculo y guardado posteriores.
- `backend/app/services/informes_service.py`: congela sólo resultados usados al
  publicar; cambiar grupos no publica ni crea snapshot.
- `backend/app/reports/presentation.py` y `reports/pdf.py`: consumidores finales
  posteriores, no participan en este PUT.

### Frontend

- `frontend/src/api/ordenes.ts`: `actualizarGruposEstudioApi` y `OrdenDetalle`.
- `frontend/src/features/ordenes/CapturaResultadosPage.tsx`:
  `handleGuardarSubestudiosInmuno`.
- `frontend/src/features/ordenes/ModalCapturaHelpers.tsx`: selector visual.
- `frontend/src/api/resultados.ts` y `api/generated/captura.ts`: recarga del
  alcance resultante.
- `frontend/src/features/ordenes/captura/estadoCaptura.ts`: fusión del response
  sin duplicar catálogo.
- `frontend/src/features/ordenes/captura/estadoAutoguardado.ts`: coordinación de
  cambios pendientes antes de operaciones estructurales.

## Contratos y APIs

| Frontera | Contrato |
|---|---|
| Request backend | `OrdenEstudioGruposUpdateRequest { grupos: list[str] }`, campos extra prohibidos |
| Response backend | `OrdenResponse` |
| Request frontend | argumento `grupos: string[]` de `actualizarGruposEstudioApi` |
| Response frontend | `OrdenDetalle`, mantenido manualmente |
| Captura posterior | `CapturaOrdenResponse`, generado desde OpenAPI |

Rutas conectadas:

| Método y ruta | Función | Escritura |
|---|---|---:|
| `GET /api/catalogo/estudios` | Expone grupos disponibles | No |
| `POST /api/ordenes/{id}/estudios` | Alta previa del estudio parcial | Sí |
| `PUT /api/ordenes/{id}/estudios/{id_estudio}/grupos` | Caso extraído | Sí |
| `GET /api/ordenes/{id}/captura` | Verifica el nuevo alcance | No |
| `POST /api/ordenes/{id}/calcular` | Evalúa entradas del alcance nuevo | No |
| `PUT /api/ordenes/{id}/resultados` | Guarda resultados posteriores | Sí |
| `DELETE /api/ordenes/{id}/estudios/{id_estudio}` | Vecino aún monolítico | Sí |
| `POST /api/ordenes/{id}/publicar` | Flujo oficial independiente | Sí |

## Persistencia, permisos y transacción

El servicio consulta `ordenes` y `orden_estudios`, comprueba que el estudio use
`seleccion_parcial`, limpia grupos, elimina las filas anteriores de
`orden_estudio_grupos`, inserta las nuevas y ejecuta un único commit.

No modifica `resultados_borrador`. Cambiar grupos puede retirar parámetros del
alcance visible, pero este refactor conserva exactamente el comportamiento
previo; cualquier política de depuración de resultados fuera de alcance exige
decisión y prueba separadas.

Resultados esperados y comprobados:

| Situación | HTTP/efecto |
|---|---|
| Autor y grupos no vacíos | 200; reemplazo completo |
| ADMIN | 403 |
| Usuario ajeno | 404 |
| Orden/estudio inexistente | 404 |
| Estudio no parcial | 400 |
| Lista vacía o sólo espacios | 400; grupos anteriores intactos |
| Orden bloqueada/publicada | 409, pendiente de caso focalizado adicional |

No hay Alembic, seed ni cambio de base. Las tablas y restricciones existentes
se mantienen.

## Pruebas ejecutadas

- `test_02_modificar_grupos_inmunoserologia`: aprobado;
- `test_02b_modificar_grupos_conserva_permisos_y_validaciones`: aprobado;
- regresión completa `tests.test_fase_3_8`: 9/9, `OK`.

La prueba nueva confirmó permisos, rechazo de grupos vacíos, conservación de
`VIH` después del rechazo, 404 para estudio inexistente y reemplazo por `VIH` +
`PCR_SEMICUANT`.

No se ejecutó la suite backend completa ni una prueba de navegador. Los avisos
Starlette/httpx, Fontconfig y psycopg ya pertenecen a P-10.

## Deudas que no se corrigieron aquí

- pertenencia de cada grupo a la versión activa;
- grupos duplicados que pueden colisionar con la PK;
- concurrencia de dos reemplazos simultáneos;
- contrato manual `OrdenDetalle` (P-17);
- tratamiento de resultados existentes cuando un grupo sale del alcance.

Las tres primeras amplían P-16. No deben resolverse silenciosamente durante una
extracción estructural.

## Criterios de rechazo futuros

- borrar grupos anteriores antes de validar la lista nueva;
- permitir ADMIN/ajeno o modificar una orden bloqueada;
- commit parcial;
- aceptar grupos que el catálogo no reconoce sin una decisión explícita;
- borrar resultados o publicar como efecto lateral;
- duplicar grupos/opciones en TypeScript.

## Resultado

La ruta queda como adaptador HTTP y el caso de uso reside en el servicio común.
La matriz focalizada y la regresión del módulo están verdes.
