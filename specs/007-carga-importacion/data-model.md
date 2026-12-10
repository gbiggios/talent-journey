# Data Model: Carga masiva e importación desde la v1

Sin tablas nuevas.

## Fila de la carga (en memoria y en el token de confirmación)

| Campo | Regla |
|---|---|
| `fila` | Número de fila en el Excel (para los mensajes) |
| `nombres`, `apellidos` | Obligatorios, ≤ 80 |
| `curso` | Obligatorio, ≤ 30 |
| `rut` | Opcional; normalizado `12345678-5` con dígito verificador válido |
| `correo` | Opcional; correo válido, en minúsculas |
| `accion` | `crear` \| `actualizar` \| `sin_cambios` \| `omitir` |
| `motivo` | Solo si se omite |
| `estudiante` | UUID del existente (si se actualiza) |

El token de confirmación es Fernet sobre `{"proposito": "carga_estudiantes", "colegio", "usuario", "filas": [...]}`
con las filas a crear o actualizar; vence a los 30 minutos.

## Auditoría (acciones nuevas)

- `estudiantes_importados` (carga desde Excel): `detalle = {filas, creados, actualizados, sin_cambios, omitidos,
  creados_ids, actualizados_ids}`.
- `importacion_v1`: `detalle = {anio, salas, docentes, talleres, estudiantes, inscripciones, clases, asistencias,
  bitacoras, planificaciones, avisos}` (conteos).
