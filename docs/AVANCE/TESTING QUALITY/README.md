# Testing Quality — novedades por estudio

Fecha de creación: 28 de noviembre de 2026 (America/La_Paz).

Esta carpeta define cómo verificar, en entregas separadas, las novedades implementadas en:

1. [01_PARASITOLOGIA.md](01_PARASITOLOGIA.md)
2. [02_HEMOGRAMA.md](02_HEMOGRAMA.md)
3. [03_EGO.md](03_EGO.md)
4. [04_AUTOGUARDADO_NAVEGACION.md](04_AUTOGUARDADO_NAVEGACION.md)
5. [05_ALTA_ESTUDIO_ORDEN.md](05_ALTA_ESTUDIO_ORDEN.md)
6. [06_ACTUALIZACION_GRUPOS_ORDEN.md](06_ACTUALIZACION_GRUPOS_ORDEN.md)
7. [07_ELIMINACION_ESTUDIO_ORDEN.md](07_ELIMINACION_ESTUDIO_ORDEN.md)
8. [08_PUBLICACION_PARCIAL_MULTI_ESTUDIO.md](08_PUBLICACION_PARCIAL_MULTI_ESTUDIO.md)

Estos documentos son planes ejecutables de control de calidad. Su contenido no
demuestra por sí mismo que una prueba haya sido ejecutada. Cada archivo indica
expresamente si sus casos son resultados históricos o validaciones pendientes.
El registro del rollback de los cambios de rendimiento y autenticación está en
[TRASTE.md](../../../TRASTE.md).

## Contenido obligatorio de cada novedad

Todo archivo nuevo de esta carpeta debe incluir, como mínimo:

- implementación y comportamiento esperado;
- archivos frontend directos y consumidores vecinos;
- archivos backend, modelos, servicios, informe y migración/seed cuando aplique;
- contrato Pydantic/OpenAPI/TypeScript y procedimiento de regeneración;
- tabla de rutas API indicando lectura, simulación, escritura o publicación;
- tablas y campos persistidos, incluida la conservación de bases existentes;
- mapa de flujo desde la fuente hasta captura, snapshot y PDF;
- pruebas automatizadas y manuales pendientes con resultado esperado;
- permisos, concurrencia, datos ficticios y criterios de rechazo;
- declaración explícita de pruebas ejecutadas o no ejecutadas.

## Reglas obligatorias de ejecución

- Usar exclusivamente datos ficticios.
- Ejecutar backend sólo contra `lis-audit-test/db_test/lis_test`.
- Nunca reutilizar credenciales, volumen, red, contenedor o URL de producción.
- El nombre real de la base debe terminar en `_test`; las guardas deben rechazar cualquier otro destino antes de emitir SQL.
- No aplicar migraciones a la base activa como parte de estas pruebas.
- No editar `definitions.py`, seeds o expectativas para hacer pasar un resultado incorrecto. Una divergencia se investiga.
- Preservar y comparar snapshots e hashes oficiales cuando el caso incluya informes publicados.
- Detener el entorno test al finalizar. No eliminar el volumen salvo que la limpieza haya sido autorizada expresamente.

## Preparación común

Desde la raíz del repositorio:

```bash
podman compose -p lis-audit-test --env-file .env.test -f compose.test.yml up -d db_test
podman compose -p lis-audit-test --env-file .env.test -f compose.test.yml run --rm --build bootstrap_test
```

Resultado esperado:

- `TEST_BOOTSTRAP_OK`;
- rol de aplicación sin privilegios administrativos;
- esquema recreado exclusivamente en `lis_test`;
- Alembic llega a la revisión `0025_presentacion_ego` o a una revisión posterior compatible;
- ningún contacto con la base activa.

Si el bootstrap falla, no deben ejecutarse los casos funcionales. Se conserva el primer error y se revisa antes de reintentar.

## Orden recomendado

1. Bootstrap limpio.
2. Pruebas focalizadas del documento correspondiente.
3. Pruebas frontend y build si la novedad tiene presentación.
4. Inspección manual en 1366×768 y 1920×1080.
5. Regresión backend completa.
6. Registro de evidencia.
7. Detención del entorno.

Regresión común futura:

```bash
podman compose -p lis-audit-test --env-file .env.test -f compose.test.yml run --rm tests discover -s tests
cd frontend
npm run test:frontend
npm run build
```

Resultados esperados con el estado documentado en Paso 8:

- backend: `306 tests`, `OK`;
- frontend: `5` archivos, sin fallos;
- TypeScript y Vite: build correcto;
- las advertencias conocidas de Fontconfig/deprecaciones no se confunden con fallos.

Al finalizar:

```bash
podman compose -p lis-audit-test --env-file .env.test -f compose.test.yml stop
```

## Evidencia mínima por ejecución

Registrar en un acta separada:

| Dato | Contenido requerido |
|---|---|
| Fecha y zona | Fecha/hora en `America/La_Paz` |
| Revisión | Commit o identificador exacto del árbol probado |
| Entorno | Proyecto Compose, contenedor y nombre real de la base |
| Datos | Identificadores ficticios utilizados |
| Casos | IDs de los casos ejecutados en el archivo correspondiente |
| Resultado | Aprobado/Fallido por caso, con salida relevante |
| Evidencia visual | Captura ficticia, resolución y navegador, si aplica |
| Migraciones | Revisión inicial/final y verificación de snapshots |
| Incidencias | Diferencia observada, causa, responsable y siguiente acción |

## Condición global de aprobación

Una novedad se considera lista para promoción cuando todos sus casos críticos pasan, no hay regresiones, las pruebas visuales son legibles con teclado y sólo lectura, y las migraciones preservan los datos históricos especificados. Esto no autoriza por sí solo el despliegue: la promoción a la base activa continúa bajo P-11.
