# Contrato de interfaz: rutas web (spec 005)

**Roles:**
- "admin o responsable" = la administradora o el docente responsable del taller; cualquier otra persona del colegio
  → 404 auditado;
- POST con CSRF;
- recurso de otro colegio → 404 auditado;
- año cerrado → mensaje de error, sin cambios.

| Método | Ruta | Rol | Resultado |
|---|---|---|---|
| GET | `/planificaciones/` | admin | Grilla talleres × meses del año en vista; `?estado=enviada` filtra; `?anio=<uuid>` cambia el año |
| GET | `/planificaciones/taller/<uuid>/` | admin o responsable | Meses del año del taller con su planificación y estado |
| GET/POST | `/planificaciones/taller/<uuid>/nueva/` | admin o responsable | `mes` (solo libres), `habilidades`, `recursos`, `actividades` → borrador |
| GET | `/planificaciones/<uuid>/` | admin o responsable | Detalle; la admin ve aprobar y devolver |
| GET/POST | `/planificaciones/<uuid>/editar/` | admin o responsable | Solo borrador u observada |
| POST | `/planificaciones/<uuid>/enviar/` | admin o responsable | Borrador u observada → enviada (campos completos) |
| POST | `/planificaciones/<uuid>/eliminar/` | admin o responsable | Solo borrador |
| POST | `/planificaciones/<uuid>/aprobar/` | admin | Enviada → aprobada |
| POST | `/planificaciones/<uuid>/devolver/` | admin | `observacion` obligatoria; enviada o aprobada → observada |
| POST | `/clases/<uuid>/bitacora/` | admin o responsable | `texto` → guarda, edita o (vacío) borra |

La bitácora se muestra y edita en `/clases/<uuid>/asistencia/`. `/mis-talleres/<uuid>/` y `/talleres/<uuid>/`
suman el enlace a la planificación del taller; el menú de la administradora suma "Planificaciones".

**Matriz de aislamiento** (se suma a `tests/rutas_con_id.py`):
- `planificaciones:taller`, `nueva`, `detalle`, `editar`, `enviar`, `eliminar`, `aprobar`, `devolver`;
- `clases:bitacora`.
