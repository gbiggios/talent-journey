# Data Model: Reportes y exportes

Sin tablas nuevas. Los informes leen:

| Entidad | Qué se usa |
|---|---|
| `Taller` | nombre, año, docente, activo |
| `Clase` | fecha, suspendida (para el período y el conteo de realizadas, pendientes y suspendidas) |
| `Asistencia` | presente, motivo (`sin_informar` = sin justificar; el resto = justificada) |
| `Inscripcion` | activa (marca de baja; filtro de las alertas) |
| `Estudiante` | nombres, apellidos, curso, activo |

## Valores calculados

- **Porcentaje** = presentes / asistencias registradas, en clases no suspendidas del período, redondeado; `None`
  sin registros.
- **Pendiente** = clase no suspendida, del período y de hoy o antes, sin asistencias.
- **En alerta** = inscripción activa, estudiante activo, al menos 3 asistencias registradas y porcentaje < umbral.

## Auditoría (acción nueva)

`exporte_descargado`: recurso = taller (informe de un taller) o año escolar (informe general y alertas).

`detalle`:

| Clave | Valor |
|---|---|
| `informe` | `general` \| `taller` \| `alertas` |
| `formato` | `xlsx` \| `csv` |
| `desde`, `hasta` | fechas ISO |
| `filas` | cantidad de filas de datos exportadas |
| `umbral` | solo en alertas |

Nunca nombres, cursos ni porcentajes de estudiantes.
