# Data Model: Plataforma

## Colegio (campos nuevos)

| Campo | Tipo | Reglas |
|---|---|---|
| `contrato_version` | texto, vacío si nunca aceptó | Debe ser igual a `CONTRATO_VERSION` para usar la plataforma |
| `contrato_aceptado_en` | fecha y hora, nullable | |
| `contrato_aceptado_por` | FK `Usuario`, nullable, PROTECT | Administradora que aceptó |
| `umbral_alerta` | entero 1–100 | Por defecto 75 |

## AccesoSoporte (nuevo, app `colegios`)

| Campo | Tipo | Reglas |
|---|---|---|
| `colegio` | FK `Colegio`, PROTECT | Vigente al iniciar |
| `operador` | FK `Usuario`, PROTECT | `is_staff` |
| `motivo` | texto ≤ 300 | Obligatorio |
| `inicio` | fecha y hora | |
| `fin` | fecha y hora | `inicio < fin ≤ inicio + 60 min` |
| `cerrado_en` | fecha y hora, nullable | Al terminar o vencer |

Vigente = `cerrado_en` nulo y `fin` en el futuro.

## Auditoría (acciones nuevas)

`contrato_aceptado`, `soporte_iniciado`, `soporte_terminado`, `soporte_pagina`, `soporte_denegado`,
`configuracion_cambiada`, `clave_enlace_enviado`.
