# Feature Specification: Año escolar y catálogos

**Feature Branch**: `v2-django`

**Created**: 2026-12-04

**Status**: Draft

**Input**: User description: "Spec 003 del roadmap v2: año escolar; estudiantes con RUT y correo cifrados; talleres con objetivo, cupo, sala, docente y horario; inscripciones por año; conflictos de horario; desactivar en vez de borrar."

## Contexto

Con colegios aislados (001) y cuentas seguras (002), esta spec agrega el corazón del dominio: **qué talleres ofrece
el colegio cada año, quién los dicta, dónde, cuándo y quiénes están inscritos**. Aquí aparecen por primera vez datos
de niños, niñas y adolescentes (NNA), así que rigen la minimización y el cifrado del
[plan de seguridad](../../memoria/plan-seguridad.md) §3 y §7.

Resuelve de la auditoría v1:
- A-02: crear taller sin error;
- A-10: borrar con dependientes → se desactiva;
- A-11 y A-12: unicidad con mensajes claros;
- A-15: inscripciones validadas y choque de horario;
- A-30: año escolar;
- A-53: salas duplicadas y validaciones;
- F-05: objetivo, cupo, horarios libres y conflictos de sala, docente y estudiante.

**Decisión de alcance:** un docente es una **persona con membresía de docente** (spec 002), no una ficha aparte. El
taller apunta a esa membresía. No se guardan RUT ni teléfono de docentes porque la plataforma no los necesita
(minimización).

## User Scenarios & Testing *(mandatory)*

### User Story 1 - Preparar el año escolar (Priority: P1)

La administradora crea el año 2027 mientras todavía corre el 2026, arma sus talleres con tiempo y, al empezar el
año, activa el 2027. El 2026 queda cerrado: se puede consultar, pero no modificar.

**Why this priority**: sin año escolar, la v1 se volvía inutilizable el segundo año (A-30). Todo lo demás (talleres,
inscripciones, y después clases y asistencia) pertenece a un año.

**Independent Test**: crear un año en preparación, agregarle un taller, activarlo y verificar que el año anterior
queda cerrado y de solo lectura.

**Acceptance Scenarios**:

1. **Given** un colegio sin años, **When** la administradora crea el año 2026 con sus fechas de inicio y fin y lo
   activa, **Then** queda como año activo y las pantallas lo muestran por defecto.
2. **Given** el año activo 2026, **When** crea el 2027, **Then** el 2027 queda "en preparación" y se le pueden crear
   talleres sin afectar al 2026.
3. **Given** el 2027 en preparación, **When** lo activa, **Then** el 2027 pasa a activo y el 2026 a cerrado
   automáticamente.
4. **Given** un año cerrado, **When** alguien intenta crear o modificar sus talleres o inscripciones, **Then** se
   rechaza con un mensaje.
5. **Given** que ya existe el año 2026, **When** intenta crear otro 2026, **Then** ve un mensaje de duplicado.
6. **Given** el 2027 en preparación, **When** elige "copiar talleres del año anterior", **Then** se copian los
   talleres del 2026 con su objetivo, cupo, sala, docente y horario, pero sin inscripciones.

---

### User Story 2 - Registrar estudiantes (Priority: P1)

La administradora registra a los estudiantes: nombres, apellidos y curso, y opcionalmente su RUT y correo
institucional. Puede buscarlos por nombre o por RUT, corregir sus datos y desactivar a quien se retira del colegio
sin perder su historial.

**Why this priority**: sin estudiantes no hay inscripciones ni asistencia. Es el primer dato de NNA de la plataforma.

**Independent Test**: registrar estudiantes con y sin RUT, buscarlos, editarlos, desactivarlos y comprobar que el
RUT y el correo no quedan legibles en la base de datos.

**Acceptance Scenarios**:

1. **Given** el formulario de estudiante, **When** se registra "Martina Soto Pérez, 5°B" sin RUT, **Then** queda
   registrada y aparece en la lista.
2. **Given** un RUT escrito con puntos, espacios o "k" minúscula, **When** se guarda, **Then** se normaliza (por
   ejemplo `12.345.678-k` → `12345678-K`) y se valida el dígito verificador; un RUT inválido muestra un error junto
   al campo.
3. **Given** un RUT ya registrado en el colegio, **When** se intenta registrar otro estudiante con ese RUT, **Then**
   ve un mensaje de duplicado. En otro colegio el mismo RUT sí se puede registrar.
4. **Given** la lista de estudiantes, **When** se busca por parte del nombre o por un RUT completo (con o sin
   puntos), **Then** aparecen las coincidencias del colegio.
5. **Given** un estudiante que se retira, **When** se desactiva, **Then** deja de aparecer en las listas para
   inscribir, conserva sus inscripciones e historial y se puede reactivar.
6. **Given** la base de datos, **When** se inspecciona directamente, **Then** el RUT y el correo de los estudiantes no
   aparecen en claro.

---

### User Story 3 - Crear talleres con horario (Priority: P1)

La administradora crea el taller "Orquesta" para el año activo, con:
- objetivo general (obligatorio) y cupo;
- sala;
- docente responsable (una persona del colegio);
- uno o más bloques de horario (por ejemplo, lunes y miércoles de 16:00 a 17:30).

Si la sala o el docente ya están ocupados en ese horario por otro taller del mismo año, la plataforma lo impide y
dice con cuál choca.

**Why this priority**: es el catálogo central. En la v1 crear un taller daba error 500 (A-02) y no se detectaban
choques (F-05).

**Independent Test**: crear un taller con dos bloques; intentar un bloque que choque en sala y otro que choque en
docente y ver los mensajes; editar y desactivar el taller.

**Acceptance Scenarios**:

1. **Given** el formulario de taller, **When** se crea con nombre, objetivo, sala, docente y cupo, **Then** queda en
   el año activo y se pueden agregar bloques de horario.
2. **Given** un bloque con hora de término anterior o igual a la de inicio, **When** se agrega, **Then** se rechaza.
3. **Given** el taller "Coro" en la Sala de Música los lunes de 16:00 a 17:00, **When** se agrega a "Orquesta" un
   bloque en la Sala de Música el lunes de 16:30 a 17:30, **Then** se rechaza indicando el choque con "Coro".
4. **Given** el mismo docente en dos talleres, **When** se superponen sus bloques, **Then** se rechaza indicando el
   choque.
5. **Given** dos talleres con el mismo nombre en el mismo año, **When** se crea el segundo, **Then** ve un mensaje de
   duplicado; en otro año el mismo nombre sí se permite.
6. **Given** un taller, **When** se desactiva, **Then** deja de ofrecerse para inscribir y se conserva todo su
   historial; puede reactivarse.
7. **Given** una sala desactivada o una persona sin membresía activa, **When** se elige al crear o editar un taller,
   **Then** no aparece como opción.

---

### User Story 4 - Inscribir estudiantes (Priority: P1)

La administradora abre un taller y le inscribe estudiantes buscándolos por nombre. La plataforma impide pasar el
cupo, inscribir dos veces a la misma persona e inscribir a alguien que ya tiene otro taller a la misma hora. Puede
dar de baja una inscripción, que queda en el historial.

**Why this priority**: es la relación que da sentido a la asistencia (spec 004). En la v1 las inscripciones no se
validaban (A-15).

**Independent Test**: inscribir estudiantes hasta llenar el cupo, intentar uno más, intentar un choque de horario,
dar de baja y volver a inscribir.

**Acceptance Scenarios**:

1. **Given** un taller con cupo 20 y 19 inscritos, **When** se inscribe a una persona más, **Then** queda inscrita;
   la siguiente se rechaza por cupo lleno.
2. **Given** una persona ya inscrita, **When** se intenta inscribirla de nuevo, **Then** ve un mensaje.
3. **Given** una persona en "Coro" los lunes de 16:00 a 17:00, **When** se intenta inscribirla en un taller los lunes
   de 16:30 a 17:30, **Then** se rechaza indicando el choque.
4. **Given** una inscripción, **When** se da de baja, **Then** deja de contar para el cupo, queda la fecha de baja y
   la persona puede volver a inscribirse.
5. **Given** un taller de un año cerrado, **When** se intenta inscribir, **Then** se rechaza.
6. **Given** una persona desactivada, **When** se buscan estudiantes para inscribir, **Then** no aparece.

---

### User Story 5 - El docente ve sus talleres (Priority: P3)

Un docente entra y ve "Mis talleres" del año activo: nombre, horario, sala y la lista de estudiantes inscritos
(nombre y curso). No ve talleres de otros docentes ni el RUT o el correo de los estudiantes.

**Why this priority**: prepara el pase de lista (spec 004) y aplica mínimo privilegio sobre datos de NNA.

**Independent Test**: un docente ve solo sus talleres; al intentar abrir un taller ajeno recibe "no encontrado".

**Acceptance Scenarios**:

1. **Given** un docente con dos talleres, **When** abre "Mis talleres", **Then** ve esos dos con sus inscritos
   activos.
2. **Given** un taller de otro docente del mismo colegio, **When** intenta abrirlo, **Then** recibe "no encontrado".
3. **Given** la ficha de inscritos que ve el docente, **When** se revisa, **Then** muestra nombre y curso, sin RUT ni
   correo.

---

### Edge Cases

- Activar un año cuando no hay otro activo: simplemente queda activo.
- Un bloque de 16:00 a 17:00 y otro de 17:00 a 18:00 en la misma sala **no** chocan (se tocan, no se superponen).
- Bajar el cupo de un taller por debajo de sus inscritos actuales: se rechaza con un mensaje.
- Cambiar el docente de un taller a uno que ya está ocupado en ese horario: se rechaza.
- Desactivar a un estudiante con inscripciones activas: las inscripciones se mantienen en el historial, pero la
  persona deja de aparecer en las listas del docente.
- RUT del tipo `11.111.111-1`: es válido según el dígito verificador, aunque sea de ejemplo; solo se exige el formato
  y el dígito correcto.
- La búsqueda por RUT exige el RUT completo: no se puede buscar por fragmentos, porque el RUT está cifrado.
- Copiar talleres cuando el año destino ya tiene un taller con el mismo nombre: ese taller se omite y se informa.

## Requirements *(mandatory)*

### Functional Requirements

**Año escolar**
- **FR-001**: El administrador MUST poder crear años escolares (año, fecha de inicio y de término) para su colegio.
  El año MUST ser único por colegio y la fecha de inicio anterior a la de término.
- **FR-002**: Un año MUST estar en uno de tres estados: en preparación, activo o cerrado. A lo sumo un año activo por
  colegio. Activar un año MUST cerrar el que estaba activo.
- **FR-003**: Los talleres e inscripciones de un año cerrado MUST ser de solo lectura.
- **FR-004**: Las pantallas MUST mostrar por defecto el año activo y permitir consultar otros años.
- **FR-005**: El administrador MUST poder copiar los talleres de un año a otro año en preparación (con sala, docente,
  objetivo, cupo y horario; sin inscripciones), omitiendo los nombres que ya existan.

**Estudiantes**
- **FR-006**: El administrador MUST poder registrar estudiantes con nombres, apellidos y curso (obligatorios), y RUT y
  correo institucional (opcionales). No MUST pedirse ningún otro dato personal.
- **FR-007**: El RUT MUST normalizarse y validarse con su dígito verificador. MUST ser único por colegio cuando se
  informa.
- **FR-008**: El RUT y el correo MUST guardarse cifrados. La unicidad y la búsqueda por RUT MUST funcionar sin
  descifrar todos los registros.
- **FR-009**: Los estudiantes MUST poder buscarse por nombre (parcial) o RUT (completo) y filtrarse por curso y
  estado. La lista MUST paginarse.
- **FR-010**: Los estudiantes MUST desactivarse en lugar de borrarse y poder reactivarse.

**Talleres**
- **FR-011**: El administrador MUST poder crear y editar talleres de un año no cerrado con nombre, objetivo general,
  cupo opcional, sala activa y docente (persona con membresía activa en el colegio).
- **FR-012**: El nombre del taller MUST ser único por colegio y año (sin distinguir mayúsculas ni espacios).
- **FR-013**: Un taller MUST tener cero o más bloques de horario (día de la semana, hora de inicio y de término). La
  hora de término MUST ser posterior a la de inicio.
- **FR-014**: Un bloque MUST rechazarse si en ese año se superpone con otro bloque de un taller activo en la misma sala
  o con el mismo docente. El mensaje MUST nombrar el taller con el que choca.
- **FR-015**: Los talleres MUST desactivarse en lugar de borrarse y poder reactivarse.

**Inscripciones**
- **FR-016**: El administrador MUST poder inscribir estudiantes activos en talleres activos de un año no cerrado.
- **FR-017**: La inscripción MUST rechazarse si el cupo está lleno, si la persona ya está inscrita, o si tiene otro
  taller del mismo año cuyo horario se superpone; el mensaje MUST explicar la razón.
- **FR-018**: El administrador MUST poder dar de baja una inscripción (queda la fecha) y volver a inscribir.
- **FR-019**: No MUST poder bajarse el cupo de un taller por debajo de sus inscritos activos.

**Docentes**
- **FR-020**: Un docente MUST ver solo los talleres en que es responsable y sus inscritos activos (nombre y curso),
  sin RUT ni correo.

**Transversales**
- **FR-021**: Todas las entidades nuevas MUST quedar aisladas por colegio y cubiertas por la matriz de aislamiento.
- **FR-022**: MUST quedar en la auditoría, sin datos personales:
  - creación, cambios y activación de años;
  - creación, edición, desactivación y reactivación de estudiantes y talleres;
  - cambios de horario;
  - inscripciones y bajas.
- **FR-023**: Ninguna entidad de esta spec MUST poder borrarse desde la interfaz, salvo un bloque de horario (que no
  tiene historial propio).

### Key Entities *(include if feature involves data)*

- **Año escolar**: año, fecha de inicio, fecha de término y estado (en preparación, activo, cerrado). Pertenece a un
  colegio.
- **Estudiante**: nombres, apellidos, curso, RUT (cifrado, opcional), correo institucional (cifrado, opcional) y
  estado. Pertenece a un colegio (no a un año: un estudiante sigue de un año al otro).
- **Taller**: año, nombre, objetivo general, cupo opcional, sala, docente (membresía) y estado.
- **Bloque de horario**: taller, día de la semana, hora de inicio y de término.
- **Inscripción**: estudiante, taller, fecha de alta, fecha de baja y estado.
- Se reutilizan **Sala** (spec 001) y **Membresía** (spec 002).

## Success Criteria *(mandatory)*

### Measurable Outcomes

- **SC-001**: Una administradora prepara un año nuevo (crear, copiar talleres, activar) en menos de 5 minutos con 10
  talleres.
- **SC-002**: El 100 % de los choques de sala, docente y estudiante probados se rechazan con un mensaje que nombra el
  taller en conflicto.
- **SC-003**: Ningún RUT ni correo de estudiante aparece legible en la base de datos (verificado leyendo las tablas
  directamente).
- **SC-004**: Buscar a un estudiante por RUT completo o por nombre devuelve el resultado en menos de 1 segundo con
  2.000 estudiantes.
- **SC-005**: Nada de lo creado en esta spec se puede borrar desde la interfaz (salvo bloques de horario); todo se
  desactiva.
- **SC-006**: Un docente nunca ve talleres ajenos ni RUT o correos de estudiantes (100 % de los casos probados).
- **SC-007**: Ningún taller ni inscripción de un año cerrado se puede modificar (100 % de las operaciones probadas).

## Assumptions

- El curso es un texto corto que define el colegio (por ejemplo "5°B" o "II Medio A"); no hay catálogo de cursos en
  esta spec.
- Días posibles: lunes a sábado.
- Las horas no dependen de zona horaria (son horas del colegio).
- Los estudiantes se registran uno a uno; la carga masiva desde Excel llega en la spec 007.
- La edad de los estudiantes no se registra; por defecto se asume que todos pueden ser menores de 14 años (lectura
  restrictiva del art. 16 quáter).

## Fuera de alcance

- Clases, asistencia y suspensiones (spec 004).
- Planificaciones y bitácoras (spec 005).
- Carga masiva de estudiantes desde Excel e importación desde la v1 (spec 007).
- Datos de apoderados, fecha de nacimiento, salud o fotos (plan §3: no se guardan).
- Ficha propia del docente con RUT o teléfono.
