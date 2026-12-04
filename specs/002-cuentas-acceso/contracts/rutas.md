# Contrato de interfaz: rutas web (spec 002)

Se suman a las de la spec 001. Todo POST exige CSRF.

**Regla del segundo paso:** una cuenta que lo necesita y no lo ha verificado en la sesión es redirigida a
`/cuenta/verificacion/` (o a `/configurar/`). Las únicas rutas exentas son `cuenta:verificacion*`, `cuentas:salir`,
los estáticos y las de invitación y recuperación.

| Método | Ruta | Rol | Resultado |
|---|---|---|---|
| GET/POST | `/invitacion/<token>/` | anónimo o la cuenta invitada | Válida y sin cuenta → formulario de nombre y clave → crea cuenta y membresía, inicia sesión → 302 a `/`. Válida con cuenta existente → pide entrar con esa cuenta y luego acepta. Inválida → 200 con "la invitación no es válida o venció" |
| GET | `/personas/` | admin_colegio | Membresías e invitaciones del colegio activo |
| POST | `/personas/invitar/` | admin_colegio | `email`, `rol` → crea la invitación y envía el correo → 302 + mensaje. Ya es miembro activo → error junto al campo |
| POST | `/personas/invitaciones/<uuid>/revocar/` | admin_colegio | 302 + mensaje |
| POST | `/personas/invitaciones/<uuid>/reenviar/` | admin_colegio | 302 + mensaje (nuevo enlace) |
| POST | `/personas/membresias/<uuid>/desactivar/` | admin_colegio | 302 + mensaje. Propia o última administradora → mensaje de error |
| POST | `/personas/membresias/<uuid>/reactivar/` | admin_colegio | 302 + mensaje |
| GET | `/cuenta/` | autenticado | "Mi cuenta": datos, verificación en dos pasos, cambiar clave |
| GET/POST | `/cuenta/verificacion/configurar/` | autenticado | QR + clave; POST `codigo` correcto → activa → muestra los códigos de recuperación |
| GET/POST | `/cuenta/verificacion/` | autenticado con dispositivo | POST `codigo` (TOTP o de recuperación) → verificado → 302 a `next` seguro o `/` |
| POST | `/cuenta/verificacion/desactivar/` | docente sin rol de admin | Borra el dispositivo y los códigos (los administradores no pueden) |
| POST | `/cuenta/verificacion/codigos/` | autenticado verificado | Regenera los 10 códigos y los muestra una vez |
| GET/POST | `/cuenta/clave/` | autenticado | Cambiar la clave (con la actual) → mantiene esta sesión y cierra las demás |
| GET/POST | `/clave/recuperar/` | anónimo | `email` → siempre "si la cuenta existe, te enviamos un correo" |
| GET/POST | `/clave/recuperar/<uidb64>/<token>/` | anónimo | Nueva clave (token de 1 h, un solo uso) |
| GET | `/clave/recuperar/listo/` | anónimo | Confirmación |
| — | bloqueo de axes | — | 429 con la página "Demasiados intentos" en español |

**Panel de plataforma:**
- `/<ADMIN_URL>/colegios/colegio/<id>/invitar/`: invita a la primera administradora.
- Acción "Restablecer verificación en dos pasos" en Usuarios.
- Ya no se pueden crear usuarios ni fijar claves desde el panel.

**Matriz de aislamiento** (se suma a `tests/rutas_con_id.py`):
- `personas:revocar_invitacion` y `personas:reenviar_invitacion` (POST): modelo `Invitacion`;
- `personas:desactivar_membresia` y `personas:reactivar_membresia` (POST): modelo `Membresia`.
