# Feature Specification: Despliegue del piloto (ensayo)

**Feature Branch**: `v2-django`

**Created**: 2026-12-09

**Status**: Draft

**Input**: User description: "Spec 010 del roadmap v2: despliegue del piloto, como ensayo en el mini PC (Proxmox) accesible solo por Tailscale; es un proyecto de portafolio."

## Contexto

Las specs 001–009 dejaron la plataforma completa. Esta spec la **despliega como lo haría un piloto real**, con las
medidas del [plan de seguridad](../../memoria/plan-seguridad.md) §6–§10, pero en un **ensayo**:
- corre en un contenedor del mini PC del autor;
- se accede solo por la red privada de Tailscale, sin exponerse a internet;
- usa solo datos sintéticos;
- el certificado TLS viene de una autoridad propia, porque no hay dominio público;
- el correo lo captura un servidor local en vez de enviarse.

Talent Journey es un proyecto de portafolio: los documentos legales quedan como **borradores** marcados como tales.

Resuelve de la auditoría v1:
- A-63: la app queda lista para desplegar, con servidor WSGI, cookies seguras, manejo del proxy e instrucciones.

**Decisiones de alcance:**
- **Ensayo, no producción:** todo lo que cambiaría en un despliegue real (dominio, certificado público, correo
  real, copia fuera del sitio en la nube, revisión legal) queda documentado como paso pendiente, no simulado a
  medias.
- **Django 6.2 LTS** aún no existe (sale en abril de 2027, D18): se mantiene 6.1 y queda como pendiente.

## User Scenarios & Testing *(mandatory)*

### User Story 1 - El piloto en línea por Tailscale (Priority: P1)

Desde cualquier equipo conectado a Tailscale, una persona abre la dirección del piloto por HTTPS, entra con su
cuenta y usa la plataforma. Desde fuera de Tailscale no responde.

**Why this priority**: es el despliegue en sí.

**Independent Test**: abrir el piloto por HTTPS desde el PC con Tailscale, entrar como administradora y navegar;
comprobar las cabeceras de seguridad; comprobar que el servidor rechaza conexiones que no vienen de Tailscale.

**Acceptance Scenarios**:

1. **Given** el contenedor desplegado, **When** se abre `https://<ip del piloto>/` desde un equipo en Tailscale,
   **Then** carga la página de entrada con TLS 1.2 o superior, HSTS y las cabeceras de la app.
2. **Given** una petición por HTTP, **When** llega, **Then** se redirige a HTTPS.
3. **Given** una conexión que no llega por el router de Tailscale, **When** intenta abrir el piloto, **Then** se
   rechaza.
4. **Given** el piloto, **When** se revisa la configuración, **Then** `DEBUG` está apagado, la base de datos solo
   escucha en el propio contenedor y los secretos están en un archivo legible solo por el servicio.
5. **Given** una persona que entra, **When** se registra en la auditoría, **Then** queda la IP que entregó el proxy
   y no una que el cliente inventó en una cabecera.

---

### User Story 2 - Aislamiento también en la base de datos (Priority: P1)

Aunque un error de programación olvidara filtrar por colegio, la base de datos no devuelve filas de otro colegio:
cada consulta lleva el colegio activo y la base aplica su propia regla.

**Why this priority**: defensa en profundidad del principio I de la constitución (plan §4, D13).

**Independent Test**: con el colegio A activo, una consulta SQL directa sobre estudiantes devuelve solo los de A;
sin colegio activo no devuelve ninguno; insertar una fila de B con el colegio A activo se rechaza.

**Acceptance Scenarios**:

1. **Given** datos de dos colegios, **When** una consulta cruda corre con el colegio A activo, **Then** solo ve
   filas de A.
2. **Given** ningún colegio activo, **When** corre una consulta cruda, **Then** no ve ninguna fila.
3. **Given** el colegio A activo, **When** se intenta insertar o mover una fila al colegio B, **Then** la base lo
   rechaza.
4. **Given** las tareas de plataforma (auditar un intento entre colegios, contar el uso por colegio, aceptar una
   invitación), **When** corren, **Then** funcionan dentro de un modo de plataforma explícito y acotado.
5. **Given** una tabla de datos de colegio nueva, **When** se agrega sin la regla, **Then** una prueba lo detecta.

---

### User Story 3 - Respaldos cifrados y restauración probada (Priority: P1)

Cada noche se respalda la base, se cifra antes de salir del contenedor, se copia a otro disco y se borran los de más
de 30 días. Una vez al mes se restaura un respaldo en otro lugar y se comprueba que está completo.

**Why this priority**: sin respaldo restaurable no hay piloto responsable (plan §7).

**Independent Test**: correr el respaldo, comprobar que el archivo no se lee sin la llave privada, restaurarlo en
otra base con la llave que vive fuera del servidor y comparar los conteos.

**Acceptance Scenarios**:

1. **Given** el temporizador nocturno, **When** corre, **Then** queda un archivo cifrado en el contenedor y una copia
   en otro disco, y se borran los de más de 30 días.
2. **Given** un respaldo, **When** se intenta leer sin la llave privada, **Then** no se puede.
3. **Given** la llave privada (fuera del servidor), **When** se restaura en otra base, **Then** los conteos de cada
   tabla coinciden con el piloto, y la prueba queda documentada.

---

### User Story 4 - Vigilancia y alertas (Priority: P2)

Cada hora la plataforma revisa la auditoría y avisa por correo al operador de lo que el plan pide vigilar. Los
errores 500 también llegan por correo.

**Why this priority**: detectar es el primer paso del plan de incidentes (§10).

**Acceptance Scenarios**:

1. **Given** 10 inicios de sesión fallidos desde una misma IP en una hora, **When** corre la vigilancia, **Then**
   avisa la ráfaga.
2. **Given** 5 exportes de una misma persona en una hora, o un exporte completo, **When** corre, **Then** avisa.
3. **Given** 10 accesos denegados a otro colegio de una misma persona, **When** corre, **Then** avisa un posible
   intento de enumeración.
4. **Given** cualquier acceso de soporte, cuenta bloqueada, eliminación de colegio o rotación de llaves, **When**
   corre, **Then** lo informa.
5. **Given** nada fuera de lo normal, **When** corre, **Then** no envía correo.

---

### User Story 5 - Verificación de seguridad del despliegue (Priority: P2)

El autor escanea el piloto con OWASP ZAP y hace un simulacro de incidente siguiendo el plan, y deja ambos
documentados.

**Acceptance Scenarios**:

1. **Given** el piloto, **When** se escanea con ZAP, **Then** no hay alertas de riesgo alto y cada alerta media o
   baja queda explicada o corregida.
2. **Given** un ataque simulado de fuerza bruta contra una administradora, **When** ocurre, **Then** el bloqueo
   lo frena, la vigilancia lo detecta y el operador sigue los pasos de contención del plan; queda el informe.

---

### User Story 6 - Documentación del despliegue (Priority: P3)

Cualquier persona puede repetir el despliegue con la guía, y los documentos legales del plan §9 existen como
borradores.

**Acceptance Scenarios**:

1. **Given** la guía de despliegue, **When** se sigue en un contenedor nuevo, **Then** el piloto queda en línea con
   los mismos scripts del repositorio.
2. **Given** `docs/legal/`, **When** se revisa, **Then** están la política de privacidad, el aviso para apoderados,
   el registro de actividades y la evaluación de impacto, marcados como borradores.

### Edge Cases

- Se reinicia el mini PC: todo vuelve solo (servicios y temporizadores habilitados).
- Falla un respaldo: el temporizador lo registra en el journal y la vigilancia lo informa al día siguiente.
- El contenedor cambia de IP por DHCP: la guía indica dónde actualizar `ALLOWED_HOSTS` y el certificado.
- Todo el tráfico de Tailscale llega con la IP del router: en el ensayo la auditoría ve esa IP (limitación
  documentada).

## Requirements *(mandatory)*

### Functional Requirements

- **FR-001**: La app MUST servirse con un servidor WSGI de producción detrás de un proxy con TLS 1.2+, redirección
  de HTTP a HTTPS, límite de tamaño de subida coherente con la app y límite de tasa en el inicio de sesión.
- **FR-002**: El piloto MUST aceptar conexiones solo desde el router de Tailscale.
- **FR-003**: La IP de auditoría y del bloqueo por intentos MUST ser la que entrega el proxy de confianza; una
  cabecera enviada por el cliente MUST no poder suplantarla.
- **FR-004**: La base de datos MUST aplicar aislamiento por colegio con políticas de fila en todas las tablas de
  datos de colegio, también para el dueño de las tablas; la app MUST fijar el colegio activo en la conexión y
  usar un modo de plataforma explícito solo donde está permitido.
- **FR-005**: MUST existir respaldos diarios cifrados con una llave pública, copia en otro disco y retención de 30
  días, y una prueba de restauración documentada.
- **FR-006**: MUST existir una vigilancia periódica que alerte por correo las situaciones del plan §8, y los errores
  500 MUST llegar al operador.
- **FR-007**: La retención (spec 008) y la limpieza de sesiones MUST correr a diario.
- **FR-008**: Los secretos MUST vivir fuera del repositorio, en un archivo legible solo por el servicio, y las
  llaves de cifrado y de respaldo MUST tener una copia fuera del servidor.
- **FR-009**: MUST documentarse un escaneo ZAP sin hallazgos altos, un simulacro de incidente y los borradores
  legales del plan §9.

## Success Criteria *(mandatory)*

- **SC-001**: El piloto se levanta desde cero con los scripts del repositorio.
- **SC-002**: Una consulta cruda sin colegio activo devuelve 0 filas de datos de colegio.
- **SC-003**: Un respaldo restaurado reproduce el 100 % de los conteos.
- **SC-004**: ZAP sin alertas de riesgo alto.

## Assumptions

- Proxmox en el mini PC con espacio y el router de Tailscale (CT 111) ya funcionando.
- Datos sintéticos de `datos_demo` en el piloto.

## Fuera de alcance

- Dominio y certificado públicos, correo real, almacenamiento en la nube, revisión legal: pasos documentados para un
  piloto real.
- Alta disponibilidad.
