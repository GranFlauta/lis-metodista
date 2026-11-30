# Testing Quality 04 — Autoguardado y navegación protegida

Fecha de implementación: 28 de noviembre de 2026 (America/La_Paz).

Estado de validación: **pendiente; no se ejecutaron pruebas ni build por
instrucción del propietario**.

## Novedad implementada

El tercer incremento frontend de I-08 extrae la composición del lote pendiente
y protege la navegación interna de React Router:

- valores, rangos modificados, observaciones por estudio, observación de orden,
  etiquetas y unidades forman un único lote congelado por petición;
- una edición posterior sólo se elimina si aún coincide con lo enviado;
- cambiar de ruta mientras existe un lote o PUT en curso bloquea la navegación,
  espera el guardado y continúa únicamente si el backend confirma éxito;
- si el PUT falla, la pantalla de captura permanece abierta y muestra el error;
- cerrar o recargar la pestaña advierte por cualquiera de las seis categorías;
- un rango ya persistido se conserva para cálculo y vista previa, pero no se
  considera perpetuamente pendiente de escritura.

No cambian fórmulas, permisos, URLs, payloads, tablas ni publicación.

## Mapa completo de conexiones

```text
campo especializado o común
  -> CapturaResultadosPage.tsx (refs pendientes)
  -> estadoAutoguardado.ts (lote inmutable + detección)
  -> api/resultados.ts::guardarResultadosApi
  -> PUT /api/ordenes/{id}/resultados
  -> api/resultados.py::actualizar_resultados
  -> evaluacion_service.py::guardar_resultados_orden
  -> resultados_borrador / orden_estudios / ordenes
  -> CapturaOrdenResponse
  -> estadoCaptura.ts + pantalla

navegación Link/NavLink/navigate/atrás
  -> createBrowserRouter + useBlocker
  -> esperar PUT
  -> éxito: proceed()
  -> fallo: reset() + conservar lote
```

### Archivos frontend directos

- `frontend/src/App.tsx`: sustituye `BrowserRouter` por la configuración
  equivalente `createBrowserRouter`/`RouterProvider`, requisito de
  `useBlocker` en React Router 7.18.4. Conserva las mismas rutas y envoltorios.
- `frontend/src/features/ordenes/CapturaResultadosPage.tsx`: integra lote,
  bloqueo, espera, reintento y advertencia de salida.
- `frontend/src/features/ordenes/captura/estadoAutoguardado.ts`: módulo puro que
  clona y detecta las seis categorías pendientes.
- `frontend/src/features/ordenes/captura/estadoCaptura.ts`: reconstruye el estado
  recibido después del PUT; no decide cuándo guardar.
- `frontend/src/features/ordenes/captura/controlSolicitudes.ts`: invalida
  respuestas antiguas de `/calcular`; no coordina persistencia.
- `frontend/src/api/resultados.ts`: request de guardado y response generado.
- `frontend/src/api/client.ts`: autenticación, errores y transporte HTTP común.

### Consumidores frontend relacionados

- `frontend/src/components/Layout.tsx`: sus `Link` y `NavLink` pasan por el
  bloqueo de la ruta de captura.
- `frontend/src/features/ordenes/OrdenesPage.tsx`, `OrdenDetallePage.tsx` y
  `NuevaOrdenPage.tsx`: rutas de entrada y salida que deben conservar paridad.
- `frontend/src/features/ordenes/ego/SeccionEgo.tsx`: produce observaciones EGO.
- `frontend/src/features/ordenes/parasitologia/SeccionCualitativaParasitologia.tsx`:
  produce selecciones canónicas.
- `frontend/src/features/ordenes/SeccionInmunoserologia.tsx` y
  `ModalCapturaHelpers.tsx`: grupos, etiquetas y rangos vecinos.
- `frontend/src/features/auth/AuthProvider.tsx` y `RutaProtegida.tsx`: deben
  conservar sesión y control de roles alrededor del árbol del router.

### Archivos backend relacionados
                                                           
                                                           
                                                           backend/app/api/resultados.py`: GET captura, POST cálculo, PUT resultados,
  confirmación y vista previa.
- `backend/app/schemas/resultado.py`: `ResultadosUpdateRequest`,
  `RangoOverrideItem` y `CapturaOrdenResponse`.
- `backend/app/services/evaluacion_service.py`: valida alcance, normaliza,
  persiste y recalcula dentro del guardado.
- `backend/app/models/result.py`: `ResultadoBorrador`.
- `backend/app/models/order.py`: `Orden`, `OrdenEstudio`, observaciones,
  `fila_version`, bloqueo y estado.
- `backend/app/core/database.py` y `backend/app/api/deps.py`: sesión y permisos.

No se modificó ninguno de estos archivos backend en este incremento.

## Contratos y APIs incluidas

| Método y ruta | Uso en el recorrido | Regla que no debe romperse |
|---|---|---|
| `GET /api/ordenes/{id}` | Carga detalle, autor y estado | Sólo lectura; mismas reglas de visibilidad |
| `GET /api/ordenes/{id}/captura` | Estado inicial y respuesta tras cambios estructurales | `CapturaOrdenResponse` generado sigue siendo la frontera |
| `POST /api/ordenes/{id}/calcular` | Debounce de 400 ms | No persiste; una respuesta obsoleta se ignora |
| `PUT /api/ordenes/{id}/resultados` | Debounce de 1500 ms, Guardar ahora y salida protegida | Clave ausente=no cambio; `null`=eliminar; calculados no se aceptan como entrada |
| `POST /api/ordenes/{id}/resultados/confirmar-defectos` | Flujo vecino de escritura | No debe confundirse con el lote parcial |
| `POST /api/ordenes/{id}/vista-previa` | Documento preliminar | No crea informe ni folio |
| `POST /api/ordenes/{id}/publicar` | Flujo posterior | Espera guardado y conserva su transacción oficial independiente |

El request se define en `ResultadosUpdateRequest` y en los argumentos de
`guardarResultadosApi`. El response es `CapturaOrdenResponse`, generado por
`scripts/generar_tipos_captura.py` en
`frontend/src/api/generated/captura.ts`. Este incremento no cambia OpenAPI y no
requiere regeneración.

## Persistencia y bases existentes

El cambio es exclusivamente de coordinación frontend. No hay Alembic, seed ni
SQL. Las bases existentes no requieren transformación.

El PUT existente puede afectar:

- `resultados_borrador`: valores, unidades y overrides de referencia;
- `orden_estudios.observaciones` y `etiqueta_cayados`;
- `ordenes.observaciones`, estado de completitud y `fila_version` según el
  servicio existente.

No afecta `folios`, `informes` ni `informe_eventos` hasta que el usuario ejecuta
la publicación existente. La salida protegida jamás debe publicar por sí sola.

## Pruebas automatizadas pendientes

### AG-A01 — módulo puro

Crear `frontend/tests/estadoAutoguardado.test.mjs` siguiendo el patrón de los
tests Node actuales.

Resultados esperados:

- el lote es una copia y una edición posterior no muta lo enviado;
- cada categoría por separado activa `loteAutoguardadoTieneCambios`;
- `observacionOrden: ""` es un cambio válido para borrar texto;
- `observacionOrden: null` y mapas vacíos no generan PUT;
- un rango cargado permanece en `rangosOverrideRef`, pero sólo uno modificado
  entra en el lote pendiente.

### AG-A02 — paridad de rutas y compilación

Ejecutar los tests frontend existentes y build.

Resultados esperados:

- login, cambio de contraseña, inicio, rutas clínicas, consulta VISITANTE,
  supervisión y fallback conservan su destino;
- `useBlocker` se ejecuta dentro de un data router sin excepción;
- tipos React Router y TypeScript compilan sin diagnóstico;
- `AuthProvider`, `RutaProtegida` y `Layout` conservan contexto.

### AG-A03 — regresión API

Ejecutar `backend/tests/test_resultados_api.py`, `test_evaluacion.py`,
`test_roles_clinicos.py` y `test_contrato_openapi.py` contra `lis_test`.

Resultados esperados: mismo contrato, permisos, Decimal, concurrencia y
persistencia; ningún cambio backend atribuible al refactor frontend.

## Pruebas de navegador pendientes

| Caso | Acción | Resultado esperado |
|---|---|---|
| AG-N01 | Editar un valor y pulsar un enlace lateral antes de 1500 ms | Un PUT confirmado precede a la navegación; el valor reaparece al volver |
| AG-N02 | Repetir con unidad, rango, observación de estudio, observación de orden y etiqueta | Cada categoría se guarda; no se pierde ni se mezcla con otra orden |
| AG-N03 | Navegar Atrás/Adelante con PUT en vuelo | La ruta espera una sola cadena de guardado y continúa al terminar |
| AG-N04 | Simular fallo 500/red en el PUT y navegar | Permanece en captura, estado Error, datos locales intactos y reintento posible |
| AG-N05 | Editar otra vez durante el primer PUT y navegar | La primera respuesta no borra la edición nueva; se guarda el lote restante antes de salir |
| AG-N06 | Recargar/cerrar pestaña con cualquier categoría pendiente | Aparece advertencia nativa; cancelar conserva la pantalla |
| AG-N07 | Navegar sin cambios | No hay PUT adicional ni bloqueo visible |
| AG-N08 | ADMIN o jefatura supervisando | Sólo lectura; no se genera PUT por navegación |
| AG-N09 | Publicar con cambios pendientes | Guardado termina antes de `POST /publicar`; folio se crea una sola vez |
| AG-N10 | Fallar el guardado previo a publicar | No se publica y la pantalla conserva cambios/error |
| AG-N11 | Expirar sesión con cambios pendientes | La redirección segura a login no queda atrapada por el bloqueo; no se intenta escribir sin sesión |

Usar sólo pacientes, órdenes y resultados ficticios. Inspeccionar la red para
comprobar orden y número de peticiones, no sólo el texto visual.

## Criterios de rechazo

- navegar aunque el PUT haya fallado;
- perder observaciones, rangos, etiquetas o unidades mientras los valores
  comunes sí se conservan;
- enviar nuevamente todos los rangos persistidos en cada guardado;
- duplicar rutas o cambiar permisos durante la migración del router;
- usar almacenamiento local para datos clínicos;
- publicar o crear folio desde el guard de navegación;
- bloquear logout o redirección por expiración de sesión;
- considerar este incremento aprobado sin ejecutar AG-A y AG-N.

## Resultado final esperado

Todos los enlaces y el historial conservan la arquitectura de rutas, y ninguna
salida interna descarta un lote clínico: éxito permite salir y fallo mantiene
captura. Hasta ejecutar estas pruebas, I-08 sigue abierta.
