---
description: "Tareas de la spec 007"
---

# Tasks: Carga masiva e importación desde la v1

**Tests**: obligatorios (constitución VI).

## Phase 1: Setup y fundamentos

- [ ] T001 Acciones `estudiantes_importados` e `importacion_v1` en la auditoría + migración
- [ ] T002 `core/subidas.py` (subida en memoria con límite) en `FILE_UPLOAD_HANDLERS`; `descifrar` con TTL
- [ ] T003 `core/planillas.py`: leer `.xlsx` con defensas (ZIP, macros, descompresión, filas, columnas)

## Phase 2: US1 y US2: Carga desde Excel y plantilla (P1)

- [ ] T004 [US1] Tests `tests/test_carga.py`:
  - plantilla (columnas, instrucciones, sin datos);
  - columnas tolerantes y de la v1; columna obligatoria faltante;
  - por fila: crear, actualizar, sin cambios, omitir (RUT inválido, sin curso, repetida, nombre existente sin RUT);
  - confirmar con filas malas; resumen; reactivar inactivo;
  - archivos: `.xls`, `.xlsm`, corrupto, > 2 MB, > 2.000 filas, bomba ZIP, fórmulas;
  - token: vencido, alterado, de otro usuario o colegio; carrera de RUT al confirmar;
  - nada en disco; auditoría sin nombres; docente → 403.
- [ ] T005 [US1] `services/carga.py` + vistas + plantillas + botón en la lista de estudiantes

## Phase 3: US3: Importación de la v1 (P2)

- [ ] T006 [US3] Tests `tests/test_importar_v1.py` con una base creada con el esquema de la v1:
  - prueba sin `--aplicar` no cambia nada; con `--aplicar` crea todo con sus conteos;
  - RUT inválido → sin RUT; RUT existente → reutilizado; docente existente → reutilizado;
  - justificación → motivo y nota cifrada; bitácora cifrada; planificación en borrador;
  - horario no entendido, clase duplicada, taller repetido, mes desconocido → avisos;
  - año con talleres y archivo que no es de la v1 → rechazo; evento de auditoría.
- [ ] T007 [US3] `talent/importacion/v1.py` + comando `importar_v1`

## Phase 4: Polish

- [ ] T008 Verificación automática completa (ruff, pytest, bandit, pip-audit, secretos, migraciones, `check --deploy`)
- [ ] T009 Guion en el navegador (Edge + Playwright): plantilla, carga, archivos malos; importación real de una base
  generada con el `seed.py` de la v1
- [ ] T010 Memoria (estado, historial, roadmap, decisiones, auditoría A-xx) + commit + push + **CI verificado por SHA**
