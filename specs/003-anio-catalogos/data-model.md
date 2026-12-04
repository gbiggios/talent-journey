# Data Model: Año escolar y catálogos

Todos heredan `ColegioModel` (UUID, `colegio`, `creado`, `modificado`) y viven en la app `catalogos`.

## AnioEscolar

| Campo | Tipo | Reglas |
|---|---|---|
| `anio` | entero 2000–2100 | Único por colegio |
| `inicio` / `termino` | fecha | `inicio` < `termino` |
| `estado` | `preparacion` \| `activo` \| `cerrado` | Por defecto `preparacion`; a lo sumo un `activo` por colegio (índice parcial) |

**Transiciones de estado:**
- `preparacion` → `activo` (activar);
- `activo` → `cerrado` (al activar otro).

No hay vuelta atrás desde la interfaz.

## Estudiante

| Campo | Tipo | Reglas |
|---|---|---|
| `nombres` / `apellidos` | texto 1–80 | Obligatorios; espacios normalizados |
| `curso` | texto 1–30 | Obligatorio (p. ej. "5°B") |
| `rut` | `CampoCifrado`, nullable | Normalizado y con dígito verificador válido |
| `rut_indice` | texto 64, nullable | HMAC(llave, colegio:rut); único por colegio si no es nulo |
| `correo` | `CampoCifrado`, nullable | Correo institucional, validado como correo |
| `activo` | bool | Por defecto `True` |

Orden: apellidos, nombres.

## Taller

| Campo | Tipo | Reglas |
|---|---|---|
| `anio` | FK → AnioEscolar | `PROTECT` |
| `nombre` / `nombre_normalizado` | texto 1–100 | Único (`colegio`, `anio`, `nombre_normalizado`) |
| `objetivo` | texto 1–1000 | Obligatorio (A-02) |
| `cupo` | entero ≥ 1, nullable | Nulo = sin límite |
| `sala` | FK → Sala | `PROTECT`; activa al elegirla |
| `docente` | FK → `colegios.Membresia` | `PROTECT`; activa y del mismo colegio |
| `activo` | bool | |

## BloqueHorario

| Campo | Tipo | Reglas |
|---|---|---|
| `taller` | FK → Taller | `CASCADE` (no tiene historial propio) |
| `dia` | 1–6 (lunes a sábado) | |
| `inicio` / `fin` | hora | `inicio` < `fin` (restricción en la base) |

Orden: `dia`, `inicio`.

## Inscripcion

| Campo | Tipo | Reglas |
|---|---|---|
| `estudiante` | FK → Estudiante | `PROTECT` |
| `taller` | FK → Taller | `PROTECT` |
| `activa` | bool | |
| `alta` | datetime | Al inscribir o reinscribir |
| `baja` | datetime nullable | Al dar de baja |

Única (`estudiante`, `taller`): reinscribir reactiva la misma fila.

## Auditoría: acciones nuevas

- **años:** `anio_creado`, `anio_activado`, `talleres_copiados`;
- **estudiantes:** `estudiante_creado`, `estudiante_editado`, `estudiante_desactivado`, `estudiante_reactivado`;
- **talleres:** `taller_creado`, `taller_editado`, `taller_desactivado`, `taller_reactivado`;
- **horario:** `horario_agregado`, `horario_quitado`;
- **inscripciones:** `inscripcion_creada`, `inscripcion_baja`.

En `detalle` van solo identificadores y nombres de campos; nunca nombres, RUT ni correos de estudiantes.
