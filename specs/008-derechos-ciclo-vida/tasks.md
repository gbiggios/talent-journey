---
description: "Tareas de la spec 008"
---

# Tasks: Derechos de los titulares y ciclo de vida

**Tests**: obligatorios (constitución VI).

## Phase 1: Setup

- [x] T001 Campos nuevos de `Estudiante` y `Colegio` + acciones de auditoría + migraciones; app `privacidad`

## Phase 2: US1–US3: Derechos sobre un estudiante (P1)

- [x] T002 Tests `tests/test_titulares.py`:
  - datos en Excel y JSON (personales, inscripciones, asistencia con nota); evento; docente no;
  - bloquear y desbloquear; fuera de nómina, inscripción, carga, reportes y vistas del docente; corrección permitida;
  - anonimizar: confirmación escrita, menciones listadas, tabla cruda sin datos, % del taller igual, bajas;
  - anonimizado: no se edita, reactiva, bloquea ni exporta.
- [x] T003 `services/titulares.py` + vistas + plantilla de confirmación + sección en la ficha; exclusiones del
  bloqueo en nómina, talleres, carga, reportes y "Mis talleres"

## Phase 3: US4–US5: Retención y exporte completo (P2)

- [x] T004 Tests `tests/test_retencion.py` y `tests/test_exporte_completo.py`
- [x] T005 `services/retencion.py` + comando `aplicar_retencion` + pantalla "Privacidad"
- [x] T006 `services/exporte.py` + vista con contraseña

## Phase 4: US6–US7: Eliminación y llaves (P3)

- [x] T007 Tests `tests/test_eliminar_colegio.py` y `tests/test_llaves.py`
- [x] T008 `services/eliminacion.py` + comando `eliminar_colegio`; `services/llaves.py` + comando `rotar_llaves`

## Phase 5: Polish

- [x] T009 Matriz de aislamiento (+4 rutas)
- [x] T010 Verificación automática completa
- [x] T011 Guion en el navegador + comandos sobre la base de desarrollo
- [x] T012 Memoria + commit + push + **CI verificado por SHA**
