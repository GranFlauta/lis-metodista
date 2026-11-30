# Paso 3 — línea base de cálculo, API, permisos, concurrencia e informes

Fecha de cierre: 27 de noviembre de 2026 (America/La_Paz).

Nota de estado: esta evidencia describe la ejecución anterior al rollback selectivo
de `TRASTE.md`; las mejoras de rendimiento, autenticación, health y PDF no deben
considerarse activas en el árbol actual.

Estado: **completado, con línea base reproducible y sin fallos críticos ocultos**.

Dependencias:

- [PASO1 AUDITORIA.md](<PASO1 AUDITORIA.md>) aisló la base de pruebas y desplegó `0022`/`0023`.
- [PASO2 AUDITORIA.md](<PASO2 AUDITORIA.md>) comprobó restauración y separó privilegios administrativos y de ejecución.

Los pendientes de copia off-site, cifrado, rotación y definición formal de RPO/RTO quedan aplazados por decisión del propietario hasta el cierre global de la auditoría. No se consideraron parte de I-03.

## Objetivo alcanzado

Se estableció una línea base ejecutada sobre `lis-audit-test/db_test/lis_test`, recreada desde cero mediante los mecanismos oficiales y migrada de `0001` a `0023`. La suite usa `lis_test_app` para las peticiones y reserva `lis_test_admin` para bootstrap y limpieza.

La ejecución final cubre cálculo, catálogo, los trece estudios, captura, contratos API existentes, permisos, concurrencia, publicación, snapshots, inmutabilidad, PDF, sesiones, usuarios, estadísticas, recuperación y guardas de infraestructura.

No se ejecutaron pruebas contra la base activa, no se desplegó código en producción y no se utilizaron datos clínicos reales.

## Resultado final

| Control | Resultado |
|---|---:|
| Bootstrap aislado y Alembic `0001 → 0023` | Correcto |
| Suite backend completa | **297/297** |
| Casos dirigidos de corrección | **9/9**, después **2/2** |
| Prueba frontend de formato numérico | **1/1** |
| Compilación TypeScript/Vite | Correcta, 89 módulos |
| `git diff --check` | Correcto |

La regresión backend final tardó 75,131 segundos en este equipo. La duración es evidencia de esta ejecución, no un objetivo operativo.

## Matriz de recorridos críticos

| Área | Evidencia comprobada | Estado |
|---|---|---|
| Motor y Decimal | Coma/punto, precisión, `ROUND_HALF_UP`, vacío distinto de cero, división por cero y fórmulas seguras | Aprobado |
| Captura y API | Claves autorizadas, tipos, `null`, no redondeo de entrada, vista previa sin escritura y guardado equivalente | Aprobado |
| Acceso | Sin sesión `401`; orden ajena `404`; ADMIN/visitante sin escritura clínica; jefatura sólo supervisa lo ajeno | Aprobado |
| Concurrencia | Numeración, solapamientos, `fila_version`, dos PUT simultáneos y órdenes bloqueadas/publicadas | Aprobado |
| Publicación | Folio, snapshot, hash y evento; publicación sin escrituras parciales | Aprobado |
| Inmutabilidad | Trigger rechaza modificación de contenido y eliminación de informes | Aprobado |
| Informes y PDF | Sólo vigente, evento de emisión, Carta, paginación, firma, vacíos, cero y “No calculable” | Aprobado |
| Sesión | Actividad humana, latidos, refresh, expiración, tope absoluto, logout e inactividad de usuario | Aprobado |
| Roles definitivos | ADMIN, BIOQUIMICO, JEFE_BIOQUIMICO y VISITANTE, con controles efectivos en backend | Aprobado |
| Hepatograma | GOT/AST y GPT/ALT en 40 inclusivo; overrides, valores y snapshots anteriores conservados | Aprobado |

## Matriz de los trece estudios

| Estudio | Especialización validada | Estado |
|---|---|---|
| Hemograma | Estimados, diferencial porcentual/absoluto y suma backend | Aprobado |
| Coagulograma | Seis unidades editables y Grupo/RH sin unidad | Aprobado |
| Química | Captura decimal, referencias, opciones y campos utilizados | Aprobado |
| Electrolitos | Completitud, vacíos y banderas | Aprobado |
| Perfil Lipídico | Friedewald, TG 400, entradas ausentes y no calculable | Aprobado |
| Hepatograma | Referencias 40/40, bilirrubina derivada y conservación histórica | Aprobado |
| Proteinograma | Derivados y división por cero | Aprobado |
| EGO | Opciones químicas, confirmación, texto y `RECUENTO_MICROSCOPICO` | Aprobado |
| Inmunoserología | PCR/FR/ASTO, Widal, VDRL, CHAGAS, muestra/método y sensibilidad | Aprobado |
| Perfil Cardíaco | Troponina cualitativa separada y parámetros numéricos | Aprobado |
| Perfil Pancreático | Orden, títulos, unidades y referencias | Aprobado |
| Parasitología | Selecciones, Moco fecal, copro simple/seriado y muestras parciales | Aprobado |
| Curva de tolerancia | Horas reales, huecos, cruce de fecha, escala y persistencia | Aprobado |

## Fallos reproducidos y correcciones

### 1. EGO aceptaba valores fuera del catálogo

`normalizar_y_validar_valor_entrada` trataba todos los campos químicos de EGO como texto libre aunque `definitions.py`, el seed y D3-04 los declaran `SELECCION` con opciones. Se retiró ese bypass.

Resultado: `NITRITOS="Invalido"` y cualquier texto ajeno a las opciones reciben `400 VALIDACION`. Vacío y `--` siguen representando ausencia y no se convierten en cero ni resultado. Los datos históricos no fueron reescritos.

### 2. JWT usaba dos relojes distintos

PyJWT validaba automáticamente `iat` con el reloj real mientras `exp` y la política de sesión usan `app.core.clock.ahora()`. Un refresh emitido bajo reloj simulado podía ser rechazado antes de la validación central.

Se desactivó únicamente la validación automática de `iat`/`exp` y se validan ambos claims de forma explícita contra `ahora()`. También se rechazan tipos inválidos y tokens realmente emitidos en el futuro. Se añadió una prueba negativa para demostrar que el cambio no relaja esa protección.

### 3. Estado ORM obsoleto en la prueba de expiración

La petición revocaba correctamente la sesión y respondía `401 SESION_EXPIRADA`, pero la prueba consultaba una entidad ya cargada por otra sesión. Ahora fuerza `refresh` antes de verificar `revocada_en`.

### 4. Fixture de migración contaminaba el catálogo compartido

La simulación de `0016` confirmaba un parámetro histórico agregado al catálogo activo y después sólo revertía la migración. El parámetro sobrevivía y hacía fallar pruebas posteriores según el orden de ejecución.

La fixture mantiene esa preparación dentro de la misma transacción y la revierte al finalizar. La migración y el caso inmediatamente posterior pasaron también en ejecución dirigida y secuencial.

### 5. Expectativas históricas desactualizadas

- DA-03 exige `SANGRE OCULTA EN HECES` en mayúsculas para Inmunoserología; se alinearon dos expectativas del catálogo vigente. La expectativa de la revisión histórica `0019` se conservó sin alterarla.
- La prueba de coproparasitológico simple confundía el `aria-label` accesible con repetición visual del nombre. Ahora comprueba que el nombre no aparezca como celda de resultado, conservando la etiqueta accesible.
- La prueba de edad volvía el reloj hacia atrás después de emitir el JWT. Ahora inicia sesión bajo el mismo reloj simulado que usa el escenario.

## Respuestas API críticas comprobadas

- Sin sesión válida: `401` controlado.
- BIOQUIMICO ante orden ajena: `404` sin revelar detalle.
- ADMIN, VISITANTE o supervisor ante escritura no autorizada: `403`.
- Entrada inválida: `400 VALIDACION`.
- Orden publicada o bloqueada ante guardado: `409`.
- `fila_version` antigua: `409 CONFLICTO_VERSION`.
- Cálculo válido: `200` sin persistencia.
- Publicación válida: `201` con folio, snapshot, hash y evento.
- PDF de `PAPELERA`, `DESPLAZADO` o `RECICLAJE`: rechazado.

## Avisos no bloqueantes registrados

La suite terminó correctamente, pero emitió avisos que deben formar parte de la deuda técnica posterior:

1. `PydanticDeprecatedSince20` por uso de `.dict()` en `evaluacion_service.py`.
2. Deprecaciones de Starlette relacionadas con `httpx`, cookies por petición y la constante HTTP 422.
3. `ResourceWarning` de conexiones psycopg que el proceso recolector encuentra abiertas al terminar algunas clases de integración.
4. Fontconfig no tiene un directorio de caché escribible dentro de la imagen; no impidió generar ni validar los PDF.

No se clasifican como fallos funcionales, pero conviene resolverlos antes de actualizar las dependencias mayores.

## Límites de esta iteración

- I-03 acredita la conducta cubierta por las pruebas existentes; no demuestra cobertura de interfaz por navegador ni sustituye una validación clínica humana.
- El frontend todavía presenta un control editable para algunas selecciones; el backend ya aplica el contrato estricto. La alineación del control visual y la generación de tipos pertenecen a I-06.
- No se reorganizaron carpetas, servicios, componentes ni CSS.
- No se añadieron métricas persistentes ni una plataforma de observabilidad; corresponden a I-07.
- No se modificó el esquema ni se añadió una migración Alembic en este paso.

## Reversión y protección de datos

Los cambios de producción de I-03 están limitados a validación de entradas y reloj JWT. Revertirlos es un cambio de código; no requiere downgrade ni restauración de BD porque no se reescribieron filas ni snapshots. Revertir la validación EGO reintroduciría la contradicción con D3-04 y no se recomienda sin una nueva decisión clínica documentada.

El proyecto `lis-audit-test` se detuvo al finalizar. Su contenedor y red se retiraron; el volumen aislado se conservó para iteraciones posteriores. La base activa y sus servicios no fueron usados ni reiniciados.

## Decisión de cierre

**I-03 queda cerrado.** No quedan fallos críticos de acceso, aislamiento, cálculo, concurrencia, publicación o inmutabilidad ocultos como “preexistentes”.

I-04 e I-05 ya fueron cerrados en Paso 1. La siguiente iteración recomendada es **I-06: contrato de captura tipado y metadatos coherentes**, antes del desacoplamiento I-08 o de la separación CSS I-09.
