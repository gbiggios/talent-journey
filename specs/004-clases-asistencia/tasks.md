---
description: "Tareas de la spec 004"
---

# Tasks: Clases y asistencia

**Tests**: obligatorios (constitución VI).

## Phase 1: Setup y fundamentos

- [ ] T001 App `talent/clases` registrada en settings; `"clases"` en `APPS_DE_COLEGIO`
- [ ] T002 Modelos `PeriodoSinClases`, `Clase` y `Asistencia` con sus restricciones + migración
- [ ] T003 Acciones nuevas de auditoría + migración
- [ ] T004 Servicios `clases/services/`: `calendario.py`, `clases.py` (generar, crear, editar, suspender, reactivar,
  eliminar, choques), `asistencia.py` (nómina, guardar, porcentajes)

## Phase 2: US1: Generar las clases del año (P1)

- [ ] T005 [US1] Tests `tests/test_calendario.py`:
  - período sin clases: crear, rango inválido, fuera del año, quitar;
  - suspende las clases sin asistencia de esas fechas (no las que tienen);
  - generar por taller y por año; omite feriados y existentes; idempotente;
  - rango fuera del año; taller sin bloques, inactivo o de año cerrado.
- [ ] T006 [US1] `clases/calendario.py` + plantillas + enlace desde `/anios/`

## Phase 3: US2: Pasar lista (P1)

- [ ] T007 [US2] Tests `tests/test_asistencia.py`:
  - nómina por fechas de alta y baja; inactivos; quien ya tiene asistencia;
  - presentes por defecto; guardar y releer; corregir borra motivo y nota;
  - los que no cambian conservan motivo y nota;
  - clase futura, suspendida o de año cerrado → rechazo;
  - UUID ajeno a la nómina se ignora;
  - docente responsable sí, otro docente 404 + evento;
  - nota cifrada en la tabla; auditoría sin nombres ni notas.
- [ ] T008 [US2] Vista de asistencia en `clases/clases.py` + plantilla con el aviso + clases en "Mis talleres"

## Phase 4: US3: Administrar cada clase (P2)

- [ ] T009 [US3] Tests `tests/test_clases.py`:
  - lista ordenada con estados y fechas dd-mm-aaaa;
  - clase extra; choque de sala y de docente ese día con el nombre del taller;
  - editar fecha y hora; suspender una vez; reactivar; eliminar;
  - con asistencia: no suspender, editar ni eliminar;
  - año cerrado de solo lectura; el docente no gestiona clases.
- [ ] T010 [US3] Vistas de gestión de clases + plantillas + enlace desde el detalle del taller

## Phase 5: US4: Porcentaje (P2)

- [ ] T011 [US4] Tests `tests/test_porcentaje.py`: 75 %; excluye suspendidas, futuras y pendientes; inscrito a mitad
  de año; baja no cambia el del taller; sin registros "—"; pendientes contadas aparte
- [ ] T012 [US4] Resumen del taller (admin y docente responsable)

## Phase 6: Polish

- [ ] T013 Matriz de aislamiento: fábricas de los modelos nuevos y las 13 rutas
- [ ] T014 `datos_demo`: vacaciones de invierno, clases del año y asistencia de las clases pasadas (idempotente)
- [ ] T015 Verificación automática completa (ruff, pytest, bandit, pip-audit, secretos, migraciones, `check --deploy`)
- [ ] T016 Guion en el navegador (Edge + Playwright) + capturas
- [ ] T017 Memoria (estado, historial, roadmap, decisiones, auditoría A-xx) + commit + push + **CI verificado por SHA**
