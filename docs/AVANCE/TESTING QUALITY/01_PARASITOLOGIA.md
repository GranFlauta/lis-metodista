# Testing Quality 01 — Parasitología cualitativa

## Novedad implementada

Los parámetros `H_PYLORI_HECES` y `SANGRE_OCULTA_HECES` se presentan dentro de PARASITOLOGÍA mediante una tabla:

`Prueba · Muestra · Método · Captura · Resultado`

No se muestra un encabezado llamado SEROLOGÍA. Moco fecal, Coproparasitológico simple y Coproparasitológico seriado mantienen sus presentaciones independientes.

La fuente de opciones, muestra y método sigue siendo la API/backend. El frontend no contiene una copia del catálogo clínico.

## Archivos relacionados

### Implementación directa

- `frontend/src/features/ordenes/parasitologia/SeccionCualitativaParasitologia.tsx`
- `frontend/src/features/ordenes/parasitologia/presentacionCualitativa.ts`
- `frontend/src/features/ordenes/CapturaResultadosPage.tsx`
- `frontend/src/index.css`

### Fuente de datos y contratos

- `backend/app/catalog/definitions.py`
- `backend/app/services/evaluacion_service.py`
- `backend/app/schemas/resultado.py`
- `frontend/src/api/resultados.ts`
- `frontend/src/api/generated/captura.ts`

### Pruebas existentes

- `frontend/tests/presentacionParasitologia.test.mjs`
- `backend/tests/test_calculo_y_catalogo.py`
- `backend/tests/test_catalogo_ampliado.py`
- `backend/tests/test_pdf_report.py`

### Documentación

- `docs/AVANCE/PASO6 PARASITOLOGIA.md`
- `docs/UX_GUIDE.md`

No existe migración propia para esta novedad porque no cambia esquema, catálogo ni datos.

## Mapa completo de conexiones

### Recorrido de la definición hasta la pantalla

```text
definitions.py
  -> scripts/generar_seed_sql.py -> db/init/002_seed_catalogo.sql
  -> estudios / estudio_versiones / parametros / rangos_referencia
  -> evaluacion_service.py
  -> schemas/resultado.py (CapturaOrdenResponse)
  -> scripts/generar_tipos_captura.py
  -> api/generated/captura.ts
  -> api/resultados.ts
  -> CapturaResultadosPage.tsx
  -> SeccionCualitativaParasitologia.tsx
```

La especialización se activa sólo para los códigos `H_PYLORI_HECES` y
`SANGRE_OCULTA_HECES`. `presentacionCualitativa.ts` decide la forma de mostrar
la respuesta, pero no define opciones, método, muestra, referencia ni reglas
clínicas. Esos datos deben llegar en `ParametroCaptura` desde backend.

### Contratos que no deben romperse

| Frontera | Contrato relevante | Invariantes de Parasitología |
|---|---|---|
| Catálogo → evaluación | `Estudio`, `EstudioVersion`, `Parametro` en `backend/app/models/catalog.py` | Códigos estables, opciones canónicas, `muestra` y `metodo` procedentes de BD |
| Evaluación → HTTP | `CapturaOrdenResponse > EstudioCaptura > SeccionCaptura > ParametroCaptura` en `backend/app/schemas/resultado.py` | `codigo`, `nombre`, `tipo_campo`, `opciones`, `valor`, `muestra`, `metodo`, `confirmado` y `es_defecto` conservan significado |
| OpenAPI → TypeScript | `scripts/generar_tipos_captura.py` y `frontend/src/api/generated/captura.ts` | El archivo TS es generado; no se corrige manualmente si cambia Pydantic |
| Cliente → componente | `frontend/src/api/resultados.ts` | Los valores enviados son canónicos; la etiqueta visual nunca se convierte en una segunda fuente de catálogo |
| Captura → informe | `backend/app/reports/presentation.py` | El informe incluye únicamente resultados usados y no agrega Muestra/Método como resultado clínico |

Si cambia `backend/app/schemas/resultado.py`, se debe regenerar
`frontend/src/api/generated/captura.ts` y validar la huella con
`backend/tests/test_contrato_openapi.py`. No se debe editar la huella SHA-256 a
mano.

### APIs incluidas y efecto

| Método y ruta | Cliente frontend | Efecto esperado |
|---|---|---|
| `GET /api/configuracion/laboratorio` | `getConfiguracionLaboratorioApi` | Sólo lectura; nombre y separador decimal |
| `GET /api/ordenes/{id}` | `obtenerOrdenApi` en `api/ordenes.ts` | Sólo lectura; cabecera, paciente, autor y estado de la orden |
| `GET /api/catalogo/estudios` | `obtenerEstudiosCatalogoApi` | Sólo lectura; permite el paginador y añadir estudios, no alimenta valores capturados |
| `GET /api/ordenes/{id}/captura` | `getCapturaOrdenApi` | Sólo lectura; entrega la forma completa y los valores persistidos/virtuales |
| `POST /api/ordenes/{id}/calcular` | `calcularResultadosApi` | Simulación; valida entradas y devuelve captura evaluada, sin escribir BD |
| `PUT /api/ordenes/{id}/resultados` | `guardarResultadosApi` | Escritura parcial; `null` elimina el borrador y una clave ausente no cambia nada |
| `POST /api/ordenes/{id}/resultados/confirmar-defectos` | `confirmarDefectosApi` | Escritura explícita de valores virtuales confirmados |
| `POST /api/ordenes/{id}/vista-previa` | `generarVistaPreviaApi` | Render preliminar Carta; no crea folio ni snapshot oficial |
| `POST /api/ordenes/{id}/publicar` | `publicarOrden` en `api/informes.ts` | Transacción oficial: folio, bloqueo, snapshot, hash y evento |
| `GET /api/informes/{folio}/vista-previa` y `GET /api/informes/{folio}/pdf` | `api/informes.ts` | Leen el snapshot inmutable, no recalculan desde el catálogo actual |

Las rutas de captura viven en `backend/app/api/resultados.py`; alta/baja de
estudios y publicación viven en `backend/app/api/ordenes.py`; la consulta del
informe oficial vive en `backend/app/api/informes.py`.

### Persistencia, publicación e informe

| Archivo/modelo | Tablas o datos afectados | Riesgo que debe cubrir QA |
|---|---|---|
| `backend/app/models/order.py` | `ordenes`, `orden_estudios` | La orden conserva la versión del estudio con la que fue creada |
| `backend/app/models/result.py` | `resultados_borrador` | Cada valor apunta a `id_parametro`; vacío es `NULL`, nunca cero inventado |
| `backend/app/services/evaluacion_service.py` | Lectura/normalización y guardado del borrador | Rechaza códigos fuera del alcance y parámetros calculados enviados por cliente |
| `backend/app/services/informes_service.py` | `folios`, `informes`, `informe_eventos`; bloqueo de `ordenes` | Publicación atómica e inmutable |
| `backend/app/reports/presentation.py` | Proyección del resultado usado | Omite vacíos y no altera el valor canónico |
| `backend/app/reports/pdf.py` y `reports/templates/informe.html` | HTML, vista previa y PDF Carta | El oficial se genera desde `snapshot_json`, no desde la plantilla frontend |

### Archivos vecinos que pueden verse afectados

- `frontend/src/features/ordenes/SeccionInmunoserologia.tsx`: sirve como
  referencia visual, pero no debe compartir clasificación clínica ni estado
  con PARASITOLOGÍA.
- `frontend/src/features/ordenes/captura/estadoCaptura.ts`: deriva valores y
  conserva ediciones locales cuando la API refresca la captura.
- `frontend/src/features/ordenes/captura/controlSolicitudes.ts`: impide que una
  respuesta antigua de `/calcular` sobrescriba la selección nueva.
- `frontend/src/index.css`: contiene la presentación global; un cambio de
  selector debe comprobar que no afecte EGO, Inmunoserología ni tablas comunes.

No hay dependencia funcional con Hemograma o EGO. Comparten transporte,
contrato y tabla de borradores, por lo que una regresión en esos elementos
comunes sí puede afectar los tres estudios.

## Datos ficticios requeridos

- usuario BIOQUÍMICO autor;
- usuario ADMIN o JEFE_BIOQUÍMICO supervisor para sólo lectura;
- paciente ficticio sin datos reales;
- una orden con PARASITOLOGÍA;
- opcionalmente otra orden con INMUNOSEROLOGÍA/PARASITOLOGÍA para comprobar aislamiento.

## Pruebas automatizadas a ejecutar

### PQ-A01 — selector exacto del componente

```bash
cd frontend
node --test tests/presentacionParasitologia.test.mjs
```

Resultados esperados:

- los dos códigos de heces activan la presentación especializada;
- un código futuro, Inmunoserología o una lista de texto no la activan;
- los nombres visibles son `HELICOBACTER PYLORI` y `SANGRE OCULTA EN HECES`;
- un valor histórico permanece visible sin agregarse al catálogo.

### PQ-A02 — catálogo y API

```bash
podman compose -p lis-audit-test --env-file .env.test -f compose.test.yml run --rm tests \
  tests.test_calculo_y_catalogo.TestCatalogo.test_parasitologia_y_subestudios_cualitativos_de_inmunoserologia \
  tests.test_catalogo_ampliado.CatalogoAmpliadoTests.test_catalogo_parasitologia_independiente_y_vdrl_con_tipo_anterior \
  -v
```

Resultados esperados:

- opciones canónicas `Negativo/Positivo`;
- muestra `Heces`;
- método `Inmunocromatográfico`;
- Parasitología permanece independiente de Inmunoserología;
- no se crean resultados al abrir una captura vacía.

### PQ-A03 — informe

```bash
podman compose -p lis-audit-test --env-file .env.test -f compose.test.yml run --rm tests \
  tests.test_pdf_report.InformePDFTests.test_selecciones_cualitativas_de_parasitologia_se_imprimen_sin_metadatos \
  -v
```

Resultados esperados:

- el informe muestra prueba y resultado;
- no imprime Unidad, V. Ref. ni Bandera para estas selecciones;
- los valores vacíos se omiten;
- un cero o resultado válido no se transforma.

## Pruebas manuales

### PQ-M01 — composición visual

1. Abrir una orden ficticia con PARASITOLOGÍA.
2. Confirmar que la primera tabla no tiene título SEROLOGÍA.
3. Verificar cinco columnas y una fila por prueba.
4. Revisar que Muestra y Método provienen de la respuesta API.

Resultado esperado: tabla legible, sin columnas truncadas ni desplazamiento horizontal innecesario en 1366×768 y 1920×1080.

### PQ-M02 — teclado y persistencia

1. Seleccionar `Negativo` en Helicobacter.
2. Avanzar con Tab/Enter.
3. Seleccionar `Positivo` en Sangre oculta.
4. Esperar el estado Guardado.
5. Recargar la orden.

Resultado esperado: ambos valores reaparecen exactamente, el foco avanza al siguiente control y no se envía el formulario accidentalmente.

### PQ-M03 — permisos

Abrir la misma orden como ADMIN y como jefatura supervisando una orden ajena.

Resultado esperado: valores visibles; selectores y acciones de escritura deshabilitados; ninguna petición de modificación aceptada por backend.

### PQ-M04 — aislamiento

Cambiar entre Parasitología, Moco fecal, simple y seriado.

Resultado esperado: sólo las dos pruebas cualitativas usan la tabla de cinco columnas; las demás secciones conservan su diseño y datos.

## Criterios de rechazo

- opciones o metadatos escritos manualmente en TypeScript;
- encabezado SEROLOGÍA visible dentro de Parasitología;
- pérdida de un valor histórico;
- posibilidad de escritura en modo supervisor;
- modificación de snapshots ya publicados;
- cambios visuales en Moco fecal o Coproparasitológicos.

## Resultado final esperado

Todos los casos PQ pasan, el build frontend termina sin errores y la regresión backend permanece verde. No se requiere Alembic ni modificación de la base activa.
