---
description: "Tareas de la spec 005"
---

# Tasks: Planificación y bitácora

**Tests**: obligatorios (constitución VI).

## Phase 1: Setup y fundamentos

- [ ] T001 Modelos `Planificacion` y `Bitacora` con sus restricciones + migración
- [ ] T002 Acciones nuevas de auditoría + migración
- [ ] T003 Servicio `textos.py` (control de nombres y RUT) + `tests/test_textos.py`
- [ ] T004 Servicios `planificaciones.py` (meses libres, crear, editar, enviar, eliminar, aprobar, devolver) y
  `bitacora.py`

## Phase 2: US1: Planificar el mes (P1)

- [ ] T005 [US1] Tests `tests/test_planificaciones.py`:
  - crear en un mes libre; meses ocupados y fuera del año no se ofrecen; única por taller y mes;
  - editar y eliminar el borrador; enviar exige los tres campos;
  - enviada no se edita ni se elimina;
  - texto con nombre de inscrito o RUT → rechazo;
  - docente ajeno → 404 + evento; año cerrado de solo lectura.
- [ ] T006 [US1] `clases/planificaciones.py` (taller, nueva, detalle, editar, enviar, eliminar) + plantillas +
  enlaces desde "Mis talleres" y el detalle del taller

## Phase 3: US2: Revisar (P1)

- [ ] T007 [US2] Tests `tests/test_revision.py`:
  - grilla con estados y filtro de enviadas;
  - aprobar; devolver exige observación; el docente la ve; reenviar;
  - devolver una aprobada;
  - el docente no aprueba ni devuelve; auditoría sin el texto de la observación.
- [ ] T008 [US2] Grilla, aprobar y devolver + enlace "Planificaciones" en el menú

## Phase 4: US3: Bitácora (P2)

- [ ] T009 [US3] Tests `tests/test_bitacora.py`:
  - guardar, editar y borrar (vacío); marca en las listas;
  - clase futura, suspendida o de año cerrado → rechazo;
  - nombre de inscrito → rechazo; docente ajeno → 404;
  - texto cifrado en la tabla; auditoría sin el texto.
- [ ] T010 [US3] Vista de bitácora + sección en la pantalla de asistencia + indicador en las listas

## Phase 5: Polish

- [ ] T011 Matriz de aislamiento: fábricas y las 9 rutas
- [ ] T012 `datos_demo`: planificaciones en varios estados y bitácoras de ejemplo (idempotente)
- [ ] T013 Verificación automática completa (ruff, pytest, bandit, pip-audit, secretos, migraciones, `check --deploy`)
- [ ] T014 Guion en el navegador (Edge + Playwright) + capturas
- [ ] T015 Memoria (estado, historial, roadmap, decisiones, auditoría A-xx) + commit + push + **CI verificado por SHA**
