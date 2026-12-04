# Quickstart / guion de verificación: spec 004

## Preparación

- `uv run python manage.py migrate` y `uv run python manage.py datos_demo`: agrega, si no existen, las vacaciones de
  invierno de 2026, las clases de marzo a hoy con asistencia y las clases futuras del año.

## Automático

`uv run pytest` y el resto del bloque de CI. **Esperado:** todo en verde, incluida la matriz ampliada.

## Guion manual

1. **Calendario (US1):**
   - Como administradora de Los Aromos, abrir el calendario de 2026 y agregar un feriado en una fecha futura con
     clases → mensaje con las clases suspendidas.
   - Generar las clases de todos los talleres de nuevo → resumen sin clases nuevas (ya existían).
2. **Clases (US3):**
   - Abrir las clases de Robótica: ordenadas, con fechas dd-mm-aaaa y estados.
   - Suspender una clase futura con "Actividad del colegio"; reactivarla.
   - Crear una clase extra un sábado; intentar otra en la misma sala y hora → mensaje con el taller.
   - Intentar eliminar una clase con asistencia → rechazo.
3. **Asistencia (US2):**
   - Como `docente.aromos@ejemplo.cl`, abrir "Mis talleres" → Orquesta → la clase de hoy o la última pendiente →
     "Pasar lista".
   - Marcar a una persona ausente con motivo "Salud" → guardar → volver a abrir: igual.
   - Abrir la asistencia de un taller ajeno pegando la URL → 404.
4. **Resumen (US4):** ver el porcentaje del taller y de cada estudiante; las clases pendientes aparecen aparte.
5. **Base de datos:** `docker compose exec db psql -U talent -c "select nota from clases_asistencia where nota is not null limit 3"`
   → texto cifrado.
