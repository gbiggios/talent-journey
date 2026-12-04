# Contrato de interfaz: rutas web (spec 004)

**Roles:**
- `admin_colegio` en todas las rutas, salvo la asistencia y el resumen de un taller, que también abre el docente
  responsable del taller (cualquier otra persona del colegio → 404 auditado);
- POST con CSRF;
- recurso de otro colegio → 404 auditado;
- año cerrado → mensaje de error, sin cambios.

| Método | Ruta | Resultado |
|---|---|---|
| GET | `/calendario/<uuid:anio>/` | Períodos sin clases del año, formulario para agregar y botón "Generar clases de todos los talleres" |
| POST | `/calendario/<uuid:anio>/nuevo/` | `desde`, `hasta`, `descripcion` → crea y suspende las clases afectadas sin asistencia |
| POST | `/calendario/periodos/<uuid>/quitar/` | Quita el período |
| POST | `/calendario/<uuid:anio>/generar/` | `desde`, `hasta` → genera las clases de todos los talleres activos; mensaje con el resumen |
| GET | `/clases/taller/<uuid:taller>/` | Clases del taller por fecha con su estado, formulario de clase extra y de generación |
| POST | `/clases/taller/<uuid:taller>/generar/` | `desde`, `hasta` → genera las clases del taller |
| POST | `/clases/taller/<uuid:taller>/nueva/` | `fecha`, `inicio`, `fin` → clase extra o explica el choque |
| GET | `/clases/taller/<uuid:taller>/resumen/` | Porcentaje por estudiante y del taller, clases pendientes (admin o docente responsable) |
| GET/POST | `/clases/<uuid>/editar/` | Fecha y hora (solo sin asistencia) |
| POST | `/clases/<uuid>/suspender/` | `motivo` → suspende (solo sin asistencia) |
| POST | `/clases/<uuid>/reactivar/` | Reactiva |
| POST | `/clases/<uuid>/eliminar/` | Elimina (solo sin asistencia) |
| GET/POST | `/clases/<uuid>/asistencia/` | Nómina con presente/ausente, motivo y nota (admin o docente responsable) |

`/mis-talleres/<uuid>/` (spec 003) suma la lista de clases del taller con el enlace a "Pasar lista" y al resumen.
`/talleres/<uuid>/` suma el enlace a sus clases; `/anios/` suma el enlace al calendario de cada año.

**Matriz de aislamiento** (se suma a `tests/rutas_con_id.py`):
- `calendario:lista`, `nuevo`, `quitar`, `generar`;
- `clases:taller`, `generar`, `nueva`, `resumen`, `editar`, `suspender`, `reactivar`, `eliminar`, `asistencia`.
