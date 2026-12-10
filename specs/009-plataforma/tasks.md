---
description: "Tareas de la spec 009"
---

# Tasks: Plataforma

**Tests**: obligatorios (constitución VI).

## Phase 1: Setup

- [x] T001 Campos de `Colegio`, modelo `AccesoSoporte`, acciones de auditoría + migraciones

## Phase 2: P1

- [x] T002 [US1] Contrato: plantilla versionada, vista, control en el middleware; tests `test_contrato.py`
- [x] T003 [US2] Paneles con indicadores; prueba de que pasar lista parte con todos presentes; tests `test_paneles.py`
- [x] T004 [US3] Límites del plan en estudiantes, carga y talleres; tests `test_limites.py`

## Phase 3: P2

- [x] T005 [US4] Modo soporte (inicio en el panel de plataforma, membresía sintética, solo lectura, auditoría,
  franja, terminar) y página de actividad; tests `test_soporte.py`
- [x] T006 [US5] Panel de plataforma con uso por colegio; tests `test_plataforma.py`
- [x] T007 [US6] Configuración del colegio (umbral); reportes con el umbral del colegio

## Phase 4: P3

- [x] T008 [US7] Talleres y personas con búsqueda y paginación; enlace de clave; recuperación para cuentas sin
  clave; tests `test_listas.py`

## Phase 5: Polish

- [x] T009 Matriz de aislamiento; `datos_demo` registra el contrato de los colegios demo
- [x] T010 Verificación automática completa
- [x] T011 Guion en el navegador
- [x] T012 Memoria + commit + push + **CI verificado por SHA**
