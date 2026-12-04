# Estado actual

*Última actualización: 2026-12-04*

## Dónde estamos

- El proyecto de título (INACAP 2024) se retomó el 2026-12-04: corre en local con SQLite, sin credenciales en el
  código, con código muerto eliminado y control de acceso corregido (ver [historial](historial.md)).
- Repo público de portafolio: `github.com/gbiggios/talent-journey` (rama `main`). El repo original
  `Proyecto_de_titulo_5.1` quedó **privado** como remoto `legado` (su historial tiene credenciales viejas).
- Se hizo una [auditoría completa](auditoria-2026-12.md): **varios flujos centrales no se pueden completar desde la
  interfaz** (crear clases, crear talleres, editar planificaciones, pasar lista en clases nuevas). Los datos de demo
  ocultaban esto porque `seed.py` escribe directo en la BD.
- Memoria + Spec Kit instalados. Aún no hay specs creadas.

## Qué sigue

1. Spec **001 — Reparar flujos rotos** (ver [roadmap](roadmap.md)): que todo lo que la UI ofrece funcione de punta a
   punta, con pruebas automatizadas.
2. Spec 002 — Base de datos sólida (migraciones antes de tocar el esquema).

## Qué está roto (resumen; detalle en la auditoría)

- Crear clase (A-01), crear taller (A-02), pasar lista del docente en clase nueva (A-03), editar planificación
  docente y admin (A-04, A-05), estados "Planificada"/"Planificado" (A-06), guardar Historial borra
  justificaciones (A-07), eliminar docente da 500 (A-08).
- Borrar entidades con dependientes da 500 (A-10). Docente "inactivo" sigue entrando (A-21).
- Planificaciones sin año: inutilizables el segundo año (A-30).
