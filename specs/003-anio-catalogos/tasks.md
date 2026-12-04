---
description: "Tareas de la spec 003"
---

# Tasks: Año escolar y catálogos

**Tests**: obligatorios (constitución VI).

## Phase 1: Setup y fundamentos

- [x] T001 `INDICE_CIEGO_LLAVE` en settings, `.env.example`, `.env` local y el paso de claves aleatorias del CI
- [x] T002 `talent/core/rut.py` + `tests/test_rut.py` (normalizar, dígito verificador, formatear)
- [x] T003 Modelos `AnioEscolar`, `Estudiante`, `Taller`, `BloqueHorario` e `Inscripcion` con sus restricciones + migración
- [x] T004 Acciones nuevas de auditoría + migración
- [x] T005 Paquete `catalogos/services/` (mover salas) con `anios.py`, `estudiantes.py` y `talleres.py`

## Phase 2: US1: Año escolar (P1)

- [x] T006 [US1] Tests `tests/test_anios.py`:
  - crear, duplicado, fechas inválidas;
  - activar cierra el anterior; un solo activo;
  - año cerrado de solo lectura (taller, bloque, inscripción);
  - copiar talleres (omite nombres existentes; sin inscripciones);
  - selector del año en vista.
- [x] T007 [US1] `catalogos/anios.py` (vistas y URLs) + plantillas + menú

## Phase 3: US2: Estudiantes (P1)

- [x] T008 [US2] Tests `tests/test_estudiantes.py`:
  - alta con y sin RUT; RUT normalizado, inválido y duplicado; mismo RUT en otro colegio;
  - búsqueda por nombre y por RUT; filtros; paginación;
  - editar; desactivar y reactivar;
  - **cifrado verificado en las tablas**; auditoría sin datos personales.
- [x] T009 [US2] `catalogos/estudiantes.py` + plantillas

## Phase 4: US3: Talleres (P1)

- [x] T010 [US3] Tests `tests/test_talleres.py`:
  - alta y edición; objetivo obligatorio; nombre único por año;
  - bloques: fin > inicio; choque de sala y de docente con el nombre del taller; los que se tocan no chocan;
  - quitar un bloque; desactivar y reactivar;
  - el cupo no baja de los inscritos;
  - solo salas activas y membresías activas como opción.
- [x] T011 [US3] `catalogos/talleres.py` (talleres y bloques) + plantillas

## Phase 5: US4: Inscripciones (P1)

- [x] T012 [US4] Tests `tests/test_inscripciones.py`:
  - inscribir; cupo; duplicado; choque de horario;
  - baja y reinscripción;
  - estudiante inactivo; taller inactivo; año cerrado;
  - candidatos htmx.
- [x] T013 [US4] Inscribir, dar de baja y candidatos en `catalogos/talleres.py` + fragmento htmx

## Phase 6: US5: Mis talleres (P3)

- [x] T014 [US5] Tests (quedaron al final de `tests/test_inscripciones.py`): solo los propios; ajeno → 404 + evento; sin RUT ni correo
- [x] T015 [US5] `catalogos/mis_talleres.py` + plantillas + menú del docente

## Phase 7: Polish

- [x] T016 Matriz de aislamiento: fábricas para los modelos nuevos y las 16 rutas
- [x] T017 `datos_demo`: año 2026 activo, estudiantes ficticios, talleres con horario e inscripciones (idempotente)
- [x] T018 Verificación automática completa (ruff, pytest, bandit, pip-audit, secretos, migraciones, `check --deploy`)
- [x] T019 Guion en el navegador (Edge + Playwright) + capturas
- [x] T020 Memoria (estado, historial, roadmap, decisiones, auditoría A-xx, plan §13 si aplica) + commit + push + **CI verificado por SHA**
