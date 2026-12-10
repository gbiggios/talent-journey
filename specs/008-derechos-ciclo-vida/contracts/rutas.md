# Contrato de interfaz: rutas web y comandos (spec 008)

**Rol:** administradora del colegio activo; POST con CSRF; recurso de otro colegio → 404 auditado.

| Método | Ruta | Resultado |
|---|---|---|
| GET/POST | `/privacidad/` | Retención (`retencion_anios`, 1–10) y vista previa de lo que vence; enlace al exporte |
| POST | `/privacidad/exporte/` | `clave` → ZIP `datos-<colegio>-<fecha>.zip`; clave incorrecta → mensaje y evento denegado |
| GET | `/privacidad/estudiante/<uuid>/datos/` | `?formato=xlsx` (defecto) o `json` → datos del titular |
| POST | `/privacidad/estudiante/<uuid>/bloquear/` | `motivo` de catálogo |
| POST | `/privacidad/estudiante/<uuid>/desbloquear/` | |
| GET/POST | `/privacidad/estudiante/<uuid>/anonimizar/` | GET: confirmación con menciones; POST `confirmacion=ANONIMIZAR` |

La ficha del estudiante suma "Derechos del titular" (descargar, bloquear o desbloquear, anonimizar) y el menú de
la administradora suma "Privacidad".

**Matriz de aislamiento:** `privacidad:datos`, `privacidad:bloquear`, `privacidad:desbloquear`,
`privacidad:anonimizar`.

## Comandos (operador)

```text
uv run python manage.py aplicar_retencion [--colegio <uuid o nombre>] [--aplicar]
uv run python manage.py eliminar_colegio <uuid> --confirmar "<nombre exacto>" [--sin-exporte] [--constancia ruta] [--aplicar]
uv run python manage.py rotar_llaves [--aplicar]
```

Sin `--aplicar` todo corre en una transacción que se revierte y se imprime el resumen.
