# Quickstart / guion de verificación: spec 003

## Preparación

- Agregar `INDICE_CIEGO_LLAVE` a `.env` (generar con
  `python -c "import secrets; print(secrets.token_urlsafe(32))"`).
- `uv run python manage.py migrate` y `uv run python manage.py datos_demo`: agrega el año 2026, estudiantes
  ficticios, talleres con horario e inscripciones si no existen.

## Automático

`uv run pytest` y el resto del bloque de CI. **Esperado:** todo en verde, incluida la matriz ampliada.

## Guion manual

1. **Año (US1):**
   - Como administradora de Los Aromos, ver el 2026 activo.
   - Crear el 2027 (en preparación) → "Copiar talleres" → resumen.
   - Activar el 2027 → el 2026 queda cerrado; en el 2026 no aparecen botones para editar.
2. **Estudiantes (US2):**
   - Crear uno con RUT `12.345.678-5` y otro con RUT inválido (error junto al campo).
   - Buscar por "12345678-5" y por parte del nombre.
   - Desactivar y reactivar.
3. **Talleres (US3):**
   - Crear "Robótica" con objetivo, sala y docente.
   - Agregar el bloque lunes 16:00–17:30.
   - Agregar un bloque que choque en sala con otro taller → mensaje con el nombre del taller.
4. **Inscripciones (US4):**
   - Inscribir estudiantes buscándolos (htmx).
   - Intentar pasar el cupo, inscribir dos veces y un choque de horario.
   - Dar de baja.
5. **Docente (US5):** como `docente.aromos@ejemplo.cl` ver "Mis talleres" con nombre y curso de los inscritos (sin
   RUT); pegar la URL de un taller ajeno → 404.
6. **Base de datos:** `docker compose exec db psql -U talent -c "select rut, correo from catalogos_estudiante limit 3"`
   → texto cifrado, sin RUT ni correos legibles.
