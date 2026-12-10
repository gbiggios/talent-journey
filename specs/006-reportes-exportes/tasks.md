---
description: "Tareas de la spec 006"
---

# Tasks: Reportes y exportes

**Tests**: obligatorios (constitución VI).

## Phase 1: Setup y fundamentos

- [x] T001 `openpyxl` en las dependencias (`uv add`) y `pip-audit` limpio
- [x] T002 Acción `exporte_descargado` en la auditoría + migración
- [x] T003 `reportes/services.py`: período, informe general, informe de un taller, alertas y asistencia de un
  estudiante; `resumen_taller` de la spec 004 pasa a `informe_taller`
- [x] T004 `reportes/exportes.py`: `celda`, `nombre_hoja`, `.xlsx`, CSV y respuesta de descarga

## Phase 2: US1: Informe por período (P1)

- [x] T005 [US1] Tests `tests/test_informes.py`:
  - solo cuentan las clases del período; justificadas y sin justificar;
  - período inválido → error y período por defecto; mes recortado al año;
  - bajas marcadas y contando; sin registros → "—";
  - docente: solo sus talleres; taller ajeno → 404 + evento; otro colegio no aparece.
- [x] T006 [US1] Vistas `general` y `taller` + plantillas; enlaces que apuntaban a `clases:resumen`; "Reportes" en
  el menú; `test_porcentaje.py` adaptado

## Phase 3: US2: Asistencia de un estudiante (P1)

- [x] T007 [US2] Tests en `tests/test_informes.py`: % por taller y total del año; "—" sin registros; marca bajo el
  umbral
- [x] T008 [US2] Ficha del estudiante con la asistencia por taller

## Phase 4: US3: Alertas (P2)

- [x] T009 [US3] Tests `tests/test_alertas.py`: bajo el umbral con 3 o más clases; menos de 3 no; umbral ajustable
  e inválido; bajas e inactivos fuera; docente solo los suyos; orden
- [x] T010 [US3] Vista y plantilla de alertas

## Phase 5: US4: Exportes (P1)

- [x] T011 [US4] Tests `tests/test_exportes.py`:
  - `celda` con `= + - @ \t \r`, números y caracteres de control;
  - `nombre_hoja` con caracteres inválidos, largo, vacío, "History" y repetidos;
  - `.xlsx` general (hojas, Acerca de) y de taller; CSV con BOM y `;`;
  - fórmulas neutralizadas en el archivo real (estudiante, taller y docente);
  - sin RUT, correo, notas ni bitácoras; `Content-Disposition` y `no-store`;
  - evento por exporte sin nombres; formato inválido → 400 sin evento;
  - docente: taller ajeno → 404; el exporte general solo trae sus talleres.
- [x] T012 [US4] Vistas de exporte y botones en las tres pantallas

## Phase 6: Polish

- [x] T013 Matriz de aislamiento: +`reportes:taller`, +`reportes:exportar_taller`, −`clases:resumen`
- [x] T014 `datos_demo`: estudiantes con baja asistencia para las alertas (idempotente)
- [x] T015 Verificación automática completa (ruff, pytest, bandit, pip-audit, secretos, migraciones, `check --deploy`)
- [x] T016 Guion en el navegador (Edge + Playwright) + capturas; abrir los archivos descargados
- [x] T017 Memoria (estado, historial, roadmap, decisiones, auditoría A-xx) + commit + push + **CI verificado por SHA**
