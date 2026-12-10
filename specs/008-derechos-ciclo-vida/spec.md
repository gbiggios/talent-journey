# Feature Specification: Derechos de los titulares y ciclo de vida de los datos

**Feature Branch**: `v2-django`

**Created**: 2026-12-09

**Status**: Draft

**Input**: User description: "Spec 008 del roadmap v2: herramientas para que el colegio atienda los derechos de los titulares (acceso y portabilidad, rectificación, bloqueo, supresión por anonimización) de un estudiante; retención configurable con anonimización al vencer; exporte completo y eliminación de los datos de un colegio al terminar el contrato; rotación de llaves de cifrado."

## Contexto

Bajo la Ley 21.719 el colegio es el **responsable** de los datos de sus estudiantes y Talent Journey es el
**encargado** (D17). Cuando un apoderado pide ver, corregir, suspender o eliminar los datos de su hijo, el colegio
tiene que poder hacerlo desde la plataforma, y la plataforma no debe guardar los datos más tiempo del necesario
([plan de seguridad](../../memoria/plan-seguridad.md) §7 y §9.6).

Esta spec entrega esas herramientas:
- **por estudiante:** descargar sus datos, bloquearlos, desbloquearlos y anonimizarlos (la corrección ya existe
  desde la spec 003, con su auditoría);
- **por colegio:** retención configurable, exporte completo y eliminación al terminar el contrato;
- **de plataforma:** rotación de las llaves de cifrado y del índice ciego (pendiente desde la spec 003).

**Decisiones de alcance:**
- **Suprimir es anonimizar:** el estudiante pierde toda identidad (nombre, RUT, correo, curso, notas) y quedan solo
  conteos sin identidad. Borrar la fila rompería los porcentajes históricos de los talleres y la auditoría, que
  la referencia por UUID.
- **Bloquear** suspende el tratamiento mientras se resuelve una solicitud: el estudiante sale de la nómina, de las
  inscripciones, de los reportes y de las vistas del docente. Sus datos quedan intactos y se pueden corregir.
- La retención, la eliminación de un colegio y la rotación de llaves son **comandos del operador**, en prueba salvo
  `--aplicar`, como la importación de la v1 (D50). La retención se programará a diario en el despliegue
  (spec 010).

## User Scenarios & Testing *(mandatory)*

### User Story 1 - Entregar los datos de un estudiante (Priority: P1)

Un apoderado pide saber qué datos tiene el colegio de su hijo. La administradora abre la ficha del estudiante y
descarga sus datos en Excel o en JSON: datos personales, talleres e inscripciones y toda su asistencia.

**Why this priority**: acceso y portabilidad son los derechos más pedidos; hoy no hay forma de juntarlos.

**Independent Test**: descargar los datos de un estudiante con RUT, dos talleres y asistencias, y comprobar que el
archivo trae todo eso y queda en la auditoría.

**Acceptance Scenarios**:

1. **Given** un estudiante con RUT, correo, dos inscripciones y asistencias con una nota, **When** la administradora
   descarga sus datos en Excel, **Then** el archivo trae sus datos personales, sus talleres con fechas de alta y
   baja, y cada asistencia con taller, fecha, presente, motivo y nota.
2. **Given** el mismo estudiante, **When** descarga en JSON, **Then** trae la misma información en un formato
   estructurado.
3. **Given** cualquier descarga, **When** se revisa la auditoría, **Then** queda el evento sin datos personales.
4. **Given** un docente, **When** intenta descargar los datos de un estudiante, **Then** no puede.

---

### User Story 2 - Bloquear y desbloquear (Priority: P1)

Mientras se revisa una solicitud (por ejemplo una corrección disputada), la administradora bloquea al estudiante
indicando el motivo. Mientras está bloqueado no se le pasa lista, no se le inscribe, no aparece en reportes,
exportes ni listas del docente, pero sus datos siguen y se pueden corregir. Al resolver, lo desbloquea.

**Why this priority**: el bloqueo es un derecho nuevo de la Ley 21.719 y no tenía soporte.

**Independent Test**: bloquear a un inscrito y comprobar que desaparece de la nómina, de las listas del docente y
de los reportes; desbloquearlo y comprobar que vuelve.

**Acceptance Scenarios**:

1. **Given** un estudiante inscrito, **When** la administradora lo bloquea con el motivo "solicitud del titular",
   **Then** la ficha lo muestra bloqueado y queda el evento.
2. **Given** un estudiante bloqueado, **When** el docente pasa lista, ve sus talleres o los reportes, **Then** no
   aparece.
3. **Given** un estudiante bloqueado, **When** se intenta inscribirlo o cargarlo desde Excel, **Then** se rechaza
   indicando que está bloqueado.
4. **Given** un estudiante bloqueado, **When** la administradora corrige sus datos, **Then** se guardan.
5. **Given** un estudiante bloqueado, **When** se desbloquea, **Then** vuelve a aparecer en todo.

---

### User Story 3 - Anonimizar a un estudiante (Priority: P1)

El apoderado pide eliminar los datos de su hijo, que ya no participa. La administradora revisa la confirmación
(que avisa qué bitácoras o planificaciones de sus talleres lo mencionan por nombre), escribe ANONIMIZAR y confirma.
El estudiante queda sin nombre, RUT, correo, curso ni notas; los porcentajes de los talleres no cambian.

**Why this priority**: es la supresión que pide la ley; sin ella el colegio no puede cumplir.

**Independent Test**: anonimizar a un estudiante con asistencias y comprobar que su nombre, RUT, correo y notas ya
no están en la base y que el porcentaje del taller es el mismo.

**Acceptance Scenarios**:

1. **Given** un estudiante con RUT, correo, inscripciones y asistencias con notas, **When** se anonimiza,
   **Then** su nombre pasa a "Estudiante anonimizado", sin RUT, correo ni curso, sus notas se borran, sus
   inscripciones activas se dan de baja y el porcentaje de sus talleres no cambia.
2. **Given** una bitácora de su taller que dice "Martina Soto llegó tarde", **When** se abre la confirmación,
   **Then** la bitácora aparece listada para revisarla.
3. **Given** la confirmación, **When** no se escribe ANONIMIZAR, **Then** no pasa nada.
4. **Given** un estudiante anonimizado, **When** se intenta editarlo, reactivarlo, bloquearlo o descargar sus
   datos, **Then** no se puede.

---

### User Story 4 - Retención configurable (Priority: P2)

La administradora define en "Privacidad" cuántos años se guardan los datos de un año escolar cerrado (2 por
defecto) y ve qué se anonimizaría hoy. Cada noche, la plataforma borra las bitácoras y planificaciones y las notas
de inasistencia de los años vencidos, y anonimiza a los estudiantes que solo participaron en esos años.

**Why this priority**: retención acotada es un principio del plan (§2.3, §7); depende de US3.

**Independent Test**: con un año 2022 cerrado y retención 2, aplicar la retención en 2026 y comprobar que sus
bitácoras, planificaciones y notas desaparecen y que el estudiante que solo estuvo en 2022 queda anonimizado,
pero no el que también está en 2026.

**Acceptance Scenarios**:

1. **Given** la pantalla de privacidad, **When** la administradora cambia la retención a 3 años, **Then** se guarda
   (entre 1 y 10) y queda el evento.
2. **Given** años cerrados vencidos, **When** se ve la pantalla, **Then** muestra qué años vencen y cuántos
   estudiantes se anonimizarían.
3. **Given** el comando de retención sin `--aplicar`, **When** corre, **Then** informa y no cambia nada; **When**
   corre con `--aplicar`, **Then** aplica y deja un evento por colegio.
4. **Given** un año activo o en preparación, **When** se aplica la retención, **Then** nunca se toca.

---

### User Story 5 - Exporte completo del colegio (Priority: P2)

Al terminar el contrato (o cuando quiera), la administradora descarga todos los datos de su colegio en un ZIP,
confirmando con su contraseña.

**Why this priority**: es la devolución de datos del contrato de encargo (plan §7 y §9.1).

**Independent Test**: descargar el exporte completo y comprobar que trae un archivo por tipo de dato con todo lo
del colegio y nada de otro.

**Acceptance Scenarios**:

1. **Given** un colegio con datos, **When** la administradora confirma con su contraseña, **Then** descarga un ZIP
   con estudiantes (con RUT y correo), talleres, inscripciones, clases, asistencia, bitácoras, planificaciones,
   personas y la auditoría del colegio, y un LÉEME que explica cada archivo.
2. **Given** una contraseña incorrecta, **When** se pide el exporte, **Then** se rechaza y queda el intento
   denegado.
3. **Given** el ZIP, **When** se revisa, **Then** no trae nada de otro colegio.

---

### User Story 6 - Eliminar los datos de un colegio (Priority: P3)

Terminado el contrato y entregado el exporte, el operador elimina los datos del colegio con un comando y entrega
la constancia de eliminación.

**Why this priority**: obligación contractual al término; ocurre poco.

**Independent Test**: eliminar un colegio suspendido y comprobar que no queda ningún dato suyo, que las cuentas
que solo eran de ese colegio quedan anonimizadas, que otro colegio no cambia y que se emite la constancia.

**Acceptance Scenarios**:

1. **Given** un colegio activo, **When** se intenta eliminar, **Then** se rechaza: primero hay que suspenderlo.
2. **Given** un colegio suspendido sin exporte completo descargado, **When** se intenta eliminar, **Then** se
   rechaza salvo que el operador lo autorice explícitamente.
3. **Given** un colegio suspendido con exporte, **When** se elimina con el nombre confirmado y `--aplicar`,
   **Then** se borran todos sus datos, sus membresías y las cuentas que solo eran suyas quedan anonimizadas y sin
   acceso, el colegio queda como "eliminado" con su auditoría, y se emite la constancia.

---

### User Story 7 - Rotar las llaves (Priority: P3)

El operador agrega una llave nueva de cifrado (o cambia la del índice ciego) y corre un comando que vuelve a cifrar
todos los datos con la llave nueva y recalcula los índices de RUT. Después puede retirar la llave antigua.

**Why this priority**: el plan pide rotar al menos una vez al año (§7); el índice ciego no se podía rotar.

**Independent Test**: cifrar datos con una llave, agregar una nueva adelante, rotar, quitar la antigua y comprobar
que todo se lee y que la búsqueda por RUT funciona.

**Acceptance Scenarios**:

1. **Given** datos cifrados con la llave A y `CIFRADO_LLAVES = B,A`, **When** se rota, **Then** todo queda cifrado
   con B y se lee con `CIFRADO_LLAVES = B`.
2. **Given** un `INDICE_CIEGO_LLAVE` nuevo, **When** se rota, **Then** la búsqueda y la unicidad por RUT siguen
   funcionando.

---

### Edge Cases

- Bloquear a un bloqueado o desbloquear a uno que no lo está: no hace nada y lo informa.
- Anonimizar a un estudiante bloqueado: se puede (es la resolución de la solicitud); queda sin bloqueo.
- Un estudiante con asistencias en un año vencido y en el año activo: la retención borra solo las notas del año
  vencido y no lo anonimiza.
- La retención no toca años en preparación ni activos, aunque sean antiguos.
- Exporte completo de un colegio sin datos: el ZIP sale con los archivos vacíos.
- Una cuenta que es docente en dos colegios: al eliminar uno, conserva su cuenta y su otra membresía.
- El operador (`is_staff`) nunca se anonimiza al eliminar un colegio.
- Rotar sin llave nueva: no cambia nada que importe (vuelve a cifrar con la misma).

## Requirements *(mandatory)*

### Functional Requirements

**Derechos sobre un estudiante**
- **FR-001**: La administradora MUST poder descargar todos los datos de un estudiante (personales, inscripciones y
  asistencia con motivo y nota) en Excel y en JSON.
- **FR-002**: MUST poder bloquear a un estudiante con un motivo de catálogo y desbloquearlo. Mientras esté
  bloqueado MUST quedar fuera de la nómina, las inscripciones, las cargas, los reportes, los exportes y las listas
  del docente, y sus datos MUST poder corregirse.
- **FR-003**: MUST poder anonimizar a un estudiante con una confirmación escrita: sin nombre, RUT, correo, curso ni
  notas; inscripciones activas dadas de baja; conteos de asistencia conservados. Es irreversible.
- **FR-004**: Antes de anonimizar, MUST listar las bitácoras y planificaciones de sus talleres que mencionan su
  nombre y primer apellido.
- **FR-005**: Un estudiante anonimizado MUST no poder editarse, reactivarse, bloquearse ni exportarse.
- **FR-006**: La corrección de datos (rectificación) MUST seguir disponible con su auditoría (spec 003).

**Retención**
- **FR-007**: Cada colegio MUST tener una retención de 1 a 10 años (2 por defecto) que la administradora puede
  cambiar y que queda en la auditoría.
- **FR-008**: Un año **cerrado** vence cuando su año más la retención es menor que el año en curso. Al vencer MUST
  borrarse sus bitácoras y planificaciones y las notas de sus asistencias, y MUST anonimizarse a los estudiantes
  cuyas inscripciones están todas en años vencidos.
- **FR-009**: La pantalla de privacidad MUST mostrar qué años vencen y cuántos estudiantes se anonimizarían.
- **FR-010**: La retención MUST aplicarse con un comando en prueba por defecto, que deja un evento por colegio.

**Fin del contrato**
- **FR-011**: La administradora MUST poder descargar, confirmando su contraseña, un ZIP con todos los datos de su
  colegio y un LÉEME. Cada intento MUST quedar en la auditoría.
- **FR-012**: El operador MUST poder eliminar los datos de un colegio suspendido con un comando que exige el nombre
  exacto, rechaza si no hubo exporte completo (salvo autorización explícita) y emite una constancia.
- **FR-013**: Al eliminar, MUST borrarse todos los datos del colegio y sus membresías, anonimizarse las cuentas que
  solo pertenecían a él (salvo el operador) y conservarse el colegio como "eliminado" con su auditoría.

**Llaves**
- **FR-014**: El operador MUST poder volver a cifrar todos los campos cifrados con la llave principal y recalcular
  los índices de RUT con un comando en prueba por defecto.

**Transversales**
- **FR-015**: Todas las acciones MUST quedar en la auditoría sin datos personales; las rutas nuevas con
  identificador MUST estar en la matriz de aislamiento; solo la administradora del colegio MUST poder usarlas.

### Key Entities *(include if feature involves data)*

- **Estudiante**: suma bloqueado, motivo y fecha del bloqueo, y fecha de anonimización.
- **Colegio**: suma retención en años, el estado "eliminado" y la fecha de eliminación.
- Nueve acciones nuevas de auditoría.

## Success Criteria *(mandatory)*

### Measurable Outcomes

- **SC-001**: La administradora atiende una solicitud de acceso en menos de 2 minutos (abrir ficha, descargar).
- **SC-002**: Tras anonimizar, ninguna consulta a la base devuelve el nombre, RUT, correo ni notas del estudiante
  (verificado en las pruebas).
- **SC-003**: Los porcentajes de asistencia de los talleres no cambian al anonimizar.
- **SC-004**: Tras eliminar un colegio no queda ninguna fila de datos suyos y el otro colegio queda idéntico.
- **SC-005**: Tras rotar, el 100 % de los datos cifrados se leen solo con la llave nueva.

## Assumptions

- Las solicitudes de los titulares llegan al colegio por sus canales; la plataforma no recibe solicitudes
  directas de apoderados (no hay cuentas de apoderados).
- Las menciones en textos libres se detectan con la misma regla del control de nombres (D38): nombre y primer
  apellido.
- Los respaldos se rigen por su propia retención de 30 días (spec 010).

## Fuera de alcance

- Portal para apoderados.
- Borrado automático de menciones en bitácoras y planificaciones (se listan para revisión humana).
- Programar la retención (spec 010, cron del servidor).
