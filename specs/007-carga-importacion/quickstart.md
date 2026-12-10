# Quickstart / guion de verificación: spec 007

## Automático

`uv run pytest` y el resto del bloque de CI. **Esperado:** todo en verde.

## Guion manual

1. **Plantilla y carga (US1, US2):** como `admin.aromos@ejemplo.cl`, "Estudiantes" → "Cargar desde Excel":
   - descargar la plantilla; llenarla con filas válidas, una con RUT inválido, una sin curso y una con el RUT de un
     estudiante existente con otro curso;
   - subirla: resumen "por crear / se actualizan / omitidas" con fila y motivo;
   - confirmar: el mensaje con los conteos; los nuevos en la lista; el existente con su curso nuevo.
2. **Archivos malos:** un `.csv` renombrado a `.xlsx`, un `.xlsm`, uno de más de 2 MB → mensajes, sin error 500.
3. **Nada en disco:** después de subir, no hay archivos nuevos en el temporal del sistema ni en el proyecto.
4. **Importación v1 (US3):**
   - generar una base con el `seed.py` del tag `v1-flask` (o usar la del colegio);
   - `importar_v1 base.db --colegio "<colegio vacío>" --anio 2025` → resumen, sin cambios;
   - repetir con `--aplicar` → los reportes del año muestran los talleres y la asistencia importados;
   - repetir otra vez → rechazo: el año ya tiene talleres.
