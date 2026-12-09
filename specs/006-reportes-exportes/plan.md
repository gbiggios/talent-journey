# Implementation Plan: Reportes y exportes

**Branch**: `v2-django` | **Date**: 2026-12-09 | **Spec**: [spec.md](spec.md)

## Summary

Un paquete nuevo `talent/reportes/`, sin modelos, con:
- cálculos agregados sobre la asistencia de la spec 004 (informe general, informe de un taller, alertas y asistencia
  de un estudiante), por año y período;
- exportes a `.xlsx` (`openpyxl`) y CSV con neutralización de fórmulas, nombres de hoja válidos, nombre de archivo
  codificado, `no-store` y un evento de auditoría por descarga.

El informe del taller reemplaza al resumen de la spec 004, y la ficha del estudiante suma su asistencia por taller.
Detalle en [research.md](research.md).

## Technical Context

**Language/Version**: Python 3.13 · Django 6.1 · PostgreSQL 17 (sin cambios)

**Primary Dependencies**: `openpyxl` (nueva, prevista en el stack); `csv` de la biblioteca estándar

**Testing**: pytest con CSRF real; los exportes se vuelven a abrir con `openpyxl` y `csv` en las pruebas

**Constraints**:
- exportes sin fórmulas ejecutables y sin RUT, correo, notas ni bitácoras;
- cada exporte auditado sin datos personales;
- el docente solo alcanza sus talleres;
- número fijo de consultas por informe.

**Scale/Scope**: 6 rutas nuevas, 1 eliminada; unas 36.000 asistencias por año en un colegio de 30 talleres

## Constitution Check

| Principio | Cumplimiento | Estado |
|---|---|---|
| I. Aislamiento | Todo pasa por `ColegioManager`; matriz +2 rutas (−1); prueba de que el informe de B no trae talleres de A | ✅ |
| II. Datos de menores | Minimización en exportes; aviso en el archivo; auditoría sin nombres | ✅ |
| III. Seguro por defecto | Docente limitado a sus talleres; formato desconocido → 400; `no-store` | ✅ |
| IV. Punta a punta | Informe → taller → exporte, y alertas, desde el menú y en el navegador | ✅ |
| V. Integridad | Solo lectura; la regla del porcentaje en un solo servicio | ✅ |
| VI. Pruebas | Por FR, incluidas inyección de fórmulas, nombres de hoja y caracteres de control | ✅ |
| VII. Migraciones | Solo la acción nueva de auditoría | ✅ |
| VIII. Español | Fechas dd-mm-aaaa, meses por nombre, encabezados en español, CSV para Excel en español | ✅ |
| IX/X | Spec + STRIDE; cálculos y exportes separados de las vistas | ✅ |

## Modelado de amenazas (STRIDE)

| Amenaza | Escenario | Mitigación |
|---|---|---|
| **S** | Un docente exporta el taller de otro cambiando el UUID | Admin o responsable; 404 + `acceso_rol_denegado` |
| **T** | Un nombre `=HYPERLINK("http://…")` se ejecuta al abrir el Excel o el CSV | Apóstrofo delante de `= + - @ \t \r` en todo texto exportado |
| **R** | Negar haber sacado los datos de un curso | Evento `exporte_descargado` con actor, informe, formato, período y filas |
| **I** | El archivo lleva más de lo necesario o queda en una caché | Solo nombre, curso y conteos; `Cache-Control: no-store`; nombre de archivo sin estudiantes |
| **I** | El informe de un colegio incluye datos de otro | Consultas con `ColegioManager`; prueba con dos colegios |
| **D** | Un período enorme o un exporte de todo el año | Período acotado al año; consultas agregadas en número fijo |
| **D** | Un carácter de control o un nombre de hoja inválido tira un 500 | Limpieza de caracteres y `nombre_hoja` |
| **E** | Un docente ve el informe general del colegio | El informe general filtra por sus talleres según el rol |

## Project Structure

```text
talent/reportes/
├── __init__.py
├── services.py        # periodo, resumen_general, informe_taller, alertas, asistencia_estudiante
├── exportes.py        # celda, nombre_hoja, libro_xlsx, texto_csv, descarga
└── views.py           # vistas + PeriodoForm + urlpatterns
templates/reportes/{_periodo,general,taller,alertas}.html
tests/test_informes.py · test_alertas.py · test_exportes.py
```

Se modifican: `config/urls.py`, `talent/clases/clases.py` (sale `resumen`), `talent/clases/services/asistencia.py`
(sale `resumen_taller`), `talent/catalogos/estudiantes.py` y su plantilla, `templates/base.html`, enlaces en tres
plantillas, `tests/test_porcentaje.py`, `tests/rutas_con_id.py` y `datos_demo`.

## Complexity Tracking

Sin violaciones.
