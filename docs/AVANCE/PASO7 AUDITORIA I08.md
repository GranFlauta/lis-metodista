# Paso 7 de auditoría — I-08, actualización de grupos

Fecha: 28 de noviembre de 2026 (America/La_Paz).

Estado: **implementado y validado en entorno aislado**.

## Objetivo

Extraer únicamente la actualización de grupos de un estudio parcial, sin tocar
eliminación, resultados, publicación o esquema.

Ruta: `PUT /api/ordenes/{id}/estudios/{id_estudio}/grupos`.

## Implementación

`actualizar_grupos_estudio_borrador` se añadió a
`backend/app/services/orden_estudios_service.py`. La ruta de
`backend/app/api/ordenes.py` conserva contrato y serialización y delega:

- permisos ADMIN/autor;
- existencia y editabilidad de la orden;
- pertenencia del estudio;
- requisito `seleccion_parcial`;
- limpieza y validación de lista no vacía;
- reemplazo de filas, actualización temporal y commit.

No hay cambios frontend, API pública, modelos, Alembic, seed o catálogo.

## Validación ejecutada

Entorno: `lis-audit-test/db_test/lis_test`.

- prueba focalizada nueva de permisos y validaciones: 1/1;
- prueba histórica de cambio de grupos: aprobada dentro de la regresión;
- módulo completo `tests.test_fase_3_8`: 9/9, `OK`.

Se verificaron ADMIN 403, ajeno 404, vacío 400 sin perder grupos anteriores,
estudio inexistente 404 y reemplazo válido. No se tocó la base activa.

Las advertencias deprecadas y de recursos coinciden con P-10 y no causaron
fallos.

## Hallazgos conservados como pendientes

P-16 se amplía con validación de pertenencia/duplicados de grupos, concurrencia
y política para resultados que salen del alcance. P-17 conserva la generación
del contrato de órdenes.

## Próximo límite

El caso `DELETE /api/ordenes/{id}/estudios/{id_estudio}` se trató de forma
separada en `PASO8 AUDITORIA I08.md`, incluida su rama de descarte físico y la
coordinación con el autoguardado frontend.

## Estado del plan

- Paso 5 / I-08 frontend: tercer incremento pendiente de navegador.
- Paso 6 / I-08 backend: alta de estudio validada.
- **Paso 7 / I-08 backend: actualización de grupos validada.**
