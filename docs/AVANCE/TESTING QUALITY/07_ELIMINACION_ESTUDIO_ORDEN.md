# Testing Quality 07 — Eliminación de estudio y descarte de orden

Fecha de implementación y validación: 28 de noviembre de 2026
(America/La_Paz).

Estado: **validación automatizada aprobada; recorrido real de navegador
pendiente en P-07**.

## Novedad implementada

El tercer caso de uso backend extraído de `api/ordenes.py` corresponde a:

```text
DELETE /api/ordenes/{id}/estudios/{id_estudio}
```

El servicio `eliminar_estudio_borrador` conserva dos salidas:

1. si quedan estudios, elimina sólo el seleccionado y devuelve la orden;
2. si era el último, registra `borradores_descartados` y elimina físicamente la
   orden borrador con sus hijos.

En frontend, la acción espera el autoguardado antes del DELETE y el contrato TS
describe ahora los campos reales `mensaje`, `orden_cancelada`,
`orden_descartada` y `orden`.

## Mapa completo de conexiones

```text
CapturaResultadosPage::handleEliminarEstudio
  -> detener debounce cálculo/guardado
  -> ejecutarGuardado
      -> PUT /api/ordenes/{id}/resultados
      -> éxito: continuar / fallo: no eliminar
  -> eliminarEstudioDeOrdenApi
  -> DELETE /api/ordenes/{id}/estudios/{id_estudio}
  -> api/ordenes.py::eliminar_estudio_de_orden
  -> orden_estudios_service.py::eliminar_estudio_borrador
      -> eliminar orden_estudios
      -> cascada grupos + resultados_borrador
      -> si quedan estudios: actualizar orden + COMMIT
      -> si no quedan: insertar borradores_descartados
                       + eliminar orden + COMMIT
  -> respuesta JSON del adaptador
  -> parcial: GET captura y reconstruir alcance
  -> total: navegar a /ordenes
```

## Archivos relacionados

### Backend directo

- `backend/app/api/ordenes.py`
- `backend/app/services/orden_estudios_service.py`
- `backend/app/models/order.py`
- `backend/app/models/result.py`
- `backend/app/schemas/orden.py` para la orden serializada
- `backend/app/core/errors.py`
- `backend/app/core/database.py`
- `backend/tests/test_fase_3_8.py`

### Backend conectado

- `backend/app/api/resultados.py`: PUT previo y GET captura posterior.
- `backend/app/services/evaluacion_service.py`: alcance antes/después y
  persistencia de resultados.
- `backend/app/services/informes_service.py`: no participa; una orden publicada
  debe recibir 409 antes de cualquier DELETE.
- `backend/app/models/report.py`: informes/folios permanecen fuera del borrado.
- `db/init/001_schema.sql`: cascadas, UNIQUE y constraint diferido que impide
  conservar una orden sin estudios.

### Frontend

- `frontend/src/api/ordenes.ts`: `EliminarEstudioResponse` y cliente DELETE.
- `frontend/src/features/ordenes/CapturaResultadosPage.tsx`: confirmación,
  guardado previo, eliminación, recarga o navegación.
- `frontend/src/features/ordenes/captura/estadoAutoguardado.ts`: detecta las
  seis categorías pendientes.
- `frontend/src/features/ordenes/captura/controlSolicitudes.ts`: invalida
  cálculos en vuelo antes del cambio estructural.
- `frontend/src/features/ordenes/captura/estadoCaptura.ts`: reconstruye el
  alcance cuando la orden continúa.
- `frontend/src/api/resultados.ts`: PUT de resultados y GET captura.
- `frontend/src/App.tsx`: bloqueo de navegación interno del data router.

## Contratos y APIs

### Response de eliminación

| Campo | Tipo | Parcial | Último estudio |
|---|---|---:|---:|
| `orden_cancelada` | boolean | `false` | `true` |
| `orden_descartada` | boolean | `false` | `true` |
| `mensaje` | string | confirmación de eliminación | explicación del descarte |
| `orden` | `OrdenResponse | null` | orden restante | `null` |

El backend continúa devolviendo un diccionario sin `response_model` específico.
El frontend ya coincide con esos nombres, pero P-17 mantiene pendiente generar
el contrato de órdenes y esta respuesta desde OpenAPI.

### Rutas conectadas

| Método y ruta | Relación | Escritura |
|---|---|---:|
| `PUT /api/ordenes/{id}/resultados` | Vacía el lote pendiente antes de borrar | Sí |
| `DELETE /api/ordenes/{id}/estudios/{id_estudio}` | Caso extraído | Sí/destructiva para borrador |
| `GET /api/ordenes/{id}/captura` | Refresca una orden que conserva estudios | No |
| `GET /api/ordenes/{id}` | Debe dar 404 después del descarte total | No |
| `POST /api/ordenes/{id}/publicar` | Flujo incompatible; PUBLICADA no se elimina | Sí, independiente |

## Persistencia y atomicidad

| Tabla | Eliminación parcial | Último estudio |
|---|---|---|
| `orden_estudios` | elimina una fila | elimina última fila y luego la orden |
| `orden_estudio_grupos` | cascada del estudio | cascada |
| `resultados_borrador` | cascada del estudio | cascada de la orden/estudios |
| `ordenes` | se conserva y actualiza fecha | eliminación física |
| `borradores_descartados` | no inserta | inserta una fila mínima de trazabilidad |
| `folios`, `informes`, `informe_eventos` | sin cambios | sin cambios |

Todo sucede en un único commit por rama. `borradores_descartados` conserva
identificadores, autor, estado y bloqueo, pero no copia resultados clínicos.

No hay Alembic, seed ni cambio de esquema. Las bases existentes no requieren
transformación.

## Permisos y errores

| Situación | Resultado esperado/comprobado |
|---|---|
| Autor, orden editable, estudio existente | HTTP 200 |
| ADMIN | HTTP 403 |
| Usuario ajeno | HTTP 404 |
| Estudio inexistente/no perteneciente | HTTP 404 |
| Orden PUBLICADA | HTTP 409 |
| Orden bloqueada | HTTP 409 por la misma validación; caso específico pendiente |

## Pruebas ejecutadas

### Backend

- prueba nueva
  `test_03b_eliminar_estudio_conserva_permisos_estado_y_cascada`: 1/1, `OK`;
- regresión `tests.test_fase_3_8`: 10/10, `OK`;
- el caso histórico `test_04_eliminar_ultimo_estudio_descarta_orden` confirmó
  404 posterior y existencia de `borradores_descartados`.

La prueba nueva comprobó 403, 404, 409, respuesta exacta, cascada de un
resultado de Hemograma y ausencia de descarte cuando permanecía Química.

### Frontend

- `npm run test:frontend`: 5/5 archivos, sin fallos;
- `npm run build`: TypeScript y Vite correctos, 96 módulos.

Vite avisó que el chunk principal supera 500 kB; se registra como deuda de
rendimiento, no como fallo de esta operación.

Las advertencias backend conocidas de Starlette/httpx, Fontconfig y recursos
psycopg permanecen en P-10.

## Pruebas de navegador pendientes

| Caso | Resultado esperado |
|---|---|
| Editar y eliminar antes de 1500 ms | PUT termina antes del DELETE |
| Fallar el PUT previo | No se envía DELETE; captura y cambios permanecen |
| Eliminar estudio parcial | GET captura no reenvía códigos ya fuera de alcance |
| Eliminar último estudio | Navega a Órdenes sin que `useBlocker` intente guardar contra una orden borrada |
| Cancelar confirmación | No hay PUT ni DELETE |
| Doble clic/reintento | No produce error 500 ni dos descartes |
| ADMIN/jefatura ajena | Sólo lectura y rechazo backend |

Usar datos ficticios y observar el orden real de peticiones en la red.

## Hallazgos y límites

- El contrato manual previo declaraba `message`, pero backend usa `mensaje`;
  quedó corregido localmente. P-17 sigue abierto para generación automática.
- El bloqueo/autoguardado ahora se integra antes del DELETE, pero su recorrido
  de navegador pertenece a P-07.
- No se ejecutó la suite backend completa.
- No se probó concurrencia de dos DELETE; debe definirse como conflicto/404
  controlado y nunca producir dos filas de descarte.

## Criterios de rechazo

- DELETE emitido aunque el guardado previo falle;
- orden sin estudios conservada fuera del flujo de descarte;
- falta o duplicación de `borradores_descartados`;
- modificación de informes con folio;
- datos hijos huérfanos;
- ADMIN/ajeno escribiendo;
- frontend leyendo `message` en vez de `mensaje`;
- declarar cubierto el navegador sólo por pasar el build.

## Resultado

La lógica destructiva del borrador reside en un caso de uso separado, el
adaptador conserva el JSON y el frontend protege el guardado previo. La matriz
automatizada está verde y P-07 conserva la verificación real de navegador.
