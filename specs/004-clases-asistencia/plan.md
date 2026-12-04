# Implementation Plan: Clases y asistencia

**Branch**: `v2-django` | **Date**: 2026-12-04 | **Spec**: [spec.md](spec.md)

## Summary

Una app nueva, `clases`, con tres modelos sobre `ColegioModel`:
- `PeriodoSinClases`: feriados y vacaciones del año, que suspenden las clases afectadas;
- `Clase`: generada desde los bloques de horario (idempotente) o creada a mano, con suspensión por motivo;
- `Asistencia`: presente o ausente sobre la nómina vigente, con motivo por categoría y nota cifrada.

El porcentaje se calcula en la base solo sobre asistencias registradas en clases no suspendidas. La asistencia la
registran la administradora y el docente responsable, desde "Mis talleres". Detalle en [research.md](research.md).

## Technical Context

**Language/Version**: Python 3.13 · Django 6.1 · PostgreSQL 17 (sin cambios)

**Primary Dependencies**: sin dependencias nuevas (`CampoCifrado` de la spec 002)

**Testing**: pytest con CSRF real; lectura directa de la tabla para la nota cifrada; fechas controladas con
`timezone.localdate()` parcheado donde importa "hoy"

**Constraints**:
- el motivo es una categoría; la nota va cifrada y nunca llega a la auditoría;
- una clase con asistencia no se suspende, mueve ni elimina;
- años cerrados de solo lectura;
- generar es idempotente.

**Scale/Scope**: 3 modelos y 13 rutas nuevas; unas 2.400 clases y 60.000 asistencias por año en un colegio de 30
talleres

## Constitution Check

| Principio | Cumplimiento | Estado |
|---|---|---|
| I. Aislamiento | Modelos con `ColegioModel`; `clases` entra al contrato automático; matriz +13 rutas | ✅ |
| II. Datos de menores | Motivo por categoría cerrada; nota cifrada con aviso; el docente solo ve sus talleres; auditoría con UUID y cantidades | ✅ |
| III. Seguro por defecto | La asistencia exige ser admin o el docente responsable; lo demás, admin | ✅ |
| IV. Punta a punta | Feriado → generar → pasar lista → resumen, desde la interfaz y en el navegador | ✅ |
| V. Integridad | Unicidad `(taller, fecha, inicio)` y `(clase, estudiante)`; bloqueo de fila al generar y al guardar la lista; clases con asistencia inmutables | ✅ |
| VI. Pruebas | Por FR, incluidos nómina por fechas, motivos que no se borran, porcentaje y año cerrado | ✅ |
| VII. Migraciones | App nueva + acciones de auditoría, sin tocar datos | ✅ |
| VIII. Español | Fechas dd-mm-aaaa, estados en palabras, mensajes que nombran el taller en conflicto | ✅ |
| IX/X | Spec + STRIDE; servicios separados de las vistas | ✅ |

## Modelado de amenazas (STRIDE)

| Amenaza | Escenario | Mitigación |
|---|---|---|
| **S** | Un docente pasa lista en un taller ajeno pegando la URL | Se exige admin o docente responsable; 404 + evento `acceso_rol_denegado` |
| **T** | Agregar a la lista un estudiante de otro taller o colegio editando el POST | Solo se procesan los UUID de la nómina calculada en el servidor |
| **T** | Dos personas guardan la lista a la vez; generar dos veces en paralelo | `select_for_update` sobre la clase y el taller; restricciones únicas |
| **T** | Reescribir el pasado: suspender o mover una clase con asistencia, tocar un año cerrado | Rechazo en el servicio con prueba por operación |
| **R** | Negar haber cambiado una asistencia | Evento con actor, clase y UUID de los estudiantes que cambiaron; `registrada_por` en la fila |
| **I** | Datos de salud en la nota; filtración de la BD | Categoría cerrada, aviso en el formulario, nota cifrada y fuera de la auditoría y de los logs |
| **D** | Generar un rango enorme | Rango acotado a las fechas del año; `bulk_create` en una transacción |
| **E** | Un docente gestiona clases | `requiere_rol(ADMIN)` en todo salvo asistencia y resumen |

## Project Structure

```text
talent/clases/
├── models.py                    # PeriodoSinClases, Clase, Asistencia
├── services/{__init__,calendario,clases,asistencia}.py
├── calendario.py · clases.py    # vistas + formularios + urlpatterns
templates/clases/{calendario,clases,asistencia}/…
talent/catalogos/mis_talleres.py # + clases del taller
tests/test_calendario.py · test_clases.py · test_asistencia.py · test_porcentaje.py
```

## Complexity Tracking

Sin violaciones.
