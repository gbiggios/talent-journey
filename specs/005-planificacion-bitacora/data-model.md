# Data Model: Planificación y bitácora

Ambos heredan `ColegioModel` (UUID, `colegio`, `creado`, `modificado`) y viven en la app `clases`.

## Planificacion

| Campo | Tipo | Reglas |
|---|---|---|
| `taller` | FK `catalogos.Taller`, PROTECT | El año del taller no está cerrado al crear o cambiar |
| `mes` | entero 1–12 | Dentro de las fechas del año del taller; único por taller |
| `habilidades` / `recursos` / `actividades` | texto ≤ 2.000 | Pueden estar vacíos en borrador; obligatorios para enviar; pasan el control de nombres y RUT |
| `estado` | `borrador` \| `enviada` \| `observada` \| `aprobada` | Por defecto `borrador` |
| `observacion` | texto ≤ 1.000 | Última observación de la administradora (vacía si nunca se devolvió) |
| `revisada_por` | FK `Usuario`, nullable, PROTECT | Quién aprobó o devolvió por última vez |
| `revisada_en` | fecha y hora, nullable | |

- **Unicidad:** `(taller, mes)`.
- **Orden:** `mes`.
- **Transiciones:** ver research R2. Editar: `borrador` u `observada`. Eliminar: `borrador`.

## Bitacora

| Campo | Tipo | Reglas |
|---|---|---|
| `clase` | OneToOne `Clase`, PROTECT | Clase no suspendida, de hoy o anterior, de un año no cerrado |
| `texto` | `CampoCifrado` | 1–2.000 caracteres; pasa el control de nombres y RUT |
| `escrita_por` | FK `Usuario`, PROTECT | Último en guardarla |

Guardar el texto vacío elimina la fila.

## Auditoría (acciones nuevas)

`planificacion_creada`, `planificacion_editada`, `planificacion_enviada`, `planificacion_aprobada`,
`planificacion_devuelta`, `planificacion_eliminada`, `bitacora_guardada`, `bitacora_borrada`.

El `detalle` lleva el mes, los nombres de los campos cambiados o el UUID de la clase; nunca el contenido de los
textos ni de la observación.
