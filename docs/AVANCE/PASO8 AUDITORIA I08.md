# Paso 8 de auditoría — I-08, eliminación de estudio

Fecha: 28 de noviembre de 2026 (America/La_Paz).

Estado: **implementado y validado automáticamente; navegador pendiente**.

## Objetivo

Extraer la eliminación de un estudio sin mezclarla con publicación o creación
de orden, preservando el descarte físico del borrador cuando se elimina el
último estudio.

Ruta: `DELETE /api/ordenes/{id}/estudios/{id_estudio}`.

## Implementación backend

Se añadió `ResultadoEliminarEstudioBorrador` y
`eliminar_estudio_borrador` a
`backend/app/services/orden_estudios_service.py`.

El servicio concentra permisos, estado, pertenencia, eliminación, conteo de
estudios restantes y un solo commit por resultado. El adaptador de
`backend/app/api/ordenes.py` conserva los mensajes y JSON anteriores.

Cuando queda al menos un estudio devuelve la orden; cuando no queda ninguno
inserta `borradores_descartados`, elimina la orden y devuelve el indicador de
descarte. No toca informes oficiales.

## Integración frontend

`CapturaResultadosPage.tsx` cancela los temporizadores y espera
`ejecutarGuardado()` antes del DELETE. Un error de persistencia detiene la
eliminación. Esto evita guardar después contra una orden ya descartada.

`frontend/src/api/ordenes.ts` incorpora `EliminarEstudioResponse` con los nombres
reales del backend. Se eliminó la discrepancia local `message`/`mensaje`.

## Validación

Entorno backend: `lis-audit-test/db_test/lis_test`.

- focalizada de permisos/estado/cascada: 1/1;
- regresión Fase 3.8: 10/10;
- frontend: 5/5 archivos de pruebas;
- TypeScript/Vite: build correcto, 96 módulos.

Se validó el descarte total mediante el caso histórico y la eliminación parcial
con resultados hijos mediante el caso nuevo. La base activa no fue consultada.

Persisten avisos conocidos de P-10 y el aviso Vite de chunk mayor a 500 kB. No
causaron fallos.

## Pendientes

- prueba real de navegador para guardar antes de eliminar y salida tras el
  descarte total, agregada a P-07;
- concurrencia de DELETE;
- generación del contrato completo de órdenes en P-17.

## Próximo límite

Los tres endpoints de modificación de estudios ya residen en
`orden_estudios_service.py`. El siguiente paso de I-08 debe reevaluar el orden
del plan antes de tocar creación de orden, guardado de resultados o publicación;
publicación es la frontera de mayor riesgo y no debe ser la siguiente extracción
automática.

## Estado del plan

- Paso 5 / I-08 frontend: guard de navegación implementado, navegador pendiente.
- Paso 6 / I-08 backend: alta validada.
- Paso 7 / I-08 backend: grupos validados.
- **Paso 8 / I-08 backend/frontend: eliminación validada automáticamente.**
