---
description: "Tareas de la spec 009"
---

# Tasks: Plataforma

**Tests**: obligatorios (constitución VI).

## Phase 1: Setup

- [ ] T001 Campos de `Colegio`, modelo `AccesoSoporte`, acciones de auditoría + migraciones

## Phase 2: P1

- [ ] T002 [US1] Contrato: plantilla versionada, vista, control en el middleware; tests `test_contrato.py`
- [ ] T003 [US2] Paneles con indicadores y "todos presentes"; tests `test_paneles.py`
- [ ] T004 [US3] Límites del plan en estudiantes, carga y talleres; tests `test_limites.py`

## Phase 3: P2

- [ ] T005 [US4] Modo soporte (inicio en el panel de plataforma, membresía sintética, solo lectura, auditoría,
  franja, terminar) y página de actividad; tests `test_soporte.py`
- [ ] T006 [US5] Panel de plataforma con uso por colegio; tests `test_plataforma.py`
- [ ] T007 [US6] Configuración del colegio (umbral); reportes con el umbral del colegio

## Phase 4: P3

- [ ] T008 [US7] Talleres y personas con búsqueda y paginación; enlace de clave; recuperación para cuentas sin
  clave; tests `test_listas.py`

## Phase 5: Polish

- [ ] T009 Matriz de aislamiento; `datos_demo` registra el contrato de los colegios demo
- [ ] T010 Verificación automática completa
- [ ] T011 Guion en el navegador
- [ ] T012 Memoria + commit + push + **CI verificado por SHA**
