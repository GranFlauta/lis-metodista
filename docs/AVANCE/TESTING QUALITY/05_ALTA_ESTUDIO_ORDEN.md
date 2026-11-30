# Testing Quality 05 — Extracción del alta de estudio en una orden

Fecha de implementación: 28 de noviembre de 2026 (America/La_Paz).

Estado de validación: **aprobado en el entorno aislado `lis_test`**.

## Novedad implementada

El primer incremento backend de I-08 extrae el caso de uso correspondiente a:

```text
POST /api/ordenes/{id}/estudios
```

La ruta conserva validación Pydantic y serialización HTTP. El nuevo servicio
`agregar_estudio_borrador` contiene permisos, consulta de la orden, selección
de la versión activa, alta de grupos, actualización temporal y transacción.

No se modificaron URL, método, status, mensajes, request, response, tablas,
catálogo ni comportamiento intencional.

## Mapa completo de conexiones

```text
CapturaResultadosPage.tsx
  -> agregarEstudioAOrdenApi
  -> POST /api/ordenes/{id}/estudios
  -> OrdenEstudioAddRequest
  -> api/ordenes.py::agregar_estudio_a_orden
  -> orden_estudios_service.py::agregar_estudio_borrador
  -> estudios + estudio_versiones
  -> ordenes + orden_estudios + orden_estudio_grupos
  -> COMMIT
  -> api/ordenes.py::serializar_orden
  -> OrdenResponse / OrdenDetalle
  -> GET /api/ordenes/{id}/captura
  -> evaluacion_service.py
  -> CapturaOrdenResponse generado
  -> estadoCaptura.ts
  -> nueva pestaña de captura
```

### Archivos backend directos

- `backend/app/api/ordenes.py`: declara la ruta, inyecta sesión/usuario,
  transforma `OrdenEstudioAddRequest` en argumentos y serializa `OrdenResponse`.
- `backend/app/services/orden_estudios_service.py`: nuevo caso de uso y frontera
  transaccional.
- `backend/app/schemas/orden.py`: request y response públicos.
- `backend/app/models/catalog.py`: `Estudio` y `EstudioVersion`.
- `backend/app/models/order.py`: `Orden`, `OrdenEstudio` y
  `OrdenEstudioGrupo`.
- `backend/app/core/errors.py`: errores 403, 404, 409 y 400 del dominio.
- `backend/app/core/clock.py`: marca `actualizado_en` con el reloj común.
- `backend/app/core/database.py`: sesión SQLAlchemy usada por la ruta.

### Backend consumidor después del alta

- `backend/app/services/evaluacion_service.py`: usa `id_estudio_version` y
  `orden_estudio_grupos` para definir el alcance de captura.
- `backend/app/api/resultados.py`: expone GET captura, POST cálculo y PUT
  resultados para el estudio recién agregado.
- `backend/app/services/informes_service.py`: sólo incorporará el estudio si
  después tiene resultados utilizados al publicar.
- `backend/app/reports/presentation.py` y `reports/pdf.py`: proyectan el estudio
  desde la evaluación/snapshot; el alta no produce informe ni folio.

### Archivos frontend relacionados

- `frontend/src/api/ordenes.ts`: `AgregarEstudioPayload`,
  `agregarEstudioAOrdenApi` y `OrdenDetalle`.
- `frontend/src/features/ordenes/CapturaResultadosPage.tsx`:
  `handleAnadirEstudioAOrden` y `handleGuardarSubestudiosInmuno`.
- `frontend/src/api/resultados.ts`: vuelve a pedir la captura completa.
- `frontend/src/api/generated/captura.ts`: contrato generado de la captura, no
  de la respuesta de alta.
- `frontend/src/features/ordenes/captura/estadoCaptura.ts`: incorpora códigos,
  unidades y valores sin perder ediciones locales.
- `frontend/src/features/ordenes/captura/estadoAutoguardado.ts`: debe vaciar el
  lote anterior antes de un cambio estructural en una prueba futura.

## Contratos y APIs incluidas

### Contrato de alta

| Capa | Tipo | Campos relevantes |
|---|---|---|
| Backend request | `OrdenEstudioAddRequest` | `codigo: str`, `grupos: list[str] | None`, `extra=forbid` |
| Backend response | `OrdenResponse` | orden, autor, `fila_version`, estado y lista de estudios |
| Frontend request | `AgregarEstudioPayload` | `codigo`, `grupos?` |
| Frontend response | `OrdenDetalle` | contrato manual consumido por `api/ordenes.ts` |
| Captura posterior | `CapturaOrdenResponse` | contrato Pydantic generado mediante `generar_tipos_captura.py` |

El contrato de órdenes todavía es manual y no participa en la huella OpenAPI
de captura. Por ello una futura modificación de `OrdenResponse` debe revisar
`OrdenDetalle`; no se debe asumir que regenerar `captura.ts` cubre esta ruta.

### Rutas conectadas

| Método y ruta | Papel | Escritura |
|---|---|---:|
| `GET /api/catalogo/estudios` | Lista estudios activos y selección parcial | No |
| `GET /api/ordenes/{id}` | Detalle antes/después | No |
| `POST /api/ordenes/{id}/estudios` | Caso extraído | Sí |
| `PUT /api/ordenes/{id}/estudios/{id_estudio}/grupos` | Vecino no extraído | Sí |
| `DELETE /api/ordenes/{id}/estudios/{id_estudio}` | Vecino no extraído | Sí |
| `GET /api/ordenes/{id}/captura` | Comprueba alcance resultante | No |
| `POST /api/ordenes/{id}/calcular` | Evalúa nuevas entradas sin persistir | No |
| `PUT /api/ordenes/{id}/resultados` | Persiste resultados posteriores | Sí |
| `POST /api/ordenes/{id}/publicar` | Flujo oficial posterior e independiente | Sí |

## Permisos y errores que deben conservarse

| Situación | Resultado esperado |
|---|---|
| Autor de borrador editable | HTTP 200 y `OrdenResponse` |
| ADMIN | HTTP 403 |
| BIOQUÍMICO ajeno o supervisor no autor | HTTP 404 para no revelar la orden |
| VISITANTE/no autenticado | Rechazo de las dependencias de autenticación/rol |
| Orden bloqueada o PUBLICADA | HTTP 409 |
| Código inexistente/inactivo | HTTP 400 |
| Estudio ya incluido | HTTP 409 |
| Sin versión activa | HTTP 400 |
| Selección parcial sin grupos | HTTP 400 |

El frontend ocultando el botón no sustituye estos controles.

## Persistencia y bases existentes

| Tabla/campo | Acción |
|---|---|
| `estudios` | Lee código, actividad y `seleccion_parcial` |
| `estudio_versiones` | Lee la versión activa |
| `ordenes` | Lee autor/bloqueo/estado y actualiza `actualizado_en` |
| `orden_estudios` | Inserta orden, estudio y versión congelada |
| `orden_estudio_grupos` | Inserta grupos para selección parcial |

`orden_estudios` posee `UNIQUE (id_orden, id_estudio)` y
`orden_estudio_grupos` usa PK `(id_orden_estudio, grupo)`. La operación conserva
un solo `db.commit()` después de preparar todas las filas. No escribe
`resultados_borrador`, `folios`, `informes` ni `informe_eventos`.

No hay cambio de esquema, Alembic ni seed. Las bases existentes no requieren
migración y el servicio usa las mismas filas que la ruta monolítica anterior.

## Pruebas automatizadas pendientes

### AO-A01 — regresión existente

Ejecutar `TestFase38GestionYRangos.test_01_agregar_estudio_a_orden`.

Resultado esperado: HTTP 200, estudio anterior y nuevo en `OrdenResponse`, y el
nuevo estudio presente en GET captura.

### AO-A02 — selección parcial

Agregar INMUNOSEROLOGÍA con grupos ficticios válidos.

Resultado esperado: se insertan el estudio y todos los grupos en una transacción;
GET captura contiene únicamente el alcance seleccionado.

### AO-A03 — matriz de permisos y estados

Cubrir ADMIN, autor, BIOQUÍMICO ajeno, jefatura ajena, VISITANTE, bloqueada y
PUBLICADA.

Resultado esperado: códigos de la tabla anterior y ninguna fila nueva en casos
rechazados.

### AO-A04 — rollback

Forzar una validación o fallo antes del commit.

Resultado esperado: no queda `orden_estudios` huérfano ni grupos parciales y la
orden conserva su `actualizado_en` anterior.

### AO-A05 — paridad antes/después

Comparar status, cuerpo, mensajes, filas y captura entre una revisión anterior
y el servicio extraído usando los mismos fixtures ficticios.

Resultado esperado: equivalencia observable; el cambio sólo mueve código.

### AO-A06 — concurrencia pendiente de endurecimiento

Enviar dos POST simultáneos del mismo estudio.

Resultado deseado para una corrección futura: una alta y un conflicto controlado,
sin duplicado ni error 500. La restricción UNIQUE protege integridad, pero la
inspección estática no encontró traducción explícita de `IntegrityError`; este
caso se registra en P-16 y no se considera corregido por esta extracción.

## Pruebas manuales pendientes

1. Abrir una orden ficticia con un estudio.
2. Elegir otro estudio desde la barra inferior.
3. Confirmar que aparece una sola vez y queda activo.
4. Capturar un valor, guardar y recargar.
5. Repetir con INMUNOSEROLOGÍA y dos grupos.
6. Repetir como ADMIN/jefatura ajena y comprobar sólo lectura/rechazo backend.

Resultado esperado: la UI refresca desde GET captura, no crea parámetros a mano
y no pierde cambios pendientes de otro estudio.

## Deudas detectadas, fuera de este refactor

- Un arreglo `grupos=[" "]` tiene longitud positiva antes de limpiar cada
  elemento y puede terminar sin filas útiles. Debe corregirse y probarse en una
  entrega separada bajo P-16.
- La carrera de dos altas iguales depende de la restricción UNIQUE, pero no hay
  manejo localizado de `IntegrityError`. P-16 debe definir el conflicto HTTP.
- `OrdenDetalle` y tipos vecinos se mantienen manualmente en TypeScript. P-17
  debe evaluar generación OpenAPI separada sin mezclarla con lógica clínica.

## Criterios de rechazo

- cambios en URL, status, mensajes o forma de respuesta;
- permitir escritura a ADMIN o usuario ajeno;
- seleccionar una versión inactiva o la definición más reciente ignorando la
  versión activa;
- commit parcial de estudio/grupos;
- duplicar catálogo, grupos o parámetros en frontend;
- crear resultados, folio o snapshot durante el alta;
- declarar aprobación sin ejecutar AO-A y los casos manuales.

## Resultado final esperado

La API continúa comportándose igual, pero la ruta deja de contener consultas y
transacción del alta.

## Resultado ejecutado

Fecha: 28 de noviembre de 2026 (America/La_Paz).

- bootstrap aislado: `TEST_BOOTSTRAP_OK`, Alembic hasta `0025_presentacion_ego`;
- regresión histórica de Fase 3.8 antes de ampliar cobertura: 7/7, `OK`;
- prueba nueva `test_01b_agregar_estudio_conserva_permisos_conflicto_y_rollback`:
  1/1, `OK`;
- regresión final de `tests.test_fase_3_8`, incluyendo alta y el siguiente caso
  de grupos: 9/9, `OK`.

La prueba nueva confirmó 403 ADMIN, 404 ajeno, 409 duplicado, rollback cuando
faltan grupos y alta válida de Inmunoserología. No se ejecutó la carrera de
P-16 ni la suite backend completa.

Se observaron las advertencias ya registradas en P-10: deprecación
Starlette/httpx, caché Fontconfig no escribible y conexiones psycopg liberadas
por GC. No causaron fallos ni se consideran resueltas por este paso.
