# Feature Specification: Cuentas y acceso

**Feature Branch**: `v2-django`

**Created**: 2026-12-04

**Status**: Draft

**Input**: User description: "Spec 002 del roadmap v2: invitaciones por correo (el operador ya no fija claves), verificación en dos pasos obligatoria para administradores, bloqueo por intentos fallidos, recuperación y cambio de contraseña, cierre de sesiones, desactivar personas con efecto inmediato y expiración de sesión por inactividad."

## Contexto

La spec 001 dejó el login por correo, pero con tres huecos que el
[plan de seguridad](../../memoria/plan-seguridad.md) §5 no acepta para un piloto con datos de menores:
- el operador fija la contraseña inicial de cada persona;
- no hay verificación en dos pasos;
- no hay límite de intentos.

Esta spec cierra §5 completo. Además da al administrador de cada colegio la gestión de **su** equipo, que antes
dependía del operador.

Resuelve de la auditoría v1:
- A-14: credenciales en un solo lugar;
- A-17: perfiles sin datos vacíos ni usuarios sin rol;
- A-20: no más clave = RUT;
- A-21: una cuenta desactivada no entra;
- A-22: límite de intentos y sin enumeración;
- A-23: política de contraseñas;
- A-25: redirección segura tras el login.

## User Scenarios & Testing *(mandatory)*

### User Story 1 - Invitar a una persona al colegio (Priority: P1)

La administradora del Colegio A invita a un docente escribiendo su correo y eligiendo su rol. El docente recibe un
correo con un enlace de un solo uso, abre el enlace, escribe su nombre y elige su contraseña, y queda dentro del
Colegio A. Si la persona ya tenía cuenta (por ejemplo, un monitor que trabaja en otro colegio), al abrir el enlace
inicia sesión con su cuenta de siempre y se le suma el Colegio A.

**Why this priority**: elimina las contraseñas fijadas por terceros (A-20) y permite que cada colegio arme su equipo
sin depender del operador.

**Independent Test**: una administradora invita a un correo nuevo y a uno existente; ambos aceptan desde el enlace y
aparecen como miembros activos del colegio con el rol elegido.

**Acceptance Scenarios**:

1. **Given** una administradora del Colegio A, **When** invita a `nuevo@…` como docente, **Then** se envía un correo
   con un enlace y la invitación aparece como "pendiente".
2. **Given** una invitación pendiente para un correo sin cuenta, **When** la persona abre el enlace y completa nombre
   y contraseña válida, **Then** queda con cuenta, membresía de docente en el Colegio A y sesión iniciada.
3. **Given** una invitación para un correo que ya tiene cuenta, **When** esa persona abre el enlace, **Then** debe
   iniciar sesión con esa cuenta (y no con otra) para aceptar, y se le agrega la membresía.
4. **Given** una invitación usada, revocada o con más de 72 horas, **When** alguien abre el enlace, **Then** ve "la
   invitación no es válida o venció" y no se crea nada.
5. **Given** una persona que ya es miembro activo del Colegio A, **When** la administradora intenta invitarla de
   nuevo, **Then** ve un mensaje que lo explica.
6. **Given** una invitación pendiente, **When** la administradora la revoca o la reenvía, **Then** el enlace anterior
   deja de servir (al reenviar se genera uno nuevo).
7. **Given** el operador de plataforma, **When** da de alta un colegio, **Then** puede invitar a su primera
   administradora con el mismo mecanismo; el operador ya no fija contraseñas de nadie.

---

### User Story 2 - Verificación en dos pasos (Priority: P1)

Toda administradora de colegio y el operador deben usar una app autenticadora (código de 6 dígitos que cambia cada
30 segundos). La primera vez que entran, la plataforma les pide configurarla escaneando un código QR y les entrega
códigos de recuperación de un solo uso. Desde entonces, después de la contraseña, se les pide el código. Los
docentes pueden activarla de forma voluntaria.

**Why this priority**: las administradoras ven y modifican datos de todos los estudiantes de su colegio; una
contraseña filtrada no debe bastar (plan §5).

**Independent Test**: una administradora sin verificación configurada entra con su contraseña, es llevada a
configurarla, no puede ver nada del colegio hasta terminar, y en el siguiente ingreso se le pide el código.

**Acceptance Scenarios**:

1. **Given** una administradora sin verificación, **When** inicia sesión, **Then** solo puede configurar la
   verificación o salir; cualquier otra página la devuelve a la configuración.
2. **Given** la pantalla de configuración, **When** escanea el QR e ingresa un código correcto, **Then** la
   verificación queda activa, ve 10 códigos de recuperación una sola vez y continúa a su panel.
3. **Given** una administradora con verificación activa, **When** inicia sesión con su contraseña, **Then** se le pide
   el código y no accede a datos hasta ingresarlo bien.
4. **Given** un código incorrecto o ya usado, **When** se ingresa, **Then** se rechaza con un mensaje y queda en la
   auditoría.
5. **Given** que perdió el teléfono, **When** ingresa un código de recuperación, **Then** entra y ese código deja de
   servir.
6. **Given** un docente, **When** entra a "Mi cuenta", **Then** puede activar la verificación en dos pasos
   voluntariamente y también desactivarla (las administradoras no pueden desactivarla).
7. **Given** el operador, **When** entra al panel de plataforma, **Then** también se le exige la verificación.

---

### User Story 3 - Resistir intentos de adivinar contraseñas (Priority: P1)

Si alguien prueba contraseñas contra una cuenta, después de 5 intentos fallidos esa combinación de cuenta y origen
queda bloqueada por 15 minutos. Los mensajes nunca revelan si un correo está registrado.

**Why this priority**: plan §5. La auditoría v1 mostró enumeración de usuarios y cero límite de intentos (A-22).

**Independent Test**: 5 intentos fallidos seguidos contra una cuenta bloquean el siguiente intento, aunque la
contraseña sea correcta, con un mensaje en español, y el bloqueo queda en la auditoría.

**Acceptance Scenarios**:

1. **Given** una cuenta, **When** se falla la contraseña 5 veces desde el mismo origen, **Then** el sexto intento se
   rechaza con "demasiados intentos, espera 15 minutos" aunque la contraseña sea correcta.
2. **Given** un bloqueo, **When** pasan 15 minutos, **Then** se puede volver a intentar.
3. **Given** un correo inexistente y uno existente con contraseña incorrecta, **When** se intenta entrar, **Then** el
   mensaje es idéntico.
4. **Given** un bloqueo, **When** ocurre, **Then** queda en la auditoría sin el correo en claro.

---

### User Story 4 - Recuperar y cambiar la contraseña (Priority: P2)

Quien olvidó su contraseña la recupera con un enlace que llega a su correo y vence en 1 hora. Quien está dentro
puede cambiarla desde "Mi cuenta". En ambos casos, las demás sesiones abiertas de esa cuenta se cierran.

**Why this priority**: sin recuperación, cada olvido termina en un pedido al operador; sin cierre de sesiones, una
clave cambiada tras una sospecha no expulsa al intruso.

**Independent Test**: solicitar la recuperación, usar el enlace para fijar una clave nueva y comprobar que otra sesión
abierta de la misma cuenta quedó cerrada y que el enlace no sirve dos veces.

**Acceptance Scenarios**:

1. **Given** cualquier correo, **When** se solicita recuperar la contraseña, **Then** el mensaje es siempre "si la
   cuenta existe, te enviamos un correo" y solo se envía si la cuenta existe y está activa.
2. **Given** el enlace recibido, **When** se usa antes de 1 hora con una clave válida, **Then** la clave cambia y el
   enlace queda inutilizable.
3. **Given** un enlace vencido o ya usado, **When** se abre, **Then** se muestra que no es válido.
4. **Given** una persona con sesión, **When** cambia su contraseña indicando la actual, **Then** su sesión sigue
   abierta y todas las demás sesiones de esa cuenta se cierran.
5. **Given** una clave nueva de menos de 12 caracteres, muy común, solo numérica o parecida a su correo, **When** se
   intenta usar, **Then** se rechaza explicando por qué.

---

### User Story 5 - Gestionar el equipo del colegio (Priority: P2)

La administradora ve a las personas de su colegio (nombre, correo, rol, estado y si usan verificación en dos pasos)
y las invitaciones pendientes. Puede desactivar a alguien que dejó el colegio, con efecto inmediato, y reactivarlo
después. No puede dejar el colegio sin ninguna administradora activa ni desactivarse a sí misma.

**Why this priority**: la salida de un docente debe cortar su acceso al instante y sin borrar su historial (plan §5).

**Independent Test**: la administradora desactiva a un docente que tiene sesión abierta; en su siguiente acción el
docente pierde el acceso al colegio; luego la administradora lo reactiva.

**Acceptance Scenarios**:

1. **Given** la página "Personas", **When** la abre una administradora, **Then** ve solo las membresías e
   invitaciones de su colegio.
2. **Given** un docente con sesión abierta, **When** la administradora lo desactiva, **Then** en su siguiente acción
   pierde el acceso a ese colegio (sin afectar sus otros colegios).
3. **Given** la única administradora activa, **When** intenta desactivarse o desactivar a la última administradora,
   **Then** se le explica que el colegio debe tener al menos una.
4. **Given** una membresía de otro colegio, **When** se intenta modificar alterando la petición, **Then** responde
   "no encontrado" y queda en la auditoría.
5. **Given** un docente, **When** intenta abrir "Personas", **Then** no tiene acceso.

---

### User Story 6 - La sesión vence por inactividad (Priority: P3)

Si una administradora deja la sesión abierta y sin uso por 30 minutos (8 horas en el caso de un docente), al volver
debe iniciar sesión de nuevo.

**Why this priority**: computadores compartidos en salas de profesores (plan §5).

**Independent Test**: simular la inactividad y comprobar que la siguiente petición pide iniciar sesión.

**Acceptance Scenarios**:

1. **Given** una administradora inactiva 30 minutos, **When** vuelve a usar la plataforma, **Then** debe iniciar
   sesión de nuevo.
2. **Given** un docente activo cada pocos minutos, **When** usa la plataforma durante horas, **Then** no se le cierra
   la sesión mientras no supere 8 horas de inactividad.

---

### Edge Cases

- Una invitación para un correo con mayúsculas distintas a la cuenta existente: se trata como el mismo correo.
- Una persona con sesión iniciada como otra cuenta abre una invitación: se le pide cerrar sesión o entrar con la
  cuenta invitada; nunca se agrega la membresía a la cuenta equivocada.
- Una persona es administradora en un colegio y docente en otro: la verificación en dos pasos se le exige porque es
  administradora en al menos un colegio.
- La administradora pierde el teléfono y los códigos de recuperación: el operador puede restablecer su verificación;
  queda auditado y se le exige configurarla de nuevo al entrar.
- La misma contraseña usada en la recuperación y en el cambio sigue las mismas reglas.
- Una cuenta desactivada que solicita recuperación: no recibe correo (mismo mensaje genérico).
- El enlace de invitación se abre dos veces en paralelo: solo una aceptación tiene efecto.

## Requirements *(mandatory)*

### Functional Requirements

**Invitaciones**
- **FR-001**: El administrador de colegio MUST poder invitar por correo a una persona a su colegio con rol
  administrador o docente.
- **FR-002**: Cada invitación MUST usar un enlace secreto de un solo uso que vence a las 72 horas. La plataforma MUST
  guardar solo una huella irreversible del secreto, nunca el secreto.
- **FR-003**: Aceptar la invitación MUST crear la cuenta (si no existe), con el nombre y la contraseña que elige la
  persona, o asociar la membresía a la cuenta existente tras iniciar sesión con ella; MUST ser atómico y de un solo
  uso aunque se envíe dos veces.
- **FR-004**: El administrador MUST poder ver, revocar y reenviar las invitaciones pendientes de su colegio; reenviar
  MUST invalidar el enlace anterior.
- **FR-005**: El operador MUST poder invitar a la primera administradora de un colegio y MUST NOT poder fijar ni ver
  contraseñas de otras personas.
- **FR-006**: No MUST existir forma de crear una cuenta sin una invitación (no hay registro público).

**Verificación en dos pasos**
- **FR-007**: La verificación MUST ser obligatoria para quien sea administrador en al menos un colegio y para el
  operador. MUST ser opcional para los docentes.
- **FR-008**: Mientras una cuenta obligada no configure o no verifique el segundo paso en la sesión actual, MUST
  poder acceder solo a la configuración o verificación y a cerrar sesión.
- **FR-009**: La configuración MUST mostrar un código QR (y la clave en texto para ingresarla a mano), exigir un
  código correcto antes de activarse y entregar 10 códigos de recuperación de un solo uso, mostrados una sola vez.
- **FR-010**: La persona MUST poder regenerar sus códigos de recuperación (los anteriores dejan de servir).
- **FR-011**: El operador MUST poder restablecer la verificación de una cuenta (quedando auditado) para casos de
  pérdida total.

**Contraseñas y bloqueo**
- **FR-012**: Las contraseñas MUST tener al menos 12 caracteres y no ser comunes, solo numéricas ni parecidas a los
  datos de la cuenta; el mensaje MUST explicar la regla incumplida.
- **FR-013**: Tras 5 intentos fallidos para una misma cuenta desde un mismo origen, los intentos siguientes MUST
  rechazarse por 15 minutos, aun con la contraseña correcta, con un mensaje en español.
- **FR-014**: Los mensajes de inicio de sesión y de recuperación MUST ser idénticos exista o no la cuenta.
- **FR-015**: La recuperación MUST enviar un enlace de un solo uso que vence en 1 hora, solo a cuentas activas.
- **FR-016**: Cambiar o recuperar la contraseña MUST cerrar todas las demás sesiones de la cuenta.

**Personas del colegio**
- **FR-017**: El administrador MUST ver las membresías e invitaciones de su colegio, y solo de su colegio.
- **FR-018**: El administrador MUST poder desactivar y reactivar membresías de su colegio, con efecto en la siguiente
  acción de la persona afectada.
- **FR-019**: El colegio MUST conservar al menos una membresía de administrador activa; nadie MUST poder desactivar
  su propia membresía.
- **FR-020**: Una cuenta desactivada por el operador MUST perder toda sesión de inmediato.

**Sesiones**
- **FR-021**: La sesión MUST vencer tras 30 minutos de inactividad para administradores y operador, y tras 8 horas
  para docentes.
- **FR-022**: Tras iniciar sesión, la redirección a la página pedida originalmente MUST aceptar solo direcciones del
  propio sitio.

**Auditoría**
- **FR-023**: MUST quedar en la auditoría, sin correos en claro:
  - invitación creada, revocada, reenviada, aceptada e inválida;
  - membresía desactivada y reactivada;
  - verificación activada, desactivada y restablecida, código correcto e incorrecto, y regeneración de códigos;
  - bloqueo por intentos;
  - recuperación solicitada y contraseña restablecida o cambiada.

### Key Entities *(include if feature involves data)*

- **Invitación**: invitación a un colegio. Correo invitado, rol, huella del enlace, vencimiento, quién la creó y
  estado (pendiente, aceptada, revocada, vencida).
- **Dispositivo de verificación**: app autenticadora asociada a una cuenta (secreto cifrado y estado confirmado).
- **Códigos de recuperación**: conjunto de códigos de un solo uso de una cuenta.
- **Intento de acceso**: registro de intentos fallidos por cuenta y origen, para el bloqueo; se borra al vencer.
- Se reutilizan **Usuario**, **Membresía** y **Evento de auditoría** de la spec 001.

## Success Criteria *(mandatory)*

### Measurable Outcomes

- **SC-001**: Una persona invitada pasa del correo a estar dentro de su colegio en menos de 3 minutos.
- **SC-002**: Ninguna administradora ni el operador pueden ver datos de un colegio sin haber completado la
  verificación en dos pasos en esa sesión (100 % de las rutas protegidas probadas).
- **SC-003**: El sexto intento fallido consecutivo contra una cuenta se rechaza el 100 % de las veces durante el
  bloqueo.
- **SC-004**: Los mensajes de login y de recuperación son idénticos para cuentas existentes e inexistentes (verificado
  comparando las respuestas).
- **SC-005**: Tras desactivar una membresía o una cuenta, la persona pierde el acceso en su siguiente acción (100 % de
  los casos probados).
- **SC-006**: Tras cambiar o recuperar la contraseña, el 100 % de las otras sesiones de esa cuenta quedan cerradas.
- **SC-007**: Ningún enlace (invitación o recuperación) sirve más de una vez ni fuera de su plazo.
- **SC-008**: Todos los eventos de FR-023 aparecen en la auditoría y ninguno contiene un correo en claro.

## Assumptions

- **Correo:** en desarrollo los correos se muestran en la consola; en pruebas se capturan en memoria. El servicio de
  envío real se configura en el despliegue (spec 010) y figura como subencargado (plan §1).
- **App autenticadora:** cualquiera compatible con TOTP (Google Authenticator, Microsoft Authenticator, Aegis, etc.).
- **Plazos:** 30 minutos y 8 horas de inactividad, 5 intentos y 15 minutos de bloqueo son los valores del plan §5;
  quedan configurables.
- **Origen de un intento:** la IP que llega al servidor; detrás del proxy de producción (spec 010) se usará la IP
  real del cliente.
- **Personas existentes:** los usuarios creados por el operador en la spec 001 (demo) siguen sirviendo; en un entorno
  real no hay usuarios previos.

## Fuera de alcance

- Llaves de seguridad físicas o biométricas (WebAuthn): se evaluará después del piloto.
- Cambiar el rol de una membresía: se desactiva y se invita con el rol nuevo.
- Ver y cerrar sesiones de otros dispositivos una por una ("cerrar todas" ocurre al cambiar la clave).
- Inicio de sesión con Google o Microsoft.
- Alta autoservicio de colegios (spec 009).
