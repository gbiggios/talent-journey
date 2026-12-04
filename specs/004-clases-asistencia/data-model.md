# Data Model: Clases y asistencia

Todos heredan `ColegioModel` (UUID, `colegio`, `creado`, `modificado`) y viven en la app nueva `clases`.

## PeriodoSinClases

| Campo | Tipo | Reglas |
|---|---|---|
| `anio` | FK `catalogos.AnioEscolar`, PROTECT | Año no cerrado al crear o quitar |
| `desde` / `hasta` | fecha | `desde` ≤ `hasta`; ambas dentro de `anio.inicio`–`anio.termino` |
| `descripcion` | texto 1–80 | Obligatoria (p. ej. "Vacaciones de invierno") |

Se puede quitar (no tiene historia propia). Orden: `desde`.

## Clase

| Campo | Tipo | Reglas |
|---|---|---|
| `taller` | FK `catalogos.Taller`, PROTECT | Taller activo al crear o generar |
| `fecha` | fecha | Dentro de las fechas del año del taller |
| `inicio` / `fin` | hora | `inicio` < `fin` (check) |
| `suspendida` | booleano | Por defecto `False` |
| `motivo_suspension` | `feriado` \| `actividad` \| `docente` \| `clima` \| `otro` \| vacío | Obligatorio si está suspendida; vacío si no |

- **Unicidad:** `(taller, fecha, inicio)`.
- **Orden:** `fecha`, `inicio`.
- **Estado mostrado** (no se guarda): suspendida → "Suspendida (motivo)"; con asistencia → "Con asistencia"; fecha
  pasada o de hoy sin asistencia → "Pendiente de registrar"; futura → "Programada".
- **Transiciones:**
  - programada ↔ suspendida, solo sin asistencia;
  - eliminar, solo sin asistencia;
  - año cerrado → ninguna.

## Asistencia

| Campo | Tipo | Reglas |
|---|---|---|
| `clase` | FK `Clase`, PROTECT | No suspendida, fecha ≤ hoy, año no cerrado |
| `estudiante` | FK `catalogos.Estudiante`, PROTECT | En la nómina de la clase (R4) |
| `presente` | booleano | |
| `motivo` | `sin_informar` \| `salud` \| `familiar` \| `otro` \| vacío | Vacío si presente; por defecto `sin_informar` si ausente |
| `nota` | `CampoCifrado`, nullable | ≤ 200 caracteres; solo si ausente |
| `registrada_por` | FK `Usuario`, PROTECT | Quien guardó el último cambio de esa fila |

- **Unicidad:** `(clase, estudiante)`.
- **Check:** `presente` implica `motivo` vacío.

## Auditoría (acciones nuevas)

`periodo_sin_clases_creado`, `periodo_sin_clases_quitado`, `clases_generadas`, `clase_creada`, `clase_editada`,
`clase_suspendida`, `clase_reactivada`, `clase_eliminada`, `asistencia_registrada`, `asistencia_modificada`.

El `detalle` solo lleva cantidades, nombres de campos y UUID (por ejemplo `{"creadas": 64, "existentes": 0}` o
`{"cambios": 2, "estudiantes": ["<uuid>", "<uuid>"]}`); nunca nombres, motivos ni notas.
