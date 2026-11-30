# Paso 6 — presentación cualitativa de Parasitología

Fecha de cierre: 27 de noviembre de 2026 (America/La_Paz).

Estado: **completado para el estudio PARASITOLOGÍA**. Hemograma y EGO no fueron modificados en esta entrega.

## Alcance solicitado

Presentar `H_PYLORI_HECES` y `SANGRE_OCULTA_HECES` con la misma organización tabular utilizada por los campos cualitativos equivalentes de Inmunoserología:

`Prueba · Muestra · Método · Captura · Resultado`

Los campos deben permanecer sueltos dentro de Parasitología, sin un encabezado o sección visible llamada «SEROLOGIA».

## Implementación

Se añadió `frontend/src/features/ordenes/parasitologia/SeccionCualitativaParasitologia.tsx`.

- No dibuja título de sección.
- Presenta una fila por prueba.
- Muestra `Heces` y `Inmunocromatográfico` usando exclusivamente los metadatos recibidos por API.
- Captura mediante el selector `-- / Negativo / Positivo` definido por el catálogo backend.
- Presenta el valor elegido en la columna Resultado.
- Mantiene sólo lectura para ADMIN/supervisión.
- Conserva visible un valor histórico ajeno a las opciones actuales, sin convertirlo en una opción nueva del catálogo.

`presentacionCualitativa.ts` limita esta presentación a los códigos `H_PYLORI_HECES` y `SANGRE_OCULTA_HECES`. Los nombres visibles se compactan a `HELICOBACTER PYLORI` y `SANGRE OCULTA EN HECES`, porque la columna Muestra ya identifica `Heces`.

`CapturaResultadosPage.tsx` deriva únicamente esa sección al componente especializado. Moco fecal, coproparasitológico simple y seriado conservan sus componentes actuales.

## Fuente de verdad y bases existentes

No se modificaron `definitions.py`, fórmulas, rangos, seed, migraciones ni tablas. La API ya entregaba:

- opciones `Negativo/Positivo`;
- muestra `Heces`;
- método `Inmunocromatográfico`.

Por tanto, el cambio es exclusivamente de presentación. Borradores existentes continúan leyendo sus valores; los informes publicados y sus snapshots no cambian. No se consultó ni migró la base activa.

## Verificación

| Control | Resultado |
|---|---|
| Selección exacta de los dos códigos de Parasitología | Aprobado |
| Exclusión de Inmunoserología, listas y códigos futuros | Aprobado |
| Nombres visibles y valor histórico | Aprobado |
| Todas las pruebas frontend | 4 archivos aprobados |
| TypeScript + Vite | Build correcto, 93 módulos |
| API: muestra, método y opciones cualitativas | 1/1 aprobado |

La prueba backend dirigida se ejecutó en `lis-audit-test/db_test/lis_test`. Se observaron únicamente los avisos no bloqueantes de Fontconfig, Starlette/httpx y cierre de conexiones ya registrados en pendientes.

## Reversión

La reversión retira el componente y vuelve a la tabla cualitativa de dos columnas. No requiere Alembic, restauración ni modificación de datos.

## Siguiente estudio autorizado

El siguiente estudio registrado es Hemograma completo, limitado a investigar y corregir la precisión de Hemoglobina estimada. EGO permanece después de Hemograma y no debe mezclarse en esa entrega.
