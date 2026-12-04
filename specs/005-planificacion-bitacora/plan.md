# Implementation Plan: Planificación y bitácora

**Branch**: `v2-django` | **Date**: 2026-12-04 | **Spec**: [spec.md](spec.md)

## Summary

Dos modelos nuevos en la app `clases`, sobre `ColegioModel`:
- `Planificacion`: una por taller y mes, con un solo catálogo de estados de revisión (borrador → enviada →
  aprobada u observada) y la observación de la administradora;
- `Bitacora`: una por clase, con el texto cifrado.

Ambos textos pasan por un control que rechaza el nombre y apellido de un inscrito del taller o un RUT. La
administradora revisa desde una grilla talleres × meses; el docente trabaja desde "Mis talleres" y desde la
pantalla de asistencia. Detalle en [research.md](research.md).

## Technical Context

**Language/Version**: Python 3.13 · Django 6.1 · PostgreSQL 17 (sin cambios)

**Primary Dependencies**: sin dependencias nuevas (`CampoCifrado` de la spec 002)

**Testing**: pytest con CSRF real; lectura directa de la tabla para la bitácora cifrada

**Constraints**:
- textos sin nombres completos de inscritos ni RUT, con aviso visible;
- la bitácora cifrada y fuera de la auditoría y de los logs;
- una planificación enviada o aprobada no se edita sin devolución;
- años cerrados de solo lectura.

**Scale/Scope**: 2 modelos y 10 rutas; unas 300 planificaciones y 2.400 bitácoras por año en un colegio de 30
talleres

## Constitution Check

| Principio | Cumplimiento | Estado |
|---|---|---|
| I. Aislamiento | Modelos con `ColegioModel` en la app `clases` (ya en el contrato); matriz +9 rutas | ✅ |
| II. Datos de menores | Aviso + control de nombres y RUT en los textos; bitácora cifrada; auditoría sin contenido | ✅ |
| III. Seguro por defecto | Admin o docente responsable; aprobar y devolver solo admin | ✅ |
| IV. Punta a punta | Planificar → enviar → devolver → reenviar → aprobar, y bitácora, desde la interfaz y en el navegador | ✅ |
| V. Integridad | Única por taller y mes; transiciones en el servicio con bloqueo de fila; una bitácora por clase | ✅ |
| VI. Pruebas | Por FR, incluidas transiciones inválidas, control de nombres y cifrado | ✅ |
| VII. Migraciones | Migración de `clases` + acciones de auditoría, sin tocar datos | ✅ |
| VIII. Español | Meses por nombre, estados en palabras, mensajes con la sugerencia de qué escribir | ✅ |
| IX/X | Spec + STRIDE; servicios separados de las vistas | ✅ |

## Modelado de amenazas (STRIDE)

| Amenaza | Escenario | Mitigación |
|---|---|---|
| **S** | Un docente edita o lee la planificación de otro taller | Admin o responsable; 404 + evento `acceso_rol_denegado` |
| **T** | Editar una planificación ya aprobada mandando el POST directo | Las transiciones se validan en el servicio con `select_for_update` |
| **T** | Un docente se aprueba a sí mismo | Aprobar y devolver exigen `admin_colegio` |
| **R** | Negar una devolución o un cambio | Eventos con actor, recurso y campos cambiados; `revisada_por` y `revisada_en` |
| **I** | Datos de un niño en un texto libre | Aviso, control de nombres y RUT, bitácora cifrada, sin contenido en la auditoría |
| **D** | Textos enormes | Límites de 2.000 y 1.000 caracteres en formulario y servicio |
| **E** | Un docente aprueba por la URL | `requiere_rol(ADMIN)` |

## Project Structure

```text
talent/clases/
├── models.py                            # + Planificacion, Bitacora
├── services/{planificaciones,bitacora,textos}.py
├── planificaciones.py                   # vistas + formularios + urlpatterns
├── clases.py                            # + vista de bitácora
templates/clases/planificaciones/…
tests/test_planificaciones.py · test_revision.py · test_bitacora.py · test_textos.py
```

## Complexity Tracking

Sin violaciones.
