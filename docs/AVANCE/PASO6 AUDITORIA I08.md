# Paso 6 de auditoría — I-08, primer caso de uso backend

Fecha: 28 de noviembre de 2026 (America/La_Paz).

Estado: **implementado y validado en entorno aislado**.

## Objetivo

Continuar el desacoplamiento monolítico con una sola operación backend, sin
modificar simultáneamente cálculo, publicación, contratos o esquema.

Caso seleccionado: `POST /api/ordenes/{id}/estudios`.

## Trabajo realizado

Se creó `backend/app/services/orden_estudios_service.py` con
`agregar_estudio_borrador`. El servicio concentra:

- ADMIN sin escritura;
- ocultamiento 404 para órdenes ajenas;
- rechazo de órdenes bloqueadas/publicadas;
- resolución del estudio activo por código;
- rechazo de duplicado;
- selección de la versión activa del catálogo;
- creación de `orden_estudios` y grupos de selección parcial;
- actualización temporal, commit y refresh.

`backend/app/api/ordenes.py` conserva la ruta, dependencias, request Pydantic y
serialización. Su función se limita a adaptar `id`, body, sesión y usuario hacia
el caso de uso.

## Elementos no modificados

- `PUT /api/ordenes/{id}/estudios/{id_estudio}/grupos`;
- `DELETE /api/ordenes/{id}/estudios/{id_estudio}`;
- creación/cabecera de orden;
- captura, cálculo, autoguardado y publicación;
- catálogo, seeds, Alembic y base de datos;
- contratos HTTP y frontend.

## Problemas encontrados y tratamiento

La revisión estática identificó dos riesgos previos del alta dinámica:

1. un grupo compuesto sólo por espacios puede superar la validación inicial y
   desaparecer al limpiarse;
2. dos altas simultáneas iguales quedan protegidas por el UNIQUE de BD, pero no
   existe traducción localizada de `IntegrityError` a un conflicto de dominio.

No se corrigieron dentro del refactor para conservar equivalencia y evitar
mezclar movimiento de código con una nueva regla. Se registran como P-16.

El response de órdenes continúa tipado manualmente en
`frontend/src/api/ordenes.ts`, a diferencia del contrato generado de captura.
Esta deuda se registra como P-17.

## Validación

La inspección estática confirmó:

- misma ruta y `response_model`;
- mismos mensajes y tipos de error trasladados;
- un único commit en el servicio;
- ninguna dependencia desde el servicio hacia FastAPI o el frontend;
- ningún cambio de modelo o esquema.

La ejecución del 28 de noviembre de 2026 usó exclusivamente
`lis-audit-test/db_test/lis_test`:

- bootstrap y migraciones hasta `0025`: correcto;
- regresión inicial de Fase 3.8: 7/7;
- cobertura nueva de permisos, duplicado y rollback: 1/1;
- regresión final ampliada: 9/9.

No se consultó ni modificó la base activa. Los avisos no bloqueantes quedaron
referenciados en P-10.

## Condición para el siguiente incremento

La matriz funcional de este caso quedó aprobada. El siguiente caso backend se
mantuvo separado y se documenta en `PASO7 AUDITORIA I08.md`.

## Estado del plan

- Paso 3 / I-03: cerrado.
- Paso 4 / I-06: cerrado.
- Paso 5 / I-08 frontend: tres incrementos implementados; tercero pendiente de
  validación.
- **Paso 6 / I-08 backend: primer caso de uso implementado y validado.**
