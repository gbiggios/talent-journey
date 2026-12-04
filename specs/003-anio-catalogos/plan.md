# Implementation Plan: Año escolar y catálogos

**Branch**: `v2-django` | **Date**: 2026-12-04 | **Spec**: [spec.md](spec.md)

## Summary

En la app `catalogos` se agregan cinco modelos, todos con `ColegioModel`:
- `AnioEscolar`, con un solo año activo por colegio;
- `Estudiante`, con RUT y correo cifrados y un índice ciego por colegio;
- `Taller`, cuyo docente es una `Membresia`;
- `BloqueHorario`, con detección de choques;
- `Inscripcion`, con cupo y choque de horario.

Los servicios bloquean las filas (`select_for_update`) para evitar carreras. Se agregan las pantallas de
administración y "Mis talleres" para el docente, todo dentro de la matriz de aislamiento. Detalle en
[research.md](research.md).

## Technical Context

**Language/Version**: Python 3.13 · Django 6.1 · PostgreSQL 17 (sin cambios)

**Primary Dependencies**: sin dependencias nuevas (`CampoCifrado` de la spec 002)

**Testing**: pytest con CSRF real; prueba directa sobre las tablas para verificar el cifrado

**Constraints**:
- RUT y correo nunca en claro en la BD ni en la auditoría;
- índice ciego con llave propia;
- años cerrados de solo lectura;
- nada se borra salvo bloques de horario.

**Scale/Scope**: 5 modelos y unas 25 rutas; objetivo de 2.000 estudiantes por colegio con búsqueda < 1 s

## Constitution Check

| Principio | Cumplimiento | Estado |
|---|---|---|
| I. Aislamiento | Todos los modelos con `ColegioModel`; contrato automático (app `catalogos`); matriz +16 rutas; el índice ciego incluye el colegio | ✅ |
| II. Datos de menores | Primeros datos de NNA: minimización (sin fecha de nacimiento, apoderados ni contacto), RUT y correo cifrados, el docente ve solo nombre y curso, auditoría sin datos personales | ✅ |
| III. Seguro por defecto | Llave del índice separada; búsqueda por RUT sin descifrar en masa | ✅ |
| IV. Punta a punta | Crear año → taller → horario → inscribir, desde la interfaz y en el navegador | ✅ |
| V. Integridad | Unicidades por colegio y año, un activo por colegio, cupo con bloqueo de fila, `PROTECT` y desactivar en vez de borrar | ✅ |
| VI. Pruebas | Pruebas por FR, incluidos choques, cupo, año cerrado, cifrado en la BD y permisos del docente | ✅ |
| VII. Migraciones | Migración nueva de `catalogos`, sin tocar los datos existentes | ✅ |
| VIII. Español | Mensajes de choque que nombran el taller; formularios con el error junto al campo | ✅ |
| IX/X | Spec + STRIDE; servicios separados de las vistas | ✅ |

## Modelado de amenazas (STRIDE)

| Amenaza | Escenario | Mitigación |
|---|---|---|
| **S** | Un docente se hace pasar por responsable de otro taller | La propiedad se verifica con la membresía del usuario autenticado; un taller ajeno responde 404 y queda auditado |
| **T** | Pasar el cupo con dos inscripciones simultáneas; dos años activos a la vez | `select_for_update` sobre el taller y los años; índice único parcial para el año activo |
| **T** | Modificar el pasado (año cerrado) | Los servicios rechazan con `AnioCerrado`; hay prueba por operación |
| **R** | Negar una baja o un cambio de horario | Eventos con actor, colegio y recurso |
| **I** | Filtración de la BD expone el RUT de niños o los cruza entre colegios | RUT y correo cifrados; índice HMAC con llave propia **y el colegio en la entrada** (no se pueden enlazar) |
| **I** | Un docente ve datos de más | "Mis talleres" muestra solo nombre y curso de sus inscritos |
| **D** | Búsqueda costosa | Paginación; candidatos limitados a 10; índice en `rut_indice` |
| **E** | Un docente inscribe o edita | `requiere_rol(ADMIN)` en todas las rutas de gestión |

## Project Structure

```text
talent/core/rut.py                        # normalizar, validar (módulo 11), formatear
talent/catalogos/
├── models.py                             # + AnioEscolar, Estudiante, Taller, BloqueHorario, Inscripcion
├── services/{__init__,salas,anios,estudiantes,talleres}.py
├── anios.py · estudiantes.py · talleres.py · mis_talleres.py   # vistas + formularios + urlpatterns
templates/catalogos/{anios,estudiantes,talleres,mis_talleres}/…
tests/test_anios.py · test_estudiantes.py · test_talleres.py · test_inscripciones.py · test_mis_talleres.py · test_rut.py
```

## Complexity Tracking

Sin violaciones.
