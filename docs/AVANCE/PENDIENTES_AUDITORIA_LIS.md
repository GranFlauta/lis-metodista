# Pendientes de la auditoría LIS

Fecha de consolidación: 27 de noviembre de 2026 (America/La_Paz).

Decisión del propietario: **I-07 queda íntegramente prorrogada en este archivo**. No bloquea el inicio controlado de I-08 porque la matriz del plan exige I-03 e I-06 para esa iteración; los controles operativos de I-07 siguen siendo obligatorios para el cierre global.

Este archivo concentra lo pendiente después de I-06. No modifica ni sustituye `PLAN_EJECUCION_AUDITORIA_LIS.md`; traduce sus hallazgos e iteraciones a tareas futuras ejecutables y registra por qué se prorrogaron.

## Cómo leer las referencias

- `H-..` identifica el hallazgo del plan maestro. Cuando una tarea no nace de un hallazgo numerado se indica expresamente «sin H específico» para no inventar trazabilidad.
- `I-..` es la iteración del plan.
- «Paso» identifica la ejecución documentada en esta carpeta: Paso 2 corresponde a I-02, Paso 3 a I-03 y Paso 4 a I-06.
- Una tarea pendiente no se considera aprobada por estar descrita. Debe producir evidencia real en el entorno autorizado.

## Resumen priorizado

| ID | Pendiente | Origen | Momento propuesto | Estado |
|---|---|---|---|---|
| P-01 | Copia externa/off-site cifrada, rotada y retenida | H-06; plan §7 I-02 y §11 I-07; Paso 2 | Cierre operativo, antes de declarar recuperación productiva completa | Prorrogado por decisión del propietario |
| P-02 | Acordar y medir RPO/RTO | H-06; plan §7 I-02 y §11 I-07; Paso 2 | Junto con P-01 | Prorrogado |
| P-03 | Ensayo periódico de restauración | H-06; plan §7 I-02 y §11 I-07; Paso 2 | Después de P-01/P-02 | Prorrogado |
| P-04 | Verificación efectiva de infraestructura activa | H-04, H-07; plan §3, §5 y §11 I-07 | Retomar con I-07 | Prorrogado por decisión del propietario |
| P-05 | Métricas y comprobaciones de seguridad | H-01 a H-07; plan §11 I-07 | Retomar con I-07 | Prorrogado por decisión del propietario |
| P-06 | Auditoría de ediciones de pacientes | Sin H específico; plan §11 I-07; D2-11 | Antes de producción formal | Requiere decisión de negocio/esquema |
| P-07 | Pruebas de navegador para asincronía/autoguardado | H-08 como prerrequisito ya cerrado; plan §12 I-08 | Antes de extraer todo el estado frontend | Implementación de salida protegida lista; ejecución de navegador pendiente |
| P-08 | Desacoplamiento modular backend/frontend | H-04, H-07 y H-08; plan §12 I-08 | Iteración activa | Tres incrementos frontend; tres casos backend extraídos y validados |
| P-09 | Separación y consolidación CSS | H-11; plan §12 I-09 | Después de pruebas visuales | Pendiente |
| P-10 | Deuda de dependencias y recursos de test | Sin H específico; hallada en Paso 3 y confirmada en Paso 4 | Antes de actualizaciones mayores | Pendiente no bloqueante |
| P-11 | Promoción controlada de I-06 al entorno activo | H-08/H-09; plan §9 I-06; Paso 4 | Ventana de despliegue conjunta | Código terminado, despliegue pendiente |
| P-12 | Decisiones clínicas aún no confirmadas | Sin H específico; `DECISIONES.md` §10 y D3-11 | Sólo con bioquímico responsable | Prorrogado por falta de autoridad clínica |
| P-13 | Decisiones operativas/de negocio | Sin H específico; `DECISIONES.md` §10, D36-03 | Antes de habilitar funciones afectadas | Pendiente de responsable |
| P-14 | Hemograma: precisión visible de Hemoglobina estimada | Solicitud del propietario; D-02, D3-02, D3-15 y Decimal | Cerrado en Paso 7 | Completado; despliegue activo sujeto a P-11 |
| P-15 | EGO: presentación Físico/Químico/Microscópico y texto «OTRO:» | Solicitud del propietario; D3-04, D3-16, DS-01 y UX §3 | Cerrado en Paso 8 | Completado; despliegue activo sujeto a P-11 |
| P-16 | Endurecer grupos, alcance y concurrencia de estudios dinámicos | Sin H específico; Pasos 6 y 7/I-08 | Después de las extracciones equivalentes | Pendiente separado |
| P-17 | Generar o verificar automáticamente el contrato TS de órdenes | Sin H específico; hallado en Paso 6/I-08 | Incremento posterior de contratos | Pendiente de diseño |

## P-01 — copia externa/off-site, cifrado, rotación y retención

**Trazabilidad:** H-06; plan sección 7, I-02; plan sección 11, I-07; pendiente declarado en Paso 2.

### Motivo de prórroga

Paso 2 demostró que un dump lógico actual puede restaurarse en `db_recovery`, pero todos los artefactos permanecen bajo el mismo ámbito local. Elegir ubicación externa, custodios, cifrado, retención y eliminación segura exige recursos y política operativa que no deben improvisarse desde el código. El propietario indicó tratar estos puntos al final.

### Implementación futura

1. Elegir un destino físicamente separado del servidor LIS y documentar propietario, acceso y disponibilidad sin depender de una cuenta personal.
2. Cifrar antes de abandonar el host, con claves separadas del archivo y del servidor de base de datos. No guardar clave y respaldo en el mismo volumen.
3. Mantener el `pg_dump` lógico validado como origen; transferir sólo después de `pg_restore --list` correcto y checksum local.
4. Registrar identificador de copia, instante, tamaño, checksum, resultado de transferencia y política de vencimiento, nunca pacientes, folios, snapshots, DSN o claves.
5. Definir retención diaria/semanal/mensual y eliminación verificable. Una sincronización que replica borrados no debe ser la única copia.
6. Documentar recuperación cuando el servidor original no exista; la ruta no puede depender de su volumen ni de secretos irrecuperables.

### Bases existentes

No se debe usar un dump activo como fixture ni restaurarlo sobre `lis`, `lis_test` o una base compartida. La primera verificación off-site debe terminar en una nueva instancia `db_recovery/lis_recovery` vacía. Los informes con folio, hashes, eventos y versiones deben compararse sin exponer su contenido.

### Pruebas de aceptación

- destino externo inaccesible para el rol cotidiano `lis_runtime`;
- archivo transferido cifrado y checksum idéntico tras recuperarlo;
- restauración completa desde la copia recuperada, no desde el original local;
- Alembic, relaciones, constraints, folios, eventos, hashes y triggers correctos;
- intento con clave errónea, archivo truncado o checksum distinto falla de forma visible;
- eliminación por retención no afecta copias que todavía deben conservarse.

## P-02 — RPO y RTO formales

**Trazabilidad:** H-06; plan §7 I-02 y §11 I-07; Paso 2.

### Motivo de prórroga

Los 1,278 segundos medidos en Paso 2 describen sólo `pg_restore` de una copia pequeña. No representan el tiempo total para detectar el incidente, obtener la copia off-site, provisionar PostgreSQL, restaurar, validar y reabrir el servicio. El RPO tampoco se deduce de «respaldo diario»: requiere acordar cuánta información puede perder el laboratorio.

### Implementación futura

- el responsable del laboratorio define pérdida máxima tolerable y tiempo máximo de recuperación;
- medir volumen real o una carga ficticia representativa, ancho de banda y tiempos de aprovisionamiento;
- separar métricas: última copia generada, última copia externa confirmada y última restauración verificada;
- diseñar frecuencia y retención para cumplir el RPO aprobado;
- registrar tiempo total y cada fase del ensayo para contrastar el RTO.

### Prueba de aceptación

Un acta aprobada fija RPO/RTO, el ensayo desde off-site los mide de extremo a extremo y cualquier incumplimiento queda como riesgo explícito con responsable y fecha, no como «éxito».

## P-03 — recuperación periódica

**Trazabilidad:** H-06; plan §7 I-02 y §11 I-07; Paso 2.

### Motivo de prórroga

Automatizar antes de decidir P-01/P-02 produciría un trabajo periódico sin destino, política o criterio de éxito válidos.

### Implementación futura y prueba

- programar restauración en infraestructura de recuperación efímera y aislada;
- usar datos ficticios para las evidencias; una copia real sólo se maneja bajo acceso restringido;
- comprobar estructura, hashes, inmutabilidad y capacidad de iniciar una imagen compatible;
- emitir resultado `correcto/fallido/no ejecutado`, fecha, duración y revisión, sin datos clínicos;
- alertar por ausencia de verificación, no sólo por fallo del comando;
- probar al menos una vez el procedimiento manual cuando la automatización no esté disponible.

## P-04 — infraestructura y despliegue activos

**Trazabilidad:** H-04 y H-07; plan §3 «qué sigue pendiente», §5 I-00 y §11 I-07.

### Alcance

- versión real de PostgreSQL y revisión Alembic aplicada;
- imagen/digest realmente ejecutado y cadena completa de migraciones;
- ubicación, propietario, capacidad y alertas del volumen;
- archivos Compose elegidos, puertos publicados y red efectiva;
- certificados Caddy, confianza instalada, renovación y TLS desde cada puesto;
- privilegios reales, propietarios y posible estado de RLS/políticas;
- salud de BD/esquema con tiempo límite, sin revelar versiones ni configuración al público.

### Consideración de bases existentes

La inspección es primero de sólo lectura. No cambiar propietarios, RLS, roles o `alembic_version` durante el inventario. Cualquier corrección posterior requiere respaldo recuperable, consulta de dependencias, migración/revisión propia y ventana de cambio. Nunca se ajusta manualmente `alembic_version` para que coincida con una imagen.

### Criterio de aceptación

Inventario fechado y reproducible que distingue configuración declarada de configuración efectiva. Las discrepancias se corrigen en entregas separadas y se vuelve a comprobar salud, permisos y revisión.

## P-05 — I-07: seguridad y métricas

**Trazabilidad:** H-01 a H-07; plan sección 11, I-07. H-01 a H-07 ya tienen controles parciales en Pasos 1 y 2; falta la instrumentación operativa integral.

**Estado tras rollback selectivo:** el trabajo de rendimiento y autenticación
del 29/11/2026 no está activo en el árbol actual. El alcance del rollback y los
errores aún sin diagnóstico están registrados en [TRASTE.md](../../TRASTE.md).
P-05 permanece pendiente: faltan instrumentación validada, carga real,
percentiles, contadores operativos, alertas e inventario de seguridad del
despliegue.

### Implementación futura

1. Centralizar categorías seguras de 401/403/404-denegado, expiración, bloqueo, 409 de concurrencia y error inesperado.
2. Añadir contadores una sola vez por evento y por plantilla de ruta; nunca usar ID, URL concreta, nombre, CI, folio, resultado, body, SQL, token, cookie o DSN como etiqueta.
3. Separar telemetría agregada de `log_seguridad`; ninguna métrica sustituye la trazabilidad clínica.
4. Restringir el recurso de métricas a una red/identidad interna.
5. Exponer revisión esperada/aplicada y estados de copia/restauración sin datos sensibles.
6. Analizar dependencias Python, npm, imágenes y servidor con fuente fechada. Registrar vulnerabilidad, versión, exposición, corrección y prueba; instalar un analizador no equivale a aprobar.
7. Medir línea base antes de definir umbrales y alertas.

### Pruebas

- cada escenario ficticio incrementa exactamente el contador esperado;
- reintentos internos no duplican;
- texto señuelo en credencial/paciente/resultado no aparece en métricas o logs técnicos;
- usuario no autorizado no consulta métricas;
- la instrumentación no cambia estado HTTP, transacción, folio o cálculo;
- reinicio del proceso deja claro qué contadores no son persistentes.

## P-06 — auditoría de ediciones de pacientes

**Trazabilidad:** sin H específico; plan §11.1, I-07; `DECISIONES.md` D2-11.

### Motivo de prórroga

El esquema no define aún evento ni política de retención para cambios de identidad del paciente. Agregar un log genérico sin decidir qué campos guardar podría duplicar o exponer datos personales.

### Decisiones previas necesarias

- quién puede corregir cada campo y bajo qué justificativo;
- si se guarda valor anterior completo, versión minimizada o sólo tipo de cambio;
- quién consulta la trazabilidad y cuánto tiempo se conserva;
- tratamiento de correcciones por homónimos, CI y fusión de registros.

### Implementación y pruebas

Crear migración Alembic nueva —sin reescribir migraciones aplicadas— y registrar el evento en la misma transacción del PATCH. Probar permisos backend, rollback, concurrencia, redacción en logs técnicos y lectura restringida. Las filas existentes permanecen válidas; no se inventa historial retroactivo.

## P-07 — pruebas de navegador y asincronía

**Trazabilidad:** H-08 quedó cerrado por I-06; plan §12 I-08 exige esta cobertura antes de modificar autoguardado/estado.

### Casos obligatorios

- respuestas de `/calcular` fuera de orden no pisan entradas más nuevas;
- error de guardado conserva cambios y permite reintentar;
- publicar espera confirmación del guardado;
- cambiar estudio o desmontar la pantalla cancela/ignora respuestas anteriores;
- referencias y unidades restauradas mantienen `null`, vacío y valor explícito;
- ADMIN/jefatura en sólo lectura no escriben mediante llamadas directas;
- cambio de folio/versión cancela documento anterior;
- selector histórico se visualiza, pero una edición nueva sólo admite opciones de API.
- eliminar un estudio espera el PUT pendiente y un fallo impide el DELETE;
- eliminar el último estudio navega sin intentar guardar contra la orden borrada.

Avance del Paso 5: las respuestas de cálculo fuera de orden ya tienen un
coordinador independiente y evidencia unitaria histórica. El tercer incremento
implementó lote de autoguardado y bloqueo de navegación interna, pero por
instrucción del propietario no se ejecutaron sus casos. Siguen pendientes los
recorridos reales de navegador, errores de red y publicación descritos en
`TESTING QUALITY/04_AUTOGUARDADO_NAVEGACION.md`.

El Paso 8 añadió la coordinación estática de guardado antes de eliminar. Suite
frontend y build aprobaron, pero los dos recorridos de eliminación anteriores
siguen requiriendo navegador/red real para cerrar P-07.

### Bases existentes

Usar fixtures ficticios en `lis_test`, incluidas versiones antiguas construidas expresamente. No copiar pacientes o informes reales. La prueba debe observar red y estado de UI, no duplicar fórmulas.

### Motivo de prórroga

El repositorio sólo tenía prueba Node de formato y build. Incorporar una herramienta de navegador durante I-06 habría mezclado contrato, nueva infraestructura de test y refactor de estado en una sola entrega.

## P-08 — I-08: desacoplamiento modular

**Trazabilidad:** H-04, H-07 y H-08; plan sección 12, I-08. H-08 ya no bloquea: el contrato generado es la frontera estable.

### Orden de ejecución

1. Añadir P-07 y congelar contratos/permisos/transacciones.
2. Extraer de `api/ordenes.py` un caso de uso por vez: crear, modificar estudios, guardar y publicar.
3. Dividir `evaluacion_service.py` por responsabilidades puras sólo donde las dependencias estén identificadas; conservar el motor y catálogo.
4. En frontend, separar transporte/tipos generados, estado/hook de captura, componentes comunes y presentaciones especializadas.
5. Mantener URLs, modelos SQLAlchemy, tablas y nombres de campos durante la extracción.
6. Introducir repositorios sólo para consultas que realmente necesiten aislamiento/reutilización.

### Bases existentes

No mover modelos y cambiar esquema en la misma entrega. Una extracción de código no genera migración. Si aparece una necesidad real de esquema, se detiene la extracción, se diseña migración nueva, se ensaya contra base antigua y se comprueba snapshot/inmutabilidad.

### Pruebas por incremento

Contrato generado vigente, 13 estudios, permisos por rol, dos PUT, `fila_version`, publicación atómica, folio/hash/evento, PDF histórico y suite completa. El resultado antes/después debe ser equivalente.

### Motivo de prórroga

Refactorizar antes de I-06 habría movido una frontera que ni backend ni frontend describían formalmente. Después de I-06 falta todavía cobertura de asincronía de navegador y observabilidad de I-07.

## P-09 — I-09: separación CSS

**Trazabilidad:** H-11; plan sección 12, I-09.

### Implementación futura

- capturar referencia con datos ficticios en temas y resoluciones 1366×768/1920×1080;
- inventariar selectores, media queries, impresión y orden efectivo de sobrescrituras;
- extraer tokens/tema/base sin cambiar valores;
- mover bloques por componente conservando orden, especificidad y nombres;
- usar CSS Modules en componentes aislados sólo después de identificar dependencias globales;
- mantener la plantilla del informe y sus estilos en backend;
- eliminar duplicados únicamente con comparación visual aprobada.

### Pruebas

Build, navegación por teclado, foco, contraste/estados, tablas de los 13 estudios, muestras, curva, serología, modal, vista previa, Carta e impresión oficial. Comparar ambos temas y resoluciones. CSS no debe contener rangos, fórmulas ni resultados de catálogo.

### Motivo de prórroga

`index.css` tiene reglas repetidas cuya cascada efectiva forma parte de la apariencia. Separar archivos antes de capturar esa evidencia puede cambiar alturas o prioridades aun copiando las mismas declaraciones.

## P-10 — deprecaciones y recursos de test

**Trazabilidad:** sin H específico; avisos de Paso 3/I-03 y Paso 4/I-06. Tratamiento recomendado durante I-07/I-08, antes de actualizar versiones mayores.

| Aviso | Tratamiento propuesto | Prueba esperada |
|---|---|---|
| Pydantic `.dict()` | Preferir `model_dump()` sin retirar compatibilidad histórica prematuramente | overrides iguales y suite de catálogo/migraciones |
| Starlette/httpx TestClient | Alinear versiones o adoptar el cliente recomendado después de revisar notas oficiales | autenticación, cookies, sesión y suite completa |
| Constante HTTP 422 | Sustituir por la constante vigente sin cambiar contrato público | mismo código/cuerpo esperado |
| Cookies por petición en tests | Configurar cookie en cliente y limpiar entre casos | refresh/logout sin contaminación |
| Conexiones psycopg abiertas al GC | Identificar propietario de engine/session y cerrar/disponer en teardown | suite sin `ResourceWarning`, sin romper concurrencia |
| Caché Fontconfig | Directorio escribible no persistente y sin privilegios adicionales | PDF/previa iguales y sin aviso |
| Chunk frontend > 500 kB | Medir carga y dividir por rutas/componentes sin alterar sesión ni captura | Build sin regresión y mejora de tamaño/tiempo comprobada |

No actualizar todas las dependencias a la vez. Cada cambio debe registrar versión anterior/nueva, aviso o vulnerabilidad que resuelve y regresión afectada.

## P-11 — promoción de I-06

**Trazabilidad:** H-08/H-09; plan sección 9, I-06; Paso 4.

### Consideraciones

- desplegar frontend y backend de la misma revisión;
- no ejecutar una migración Alembic por I-06: no existe cambio de esquema;
- verificar primero que la base activa siga en la revisión esperada y que la imagen contenga toda la cadena histórica;
- mantener las compatibilidades de serología, VDRL, Parasitología y Grupo/RH;
- smoke test con orden ficticia/autorizada o entorno previo: captura, cálculo y guardado, más EGO y muestras;
- comprobar que `/docs` y `/openapi.json` continúan desactivados en producción;
- reversión conjunta de ambas imágenes; no restaurar BD por un cambio sólo de código.

### Motivo de prórroga

I-06 se desarrolló y probó en el entorno aislado. Promoverlo modifica el servicio activo y requiere ventana, imagen identificada y autorización operativa; no se infiere de la orden de continuar la auditoría.

## P-12 — decisiones clínicas

**Trazabilidad:** sin H específico salvo GOT/GPT, que fue H-12 y ya está resuelto; `DECISIONES.md` §10 y D3-11.

Pendientes que requieren bioquímico responsable:

- ácido úrico 2,5–7,0 frente a 1,5–7,0;
- HbA1c 6,0–8,3 % como supuesto rango;
- fósforo 2,5–5,0 frente a 2,5–5,6;
- fosfatasa alcalina 98–279 frente a 25–90;
- denominación «Hepatitis A (Ag. superficie)»;
- incorporación o no de basófilos al diferencial;
- valores críticos, límites fisiológicos y reemplazo de GR/Hb estimados por medición.

### Regla de implementación

No corregir por conocimiento general ni por búsqueda externa. Documentar decisión, editar únicamente `definitions.py`, generar seed, crear migración nueva si debe sincronizar catálogos ya existentes y añadir pruebas de límite/conservación. No reescribir snapshots ni una migración histórica aplicada.

## P-13 — decisiones operativas y de negocio

**Trazabilidad:** sin H específico; `DECISIONES.md` §10 y D36-03.

- confirmar formato definitivo de folio;
- confirmar separador visual decimal del laboratorio;
- definir si ADMIN imprime informes vigentes;
- ratificar quién restaura desde papelera;
- definir transferencia cuando el autor queda inactivo;
- proporcionar RUC, teléfono, horario y recursos institucionales autorizados;
- decidir si inicio del estudio y toma de muestra son campos distintos.

Cada decisión debe actualizar `DECISIONES.md`, implementación y pruebas en la misma entrega. Si requiere esquema, se agrega una migración nueva y se preservan registros existentes; no se inventan valores para filas históricas.

## P-14 — Hemograma completo, Hemoglobina estimada

**Trazabilidad:** solicitud del propietario; `DECISIONES.md` D-02 y D3-02; reglas Decimal del proyecto. No corresponde a un H numerado previo.

**Estado de desarrollo:** completado el 27 de noviembre de 2026 en `PASO7 HEMOGRAMA.md`. La causa era `decimales=1` en el catálogo backend, no el formato del frontend. `definitions.py`, el seed regenerado y Alembic `0024` establecen dos decimales sin cambiar la fórmula.

Las pruebas Decimal, API, captura, persistencia, concurrencia, migración e inmutabilidad de snapshot están aprobadas. No se reescribieron resultados ni informes históricos. Sólo queda la promoción controlada de `0024` a una base activa, incluida en P-11 y no autorizada durante esta iteración.

## P-15 — EGO, presentación de sus tres secciones

**Trazabilidad:** solicitud del propietario; `DECISIONES.md` D3-04 y DS-01; `UX_GUIDE.md` §3. No corresponde a un H numerado previo.

**Estado de desarrollo:** completado el 28 de noviembre de 2026 en `PASO8 EGO.md`.

Físico, Químico y Microscópico tienen sus columnas especializadas. Química transforma sólo las etiquetas visibles y conserva los valores canónicos de BD/API. `OTROS` fue trasladado a la observación mediante `0025`, con preservación de borradores existentes e inmutabilidad de informes publicados.

Sólo queda la promoción controlada de `0025` a una base activa, incluida en P-11 y no autorizada durante esta iteración.

## P-16 — grupos, alcance y concurrencia de estudios dinámicos

**Trazabilidad:** sin H específico; hallado por inspección estática durante Paso
6, I-08, al extraer `POST /api/ordenes/{id}/estudios`.

### Evidencia y motivo de separación

El endpoint comprueba que `grupos` tenga elementos antes de limpiar espacios.
Una entrada como `[" "]` puede crear el estudio parcial sin grupos útiles. La
creación inicial de órdenes posee validaciones más estrictas, por lo que ambos
caminos no son equivalentes en este borde.

La tabla `orden_estudios` tiene `UNIQUE (id_orden, id_estudio)`, pero la ruta
hace primero una comprobación en aplicación y no captura localmente
`IntegrityError`. Dos POST simultáneos pueden alcanzar juntos el INSERT: la BD
conserva integridad, pero falta comprobar y normalizar el resultado HTTP.

La actualización de grupos comparte deudas relacionadas: no contrasta cada
grupo con los parámetros de la versión activa, un grupo repetido puede
colisionar con la PK y dos reemplazos concurrentes no tienen política explícita.
Además, retirar un grupo del alcance requiere decidir qué ocurre con resultados
borrador ya guardados para sus parámetros.

No se corrigieron durante las extracciones porque mover código y cambiar
validaciones o datos en la misma entrega impediría demostrar equivalencia.

### Implementación futura y pruebas

- limpiar grupos antes de comprobar lista vacía;
- validar duplicados y pertenencia a los grupos de la versión activa, siguiendo
  la regla existente de creación de orden;
- decidir y documentar si un grupo repetido produce 400 o se normaliza;
- traducir la colisión UNIQUE concurrente a un conflicto de dominio sin revelar
  SQL ni devolver 500;
- probar rollback completo y ausencia de filas parciales;
- probar dos POST simultáneos con datos ficticios y confirmar una sola fila.
- definir y probar la política de resultados existentes al retirar grupos,
  preservando informes oficiales y sin inventar valores;
- probar dos PUT de grupos concurrentes y documentar el resultado esperado.

No requiere migración: las restricciones ya existen. Antes de afirmar que no
hay datos anómalos en una base existente se necesita una consulta de sólo
lectura autorizada; este documento no la ejecutó.

## P-17 — contrato TypeScript de órdenes

**Trazabilidad:** sin H específico; hallado en Paso 6/I-08. H-08 resolvió el
contrato generado de captura, no todos los esquemas de órdenes.

`backend/app/schemas/orden.py` define `OrdenResponse`, mientras
`frontend/src/api/ordenes.ts` mantiene manualmente `OrdenDetalle` y tipos
vecinos. La respuesta backend contiene campos de estudios que la interfaz TS no
describe completamente. TypeScript tolera campos adicionales recibidos, pero
no detecta automáticamente una divergencia futura de nombre, nulabilidad o
tipo. Paso 8 corrigió localmente `message`/`mensaje` en la eliminación y tipó su
respuesta completa; eso no sustituye la generación automática del conjunto.

### Tratamiento futuro

- ampliar el generador OpenAPI por raíces o crear un generador separado para
  órdenes, sin editar archivos generados a mano;
- mantener request y response como fronteras distintas;
- agregar una prueba de huella equivalente a `test_contrato_openapi.py`;
- actualizar consumidores antes de retirar los tipos manuales;
- no mezclar la generación con cambios de lógica, URL o esquema.

No afecta la base de datos ni requiere Alembic.

## Secuencia recomendada al retomar

1. **I-08 modular activo:** queda pendiente la validación de navegador de Pasos
   5 y 8; Pasos 6, 7 y 8 backend están validados. Antes de otra extracción se
   debe elegir entre creación de orden y guardado de resultados; publicación no
   es el siguiente cambio recomendado por su riesgo transaccional.
2. **I-07 prorrogado:** P-04, P-05 y diseño autorizado de P-06.
3. **Cierre operativo de Paso 2:** P-01, P-02 y P-03, cuando el propietario habilite recursos off-site.
4. **I-09 estilos:** P-09 con evidencia visual.
5. **Mantenimiento:** P-10, distribuido en entregas acotadas.
6. **Despliegue:** P-11 en una ventana autorizada; su posición exacta depende de qué revisión se quiera promover.
7. **Decisiones clínicas/negocio:** P-12 y P-13 sólo con responsables competentes; pueden entrar antes si bloquean una función concreta.
8. **Estudios solicitados:** P-14 Hemograma y P-15 EGO están completados, cada uno en su entrega aislada.

## Condición de cierre global

La auditoría no debe declararse operativamente cerrada mientras no exista al menos una copia off-site recuperada con éxito, RPO/RTO aprobados y medidos, inventario efectivo del entorno activo, controles críticos de I-07 y una decisión explícita sobre la auditoría de pacientes. Los refactors I-08/I-09 pueden planificarse después sin convertirlos artificialmente en requisito para proteger los datos actuales.
