# Implementation Plan: Derechos de los titulares y ciclo de vida

**Branch**: `v2-django` | **Date**: 2026-12-10 | **Spec**: [spec.md](spec.md)

## Summary

Un paquete `talent/privacidad/` con:
- las acciones sobre un estudiante: descargar sus datos, bloquear, desbloquear y anonimizar;
- la retención configurable con su vista previa y su comando;
- el exporte completo con contraseña;
- la eliminación de un colegio con constancia;
- la rotación de llaves.

El bloqueo se respeta en la nómina, las inscripciones, las cargas, los reportes y las vistas del docente. Detalle en
[research.md](research.md).

## Technical Context

**Language/Version**: Python 3.13 · Django 6.1 · PostgreSQL 17 (sin cambios)

**Primary Dependencies**: sin nuevas (`openpyxl`, `zipfile`, `json`)

**Testing**: pytest con CSRF real; lectura directa de tablas para comprobar anonimización, eliminación y cifrado

**Constraints**:
- anonimizar y eliminar son irreversibles: confirmación escrita, prueba por defecto en los comandos;
- los porcentajes históricos no cambian;
- la auditoría inmutable se conserva;
- nada de otro colegio se toca.

**Scale/Scope**: 2 migraciones, 6 rutas, 3 comandos

## Constitution Check

| Principio | Cumplimiento | Estado |
|---|---|---|
| I. Aislamiento | `en_colegio` en servicios y comandos; matriz +4 rutas; pruebas con dos colegios en eliminación y exporte | ✅ |
| II. Datos de menores | Derechos ARCO + bloqueo + portabilidad; retención; anonimización irreversible | ✅ |
| III. Seguro por defecto | Contraseña para el exporte completo; comandos en prueba; nombre exacto para eliminar | ✅ |
| IV. Punta a punta | Ficha → derechos; Privacidad; comandos probados sobre datos reales de desarrollo | ✅ |
| V. Integridad | Transacciones; orden de borrado por dependencias; auditoría intacta | ✅ |
| VI. Pruebas | Por FR, con lectura cruda de la base | ✅ |
| VII. Migraciones | Campos nuevos con valores por defecto; acciones de auditoría | ✅ |
| VIII. Español | Motivos y estados en palabras; constancia legible | ✅ |
| IX/X | Spec + STRIDE; servicios separados de vistas y comandos | ✅ |

## Modelado de amenazas (STRIDE)

| Amenaza | Escenario | Mitigación |
|---|---|---|
| **S** | Alguien con una sesión abierta ajena descarga el exporte completo | Contraseña actual requerida; intento denegado auditado |
| **T** | Anonimizar por error o con un POST forjado | CSRF + escribir ANONIMIZAR; solo admin |
| **R** | Negar haber anonimizado o eliminado | Eventos con actor; constancia de eliminación |
| **I** | Datos que sobreviven a la anonimización (notas, RUT, correo, índice) | Pruebas que leen la tabla cruda; menciones listadas |
| **I** | El exporte completo trae datos de otro colegio | `en_colegio`; prueba con dos colegios |
| **D** | Eliminar el colegio equivocado | Exige suspendido + nombre exacto + exporte previo + `--aplicar` |
| **E** | Un docente bloquea o anonimiza | `requiere_rol(ADMIN)` |

## Project Structure

```text
talent/privacidad/
├── apps.py · views.py
├── services/{titulares,retencion,exporte,eliminacion,llaves}.py
└── management/commands/{aplicar_retencion,eliminar_colegio,rotar_llaves}.py
templates/privacidad/{privacidad,anonimizar}.html
tests/test_titulares.py · test_retencion.py · test_exporte_completo.py · test_eliminar_colegio.py · test_llaves.py
```

## Complexity Tracking

Sin violaciones.
