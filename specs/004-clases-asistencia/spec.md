# Feature Specification: Clases y asistencia

**Feature Branch**: `v2-django`

**Created**: 2026-12-04

**Status**: Draft

**Input**: User description: "Spec 004 del roadmap v2: generar las clases según el horario de cada taller considerando feriados; crear, editar, suspender y reactivar clases; pasar lista (docente y administradora) sobre la nómina vigente; motivo de inasistencia por categoría; porcentaje de asistencia que excluye las clases suspendidas y las futuras."

## Contexto

Con los talleres, sus horarios y sus inscritos (spec 003), esta spec agrega **lo que pasa cada semana**: las clases
de cada taller y la asistencia de sus estudiantes. La asistencia es dato de niños, niñas y adolescentes (NNA) y el
motivo de una inasistencia puede rozar información de salud, así que rige el
[plan de seguridad](../../memoria/plan-seguridad.md) §3: **el motivo es una categoría cerrada** y la nota opcional
va cifrada, con un aviso de no registrar diagnósticos.

Resuelve de la auditoría v1:
- A-01 y A-16: crear clases (una o muchas) con validaciones;
- A-03: pasar lista sobre la nómina vigente, aunque la clase sea nueva o el estudiante se haya inscrito después;
- A-07 y A-43: guardar la asistencia no borra motivos ni crea registros en clases futuras o suspendidas;
- A-40: el porcentaje excluye las clases suspendidas, las futuras y las que aún no tienen asistencia;
- A-41 y A-42: suspender una sola vez, reactivar, editar y ver el estado de cada clase;
- A-44 y A-45: listas ordenadas, con fechas legibles y con el estado de la asistencia;
- F-10: generar las clases desde el horario, sin feriados ni vacaciones.

**Decisión de alcance:** los feriados y vacaciones los registra cada colegio como **períodos sin clases** de su año
escolar. No se carga un calendario oficial: los feriados cambian por ley de un año a otro y cada colegio tiene sus
propias vacaciones e interferiados.

## User Scenarios & Testing *(mandatory)*

### User Story 1 - Generar las clases del año (Priority: P1)

Al empezar el año, la administradora registra los períodos sin clases (feriados, vacaciones de invierno) y genera de
una vez todas las clases de todos los talleres según su horario. Si después crea un taller nuevo, genera solo las
de ese taller.

**Why this priority**: en la v1 no se podían crear clases (A-01) y, sin clases, no hay asistencia. Generarlas a mano
una por una no es viable con 20 talleres y 40 semanas.

**Independent Test**: con un taller que tiene clases los lunes y miércoles y un feriado un lunes, generar las clases
de un mes y comprobar que hay una por cada lunes y miércoles salvo el feriado, y que generar de nuevo no duplica.

**Acceptance Scenarios**:

1. **Given** un taller del año activo con bloques lunes y miércoles 16:00–17:30, **When** la administradora genera
   sus clases del 2 al 31 de marzo, **Then** se crea una clase por cada lunes y miércoles de ese rango con el
   horario de su bloque.
2. **Given** un período sin clases del 15 al 26 de julio, **When** se generan las clases del año, **Then** no se crea
   ninguna clase en esas fechas y el resumen informa cuántas se omitieron por ese motivo.
3. **Given** clases ya generadas, **When** se vuelve a generar el mismo rango, **Then** no se duplica ninguna y el
   resumen lo informa.
4. **Given** el año activo, **When** la administradora genera las clases de todos los talleres activos, **Then** cada
   taller recibe sus clases y el resumen muestra el total.
5. **Given** un rango que se sale de las fechas del año escolar o cuyo término es anterior al inicio, **When** se
   intenta generar, **Then** se rechaza con un mensaje.
6. **Given** clases ya generadas en una fecha, **When** se registra después un período sin clases que la incluye,
   **Then** las clases de esas fechas que aún no tienen asistencia quedan suspendidas con el motivo "Feriado o día
   sin clases" y el mensaje informa cuántas.

---

### User Story 2 - Pasar lista (Priority: P1)

El docente abre la clase de hoy desde "Mis talleres" y ve la nómina vigente: los estudiantes inscritos en el taller
a la fecha de la clase. Marca quién vino y, para quien faltó, puede elegir un motivo (salud, familiar u otro) y una
nota breve. La administradora puede hacer lo mismo en cualquier clase del colegio.

**Why this priority**: es la razón de ser de la plataforma. En la v1 el docente no podía pasar lista en una clase
nueva (A-03) y guardar borraba las justificaciones (A-07).

**Independent Test**: inscribir a tres estudiantes, pasar lista con uno ausente por motivo de salud, volver a abrir
la clase y ver lo mismo guardado; corregir y comprobar que el cambio queda en la auditoría sin datos personales.

**Acceptance Scenarios**:

1. **Given** una clase de hoy sin asistencia, **When** el docente responsable la abre, **Then** ve a todos sus
   inscritos vigentes marcados como presentes por defecto, con nombre y curso.
2. **Given** la lista, **When** marca a Martina como ausente con motivo "Salud" y guarda, **Then** la asistencia
   queda registrada y, al volver a abrir, aparece igual.
3. **Given** una asistencia ya registrada, **When** se corrige a un estudiante de ausente a presente, **Then** su
   motivo y nota se borran y el cambio queda en la auditoría (qué clase, cuántos cambios), sin nombres ni notas.
4. **Given** un estudiante inscrito después de la fecha de una clase, **When** se abre esa clase, **Then** no aparece
   en su nómina. **Given** un estudiante dado de baja después de la clase, **Then** sí aparece.
5. **Given** una clase futura o suspendida, **When** alguien intenta pasar lista, **Then** se rechaza con un mensaje.
6. **Given** una clase de un taller ajeno, **When** un docente intenta abrir su asistencia, **Then** responde como si
   no existiera y queda en la auditoría.
7. **Given** la nota de una inasistencia, **When** se inspecciona la base de datos, **Then** la nota no aparece en
   claro. El formulario muestra el aviso de no registrar diagnósticos ni detalles de salud.

---

### User Story 3 - Administrar cada clase (Priority: P2)

La administradora ve las clases de un taller ordenadas por fecha, con su estado (programada, suspendida, con
asistencia o pendiente de registrar). Puede crear una clase extra, cambiar la fecha u hora de una que aún no tiene
asistencia, suspender una clase con un motivo, reactivarla y eliminar una creada por error.

**Why this priority**: el calendario real cambia (actividades del colegio, docente con licencia, lluvia). En la v1
suspender se podía repetir, no se veía en las listas y no se podía reactivar ni editar (A-41, A-42).

**Independent Test**: suspender una clase, comprobar que no se puede pasar lista ni suspender otra vez, reactivarla y
pasar lista; crear una clase extra un sábado y eliminar otra sin asistencia.

**Acceptance Scenarios**:

1. **Given** las clases de un taller, **When** la administradora las abre, **Then** las ve ordenadas por fecha, con
   fechas en formato chileno y el estado de cada una.
2. **Given** una clase programada sin asistencia, **When** la suspende con el motivo "Actividad del colegio",
   **Then** queda suspendida, se ve así en las listas de la administradora y del docente, y suspenderla otra vez no
   tiene efecto.
3. **Given** una clase suspendida, **When** la reactiva, **Then** vuelve a quedar programada.
4. **Given** una clase con asistencia registrada, **When** intenta suspenderla, editar su fecha o eliminarla,
   **Then** se rechaza: la clase ya ocurrió.
5. **Given** el taller, **When** crea una clase extra el sábado 16:00–17:00, **Then** queda programada; si choca ese
   día con otra clase en la misma sala o del mismo docente, se rechaza nombrando el taller con el que choca.
6. **Given** una clase de un año cerrado, **When** se intenta cualquier cambio (incluida la asistencia), **Then** se
   rechaza: el año es de solo lectura.

---

### User Story 4 - Ver el porcentaje de asistencia (Priority: P2)

La administradora y el docente ven, por taller, el porcentaje de asistencia de cada inscrito y el del taller,
calculados solo sobre las clases que ocurrieron y tienen asistencia registrada. Las clases pasadas sin asistencia
aparecen como "pendientes de registrar", no como ausencias.

**Why this priority**: en la v1 el porcentaje contaba clases suspendidas y futuras, y a estudiantes que no estaban
inscritos (A-40), así que el número no servía para decidir nada.

**Independent Test**: con cuatro clases (dos con asistencia, una suspendida y una futura), comprobar que el
porcentaje de un estudiante presente en una de las dos registradas es 50 %.

**Acceptance Scenarios**:

1. **Given** un estudiante presente en 3 de 4 clases registradas, **When** se ve el resumen del taller, **Then**
   aparece con 75 %.
2. **Given** clases suspendidas, futuras o pasadas sin asistencia, **When** se calcula el porcentaje, **Then** no
   cuentan; las pasadas sin asistencia se muestran aparte como pendientes.
3. **Given** un estudiante inscrito a mitad de año, **When** se calcula su porcentaje, **Then** solo cuentan las
   clases en que estaba en la nómina.
4. **Given** un estudiante dado de baja, **When** se ve el resumen, **Then** su historial sigue visible y el
   porcentaje del taller no cambia por la baja.

---

### Edge Cases

- Generar clases de un taller sin bloques de horario: no crea nada y lo informa.
- Generar clases de un taller desactivado o en un año cerrado: se rechaza.
- Un bloque de horario que se quita después de generar: sus clases ya creadas se mantienen; las que no tienen
  asistencia se pueden eliminar.
- Un bloque que se agrega después de generar: al volver a generar se crean solo las clases que faltan.
- Una clase en la fecha de hoy se puede pasar lista desde la hora 00:00 (no se exige que haya empezado).
- Período sin clases de un solo día (feriado): desde y hasta iguales.
- Período sin clases que se sale de las fechas del año: se rechaza.
- Eliminar un período sin clases no reactiva las clases que se suspendieron al crearlo (se reactivan una a una).
- Un estudiante desactivado no aparece en la nómina de clases nuevas, pero si ya tenía asistencia en una clase, sigue
  apareciendo en esa clase.
- Guardar la lista con un estudiante que no pertenece a la nómina (petición manipulada): se ignora ese estudiante.
- Un taller sin clases registradas: porcentaje "—" (no 0 % ni 100 %).
- Una clase eliminada se puede volver a generar si cae dentro del horario.

## Requirements *(mandatory)*

### Functional Requirements

**Calendario**
- **FR-001**: La administradora MUST poder registrar períodos sin clases (desde, hasta y una descripción breve) en
  un año no cerrado, dentro de las fechas del año, y quitarlos.
- **FR-002**: Al registrar un período sin clases, las clases programadas en esas fechas que no tengan asistencia MUST
  quedar suspendidas con el motivo "Feriado o día sin clases".

**Clases**
- **FR-003**: La administradora MUST poder generar las clases de un taller, o de todos los talleres activos del año,
  en un rango de fechas dentro del año: una clase por cada día del rango que coincida con un bloque de horario,
  con la hora de ese bloque, omitiendo los períodos sin clases y las clases que ya existen. MUST informar cuántas
  creó y cuántas omitió y por qué.
- **FR-004**: La administradora MUST poder crear una clase individual (fecha dentro del año, hora de inicio y de
  término) en un taller activo. MUST rechazarse si se superpone ese día con otra clase no suspendida en la misma
  sala o del mismo docente, nombrando el taller con el que choca.
- **FR-005**: La administradora MUST poder cambiar la fecha y hora de una clase sin asistencia, con las mismas
  validaciones que al crearla.
- **FR-006**: La administradora MUST poder suspender una clase sin asistencia eligiendo un motivo de una lista
  cerrada, y reactivarla. Suspender una clase ya suspendida no MUST tener efecto.
- **FR-007**: La administradora MUST poder eliminar una clase sin asistencia. Una clase con asistencia no MUST
  poder eliminarse, suspenderse ni cambiar de fecha.
- **FR-008**: Las listas de clases MUST estar ordenadas por fecha, con fechas en formato chileno, y mostrar el estado
  de cada clase: programada, suspendida (con su motivo), con asistencia o pendiente de registrar.

**Asistencia**
- **FR-009**: La nómina de una clase MUST ser la de los estudiantes inscritos en el taller a la fecha de la clase
  (inscritos en esa fecha o antes y sin baja anterior a ella), más cualquiera que ya tenga asistencia registrada en
  esa clase. Los estudiantes desactivados MUST quedar fuera, salvo que ya tengan asistencia en la clase.
- **FR-010**: El docente responsable del taller y la administradora MUST poder registrar y corregir la asistencia
  (presente o ausente) de la nómina en clases no suspendidas cuya fecha sea hoy o anterior, de un año no cerrado.
- **FR-011**: Para un ausente MUST poder elegirse un motivo de una lista cerrada (Salud, Familiar, Otro; por defecto
  "Sin informar") y una nota breve opcional (máximo 200 caracteres). La nota MUST guardarse cifrada y el formulario
  MUST advertir que no se registren diagnósticos ni detalles de salud.
- **FR-012**: Marcar presente a un estudiante MUST borrar su motivo y nota. Guardar la lista no MUST alterar el
  motivo ni la nota de los estudiantes que no cambiaron.
- **FR-013**: Un docente no MUST poder ver ni registrar la asistencia de talleres ajenos (respuesta 404 auditada) ni
  gestionar clases.

**Porcentaje**
- **FR-014**: El porcentaje de asistencia de un estudiante en un taller MUST calcularse como presentes sobre
  asistencias registradas en clases no suspendidas. El del taller, como el total de presentes sobre el total de
  asistencias registradas. Sin asistencias registradas MUST mostrarse "—".
- **FR-015**: El resumen del taller MUST mostrar el porcentaje de cada estudiante con asistencia registrada (incluidos
  los dados de baja), el del taller y la cantidad de clases pasadas pendientes de registrar.

**Transversales**
- **FR-016**: Todo lo de un año cerrado MUST ser de solo lectura: clases, períodos sin clases y asistencia.
- **FR-017**: Todas las entidades nuevas MUST quedar aisladas por colegio y cubiertas por la matriz de aislamiento.
- **FR-018**: MUST quedar en la auditoría, sin datos personales: la generación de clases, la creación, edición,
  suspensión, reactivación y eliminación de clases, los períodos sin clases, y el registro y la corrección de la
  asistencia (qué clase y qué estudiantes cambiaron, por su identificador; nunca nombres, motivos ni notas).

### Key Entities *(include if feature involves data)*

- **Período sin clases**: año escolar, desde, hasta y descripción (por ejemplo "Vacaciones de invierno").
- **Clase**: taller, fecha, hora de inicio y de término, estado (programada o suspendida) y motivo de la suspensión.
- **Asistencia**: clase, estudiante, presente o ausente, motivo de la inasistencia (categoría), nota cifrada opcional
  y quién la registró.
- Se reutilizan **Año escolar**, **Taller**, **Bloque de horario**, **Estudiante** e **Inscripción** (spec 003).

## Success Criteria *(mandatory)*

### Measurable Outcomes

- **SC-001**: Una administradora genera las clases de todo el año para 20 talleres en menos de 1 minuto, con los
  feriados ya registrados.
- **SC-002**: Un docente pasa lista a un taller de 25 estudiantes en menos de 1 minuto desde que abre "Mis talleres".
- **SC-003**: El 100 % de los porcentajes probados excluye las clases suspendidas, las futuras y las pendientes, y a
  quienes no estaban inscritos en la fecha.
- **SC-004**: Guardar la lista nunca borra motivos de estudiantes que no cambiaron (100 % de los casos probados).
- **SC-005**: Ninguna nota de inasistencia aparece legible en la base de datos ni en la auditoría.
- **SC-006**: Ninguna clase ni asistencia de un año cerrado se puede modificar (100 % de las operaciones probadas).

## Assumptions

- Las clases duran lo que dice su bloque; no hay clases que crucen la medianoche.
- "Hoy" es la fecha del colegio (zona horaria de Chile).
- La administradora suele registrar los feriados al preparar el año; si los registra después, las clases afectadas
  se suspenden solas (FR-002).
- No se avisa por correo de las suspensiones en esta spec (la v1 lo hacía; queda para una spec de notificaciones).
- Los motivos de suspensión son: "Feriado o día sin clases", "Actividad del colegio", "Ausencia del docente",
  "Clima o fuerza mayor" y "Otro".

## Fuera de alcance

- Informes por mes o período, exportes y alertas de baja asistencia (spec 006).
- Planificación y bitácora de las clases (spec 005).
- Calendario oficial de feriados precargado.
- Avisos por correo a docentes o apoderados.
- Asistencia de los docentes.
