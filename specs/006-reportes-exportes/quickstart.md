# Quickstart / guion de verificación: spec 006

## Preparación

- `uv sync` (instala `openpyxl`).
- `uv run python manage.py datos_demo`: si ningún estudiante demo está bajo el 75 % en un taller, deja a dos
  estudiantes de Los Aromos con baja asistencia para que las alertas tengan contenido.

## Automático

`uv run pytest` y el resto del bloque de CI. **Esperado:** todo en verde, incluida la matriz ampliada.

## Guion manual

1. **Informe (US1):** como `admin.aromos@ejemplo.cl`, "Reportes":
   - el año completo y luego un mes (abril): los conteos cambian;
   - un rango con el término antes del inicio → error y período por defecto;
   - abrir un taller: presentes, justificadas, sin justificar y %; las bajas marcadas.
2. **Estudiante (US2):** "Estudiantes" → un estudiante: % por taller y total del año.
3. **Alertas (US3):** "Reportes" → "Alertas": los estudiantes bajo 75 %; con umbral 60 la lista se acorta.
4. **Exportes (US4):** descargar el informe general en Excel y en CSV, y el de un taller:
   - el Excel abre sin reparaciones, con una hoja por taller y la hoja "Acerca de";
   - el CSV abre en columnas y con tildes;
   - la auditoría (`Evento`) tiene un `exporte_descargado` por descarga.
5. **Docente:** como `docente.aromos@ejemplo.cl`, "Reportes" muestra solo sus talleres; la URL del informe de un
   taller ajeno → 404.
