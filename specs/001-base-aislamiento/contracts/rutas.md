# Contrato de interfaz: rutas web (spec 001)

Aplicación server-rendered. Todo POST exige token CSRF (campo `csrfmiddlewaretoken` o header `X-CSRFToken`).

**Respuestas comunes:**
- sin sesión → 302 al login;
- sin colegio activo → 302 a `/elegir-colegio/`;
- recurso de otro colegio o inexistente → 404 (página propia);
- rol insuficiente → 403 (página propia);
- CSRF inválido o vencido → 403 (página propia "el formulario venció").

| Método | Ruta | Rol | Resultado |
|---|---|---|---|
| GET | `/entrar/` | anónimo | Formulario de inicio de sesión |
| POST | `/entrar/` | anónimo | Credenciales válidas → 302 a `/` (o a `/elegir-colegio/` si hay varias membresías vigentes). Inválidas → 200 con mensaje genérico. Sin membresía vigente → 200 con "no tienes acceso a ningún colegio activo" y sin sesión de colegio |
| POST | `/salir/` | autenticado | Cierra la sesión → 302 a `/entrar/` |
| GET | `/elegir-colegio/` | autenticado | Lista de colegios con membresía vigente |
| POST | `/elegir-colegio/` | autenticado | `colegio` (UUID). Si tiene membresía vigente → fija el colegio activo → 302 a `/`. Si no → 403 y evento `colegio_eleccion_denegada` |
| GET | `/` | membresía vigente | Panel del colegio activo (nombre del colegio y accesos según el rol) |
| GET | `/salas/` | admin_colegio | Lista de salas del colegio activo (activas primero) |
| GET | `/salas/nueva/` | admin_colegio | Formulario |
| POST | `/salas/nueva/` | admin_colegio | `nombre`. Válido → 302 a `/salas/` + mensaje. Inválido o duplicado → 200 con el error junto al campo |
| GET | `/salas/<uuid>/editar/` | admin_colegio | Formulario con datos (404 si es de otro colegio) |
| POST | `/salas/<uuid>/editar/` | admin_colegio | `nombre`. Igual que crear |
| POST | `/salas/<uuid>/desactivar/` | admin_colegio | 302 a `/salas/` + mensaje; con htmx (`HX-Request`) responde la fila actualizada |
| POST | `/salas/<uuid>/reactivar/` | admin_colegio | Ídem |
| GET/POST | `/{ADMIN_URL}/` | operador (`is_superuser`) | Panel de plataforma: colegios, usuarios, membresías, auditoría (solo lectura). La ruta sale de la variable de entorno `ADMIN_URL` (no predecible) |

**Lista declarativa para la matriz de aislamiento** (`tests/rutas_con_id.py`):
- `salas:editar` (GET, POST)
- `salas:desactivar` (POST)
- `salas:reactivar` (POST)
