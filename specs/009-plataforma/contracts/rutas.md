# Contrato de interfaz: rutas web (spec 009)

| Método | Ruta | Rol | Resultado |
|---|---|---|---|
| GET/POST | `/contrato/` | admin (acepta) · docente (solo aviso) | Texto vigente; POST `acepto=on` registra la aceptación |
| GET | `/` (panel) | admin · docente | Indicadores (F-06, F-07) |
| GET/POST | `/configuracion/` | admin | `umbral_alerta`; plan, uso y contrato |
| GET | `/actividad/` | admin | Accesos de soporte + eventos paginados; `?grupo=` |
| POST | `/soporte/terminar/` | operador en soporte | Cierra el acceso y vuelve al panel de plataforma |
| GET/POST | `/<ADMIN_URL>/colegios/colegio/<uuid>/soporte/` | operador | `motivo`, `minutos` (5–60) → inicia el soporte |
| POST | `/personas/membresias/<uuid>/enlace-clave/` | admin | Envía el enlace de restablecimiento |
| GET | `/clases/<uuid>/asistencia/?todos=presentes` | admin o responsable | Formulario con todos marcados presentes |
| GET | `/talleres/?q=&estado=&page=` | admin | Búsqueda, filtro y paginación |
| GET | `/personas/?q=&page=` | admin | Búsqueda y paginación |

**Matriz de aislamiento:** se agrega `personas:enlace_clave`. La ruta de soporte del panel de plataforma queda
fuera de la matriz (namespace `admin`, solo operador).
