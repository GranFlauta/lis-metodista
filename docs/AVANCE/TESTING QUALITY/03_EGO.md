# Testing Quality 03 — Examen General de Orina

## Novedad implementada

EGO dispone de presentación propia por sección:

- FÍSICO: `Parámetro · Resultado`;
- QUÍMICA: `Parámetro · Resultado`;
- MICROSCÓPICO: `Parámetro · Resultado · Unidad`.

Química reordena sólo la etiqueta visible de las opciones con cruces, por ejemplo `+ 30 mg/dL` → `30 + mg/dL`. El valor canónico de API/BD no cambia.

`OTROS` deja de ser capturable como fila microscópica. La observación del estudio sugiere `OTRO:` al recibir foco y no guarda el prefijo solo.

## Archivos relacionados

### Frontend

- `frontend/src/features/ordenes/ego/SeccionEgo.tsx`
- `frontend/src/features/ordenes/ego/presentacionEgo.ts`
- `frontend/src/features/ordenes/CapturaResultadosPage.tsx`
- `frontend/src/index.css`
- `frontend/tests/presentacionEgo.test.mjs`

### Backend y catálogo

- `backend/app/catalog/definitions.py`
- `backend/app/services/evaluacion_service.py`
- `backend/app/schemas/resultado.py`
- `db/init/002_seed_catalogo.sql`
- `backend/alembic/versions/0025_presentacion_ego.py`

### Pruebas backend

- `backend/tests/test_ego_presentacion.py`
- `backend/tests/test_resultados_api.py`
- `backend/tests/test_calculo_y_catalogo.py`
- `backend/tests/test_serologia.py`

### Decisiones y avance

- `docs/DECISIONES.md`, D3-04 y D3-16
- `docs/UX_GUIDE.md`, sección 3
- `docs/AVANCE/PASO8 EGO.md`

## Mapa completo de conexiones

### Recorrido de configuración, captura y observación

```text
definitions.py (parámetros, opciones, columnas, parametros_observacion)
  -> scripts/generar_seed_sql.py -> db/init/002_seed_catalogo.sql
  -> estudio_versiones.configuracion_json + parametros
  -> evaluacion_service.py
  -> CapturaOrdenResponse / OpenAPI / captura.ts generado
  -> resultados.ts -> CapturaResultadosPage.tsx
  -> SeccionEgo.tsx + presentacionEgo.ts
  -> resultados_borrador + orden_estudios.observaciones
  -> informes_service.py -> snapshot_json -> PDF
```

`backend/alembic/versions/0025_presentacion_ego.py` alinea bases existentes:
actualiza la configuración vigente y traslada el antiguo borrador `OTROS` a la
observación del estudio sin modificar informes oficiales. Instalaciones nuevas
reciben la misma definición desde el seed generado.

### Contratos que no deben romperse

| Frontera | Contrato relevante | Invariantes de EGO |
|---|---|---|
| Catálogo → evaluación | `EstudioVersion.configuracion_json`, `Parametro` | Grupos, orden, opciones canónicas y `parametros_observacion` provienen de BD |
| Evaluación → HTTP | `SeccionCaptura.columnas` y `ParametroCaptura` | FÍSICO/QUÍMICO/MICROSCÓPICO conservan códigos y valores; `OTROS` no entra al alcance nuevo |
| HTTP → TypeScript | `schemas/resultado.py` → `generar_tipos_captura.py` → `api/generated/captura.ts` | `RECUENTO_MICROSCOPICO`, columnas y observación se mantienen tipados |
| TypeScript → pantalla | `SeccionEgo.tsx`, `presentacionEgo.ts` | El reordenamiento `30 + mg/dL` es sólo etiqueta; el valor enviado sigue siendo `+ 30 mg/dL` |
| Guardado → BD | `ResultadosUpdateRequest.observaciones_estudios` | `OTRO:` vacío se normaliza a ausencia; contenido real se guarda en `orden_estudios.observaciones` |
| Publicación → PDF | `snapshot_json` y proyección de informe | No vuelve a consultar `OTROS` ni cambia un informe publicado antes de `0025` |

Si cambia el esquema Pydantic se regenera `frontend/src/api/generated/captura.ts`
y se valida `backend/tests/test_contrato_openapi.py`. Si cambia el catálogo, se
edita `definitions.py`, se regenera el seed y se crea otra migración para bases
existentes; `0025` no debe reescribirse después de desplegada.

### APIs incluidas y efecto

| Método y ruta | Cliente frontend | Efecto en EGO |
|---|---|---|
| `GET /api/configuracion/laboratorio` | `getConfiguracionLaboratorioApi` | Separador decimal para entradas numéricas; no cambia opciones |
| `GET /api/ordenes/{id}` | `obtenerOrdenApi` | Cabecera, autor y bloqueo |
| `GET /api/ordenes/{id}/captura` | `getCapturaOrdenApi` | Entrega secciones, columnas, opciones, valores y observación persistida |
| `POST /api/ordenes/{id}/calcular` | `calcularResultadosApi` | Valida/simula valores locales; no escribe observaciones ni resultados |
| `PUT /api/ordenes/{id}/resultados` | `guardarResultadosApi` | Persiste cambios parciales y `observaciones_estudios.EGO` |
| `POST /api/ordenes/{id}/resultados/confirmar-defectos` | `confirmarDefectosApi` | Confirma únicamente defectos virtuales autorizados |
| `POST /api/ordenes/{id}/vista-previa` | `generarVistaPreviaApi` | Render Carta preliminar con observación local, sin folio |
| `POST /api/ordenes/{id}/publicar` | `publicarOrden` | Congela EGO, observación, folio y hash en la misma transacción |
| `GET /api/informes/{folio}/vista-previa` y `/pdf` | `api/informes.ts` | Lee el snapshot histórico, no la definición EGO vigente |

La API debe rechazar un PUT con código `OTROS` fuera del alcance aunque el
frontend oculte la fila. La seguridad no depende del componente.

### Persistencia y migración

| Archivo/modelo | Tablas/campos | Riesgo que debe cubrir QA |
|---|---|---|
| `backend/app/models/catalog.py` | `estudio_versiones.configuracion_json`, `parametros.opciones`, grupo y orden | Columnas y alcance coherentes en instalación nueva y base migrada |
| `backend/app/models/order.py` | `orden_estudios.observaciones` | Traslado de `OTROS` conserva texto previo y no duplica el prefijo |
| `backend/app/models/result.py` | `resultados_borrador` | Valores canónicos permanecen; sólo se elimina la fila antigua trasladada |
| `backend/alembic/versions/0025_presentacion_ego.py` | Configuración EGO, observación y fila `OTROS` de borrador | Idempotencia práctica, sólo borradores, ningún snapshot oficial modificado |
| `backend/app/models/report.py` | `informes.snapshot_json`, `snapshot_sha256` | Hash e informe publicado permanecen inmutables |

### Archivos vecinos que pueden verse afectados

- `frontend/src/features/ordenes/captura/estadoCaptura.ts`: carga valores,
  unidades y observaciones desde el contrato y conserva ediciones locales.
- `frontend/src/features/ordenes/captura/controlSolicitudes.ts`: evita aplicar
  una simulación anterior después de una selección química nueva.
- `frontend/src/features/ordenes/CapturaResultadosPage.tsx`: filtra payloads por
  los códigos que devolvió backend; allí se integra `ObservacionEgo`.
- `frontend/src/index.css`: comparte estilos con tablas comunes; revisar que la
  tabla de tres columnas no cambie Parasitología, Hemograma o Serología.
- `backend/app/reports/presentation.py`, `pdf.py` y
  `reports/templates/informe.html`: controlan la salida oficial independiente
  del CSS del frontend.

EGO no comparte reglas clínicas con otros estudios, pero sí el contrato,
autoguardado, tabla `resultados_borrador` y canal de informe. Por eso un test de
EGO debe observar también que una orden mixta no altere el resto de estudios.

## Inventario que debe permanecer intacto

### Físico

`CANTIDAD`, `COLOR`, `ASPECTO`, `ESPUMA`, `DENSIDAD`, `PH`, `SEDIMENTO`.

### Químico

`PROTEINAS`, `GLUCOSA`, `CETONAS`, `ESTERASA_LEUCOCITARIA`, `NITRITOS`, `PIGMENTOS_BILIARES`, `UROBILINOGENO`, `SANGRE`.

### Microscópico visible

`HEMATIES`, `LEUCOCITOS`, `CELULAS_EPITELIALES`, `CRISTALES`, `CILINDROS`, `BACTERIAS`.

`OTROS` puede existir en versiones históricas del catálogo, pero no pertenece al alcance de nuevas capturas configuradas con `parametros_observacion`.

## Pruebas automatizadas a ejecutar

### EQ-A01 — presentación pura de opciones y prefijo

```bash
cd frontend
node --test tests/presentacionEgo.test.mjs
```

Resultados esperados:

- `+ 30 mg/dL` → `30 + mg/dL`;
- `++++ 1000 mg/dL` → `1000 ++++ mg/dL`;
- funcionan unidades `Leu/µL` y `Eri/µL`;
- `Negativo`, `Trazas`, `Normal`, `Aumentado` y `Positivo` no cambian;
- la especialización sólo se activa para EGO/FÍSICO/QUÍMICO/MICROSCÓPICO;
- `OTRO:` solo se reconoce como prefijo, no como observación completa.

### EQ-A02 — contrato API y escritura

```bash
podman compose -p lis-audit-test --env-file .env.test -f compose.test.yml run --rm tests \
  tests.test_ego_presentacion.PresentacionEgoApiTests.test_api_define_columnas_oculta_otros_y_conserva_valores_canonicos \
  -v
```

Resultados esperados:

| Sección | Unidad | V. Ref. | Bandera |
|---|---:|---:|---:|
| FÍSICO | No | No | No |
| QUÍMICO | No | No | No |
| MICROSCÓPICO | Sí | No | No |

- `OTROS` no aparece en secciones;
- COLOR acepta texto;
- DENSIDAD usa entrada numérica;
- HEMATÍES acepta recuento como `2-4`;
- PROTEÍNAS almacena el canónico `+ 30 mg/dL`;
- un PUT nuevo con `OTROS` recibe HTTP 400.

### EQ-A03 — migración de bases existentes

```bash
podman compose -p lis-audit-test --env-file .env.test -f compose.test.yml run --rm tests \
  tests.test_ego_presentacion.PresentacionEgoApiTests.test_migracion_traslada_borrador_y_preserva_informe_publicado \
  -v
```

Resultados esperados:

- borrador sin observación: `OTROS=Levaduras` → observación `OTRO: Levaduras`;
- borrador con `Nota previa` → `Nota previa\nOTRO: Levaduras`;
- se elimina la fila `resultados_borrador` trasladada;
- ejecutar `0025` dos veces no duplica texto;
- una fila perteneciente a orden PUBLICADA no se reescribe;
- snapshot y SHA-256 oficiales permanecen idénticos.

### EQ-A04 — valores predeterminados y orden microscópico

```bash
podman compose -p lis-audit-test --env-file .env.test -f compose.test.yml run --rm tests \
  tests.test_resultados_api.TestResultadosAPI.test_03_ego_defectos_virtuales_sin_filas \
  tests.test_resultados_api.TestResultadosAPI.test_20_ego_confirmar_defectos \
  tests.test_resultados_api.TestResultadosAPI.test_serologia_captura_columnas_vdrl_y_orden_ego \
  tests.test_calculo_y_catalogo.TestCatalogo.test_ego_quimica_opciones_enriquecidas \
  tests.test_serologia.SerologiaTests.test_orden_final_microscopico_ego \
  -v
```

Resultados esperados:

- abrir EGO no crea filas ni confirma valores automáticamente;
- la confirmación explícita incorpora sólo los defectos autorizados;
- el orden microscópico termina en C. epiteliales, Cristales, Cilindros y Bacterias;
- las opciones canónicas coinciden con `definitions.py`.

## Pruebas manuales

### EQ-M01 — Físico

1. Abrir EGO ficticio.
2. Verificar dos columnas.
3. Escribir Color, Aspecto y Sedimento.
4. Capturar Densidad y pH con punto y coma decimal cuando corresponda.
5. Guardar y recargar.

Resultado esperado: texto y números reaparecen; no se muestran Unidad, V. Ref. ni Bandera.

### EQ-M02 — todas las familias químicas

Revisar el desplegable de cada campo químico.

Resultado esperado:

- concentración antes de cruces y unidad después;
- orden de opciones igual al catálogo;
- Negativo y Trazas intactos;
- seleccionar una etiqueta reordenada guarda el valor canónico y reaparece con la misma etiqueta visual tras recargar.

### EQ-M03 — Microscópico

Capturar recuentos y textos en las seis filas visibles.

Resultado esperado: tres columnas, unidad `p/c` donde corresponde, sin V. Ref., Bandera ni fila Otros.

### EQ-M04 — observación con teclado

1. Llegar mediante Tab a la observación vacía.
2. Confirmar que aparece `OTRO:` en gris.
3. Salir sin escribir y esperar el autoguardado.
4. Recargar: la observación debe seguir vacía.
5. Volver, escribir `OTRO: Levaduras escasas`, guardar y recargar.

Resultado esperado: sólo el segundo recorrido persiste; el texto queda editable y aparece en la vista previa correspondiente.

### EQ-M05 — modo sólo lectura

Abrir EGO como ADMIN y como jefatura supervisora.

Resultado esperado: todas las secciones y observaciones son visibles, pero los controles están deshabilitados y backend rechaza escrituras.

### EQ-M06 — resoluciones objetivo

Inspeccionar 1366×768 y 1920×1080 con tema claro y oscuro.

Resultado esperado: encabezados legibles, selectores sin recorte, foco visible, texto gris con contraste suficiente y sin desplazamiento horizontal innecesario.

## Criterios de rechazo

- guardar etiquetas visuales reordenadas como nuevos valores clínicos;
- cambiar `Negativo` o `Trazas`;
- aceptar `OTROS` mediante API después de `0025`;
- perder o duplicar texto de un borrador existente;
- modificar una orden publicada o su snapshot;
- guardar `OTRO:` sin contenido por el solo hecho de enfocar;
- ocultar Unidad en MICROSCÓPICO;
- mostrar V. Ref. o Bandera en las secciones especializadas.

## Resultado final esperado

EGO mantiene sus valores clínicos canónicos y sus datos históricos, mientras la captura presenta exactamente las columnas solicitadas y migra el antiguo texto Otros sin pérdida ni duplicación.
