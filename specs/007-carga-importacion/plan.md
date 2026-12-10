# Implementation Plan: Carga masiva e importación desde la v1

**Branch**: `v2-django` | **Date**: 2026-12-09 | **Spec**: [spec.md](spec.md)

## Summary

- **Carga de estudiantes desde Excel** en dos pasos (revisar y confirmar), tolerante a errores por fila, con
  plantilla servida por la app. El archivo se lee en memoria con defensas (macros, bomba ZIP, tamaño, filas) y entre
  los dos pasos el resultado viaja cifrado en el formulario, sin guardarse en el servidor.
- **Importación de una base de la v1** con un comando de plataforma, en prueba por defecto, que trae salas,
  docentes, talleres, estudiantes, inscripciones, clases, asistencia, bitácoras y planificaciones con las reglas de
  la v2.

Detalle en [research.md](research.md).

## Technical Context

**Language/Version**: Python 3.13 · Django 6.1 · PostgreSQL 17 (sin cambios)

**Primary Dependencies**: `openpyxl` (spec 006), `sqlite3` y `zipfile` de la biblioteca estándar

**Testing**: pytest con CSRF real; planillas generadas en memoria; base v1 creada en las pruebas con el esquema real
de la v1

**Constraints**:
- ningún archivo subido en disco;
- una fila mala no bloquea las demás;
- confirmación atada a usuario, colegio y 30 minutos;
- importación v1 que no escribe sin `--aplicar`.

**Scale/Scope**: 4 rutas, 1 comando; planillas de hasta 2.000 filas; una base v1 de un colegio (miles de asistencias)

## Constitution Check

| Principio | Cumplimiento | Estado |
|---|---|---|
| I. Aislamiento | La carga usa el colegio activo; el token se ata al colegio; la importación fija el colegio con `en_colegio` | ✅ |
| II. Datos de menores | Archivo solo en memoria; token cifrado; RUT y notas cifrados; auditoría sin nombres | ✅ |
| III. Seguro por defecto | Solo `.xlsx` sin macros, límites de tamaño y filas; importación en prueba salvo `--aplicar` | ✅ |
| IV. Punta a punta | Plantilla → revisar → confirmar en el navegador; importación con el comando y vista en los reportes | ✅ |
| V. Integridad | `savepoint` por fila; revalidación al confirmar; importación en una transacción | ✅ |
| VI. Pruebas | Por FR, incluidos archivos maliciosos, token alterado o ajeno y base v1 real | ✅ |
| VII. Migraciones | Solo dos acciones nuevas de auditoría | ✅ |
| VIII. Español | Mensajes por fila con su número y motivo; resumen en palabras | ✅ |
| IX/X | Spec + STRIDE; servicios separados de vistas y comando | ✅ |

## Modelado de amenazas (STRIDE)

| Amenaza | Escenario | Mitigación |
|---|---|---|
| **S** | Un usuario de otro colegio reutiliza el token de confirmación | Token con colegio, usuario y propósito; TTL 30 min |
| **T** | Alterar en el navegador las filas entre revisar y confirmar | Fernet autenticado; además se revalida cada fila |
| **T** | Un `.xlsm` con macros o fórmulas | Solo `.xlsx` sin `vbaProject.bin`; `data_only=True` |
| **R** | Negar haber cargado 500 estudiantes | Evento `estudiantes_importados` con actor, conteos y UUID |
| **I** | El archivo con RUT queda en el disco o en la sesión | Manejador de subida en memoria; nada en sesión; token cifrado |
| **D** | Archivo enorme, bomba ZIP o 1 millón de filas | 2 MB, 30 MB descomprimido, 2.000 filas, 20 columnas, lectura en streaming |
| **E** | Un docente carga estudiantes por la URL | `requiere_rol(ADMIN)` |
| **E** | La importación v1 crea cuentas con privilegios | Solo membresía de docente, sin clave; la corre el operador |

## Project Structure

```text
talent/core/subidas.py                 # manejador de subida en memoria con límite
talent/core/planillas.py               # leer .xlsx con defensas
talent/core/cifrado.py                 # + descifrar con TTL
talent/catalogos/services/carga.py     # columnas, validación, plan por fila, token, aplicar
talent/catalogos/carga.py              # vistas + urlpatterns
talent/importacion/                    # v1.py (lectura y mapeo) + management/commands/importar_v1.py
templates/catalogos/estudiantes/carga.html · carga_revisar.html
tests/test_carga.py · test_importar_v1.py · v1_esquema.py
```

## Complexity Tracking

Sin violaciones.
