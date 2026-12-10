# Feature Specification: Plataforma

**Feature Branch**: `v2-django`

**Created**: 2026-12-09

**Status**: Draft

**Input**: User description: "Spec 009 del roadmap v2: alta de colegio con aceptación del contrato, panel del operador, modo soporte auditado, planes y límites, panel del colegio con indicadores, búsqueda y paginación; umbral de alerta por colegio."

## Contexto

Con las funciones del colegio completas (specs 001–008), falta lo que convierte la app en una plataforma para
varios colegios:
- que un colegio nuevo acepte el contrato de encargo antes de cargar datos;
- que el operador vea el uso de cada colegio sin ver datos de estudiantes, y que pueda dar soporte de forma
  temporal, de solo lectura y visible para el colegio ([plan de seguridad](../../memoria/plan-seguridad.md) §8);
- que el plan de cada colegio tenga límites que se respeten;
- que la administradora y el docente vean al entrar lo que tienen que hacer hoy.

Resuelve de la auditoría v1:
- F-03: búsqueda, filtro y paginación de talleres, con inscritos y cupo;
- F-06: panel de la administradora con indicadores;
- F-07: panel del docente (clase de hoy y próximas, "todos presentes"); el exporte y el perfil ya existen
  (specs 002 y 006). El contacto de los estudiantes no se muestra al docente (minimización, plan §3);
- F-08: la administradora envía a un docente el enlace para restablecer su clave (la recuperación por correo ya
  existe, spec 002);
- A-52: la paginación de personas conserva la búsqueda.

También corrige un defecto de la spec 007: los docentes importados de la v1 tienen cuenta sin clave y "Olvidé mi
contraseña" no les enviaba el enlace.

**Decisiones de alcance:**
- El **modo soporte es de solo lectura**: el operador ve lo que ve la administradora, pero no guarda cambios ni
  descarga exportes. Si un dato hay que corregirlo, lo corrige el colegio.
- El texto del contrato es un **borrador** derivado del plan de seguridad §9.1, versionado; la versión revisada por
  un abogado lo reemplaza antes del piloto y obliga a aceptarlo de nuevo.

## User Scenarios & Testing *(mandatory)*

### User Story 1 - Aceptar el contrato (Priority: P1)

El operador crea el colegio e invita a su administradora (spec 002). Al entrar por primera vez, ella lee el contrato
de encargo de tratamiento y lo acepta con su nombre; recién entonces el colegio puede usar la plataforma. Si el
contrato cambia de versión, la próxima vez que entre debe aceptarlo de nuevo.

**Why this priority**: sin el contrato aceptado no hay base legal para que la plataforma trate datos de NNA (plan
§9.1).

**Independent Test**: con un colegio sin contrato aceptado, la administradora ve el contrato en cualquier página;
lo acepta y llega al panel; un docente del mismo colegio, antes de eso, ve que el colegio aún no está habilitado.

**Acceptance Scenarios**:

1. **Given** un colegio sin contrato aceptado, **When** su administradora entra, **Then** ve el contrato y no puede
   usar ninguna otra página del colegio.
2. **Given** el contrato, **When** lo acepta marcando la casilla, **Then** queda registrado quién, cuándo, la
   versión y desde qué IP, y llega al panel.
3. **Given** un colegio sin contrato aceptado, **When** entra un docente, **Then** ve que el colegio aún no habilita
   la plataforma y no puede aceptar.
4. **Given** un colegio que aceptó una versión anterior, **When** cambia la versión vigente, **Then** la
   administradora debe aceptar la nueva.

---

### User Story 2 - Paneles con lo de hoy (Priority: P1)

Al entrar, la administradora ve las clases de hoy, las clases pendientes de pasar lista, el % de asistencia del
mes, los estudiantes en alerta, las planificaciones por revisar y el uso de su plan. El docente ve su clase de hoy
y las de los próximos 7 días con el botón para pasar lista, sus planificaciones con observaciones y sus alertas. Al
pasar lista, puede marcar a todos presentes de una vez y corregir solo las ausencias.

**Why this priority**: es lo primero que ven todos los días (F-06, F-07); hoy el panel solo tiene enlaces.

**Independent Test**: con una clase hoy, una pendiente y una planificación enviada, ver los indicadores en el panel
de la administradora; como docente, ver su clase de hoy y pasar lista con "todos presentes".

**Acceptance Scenarios**:

1. **Given** clases hoy, clases pasadas sin asistencia y planificaciones enviadas, **When** la administradora abre
   el panel, **Then** ve cuántas hay de cada una con enlace a cada lista.
2. **Given** asistencia registrada este mes, **When** abre el panel, **Then** ve el % del mes y cuántos estudiantes
   están bajo el umbral.
3. **Given** un docente con una clase hoy y otra en 3 días, **When** abre su panel, **Then** ve ambas en orden con
   su estado y el botón de pasar lista en la de hoy.
4. **Given** una planificación suya devuelta con observaciones, **When** abre su panel, **Then** la ve para
   corregirla.
5. **Given** la pantalla de pasar lista sin registro, **When** elige "Marcar todos presentes", **Then** todos quedan
   marcados presentes y solo cambia las ausencias antes de guardar.

---

### User Story 3 - Planes y límites (Priority: P1)

Cada colegio tiene un plan con un máximo de estudiantes activos y de talleres activos por año. Al llegar al límite,
la app no deja crear más y lo dice; la administradora ve su uso.

**Why this priority**: los límites existen desde la spec 001 (D15) pero no se aplicaban.

**Independent Test**: con un límite de 2 estudiantes y 2 activos, crear un tercero se rechaza con el mensaje; en la
carga desde Excel, las filas que exceden se omiten con ese motivo.

**Acceptance Scenarios**:

1. **Given** el límite de estudiantes alcanzado, **When** se crea, reactiva o carga desde Excel un estudiante nuevo,
   **Then** se rechaza (en la carga, se omiten las filas que exceden) diciendo el límite del plan.
2. **Given** el límite de talleres alcanzado en el año, **When** se crea, reactiva o copia un taller, **Then** se
   rechaza con el mensaje.
3. **Given** el panel o la configuración del colegio, **When** se abren, **Then** muestran el uso ("120 de 1.000
   estudiantes").
4. **Given** estudiantes desactivados o anonimizados, **When** se cuenta el uso, **Then** no cuentan.

---

### User Story 4 - Modo soporte auditado (Priority: P2)

Un colegio pide ayuda. El operador inicia en el panel de plataforma un acceso de soporte a ese colegio, escribiendo
el motivo y la duración (hasta 60 minutos). Durante ese tiempo ve las páginas como la administradora, con una franja
que lo recuerda, pero no puede guardar cambios ni descargar exportes. La administradora ve en la actividad de su
colegio cada acceso de soporte con su motivo.

**Why this priority**: el plan §8 prohíbe que el operador navegue datos de colegios salvo así; sin esto, el soporte
se hace a ciegas o con la clave de alguien.

**Independent Test**: iniciar un soporte, ver la lista de estudiantes, intentar guardar algo (rechazado), terminar
el soporte; como administradora, verlo en la actividad.

**Acceptance Scenarios**:

1. **Given** el panel de plataforma, **When** el operador inicia un soporte con motivo y 30 minutos, **Then** entra
   al panel del colegio con una franja que dice "Modo soporte (solo lectura)", el motivo y la hora de término.
2. **Given** el modo soporte, **When** intenta guardar cualquier cosa o descargar un exporte, **Then** se rechaza y
   queda en la auditoría.
3. **Given** el modo soporte, **When** navega, **Then** cada página que abre queda en la auditoría del colegio.
4. **Given** que pasó la hora de término, **When** abre otra página, **Then** el soporte termina solo.
5. **Given** la página de actividad del colegio, **When** la administradora la abre, **Then** ve los accesos de
   soporte (quién, motivo, inicio y fin) y los eventos de su colegio, paginados y filtrables por tipo.
6. **Given** un usuario que no es operador, **When** intenta iniciar un soporte, **Then** no puede.

---

### User Story 5 - Panel de plataforma (Priority: P2)

El operador ve la lista de colegios con su estado, si aceptaron el contrato, el uso de su plan y la fecha de su
última actividad, sin ver datos de estudiantes.

**Why this priority**: es la vista diaria del operador.

**Acceptance Scenarios**:

1. **Given** varios colegios, **When** el operador abre el panel de plataforma, **Then** ve para cada uno estudiantes
   activos y talleres activos frente a su límite, la versión del contrato aceptada y la última actividad.

---

### User Story 6 - Configuración del colegio (Priority: P2)

La administradora define el umbral de alerta de baja asistencia de su colegio (75 % por defecto), que usan los
reportes, las alertas y el panel. Ve también su plan, su uso y el contrato aceptado.

**Acceptance Scenarios**:

1. **Given** la configuración, **When** cambia el umbral a 80 %, **Then** los reportes y el panel lo usan por
   defecto y queda en la auditoría.

---

### User Story 7 - Listas que crecen y claves (Priority: P3)

La administradora busca talleres por nombre o docente, los filtra por estado y ve inscritos frente a cupo, con
paginación que conserva los filtros; busca personas con paginación que conserva la búsqueda; y le envía a un docente
el enlace para restablecer su clave.

**Acceptance Scenarios**:

1. **Given** 30 talleres, **When** busca "orq", **Then** ve los que coinciden con su número de inscritos y cupo, y al
   pasar de página conserva la búsqueda.
2. **Given** la lista de personas, **When** busca y pagina, **Then** la búsqueda se conserva (A-52).
3. **Given** un docente activo, **When** la administradora pulsa "Enviar enlace para restablecer la clave",
   **Then** el docente recibe el correo de recuperación y queda en la auditoría.
4. **Given** un docente importado de la v1 (cuenta sin clave), **When** pide "Olvidé mi contraseña", **Then** recibe
   el enlace.

---

### Edge Cases

- El operador no tiene membresías: fuera del modo soporte sigue sin ver colegios.
- Iniciar un soporte en un colegio suspendido o eliminado: no se permite.
- Dos soportes seguidos: iniciar uno nuevo cierra el anterior.
- El panel de un colegio sin año activo: indicadores en cero con el enlace para crear el año.
- La clase de hoy suspendida aparece como suspendida, sin botón de pasar lista.
- El límite del plan no impide editar ni dar de baja; solo crear o reactivar.
- La carga desde Excel que actualiza existentes no consume cupo.

## Requirements *(mandatory)*

### Functional Requirements

**Contrato**
- **FR-001**: Un colegio MUST aceptar la versión vigente del contrato antes de usar la plataforma; solo su
  administradora MUST poder aceptarlo, y MUST registrarse quién, cuándo, la versión y la IP.

**Paneles**
- **FR-002**: El panel de la administradora MUST mostrar clases de hoy, clases pendientes de pasar lista, % de
  asistencia del mes, estudiantes en alerta, planificaciones por revisar y uso del plan, con enlaces.
- **FR-003**: El panel del docente MUST mostrar sus clases de hoy y de los próximos 7 días con su estado y acceso a
  pasar lista, sus planificaciones con observaciones y sus estudiantes en alerta.
- **FR-004**: Pasar lista MUST ofrecer marcar a todos presentes antes de guardar.

**Planes**
- **FR-005**: Crear, reactivar o cargar estudiantes MUST respetar el límite de estudiantes activos del plan; crear,
  reactivar o copiar talleres, el límite de talleres activos del año.
- **FR-006**: El uso del plan MUST verse en el panel y en la configuración.

**Soporte y actividad**
- **FR-007**: El operador MUST poder iniciar un acceso de soporte a un colegio vigente con motivo y duración de
  hasta 60 minutos, y terminarlo.
- **FR-008**: En soporte MUST rechazarse toda escritura y toda descarga de exportes; cada página vista y cada
  rechazo MUST quedar en la auditoría del colegio.
- **FR-009**: La administradora MUST ver la actividad de su colegio (eventos y accesos de soporte), paginada y
  filtrable.

**Plataforma**
- **FR-010**: El panel de plataforma MUST mostrar por colegio el uso del plan, el contrato aceptado y la última
  actividad, sin datos de estudiantes.

**Configuración y listas**
- **FR-011**: La administradora MUST poder definir el umbral de alerta de su colegio (1–100).
- **FR-012**: La lista de talleres MUST tener búsqueda, filtro por estado, paginación que conserva los filtros e
  inscritos frente a cupo; la de personas, búsqueda y paginación que la conserva.
- **FR-013**: La administradora MUST poder enviar a un docente el enlace de restablecimiento de clave; las cuentas
  sin clave de un colegio vigente MUST poder recuperarla.

**Transversales**
- **FR-014**: Todo lo nuevo MUST quedar auditado sin datos personales y aislado por colegio.

### Key Entities *(include if feature involves data)*

- **Colegio**: suma versión del contrato aceptada, cuándo y por quién, y el umbral de alerta.
- **Acceso de soporte** (nuevo): colegio, operador, motivo, inicio, fin previsto y cierre.

## Success Criteria *(mandatory)*

### Measurable Outcomes

- **SC-001**: La administradora sabe al entrar, sin abrir otra página, qué clases faltan por registrar y qué
  planificaciones esperan revisión.
- **SC-002**: Ninguna escritura se guarda durante el modo soporte (100 % de los intentos probados).
- **SC-003**: Ningún colegio supera su límite por ninguna vía de alta (formulario, reactivación, carga, copia).
- **SC-004**: El 100 % de los accesos de soporte quedan visibles para el colegio.

## Assumptions

- Un solo plan (piloto) con límites por colegio que el operador ajusta; el cobro llega más adelante.
- El contrato se acepta en la app; la firma formal, si el colegio la exige, va por fuera.

## Fuera de alcance

- Cobro y facturación.
- Escritura en modo soporte.
- Notificaciones por correo de los indicadores.
