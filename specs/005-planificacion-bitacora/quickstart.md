# Quickstart / guion de verificación: spec 005

## Preparación

- `uv run python manage.py migrate` y `uv run python manage.py datos_demo`: agrega, si no existen, planificaciones
  de ejemplo en distintos estados y bitácoras en algunas clases pasadas.

## Automático

`uv run pytest` y el resto del bloque de CI. **Esperado:** todo en verde, incluida la matriz ampliada.

## Guion manual

1. **Planificar (US1):** como `docente.aromos@ejemplo.cl`, en "Mis talleres" → Orquesta → Planificación:
   - crear la de un mes libre como borrador; intentar guardar un texto con el nombre y apellido de un inscrito →
     rechazo con sugerencia;
   - completar y enviar → ya no se puede editar.
2. **Revisar (US2):** como `admin.aromos@ejemplo.cl`, abrir "Planificaciones":
   - grilla con estados; filtrar "Por revisar";
   - devolver la enviada sin observación (rechazo) y con observación;
   - como docente, ver la observación, corregir y reenviar; como admin, aprobar.
3. **Bitácora (US3):** como docente, abrir una clase pasada → escribir la bitácora → la lista la marca. Intentar un
   RUT en el texto → rechazo.
4. **Base de datos:** `docker compose exec db psql -U talent -c "select texto from clases_bitacora limit 3"` →
   texto cifrado.
