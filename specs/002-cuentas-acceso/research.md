# Research: Cuentas y acceso

Fecha: 2026-12-04. Versiones verificadas en PyPI ese día.

## R1. ¿django-allauth o piezas propias?

- **Decision:**
  - las vistas de Django para recuperar y cambiar la contraseña;
  - invitaciones propias;
  - **django-axes 9.1** para el bloqueo;
  - **pyotp 2.12 + modelos propios** para la verificación en dos pasos.
- **Rationale:** allauth trae registro público, login social y verificación de correo que este producto no quiere
  (FR-006: no hay registro público), y no tiene invitaciones nativas. Sumaría muchas plantillas propias, que son más
  superficie para la CSP estricta. Las vistas de Django para recuperar y cambiar la clave ya usan tokens firmados de
  un solo uso y cierran las demás sesiones (el hash de sesión depende de la contraseña).
- **Alternatives considered:** django-allauth 65 (con `allauth.mfa`); django-invitations.

## R2. Verificación en dos pasos (TOTP)

- **Decision:** modelos propios `DispositivoTOTP` (secreto **cifrado**) y `CodigoRecuperacion` (solo el HMAC), con
  pyotp para calcular y verificar.
  - **Ventana de tolerancia:** ±1 paso de 30 s.
  - **Anti-repetición:** se guarda el último paso usado y se rechaza todo código de un paso igual o anterior.
  - **Límite de errores:** 5 fallos seguidos bloquean el segundo paso 15 minutos.
  - **Sesión:** el estado "verificado" vive en la sesión y se pierde al cerrarla (llave `mfa_verificado` = hash del
    dispositivo).
  - **QR:** generado en el servidor con **segno** como SVG en línea (sin scripts ni recursos externos).
- **Rationale:** el plan §7 exige secretos de MFA cifrados; django-otp los guarda en claro. La lógica TOTP es
  pequeña y queda cubierta por pruebas.
- **Alternatives considered:** django-otp 1.7 (secreto en claro); allauth.mfa.

## R3. Cifrado de campos (adelantado de la spec 003)

- **Decision:** `talent/core/cifrado.py` con **MultiFernet** (AES-128-CBC + HMAC-SHA256, de `cryptography` 51).
  - **Llaves:** vienen de `CIFRADO_LLAVES` (lista separada por comas; la primera cifra y todas descifran, así se rota
    sin migrar).
  - **Campo:** `CampoCifrado` (TextField) que cifra al guardar y descifra al leer.
  - **Comandos:** `manage.py generar_llave_cifrado` y `manage.py rotar_cifrado`. La rotación llega con la spec 003,
    donde hay más campos.
- **Rationale:** plan §7. Se necesita ya para el secreto TOTP y la spec 003 lo reutiliza para RUT y contactos.

## R4. Bloqueo por intentos (django-axes)

- **Decision:** django-axes 9.1:
  - `AXES_FAILURE_LIMIT=5` y `AXES_COOLOFF_TIME=15 min`;
  - `AXES_LOCKOUT_PARAMETERS=[["username", "ip_address"]]`: por cuenta y origen, para que nadie bloquee a otro
    desde otra IP adivinando su correo;
  - `AXES_RESET_ON_SUCCESS=True`;
  - `AXES_USERNAME_FORM_FIELD="username"` y normalización del correo (`AXES_USERNAME_CALLABLE`);
  - `AXES_LOCKOUT_CALLABLE` con una vista propia en español (HTTP 429);
  - `AXES_VERBOSE=False`.

  `AxesBackend` va primero en `AUTHENTICATION_BACKENDS` y `AxesMiddleware` al final. La señal `user_locked_out`
  genera el evento `cuenta_bloqueada` (HMAC del correo).
- **Rationale:** FR-013, plan §5. La lista de intentos de axes guarda correo e IP de adultos: se limpia sola con el
  `cooloff` y el reset por éxito; se documenta en el registro de tratamiento.
- **Enumeración por tiempo:** `ModelBackend` de Django ya ejecuta el hasher cuando el usuario no existe, para igualar
  tiempos. Los mensajes son idénticos (FR-014).

## R5. Invitaciones

- **Decision:**
  - **Modelo y token:** `Invitacion(ColegioModel)`. El token sale de `secrets.token_urlsafe(32)` y solo se guarda su
    **SHA-256** (`token_hash`, único).
  - **Enlace:** `/invitacion/<token>/`.
  - **Aceptación:** se busca por el hash con `sin_aislamiento`. Se permite en `talent/cuentas/invitaciones.py`, que se
    agrega a la lista de módulos autorizados de la prueba. Luego se opera dentro de `en_colegio(invitacion.colegio)`.
  - **Concurrencia:** `select_for_update` + transacción, así el doble envío acepta una sola vez.
  - **Correo existente:** exige iniciar sesión con **esa** cuenta. Si la sesión es de otra cuenta, se pide salir.
  - **Reenviar:** genera token nuevo y nuevo vencimiento (el hash anterior deja de existir).
  - **Membresía activa:** si el correo ya es miembro activo → error. Si es miembro inactivo → se reactiva al aceptar
    con el rol invitado.
- **Rationale:** FR-001 a FR-006; un token en claro en la BD sería una credencial.

## R6. Exigir el segundo paso

- **Decision:** `SegundoPasoMiddleware`, después de `ColegioActivoMiddleware`.
  - **A quién aplica:** a todo usuario autenticado que lo necesite (`is_superuser`, alguna membresía vigente de
    administrador o un dispositivo confirmado).
  - **Qué hace:** si la sesión no está verificada, redirige a `/cuenta/verificacion/` (o a `/configurar/` si no
    tiene dispositivo).
  - **Rutas exentas:** las de verificación, salir, estáticos y la página de bloqueo.
  - **Panel de plataforma:** **no** está exento; el operador también pasa por aquí.
  - **htmx:** a las peticiones htmx se les responde con `HX-Redirect`.
- **Rationale:** FR-007/FR-008; un solo punto, igual que el aislamiento.

## R7. Sesiones por inactividad

- **Decision:** `ExpiracionSesionMiddleware`: en cada petición autenticada, `request.session.set_expiry()` con 30 min
  (administradores y operador) u 8 h (docentes); la expiración se va renovando con el uso.
  `SESSION_EXPIRE_AT_BROWSER_CLOSE` se mantiene.
- **Rationale:** FR-021, plan §5.

## R8. Correo

- **Decision:**
  - backends: consola en desarrollo, `locmem` en pruebas y SMTP por variables de entorno en producción (spec 010);
  - `DEFAULT_FROM_EMAIL` por variable de entorno;
  - plantillas de texto plano en español, sin datos de estudiantes.
- **Rationale:** simple; el proveedor se elige en el despliegue y se lista como subencargado.

## R9. Operador: alta de la primera administradora y restablecer MFA

- **Decision:**
  - **Alta:** vista propia del panel de plataforma en `ColegioAdmin` ("Invitar administradora"), con un formulario de
    correo que usa el mismo servicio de invitaciones.
  - **Restablecer MFA:** acción en `UsuarioAdmin` que borra el dispositivo y los códigos, cierra las sesiones de esa
    cuenta y lo audita.
  - **Sin claves del operador:** `UsuarioAdmin` deja de permitir crear usuarios y fijar contraseñas (el operador
    entra con `createsuperuser` por consola).
- **Rationale:** FR-005, FR-011.

## R10. Cerrar sesiones de una cuenta

- **Decision:** al cambiar o recuperar la contraseña, Django invalida las otras sesiones (el hash de sesión cambia).
  Para desactivar una cuenta o restablecer MFA sin cambiar la clave se usa `cerrar_sesiones(usuario)`.
  - **Cómo:** recorre `Session` y borra las del usuario. Es un costo aceptable con pocos usuarios.
  - **Antes de la spec 010:** se reemplaza por un contador de sesión (`sesion_version`) en `Usuario`, verificado por
    middleware, que escala sin recorrer sesiones. **Se implementa así desde ya**: campo
    `Usuario.version_sesion`, que se guarda en la sesión al entrar y se compara en cada petición.
