# Data Model: Derechos de los titulares y ciclo de vida

## Estudiante (campos nuevos)

| Campo | Tipo | Reglas |
|---|---|---|
| `bloqueado` | booleano | Por defecto `False` |
| `bloqueo_motivo` | `solicitud` \| `verificacion` \| `otro` | Solo si está bloqueado (restricción) |
| `bloqueado_en` | fecha y hora, nullable | |
| `anonimizado_en` | fecha y hora, nullable | Si tiene valor: sin RUT, correo ni bloqueo, inactivo |

## Colegio (campos nuevos)

| Campo | Tipo | Reglas |
|---|---|---|
| `retencion_anios` | entero 1–10 | Por defecto 2 |
| `estado` | + `eliminado` | |
| `eliminado_en` | fecha y hora, nullable | |

## Auditoría (acciones nuevas)

`datos_titular_exportados`, `estudiante_bloqueado`, `estudiante_desbloqueado`, `estudiante_anonimizado`,
`retencion_cambiada`, `retencion_aplicada`, `exporte_completo`, `colegio_eliminado`, `llaves_rotadas`.

El `detalle` lleva formatos, motivos de catálogo, conteos y UUID; nunca nombres, RUT ni textos.
