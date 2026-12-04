# Testing Quality 08 — Publicación parcial multiestudio

Fecha de implementación: 29 de noviembre de 2026 (America/La_Paz).

Estado: **implementación realizada; pruebas automatizadas y recorrido de
navegador pendientes de ejecución en el entorno aislado de testing**.

## Historia de usuario y regla de aceptación

Una orden puede contener uno o varios estudios sin que sea obligatorio llenar
todos los campos de cada estudio. Si la vista previa contiene al menos un
resultado válido, esa misma proyección puede convertirse en informe oficial.
Los campos, filas compuestas y estudios sin resultado proyectable se omiten.
Una orden completamente vacía nunca se publica.

`COMPLETO/INCOMPLETO` continúa informando el avance de captura, pero deja de ser
una autorización de publicación. Los errores clínicos reales que afectan un
resultado incluido continúan bloqueando.

## Mapa de conexiones

```text
GET/POST/PUT captura
  -> evaluacion_service::evaluar_captura_orden
  -> reports/presentation::estudios_para_informe
  -> reports/presentation::resumen_publicacion
  -> CapturaOrdenResponse.publicacion
  -> CapturaResultadosPage
       -> habilita Publicar por publicacion.publicable
       -> muestra conteo incluido y estudios totalmente omitidos

POST /api/ordenes/{id}/publicar
  -> informes_service::publicar_orden
  -> vuelve a evaluar bajo bloqueo FOR UPDATE
  -> conserva errores clínicos bloqueantes
  -> rechaza sólo si la proyección oficial está vacía
  -> congela exactamente estudios_para_informe(...)
  -> folio + informe + evento + PUBLICADA en una transacción
  -> PDF/histórico consumen el snapshot inmutable
```

## Archivos relacionados

### Backend directo

- `backend/app/reports/presentation.py`: proyección única y resumen publicable.
- `backend/app/services/evaluacion_service.py`: separa avance, omisiones por
  incompletitud y errores bloqueantes; expone `publicacion`.
- `backend/app/services/informes_service.py`: deja de exigir
  `completitud.completo`, pendientes y confirmaciones; conserva el rechazo del
  informe vacío y de errores clínicos bloqueantes.
- `backend/app/schemas/resultado.py`: contrato estricto
  `PublicacionCaptura`.
- `backend/app/api/resultados.py`: GET captura, cálculo y guardado devuelven el
  contrato común.
- `backend/app/api/ordenes.py`: adaptador del POST de publicación.
- `backend/app/reports/pdf.py`: consume `estudios_para_informe`, igual que la
  publicación.
- `backend/app/models/report.py`: `Informe` e `InformeEvento`; sin cambio de
  esquema.
- `backend/tests/test_resultados_api.py`: casos multiestudio, serología
  incompleta y serología completa.

### Frontend directo

- `frontend/src/features/ordenes/CapturaResultadosPage.tsx`: botón, modal,
  conteo y advertencia de estudios omitidos.
- `frontend/src/api/resultados.ts`: exporta el contrato generado.
- `frontend/src/api/generated/captura.ts`: DTO generado desde OpenAPI.
- `frontend/src/api/informes.ts`: ejecuta
  `POST /api/ordenes/{id}/publicar`.
- `frontend/src/components/VistaPreviaInforme.tsx`: presenta la vista previa
  que debe coincidir con el snapshot definitivo.

### Decisiones y UX

- `docs/DECISIONES.md`, D3-06.
- `docs/UX_GUIDE.md`, hoja de captura y coproparasitológico seriado.

No se modifican `definitions.py`, seeds ni migraciones Alembic. Las bases
existentes no requieren transformación.

## Contrato `publicacion`

| Campo | Tipo | Significado |
|---|---|---|
| `publicable` | boolean | Existe al menos un resultado proyectable y no hay error clínico bloqueante |
| `resultados_incluidos` | integer | Filas de parámetros que se congelarán |
| `estudios_incluidos` | string[] | Estudios con al menos un resultado proyectado |
| `estudios_omitidos` | string[] | Estudios completamente ausentes de la proyección |
| `errores_bloqueantes` | string[] | Validaciones clínicas reales, no simples faltantes |

El contrato se regenera con:

```bash
python scripts/generar_tipos_captura.py
python scripts/generar_tipos_captura.py --check
```

Debe ejecutarse dentro del entorno backend que contiene FastAPI. El Python del
host no dispone de esas dependencias.

## APIs afectadas

| Método y ruta | Función | Persistencia |
|---|---|---:|
| `GET /api/ordenes/{id}/captura` | Estado y elegibilidad actuales | No |
| `POST /api/ordenes/{id}/calcular` | Simulación y elegibilidad en memoria | No |
| `PUT /api/ordenes/{id}/resultados` | Guarda parcialmente y recalcula | Sí, borrador |
| `POST /api/ordenes/{id}/vista-previa` | Render Carta con la proyección | No |
| `POST /api/ordenes/{id}/publicar` | Congela proyección, folio y evento | Sí, atómica |
| `GET /api/informes/{folio}` | Histórico oficial | No |
| `GET /api/informes/{folio}/pdf` | PDF desde snapshot | No |

## Persistencia, bases existentes y auditoría

- `resultados_borrador` conserva entradas parciales hasta publicar.
- `informes.snapshot_json.estudios` guarda únicamente la proyección oficial.
- `informe_eventos.detalle` registra `publicacion_parcial`, conteo y estudios
  incluidos/omitidos sin duplicar valores clínicos.
- `ordenes.estado_trabajo` puede pasar de `INCOMPLETO` a `PUBLICADA` dentro de
  la misma transacción.
- `folios`, hash e inmutabilidad no cambian.
- No hay DDL ni migración; el JSON nuevo es compatible con bases existentes.
- Los snapshots históricos no se recalculan ni reescriben.

## Casos automatizados a ejecutar

### Caso crítico nuevo

`test_orden_multiestudio_publica_resultados_y_omite_serologia_incompleta`

1. Crear orden ficticia con Hemograma e Inmunoserología.
2. Capturar Hematocrito y resultados serológicos íntegros.
3. Iniciar FR sin completar su dilución.
4. Confirmar que la orden permanece `INCOMPLETO`.
5. Confirmar `publicacion.publicable = true`.
6. Publicar con HTTP 201.
7. Verificar que el snapshot contiene Hematocrito/estimados y serologías
   completas, pero no `FR_DILUCION`.
8. Verificar PDF válido.

### Regresiones obligatorias

| Caso | Resultado esperado |
|---|---|
| Orden con todos los estudios vacíos | HTTP 400; cero folios |
| Dos estudios, un único campo simple | HTTP 201; sólo ese campo |
| Cuatro estudios, dos resultados usados | HTTP 201; sólo estudios proyectados |
| Serología completa | Se congela resultado calculado exacto |
| Sólo muestra seriada incompleta | HTTP 400 por proyección vacía |
| Muestra completa más otra incompleta | HTTP 201; sólo fila completa |
| Error cruzado clínico real | `publicable=false`; publicación rechazada |
| Valor por defecto no confirmado más resultado manual | Se omite el defecto y publica el manual |
| Orden ya publicada/bloqueada | HTTP 409 |
| Usuario sin permiso | 403/404 conforme al rol |

Comandos focalizados propuestos:

```bash
podman compose -p lis-audit-test --env-file .env.test -f compose.test.yml run --rm tests \
  tests.test_resultados_api.TestResultadosAPI.test_orden_multiestudio_publica_resultados_y_omite_serologia_incompleta \
  tests.test_resultados_api.TestResultadosAPI.test_serologia_completa_se_congela_con_su_resultado

podman compose -p lis-audit-test --env-file .env.test -f compose.test.yml run --rm tests \
  tests.test_fase_4_informes tests.test_catalogo_ampliado tests.test_coproparasitologicos
```

## Verificación frontend pendiente

1. Abrir orden multiestudio con un resultado y otros estudios vacíos.
2. Confirmar que el indicador puede decir `Incompleto` y el botón Publicar
   permanece disponible.
3. Abrir el modal: conteo incluido correcto y estudios totalmente vacíos
   enumerados.
4. Comparar visualmente la vista previa con el informe histórico/PDF.
5. Confirmar que una orden vacía no muestra una publicación posible y el
   backend la rechaza aun si se invoca directamente.
6. Verificar teclado, 1366×768 y que el modal no crea scroll innecesario.

Después ejecutar:

```bash
cd frontend
npm run test:frontend
npm run build
```

## Pruebas ejecutadas en esta iteración

No se ejecutaron pruebas backend, frontend ni de navegador por la instrucción
de documentar el testing para ejecución posterior. Sí se regeneró el contrato
TypeScript desde el OpenAPI usando la imagen backend existente y se ejecutó
`git diff --check`, sin errores de espacios o parches.

## Criterios de rechazo

- exigir que `completitud.completo` sea verdadero para publicar;
- mostrar una vista previa con resultados y rechazar ese mismo conjunto por
  campos no utilizados;
- publicar un snapshot sin resultados;
- incluir en el snapshot una captura compuesta que la proyección omitió;
- discrepancia entre vista previa, snapshot y PDF;
- reservar un folio antes de terminar todas las validaciones;
- modificar snapshots históricos o requerir migración innecesaria;
- confiar únicamente en ocultar o mostrar el botón del frontend.

## Resultado esperado

La cantidad de estudios y campos vacíos deja de decidir la publicación. La
única plantilla clínica publicable es la proyección no vacía compartida por la
vista previa, el snapshot inmutable y el PDF oficial.
