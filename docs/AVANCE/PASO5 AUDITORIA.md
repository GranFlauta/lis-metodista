# Paso 5 — I-08: extracción incremental de captura

Fecha: 27 de noviembre de 2026 (America/La_Paz).

Estado: **tres incrementos frontend implementados; I-08 continúa abierta y el
tercero tiene validación pendiente**.

Decisión de secuencia: I-07 fue trasladada íntegramente a [PENDIENTES_AUDITORIA_LIS.md](<PENDIENTES_AUDITORIA_LIS.md>) por instrucción del propietario. La matriz del plan permite iniciar I-08 después de I-03 e I-06, ambas cerradas.

## Problema comprobado

`CapturaResultadosPage.tsx` enviaba cálculos con debounce, pero aceptaba cualquier respuesta al llegar. Si la red entregaba primero el cálculo nuevo y después uno anterior, la respuesta anterior podía sobrescribir `captura` y `estudiosAsignados`.

El backend seguía siendo correcto y ningún valor anterior se escribía por este hecho porque `/calcular` no persiste. Sin embargo, la pantalla podía mostrar temporalmente calculados, banderas o completitud correspondientes a una edición anterior.

## Implementación

Se creó `frontend/src/features/ordenes/captura/controlSolicitudes.ts` con `ControlUltimaRespuesta`, una clase sin React, red ni reglas clínicas.

- `iniciar()` entrega una revisión y vuelve obsoletas las solicitudes anteriores.
- `invalidar()` descarta respuestas en vuelo ante una nueva edición, guardado, cambio estructural o desmontaje.
- `esVigente()` permite aplicar únicamente la última respuesta válida.

La pantalla ahora:

- toma una revisión antes de cada `POST /calcular`;
- ignora respuestas y errores obsoletos;
- invalida cálculos al editar valores, unidades o referencias;
- invalida cálculos al guardar, cambiar subestudios, agregar/eliminar estudios o salir de la pantalla;
- conserva intactos los debounces de 400 ms para cálculo y 1500 ms para guardado.

No se movieron fórmulas, rangos, normalización, permisos ni persistencia al frontend.

### Estado derivado de la captura

Se creó `frontend/src/features/ordenes/captura/estadoCaptura.ts`. La pantalla repetía el recorrido completo de estudios, secciones y parámetros al cargar, confirmar defectos, añadir un estudio, modificar Inmunoserología y eliminar un estudio.

El módulo puro centraliza ahora:

- el conjunto de códigos que realmente pertenecen a la orden;
- valores persistidos utilizables, conservando `"0"` y omitiendo calculados o defectos no confirmados;
- unidades modificadas y referencias personalizadas;
- observaciones, etiqueta de Cayados y grupos de Inmunoserología;
- la fusión después de un cambio estructural, conservando primero las ediciones locales.

La extracción reduce recorridos duplicados sin trasladar decisiones clínicas: interpreta exclusivamente el contrato generado por backend.

## Pruebas

Se añadió `frontend/tests/controlSolicitudes.test.mjs` y scripts específicos en `package.json`.

| Caso | Resultado |
|---|---|
| Respuesta anterior después de una nueva | Ignorada |
| Edición local con cálculo en vuelo | Cálculo invalidado |
| Guardado confirmado frente a cálculo anterior | Cálculo anterior invalidado |
| Estado derivado: cero, defectos, unidad, referencia y grupos | Aprobado |
| Cambio de estudios conserva edición local | Aprobado |
| Todas las pruebas frontend | 3 archivos aprobados |
| TypeScript + Vite | Build correcto, 91 módulos |
| `git diff --check` | Correcto |

No se reejecutó la suite backend de 300 casos porque este incremento sólo modifica coordinación frontend, tests frontend y documentación. La última línea base backend continúa siendo Paso 4.

## Bases existentes y reversión

No hay cambio de BD, API, OpenAPI o Alembic. No se consultó la base activa. La reversión consiste en retirar el coordinador y su integración; no requiere restaurar datos.

## Incremento 3 — autoguardado y navegación protegida

Fecha: 28 de noviembre de 2026 (America/La_Paz).

Se creó `frontend/src/features/ordenes/captura/estadoAutoguardado.ts` para
congelar el lote de valores, rangos pendientes, observaciones, etiquetas y
unidades antes de cada PUT. La pantalla elimina una edición del estado pendiente
sólo si todavía coincide con lo enviado, por lo que una modificación realizada
durante la petición no se descarta al llegar la respuesta.

Se separaron los rangos actuales (`rangosOverrideRef`) de los que realmente
requieren persistencia (`rangosModificadosRef`). Esto evita tratar un rango ya
cargado desde BD como una escritura pendiente permanente.

`App.tsx` conserva las rutas existentes pero usa el data router oficial de
React Router 7. La captura utiliza `useBlocker`: una navegación interna con PUT
pendiente espera el resultado; sólo continúa si el guardado es correcto y, si
falla, permanece en la pantalla. `beforeunload` considera ahora todas las
categorías pendientes, no sólo valores y unidades.

No se modificaron backend, API, OpenAPI, modelos, BD, Alembic, catálogo,
fórmulas, permisos ni publicación.

### Validación del incremento 3

Por instrucción del propietario no se ejecutaron tests, build, migraciones ni
contenedores. Se realizó únicamente inspección estática de las rutas, tipos
instalados de React Router y bloques editados. La matriz completa queda en
`TESTING QUALITY/04_AUTOGUARDADO_NAVEGACION.md`; por tanto, este incremento no
se declara aprobado todavía.

## Límites y siguiente incremento I-08

Este control no sustituye pruebas de navegador. Continúan pendientes:

- ejecución real de cambio de ruta mientras un guardado está en vuelo;
- ejecución real de error y reintento de guardado;
- publicación con cambios nuevos durante el guardado;
- cancelación de documento al cambiar folio/versión;
- ampliar la extracción del estado de captura fuera del componente monolítico;
- extracción backend de un caso de uso por vez.

La secuencia recomendada era ejecutar la matriz antes del siguiente cambio. Por
instrucción posterior del propietario se continuó sin ejecutar pruebas y el
primer caso backend quedó aislado en `PASO6 AUDITORIA I08.md`; tanto este
incremento frontend como el Paso 6 conservan validación pendiente. P-07 mantiene
las pruebas de navegador y P-08 el desacoplamiento restante.
