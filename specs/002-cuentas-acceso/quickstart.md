# Quickstart / guion de verificación: spec 002

## Preparación

- Agregar a `.env` la llave de cifrado: `uv run python manage.py generar_llave_cifrado` → pegarla en
  `CIFRADO_LLAVES`.
- `uv sync` y `uv run python manage.py migrate`.
- En desarrollo los correos se imprimen en la consola del servidor: de ahí se copian los enlaces.

## Pruebas automáticas

Mismas de la spec 001 (`uv run pytest` y CI completo). **Esperado:** todo en verde, incluidas las rutas nuevas en la
matriz de aislamiento.

## Guion manual

1. **Segundo paso obligatorio (US2):**
   - Entrar como `admin.aromos@ejemplo.cl` → la plataforma lleva a configurar la verificación.
   - Intentar abrir `/salas/` → vuelve a la configuración.
   - Escanear el QR con una app autenticadora (o generar el código con la clave mostrada) e ingresar el código → se
     muestran 10 códigos de recuperación.
   - Salir y entrar de nuevo → se pide el código.
   - Probar un código de recuperación: funciona una sola vez.
2. **Invitar (US1):**
   - En "Personas", invitar `nueva.docente@ejemplo.cl` como docente.
   - Copiar el enlace de la consola y abrirlo en otra ventana privada → elegir nombre y clave → entra a Los Aromos.
   - Abrir el mismo enlace otra vez → "no es válida o venció".
3. **Invitar a una cuenta existente (US1-3):**
   - Desde Altamira, invitar `docente.aromos@ejemplo.cl`.
   - Abrir el enlace sin sesión → pide entrar con esa cuenta.
   - Al entrar, se suma Altamira y aparece "Cambiar colegio".
4. **Desactivar (US5):**
   - Con el docente en otra ventana, la administradora lo desactiva → en su siguiente clic el docente pierde el
     acceso.
   - Intentar desactivarse a sí misma → mensaje de error.
5. **Bloqueo (US3):** 5 claves incorrectas para `docente.altamira@ejemplo.cl` → el sexto intento, aun con la clave
   correcta, muestra "Demasiados intentos" (429).
6. **Recuperar clave (US4):**
   - "¿Olvidaste tu contraseña?" → mensaje genérico.
   - Usar el enlace de la consola → clave nueva.
   - Otra sesión abierta de esa cuenta queda cerrada.
7. **Auditoría (FR-023):** el operador (que también pasa por el segundo paso) ve los eventos nuevos, sin correos en
   claro.
