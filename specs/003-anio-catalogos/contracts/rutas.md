# Contrato de interfaz: rutas web (spec 003)

**Roles:**
- `admin_colegio` en todas las rutas, salvo `/mis-talleres/`, que es para cualquier persona con talleres a su cargo;
- POST con CSRF;
- recurso de otro colegio → 404 auditado;
- año cerrado → mensaje de error, sin cambios.

| Método | Ruta | Resultado |
|---|---|---|
| GET | `/anios/` | Años del colegio + formulario para crear |
| POST | `/anios/nuevo/` | `anio`, `inicio`, `termino` → crea en preparación |
| POST | `/anios/<uuid>/activar/` | Activa y cierra el activo anterior |
| POST | `/anios/<uuid>/copiar/` | Copia talleres del año activo (o del cerrado más reciente) al año en preparación; mensaje con el resumen |
| GET | `/estudiantes/` | `q` (nombre o RUT), `curso`, `estado` (activos/inactivos), `page` |
| GET/POST | `/estudiantes/nuevo/` | Alta |
| GET | `/estudiantes/<uuid>/` | Ficha: datos y talleres (inscripciones por año) |
| GET/POST | `/estudiantes/<uuid>/editar/` | Edición |
| POST | `/estudiantes/<uuid>/desactivar/` · `/reactivar/` | |
| GET | `/talleres/` | Talleres del año en vista; `?anio=<uuid>` cambia el año en vista |
| GET/POST | `/talleres/nuevo/` | Alta en el año en vista (no cerrado) |
| GET | `/talleres/<uuid>/` | Detalle: horario, inscritos, formularios de bloque e inscripción |
| GET/POST | `/talleres/<uuid>/editar/` | Edición (cupo ≥ inscritos activos) |
| POST | `/talleres/<uuid>/desactivar/` · `/reactivar/` | |
| POST | `/talleres/<uuid>/bloques/` | `dia`, `inicio`, `fin` → agrega o explica el choque |
| POST | `/talleres/bloques/<uuid>/quitar/` | Quita el bloque |
| GET | `/talleres/<uuid>/candidatos/?q=` | Fragmento htmx con hasta 10 estudiantes activos no inscritos |
| POST | `/talleres/<uuid>/inscribir/` | `estudiante` (UUID) → inscribe o explica (cupo, ya inscrito, choque) |
| POST | `/talleres/inscripciones/<uuid>/baja/` | Da de baja |
| GET | `/mis-talleres/` | Talleres del año activo de la persona |
| GET | `/mis-talleres/<uuid>/` | Detalle propio: horario, sala e inscritos (nombre y curso); ajeno → 404 |

**Matriz de aislamiento** (se suma a `tests/rutas_con_id.py`):
- `anios:activar`, `anios:copiar`;
- `estudiantes:detalle`, `editar`, `desactivar`, `reactivar`;
- `talleres:detalle`, `editar`, `desactivar`, `reactivar`, `agregar_bloque`, `quitar_bloque`, `candidatos`,
  `inscribir`, `baja_inscripcion`;
- `mis_talleres:detalle`.
