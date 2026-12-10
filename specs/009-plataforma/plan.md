# Implementation Plan: Plataforma

**Branch**: `v2-django` | **Date**: 2026-12-09 | **Spec**: [spec.md](spec.md)

## Summary

- Contrato versionado que el colegio acepta antes de usar la app (control en el middleware de colegio).
- Modo soporte de solo lectura con membresía sintética, auditoría por página y página de actividad para el colegio.
- Límites del plan en todas las vías de alta.
- Paneles con indicadores para la administradora y el docente ("todos presentes" ya existía).
- Panel de plataforma con uso por colegio.
- Umbral de alerta por colegio.
- Listas con búsqueda y paginación, y enlace de restablecimiento de clave.

Detalle en [research.md](research.md).

## Technical Context

**Language/Version**: Python 3.13 · Django 6.1 · PostgreSQL 17 (sin cambios)

**Primary Dependencies**: sin nuevas

**Testing**: pytest con CSRF real; el operador con MFA verificado; correos en `mail.outbox`

**Constraints**:
- el soporte nunca escribe ni descarga;
- el operador no ve datos de estudiantes fuera del soporte (el panel de plataforma solo muestra conteos);
- ningún colegio supera su límite.

**Scale/Scope**: 2 migraciones, 1 modelo, ~8 rutas

## Constitution Check

| Principio | Cumplimiento | Estado |
|---|---|---|
| I. Aislamiento | Soporte fija un solo colegio con `en_colegio`; conteos de plataforma en un módulo de plataforma | ✅ |
| II. Datos de menores | Panel de plataforma sin datos de NNA; soporte solo lectura, auditado y visible | ✅ |
| III. Seguro por defecto | Contrato obligatorio; soporte ≤ 60 min; exportes bloqueados en soporte | ✅ |
| IV. Punta a punta | Contrato, paneles, soporte y límites en el navegador | ✅ |
| V. Integridad | Límites contados en el servicio, dentro de la transacción del alta | ✅ |
| VI. Pruebas | Por FR, incluidos intentos de escritura en soporte | ✅ |
| VII. Migraciones | Campos con valores por defecto; modelo nuevo | ✅ |
| VIII. Español | Mensajes de límite con el número del plan | ✅ |
| IX/X | Spec + STRIDE; servicios separados de vistas | ✅ |

## Modelado de amenazas (STRIDE)

| Amenaza | Escenario | Mitigación |
|---|---|---|
| **S** | Alguien se hace pasar por operador para entrar en soporte | Solo `is_staff` con MFA; inicio desde el panel de plataforma |
| **T** | El operador modifica datos del colegio | Solo lectura en `process_view`: 403 + evento |
| **R** | Negar un acceso de soporte | `AccesoSoporte` + eventos por página, visibles para el colegio |
| **I** | El operador descarga datos en soporte | Exportes bloqueados por nombre de vista |
| **I** | El panel de plataforma muestra datos de NNA | Solo conteos |
| **D** | Un colegio supera su plan | Límites en el servicio |
| **E** | Un docente acepta el contrato | Solo administradora |
| **E** | Un soporte olvidado queda abierto | Vence solo (≤ 60 min); uno nuevo cierra el anterior |

## Project Structure

```text
talent/colegios/{models.py (+AccesoSoporte), middleware.py, soporte.py, contrato.py, panel.py, configuracion.py, actividad.py, admin.py}
talent/catalogos/services/limites.py
talent/cuentas/forms.py (+RecuperarClaveForm)
templates/colegios/{panel,contrato,configuracion,actividad}.html · templates/legal/contrato_encargo.html
tests/test_contrato.py · test_paneles.py · test_limites.py · test_soporte.py · test_plataforma.py · test_listas.py
```

## Complexity Tracking

Sin violaciones.
