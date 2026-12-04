# Feature Specification: Base de la plataforma y aislamiento entre colegios

**Feature Branch**: `v2-django`

**Created**: 2026-12-04

**Status**: Draft

**Input**: User description: "Spec 001 del roadmap v2: base de la plataforma multi-colegio con aislamiento entre colegios, auditoría base, cabeceras de seguridad, páginas de error en español y verificación automática de seguridad. Primera entidad por colegio: salas."

## Contexto

Primera spec de la v2 (SaaS multi-colegio, D12). Construye la base sobre la que se apoyan todas las demás:
- colegios separados entre sí;
- usuarios que pertenecen a uno o más colegios con un rol;
- registro de auditoría;
- protecciones base y mensajes en español.

Para demostrar el aislamiento de punta a punta con un caso real, incluye la gestión de **salas**, la primera entidad
que pertenece a un colegio. Implementa los controles del [plan de seguridad](../../memoria/plan-seguridad.md) §4
(capa 1), §6 (cabeceras y errores), §8 (auditoría base) y §12 (verificación continua).

## User Scenarios & Testing *(mandatory)*

### User Story 1 - Trabajar solo con los datos de mi colegio (Priority: P1)

Una administradora del Colegio A entra a la plataforma y llega al panel de **su** colegio, con su nombre visible.
Ve la lista de salas de su colegio y puede crear una sala, cambiarle el nombre y desactivarla. Nunca ve salas de otro
colegio.

**Why this priority**: es la promesa central del producto: cada colegio trabaja en su propio espacio. Sin esto no
hay SaaS.

**Independent Test**: con dos colegios y una administradora en cada uno, la del Colegio A crea, edita y desactiva
salas desde la interfaz y solo ve las suyas; la del Colegio B no ve ninguna de esas salas.

**Acceptance Scenarios**:

1. **Given** una administradora del Colegio A con sesión iniciada, **When** abre "Salas", **Then** ve solo las salas
   del Colegio A.
2. **Given** la lista de salas, **When** crea la sala "Laboratorio" con un nombre válido, **Then** aparece en la
   lista y ve un mensaje de confirmación.
3. **Given** una sala del Colegio A, **When** le cambia el nombre o la desactiva, **Then** el cambio se refleja y ve
   un mensaje de confirmación; una sala desactivada se distingue de las activas y puede reactivarse.
4. **Given** que el Colegio A ya tiene una sala "Gimnasio", **When** intenta crear otra con el mismo nombre,
   **Then** ve un mensaje que explica que ya existe; en el Colegio B sí se puede crear una "Gimnasio".
5. **Given** un docente del Colegio A, **When** intenta gestionar salas, **Then** no tiene acceso (solo el
   administrador del colegio gestiona salas).

---

### User Story 2 - Nadie puede alcanzar datos de otro colegio (Priority: P1)

Un usuario del Colegio B, por error o a propósito, intenta abrir o modificar una sala del Colegio A: pega una
dirección copiada, altera un identificador o reenvía un formulario. La plataforma responde como si ese recurso no
existiera, y el intento queda registrado.

**Why this priority**: un solo fallo expondría datos de menores de un colegio ante otro (constitución, principio I).

**Independent Test**: con usuarios de dos colegios, cada operación sobre salas (ver, editar, desactivar) se intenta
con el identificador de un recurso del otro colegio; todas responden "no encontrado" y nada cambia.

**Acceptance Scenarios**:

1. **Given** un usuario del Colegio B, **When** abre la dirección de una sala del Colegio A, **Then** ve la página
   "no encontrado" en español y el intento queda en la auditoría.
2. **Given** un usuario del Colegio B, **When** envía un formulario de edición o desactivación con el identificador
   de una sala del Colegio A, **Then** la sala no cambia y la respuesta es "no encontrado".
3. **Given** los identificadores visibles en las direcciones, **When** alguien intenta adivinar el siguiente,
   **Then** no puede deducirlo (los identificadores no son correlativos).
4. **Given** cualquier consulta de datos de un colegio que se ejecute sin saber a qué colegio pertenece, **When**
   ocurre, **Then** la plataforma la rechaza en vez de devolver datos de todos los colegios.

---

### User Story 3 - Elegir el colegio activo (Priority: P2)

Un monitor trabaja en dos colegios. Al entrar, elige en cuál va a trabajar; puede cambiar de colegio cuando quiera
sin cerrar sesión. Si pertenece a uno solo, entra directo.

**Why this priority**: es común que un monitor dicte talleres en más de un colegio, y la elección del colegio activo
es la base del aislamiento.

**Independent Test**: un usuario con membresía en dos colegios entra, elige el Colegio A y ve sus datos; cambia al
Colegio B y ve solo los de B.

**Acceptance Scenarios**:

1. **Given** un usuario con membresía activa en un solo colegio, **When** inicia sesión, **Then** entra directo al
   panel de ese colegio.
2. **Given** un usuario con membresía activa en dos colegios, **When** inicia sesión, **Then** elige entre ellos y
   entra al elegido.
3. **Given** un usuario trabajando en el Colegio A, **When** cambia al Colegio B, **Then** ve solo datos de B y el
   cambio queda en la auditoría.
4. **Given** un usuario, **When** intenta activar un colegio al que no pertenece (alterando la petición), **Then** se
   rechaza y queda registrado.
5. **Given** un usuario sin membresías activas, o cuyo único colegio está suspendido, **When** inicia sesión,
   **Then** ve un mensaje claro y no accede a datos.
6. **Given** un colegio que el operador suspende, **When** sus usuarios con sesión abierta hacen la siguiente
   acción, **Then** pierden el acceso a ese colegio.

---

### User Story 4 - Operar la plataforma y auditar (Priority: P2)

El operador de la plataforma (superadmin) da de alta colegios, crea usuarios y les asigna membresías y roles desde
un panel de administración reservado para él. Puede consultar el registro de auditoría: inicios de sesión exitosos y
fallidos, cambios de colegio, cambios en salas e intentos de acceso a datos de otro colegio.

**Why this priority**: sin una forma de crear colegios y usuarios no se puede probar nada. El alta autoservicio llega
en la spec 009 y las invitaciones en la 002; mientras tanto, el operador hace el alta.

**Independent Test**: el operador crea dos colegios con un usuario cada uno, esos usuarios entran y operan, y el
operador ve todos esos eventos en la auditoría.

**Acceptance Scenarios**:

1. **Given** el operador con sesión iniciada, **When** crea un colegio, un usuario y una membresía con rol
   "administrador de colegio", **Then** ese usuario puede entrar a ese colegio.
2. **Given** un usuario que no es operador, **When** intenta abrir el panel de administración de la plataforma,
   **Then** no puede acceder.
3. **Given** eventos de seguridad ocurridos, **When** el operador consulta la auditoría, **Then** ve cada evento con
   quién, qué, sobre qué recurso, en qué colegio, cuándo, desde qué IP y con qué resultado.
4. **Given** un evento de auditoría existente, **When** cualquier usuario (incluido el operador) intenta modificarlo
   o borrarlo desde la plataforma, **Then** no es posible.

---

### User Story 5 - Mensajes claros y errores en español (Priority: P3)

Cualquier usuario que comete un error o se encuentra con un problema recibe un mensaje en español que entiende:
- formulario inválido: qué campo corregir, sin perder lo escrito;
- página inexistente, sin permiso o sesión expirada: una página propia del producto;
- falla interna: una página que no muestra detalles técnicos.

**Why this priority**: los usuarios no son técnicos (constitución, principio VIII); un error en inglés o técnico se
percibe como "la app no sirve".

**Independent Test**: provocar cada situación (formulario inválido, 404, 403, sesión o formulario vencido, error
interno) y verificar que todas muestran páginas o mensajes en español sin datos técnicos.

**Acceptance Scenarios**:

1. **Given** un formulario de sala con el nombre vacío, **When** se envía, **Then** se muestra el error junto al
   campo y se conservan los demás datos.
2. **Given** un formulario abierto por mucho tiempo cuya protección venció, **When** se envía, **Then** el usuario ve
   un mensaje en español que le pide recargar, sin página técnica.
3. **Given** una falla interna, **When** ocurre, **Then** el usuario ve una página de error en español sin rastros
   técnicos y el detalle queda en los registros internos sin datos personales.

---

### Edge Cases

- Un usuario pierde la membresía o el operador la desactiva mientras tiene sesión abierta: en su siguiente acción ya
  no ve datos de ese colegio.
- El colegio activo guardado en la sesión deja de ser válido (suspendido, membresía revocada): se pide elegir de
  nuevo o se muestra el mensaje de "sin acceso".
- Dos administradores del mismo colegio crean a la vez una sala con el mismo nombre: solo una se crea y el otro
  recibe el mensaje de duplicado (no un error interno).
- Nombres de sala con mayúsculas o espacios distintos ("gimnasio", " Gimnasio "): cuentan como duplicado.
- Intentos repetidos de abrir recursos de otro colegio: cada uno queda en la auditoría.
- El operador no pertenece a ningún colegio: no puede ver datos de colegios desde la aplicación (el acceso de soporte
  llega en la spec 009).

## Requirements *(mandatory)*

### Functional Requirements

**Colegios y membresías**
- **FR-001**: La plataforma MUST permitir registrar colegios con nombre, estado (activo/suspendido), plan y límites
  de uso (los límites se guardan; no se hacen cumplir hasta la spec 009).
- **FR-002**: La plataforma MUST permitir que un usuario pertenezca a uno o más colegios mediante membresías, cada
  una con un rol (administrador de colegio o docente) y un estado (activa/inactiva).
- **FR-003**: Al iniciar sesión, el sistema MUST fijar el colegio activo solo a partir de las membresías activas del
  usuario en colegios activos: entrar directo si hay una, pedir elegir si hay varias y negar el acceso con un mensaje
  si no hay ninguna.
- **FR-004**: Los usuarios con más de una membresía MUST poder cambiar el colegio activo sin cerrar sesión.
- **FR-005**: El sistema MUST revalidar en cada petición que la membresía y el colegio activos sigan vigentes.

**Aislamiento**
- **FR-006**: Todo dato que pertenezca a un colegio MUST quedar asociado a ese colegio y MUST ser inaccesible, para
  lectura y escritura, desde cualquier otro colegio.
- **FR-007**: Un recurso que no pertenece al colegio activo MUST responder igual que uno inexistente ("no
  encontrado").
- **FR-008**: Una consulta de datos de colegio que se intente sin un colegio en contexto MUST fallar, en vez de
  devolver datos de todos los colegios.
- **FR-009**: Los identificadores de recursos visibles para el usuario MUST ser no correlativos y no adivinables.
- **FR-010**: La regla de nombres únicos MUST aplicar dentro de cada colegio (dos colegios pueden tener una sala con
  el mismo nombre).

**Salas (primera entidad por colegio)**
- **FR-011**: Un administrador de colegio MUST poder listar, crear, renombrar, desactivar y reactivar salas de su
  colegio.
- **FR-012**: Los nombres de sala MUST ser obligatorios, de 1 a 80 caracteres y únicos por colegio sin distinguir
  mayúsculas ni espacios al inicio o al final.
- **FR-013**: Las salas MUST desactivarse en lugar de borrarse.
- **FR-014**: Solo el rol administrador de colegio MUST poder gestionar salas; los docentes no.

**Operación de la plataforma**
- **FR-015**: El operador de la plataforma MUST disponer de un panel de administración exclusivo para gestionar
  colegios, usuarios y membresías y consultar la auditoría; ningún otro rol MUST poder acceder a él.
- **FR-016**: Las contraseñas MUST guardarse solo como hash con un algoritmo resistente a fuerza bruta y exigir un
  largo mínimo de 12 caracteres.

**Auditoría**
- **FR-017**: El sistema MUST registrar como eventos de auditoría:
  - inicio de sesión exitoso y fallido, y cierre de sesión;
  - elección y cambio de colegio activo, y su rechazo;
  - creación, edición, desactivación y reactivación de salas;
  - cambios de colegios, usuarios y membresías hechos por el operador;
  - todo acceso rechazado a recursos de otro colegio o por falta de permisos.
- **FR-018**: Cada evento MUST incluir quién, qué acción, sobre qué recurso (por su identificador), en qué colegio,
  cuándo, desde qué IP y el resultado, y MUST NOT incluir datos personales de estudiantes.
- **FR-019**: Los eventos de auditoría MUST ser inmutables desde la aplicación: nadie puede editarlos ni borrarlos.

**Protecciones base y mensajes**
- **FR-020**: La plataforma MUST aplicar las protecciones de navegador del plan de seguridad §6:
  - transporte seguro obligatorio;
  - política de contenido sin scripts en línea;
  - prohibir mostrarse dentro de otros sitios;
  - política de referer restrictiva;
  - protección contra falsificación de peticiones en todo envío.
- **FR-021**: Los recursos de la interfaz (estilos y scripts) MUST servirse desde el propio dominio, sin depender de
  servicios externos.
- **FR-022**: Las situaciones "no encontrado", "sin permiso", "sesión o formulario vencido" y "error interno" MUST
  mostrar páginas propias en español, sin detalles técnicos.
- **FR-023**: Toda acción que cambia datos MUST terminar con un mensaje visible de éxito o de error en español; los
  errores de validación MUST indicar el campo y conservar lo escrito.
- **FR-024**: Los registros internos de la aplicación MUST NOT contener datos personales (solo identificadores).

**Verificación continua**
- **FR-025**: Cada cambio al repositorio MUST pasar una verificación automática que incluya:
  - las pruebas funcionales y de aislamiento;
  - el análisis de seguridad del código y de las dependencias;
  - la búsqueda de secretos;
  - que no falten cambios de esquema por registrar;
  - la revisión de configuración de producción.

  Si algo falla, el cambio MUST NOT integrarse.
- **FR-026**: La verificación MUST incluir una prueba que falle si se agrega una entidad de datos de colegio sin la
  protección de aislamiento.
- **FR-027**: Los datos de demostración y de prueba MUST ser sintéticos (sin personas reales).

### Key Entities *(include if feature involves data)*

- **Colegio**: cliente de la plataforma. Nombre, estado (activo/suspendido), plan, límites de uso y fecha de alta.
  Dueño de todos sus datos.
- **Usuario**: persona que entra a la plataforma. Correo (único, su forma de entrar), nombre, contraseña (solo hash),
  estado y la marca de operador de plataforma.
- **Membresía**: relación entre un usuario y un colegio. Rol (administrador de colegio o docente) y estado. Un
  usuario tiene a lo sumo una membresía por colegio.
- **Sala**: espacio físico de un colegio. Nombre (único por colegio) y estado (activa/inactiva).
- **Evento de auditoría**: registro inmutable de una acción de seguridad. Actor, acción, recurso, colegio, fecha y
  hora, IP y resultado.

## Success Criteria *(mandatory)*

### Measurable Outcomes

- **SC-001**: El 100 % de los intentos de leer o modificar recursos de otro colegio, en todas las operaciones
  existentes, responde "no encontrado" sin cambiar datos, y la verificación automática lo comprueba en cada cambio.
- **SC-002**: Agregar una entidad de colegio sin la protección de aislamiento hace fallar la verificación automática
  el 100 % de las veces.
- **SC-003**: Una administradora crea, renombra y desactiva una sala en menos de 1 minuto cada operación, y ve una
  confirmación en todas.
- **SC-004**: El operador da de alta un colegio con su primera administradora en menos de 5 minutos.
- **SC-005**: El 100 % de los eventos listados en FR-017 aparecen en la auditoría con todos los campos de FR-018.
- **SC-006**: Las situaciones de error (formulario inválido, no encontrado, sin permiso, formulario vencido, error
  interno) muestran mensajes o páginas en español sin detalles técnicos en el 100 % de los casos probados.
- **SC-007**: La revisión de configuración de producción y el escaneo de secretos no reportan problemas.
- **SC-008**: Ninguna línea de los registros internos generados por las pruebas contiene nombres, RUT ni correos.

## Assumptions

- Mientras no exista el alta autoservicio (spec 009) ni las invitaciones (spec 002), el operador crea colegios,
  usuarios y membresías y define la contraseña inicial de cada usuario, que se la comunica por un canal seguro.
- Se entra con correo y contraseña. El RUT deja de usarse como usuario.
- El rol "docente" existe desde esta spec para validar permisos, aunque sus funciones llegan en las specs 003–005.
- La zona horaria de la plataforma es America/Santiago y la interfaz está en español.
- El aislamiento en la base de datos como segunda capa, los respaldos y el despliegue llegan en la spec 010; esta
  spec trabaja en un entorno de desarrollo local.
- La v1 (Flask) no se modifica: queda disponible completa en el tag `v1-flask` (y en `main` hasta la fusión). En la
  rama de la v2 se retira su código.

## Fuera de alcance

- Invitaciones, recuperación de contraseña, verificación en dos pasos, bloqueo por intentos fallidos y cierre de
  sesiones al cambiar la clave (spec 002).
- Docentes, estudiantes, talleres, año escolar y demás catálogos (spec 003).
- Acceso de soporte del operador a datos de un colegio, alta autoservicio y aplicación de límites del plan (spec 009).
- Vista de la auditoría para el administrador de cada colegio (spec 009).
- Cifrado de campos (spec 003, cuando existan datos personales que cifrar).
- Despliegue, aislamiento a nivel de base de datos, respaldos y monitoreo (spec 010).
