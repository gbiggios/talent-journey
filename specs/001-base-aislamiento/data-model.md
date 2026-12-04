# Data Model: Base de la plataforma y aislamiento

Todas las tablas viven en PostgreSQL. Fechas en UTC; se muestran en America/Santiago.

## cuentas.Usuario

| Campo | Tipo | Reglas |
|---|---|---|
| `id` | UUID (PK) | v4, generado |
| `email` | texto ≤ 254 | Único (case-insensitive: se guarda en minúsculas). Identificador para entrar |
| `nombre` | texto ≤ 120 | Obligatorio |
| `password` | hash | Argon2; largo mínimo de la clave: 12 |
| `is_active` | bool | Por defecto `True`. Inactivo = no entra |
| `is_staff` / `is_superuser` | bool | Solo el **operador de plataforma** tiene ambos en `True` |
| `fecha_alta` | datetime | Automático |

## colegios.Colegio

| Campo | Tipo | Reglas |
|---|---|---|
| `id` | UUID (PK) | |
| `nombre` | texto ≤ 150 | Obligatorio, único (sin distinguir mayúsculas) |
| `estado` | catálogo | `activo` \| `suspendido` (por defecto `activo`) |
| `plan` | catálogo | `piloto` (único valor por ahora, D15) |
| `limite_estudiantes` | entero ≥ 0 | Por defecto 1000; se guarda y no se hace cumplir hasta la spec 009 |
| `limite_talleres` | entero ≥ 0 | Por defecto 50; ídem |
| `fecha_alta` | datetime | Automático |

No hereda de `ColegioModel` (es el dueño, no un dato de colegio). Solo lo gestiona el operador.

## colegios.Membresia

| Campo | Tipo | Reglas |
|---|---|---|
| `id` | UUID (PK) | |
| `usuario` | FK → Usuario | `PROTECT` |
| `colegio` | FK → Colegio | `PROTECT` |
| `rol` | catálogo | `admin_colegio` \| `docente` |
| `activa` | bool | Por defecto `True` |
| `fecha_alta` | datetime | |

- Única por (`usuario`, `colegio`).
- **Membresía vigente** = `activa` + usuario `is_active` + colegio `activo`.
- Tampoco hereda de `ColegioModel`: el middleware la consulta para *establecer* el contexto; la gestiona el operador.

## colegios.ColegioModel (abstracto)

| Campo | Tipo | Reglas |
|---|---|---|
| `id` | UUID (PK) | v4 (FR-009) |
| `colegio` | FK → Colegio | NOT NULL, `PROTECT`, indexado; se asigna desde el contexto al crear; nunca cambia |
| `creado` / `modificado` | datetime | Automáticos |

Managers:
- `objects = ColegioManager()`, el de **por defecto**. Filtra por `colegio_actual`; sin contexto lanza
  `ColegioNoDefinido`.
- `sin_aislamiento = models.Manager()`. Uso restringido (ver research R4/R5).

Reglas al guardar:
- si el objeto es nuevo y no trae colegio, toma el del contexto (sin contexto → error);
- si el objeto pertenece a otro colegio distinto del contexto → error.

## catalogos.Sala (hereda `ColegioModel`)

| Campo | Tipo | Reglas |
|---|---|---|
| `nombre` | texto 1–80 | Obligatorio; se recortan los espacios al inicio y al final |
| `nombre_normalizado` | texto | `nombre` en minúsculas y sin espacios en los extremos; uso interno para la unicidad |
| `activa` | bool | Por defecto `True` |

- Restricción única (`colegio`, `nombre_normalizado`) (FR-010, FR-012).
- Estados y transiciones: `activa` → `inactiva` (desactivar) → `activa` (reactivar). No hay borrado (FR-013).

## auditoria.Evento

| Campo | Tipo | Reglas |
|---|---|---|
| `id` | UUID (PK) | |
| `fecha` | datetime | Automático, indexado |
| `actor` | FK → Usuario, nullable | `PROTECT`; null en login fallido de usuario inexistente |
| `accion` | catálogo | Ver lista abajo |
| `recurso_tipo` | texto ≤ 50 | p. ej. `sala`, `colegio`, `membresia`, `usuario` |
| `recurso_id` | texto ≤ 64 | UUID u otro identificador; nunca nombres |
| `colegio` | FK → Colegio, nullable | `PROTECT` |
| `ip` | IP, nullable | |
| `resultado` | catálogo | `ok` \| `denegado` \| `error` |
| `detalle` | JSON | Acotado; **sin datos personales** (p. ej. `{"campos": ["nombre"]}`, `{"email_hmac": "…"}`) |

Inmutable: la aplicación no permite actualizar ni borrar, y un trigger de Postgres rechaza `UPDATE` y `DELETE`.

**Catálogo de acciones (spec 001):**
- sesión: `sesion_iniciada`, `sesion_fallida`, `sesion_cerrada`;
- colegio activo: `colegio_elegido`, `colegio_cambiado`, `colegio_eleccion_denegada`;
- salas: `sala_creada`, `sala_editada`, `sala_desactivada`, `sala_reactivada`;
- denegaciones: `acceso_otro_colegio_denegado`, `acceso_rol_denegado`;
- operador: `plataforma_colegio_cambiado`, `plataforma_usuario_cambiado`, `plataforma_membresia_cambiada`.

## Relaciones

```
Usuario 1─* Membresia *─1 Colegio 1─* Sala
Evento *─1 Usuario (opcional)   Evento *─1 Colegio (opcional)
```
