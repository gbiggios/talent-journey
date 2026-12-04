# Feature Specification: Planificación y bitácora

**Feature Branch**: `v2-django`

**Created**: 2026-12-04

**Status**: Draft

**Input**: User description: "Spec 005 del roadmap v2: planificación mensual por taller y año, con el mes elegible, estados de un solo catálogo y revisión de la administradora (aprobar o devolver con observaciones); bitácora de cada clase; avisos de no identificar alumnos ni registrar datos de salud."

## Contexto

Con las clases y la asistencia (spec 004), falta el registro pedagógico: **qué planea el docente para cada mes**
(habilidades, recursos y actividades) y **qué pasó en cada clase** (bitácora). La administradora revisa las
planificaciones y las aprueba o las devuelve con observaciones.

Los dos son textos libres que escribe el docente y pueden terminar mencionando a niños o datos de salud, así que
rige el [plan de seguridad](../../memoria/plan-seguridad.md) §3: aviso visible en cada formulario y, además, un
control que **rechaza el texto si nombra con nombre y apellido a un estudiante del taller o incluye un RUT**.

Resuelve de la auditoría v1:
- A-04 y A-05: el docente y la administradora pueden editar planificaciones;
- A-06: un solo catálogo de estados;
- A-46: crear la planificación de cualquier mes libre, sin "None";
- F-09: elegir el mes, borrar un borrador y revisión de la administradora con observaciones.

**Decisión de alcance:** el estado de la planificación es el de su **revisión** (borrador, enviada, con
observaciones, aprobada). El estado de ejecución de la v1 ("No realizado", "En desarrollo", "Planificado") se
descarta: mezclaba dos ideas y era la causa de A-06; lo que ocurrió en cada clase queda en la bitácora.

## User Scenarios & Testing *(mandatory)*

### User Story 1 - Planificar el mes (Priority: P1)

El docente abre su taller, elige el mes (por ejemplo abril, aunque estemos en marzo) y escribe las habilidades, los
recursos y las actividades. Puede guardar un borrador y volver después. Cuando está lista, la envía a revisión.

**Why this priority**: es la tarea mensual del docente; en la v1 no podía editarla (A-04) y el mes se forzaba.

**Independent Test**: crear la planificación de abril como borrador, editarla, enviarla y comprobar que ya no se
puede editar ni crear otra de abril para el mismo taller.

**Acceptance Scenarios**:

1. **Given** su taller del año activo, **When** el docente crea la planificación de abril con habilidades, recursos
   y actividades, **Then** queda como borrador.
2. **Given** un borrador, **When** lo edita y guarda, **Then** se conservan los cambios; **When** lo elimina,
   **Then** desaparece y abril vuelve a estar libre.
3. **Given** un borrador completo, **When** lo envía a revisión, **Then** queda "enviada" y ya no se puede editar ni
   eliminar.
4. **Given** un borrador con algún campo vacío, **When** intenta enviarlo, **Then** se rechaza indicando qué falta.
5. **Given** que abril ya tiene planificación, **When** intenta crear otra de abril, **Then** abril no aparece entre
   los meses disponibles.
6. **Given** un mes fuera de las fechas del año escolar, **When** intenta elegirlo, **Then** no está disponible.
7. **Given** un texto que nombra a "Martina Soto", inscrita en el taller, o que incluye un RUT, **When** se guarda,
   **Then** se rechaza con un mensaje que sugiere usar iniciales o "un estudiante".

---

### User Story 2 - Revisar las planificaciones (Priority: P1)

La administradora ve una grilla con los talleres del año y los meses, con el estado de cada planificación, y puede
filtrar las que esperan revisión. Abre una, la aprueba o la devuelve con una observación. El docente ve la
observación, corrige y la vuelve a enviar.

**Why this priority**: la revisión es el control de calidad del colegio sobre los talleres (F-09); en la v1 no
existía.

**Independent Test**: enviar una planificación, devolverla con observación, corregirla, reenviarla y aprobarla,
viendo los estados en la grilla.

**Acceptance Scenarios**:

1. **Given** planificaciones en distintos estados, **When** la administradora abre la grilla, **Then** ve cada
   taller por mes con su estado y los meses sin planificación vacíos.
2. **Given** una planificación enviada, **When** la aprueba, **Then** queda aprobada y nadie puede editarla.
3. **Given** una planificación enviada, **When** la devuelve sin escribir observación, **Then** se rechaza; **When**
   la devuelve con "Falta detallar los recursos", **Then** queda "con observaciones" y el docente ve el texto.
4. **Given** una planificación con observaciones, **When** el docente la corrige y la reenvía, **Then** vuelve a
   "enviada".
5. **Given** una planificación aprobada que necesita un cambio, **When** la administradora la devuelve con una
   observación, **Then** el docente puede volver a editarla.
6. **Given** un docente, **When** intenta aprobar o devolver, **Then** no puede.

---

### User Story 3 - Escribir la bitácora de la clase (Priority: P2)

Al pasar lista, el docente escribe en la misma pantalla un breve registro de lo que se hizo en la clase. La
administradora puede leerlo y corregirlo. Las listas de clases indican cuáles tienen bitácora.

**Why this priority**: completa el registro de cada clase; es secundario a la asistencia y a la planificación.

**Independent Test**: escribir la bitácora de una clase pasada, volver a abrirla, verla marcada en la lista y
comprobar que el texto no queda legible en la base de datos.

**Acceptance Scenarios**:

1. **Given** una clase de hoy o anterior, no suspendida, **When** el docente responsable escribe "Ensayo de la
   primera parte del repertorio" y guarda, **Then** la bitácora queda guardada y la lista de clases la marca.
2. **Given** una bitácora, **When** se edita, **Then** se guarda el nuevo texto y queda en la auditoría que cambió
   (sin el texto).
3. **Given** una clase futura, suspendida o de un año cerrado, **When** se intenta guardar la bitácora, **Then** se
   rechaza.
4. **Given** un texto que nombra con nombre y apellido a un estudiante del taller, **When** se guarda, **Then** se
   rechaza con la sugerencia de usar iniciales.
5. **Given** la base de datos, **When** se inspecciona, **Then** el texto de la bitácora no aparece en claro.
6. **Given** un taller ajeno, **When** un docente intenta escribir su bitácora, **Then** responde como si no
   existiera.

---

### Edge Cases

- Vaciar el texto de una bitácora existente: la borra.
- Un año que va de marzo a diciembre ofrece de marzo a diciembre; un año que empieza el 15 de marzo igual ofrece
  marzo.
- Eliminar un borrador no deja rastro salvo el evento de auditoría.
- Una planificación enviada no se puede eliminar; una aprobada tampoco (se devuelve primero).
- El control de nombres compara sin tildes ni mayúsculas ("martina soto" = "Martína Soto") y exige nombre y apellido
  juntos: un nombre suelto no se rechaza (evita falsos positivos como "Rosa" o "Luz").
- Un estudiante dado de baja del taller ya no cuenta para el control de nombres.
- Taller desactivado: sus planificaciones y bitácoras existentes se pueden leer; no se crean nuevas planificaciones.

## Requirements *(mandatory)*

### Functional Requirements

**Planificación**
- **FR-001**: El docente responsable de un taller y la administradora MUST poder crear la planificación de
  cualquier mes del año escolar del taller que aún no tenga una, con habilidades, recursos y actividades (cada uno
  hasta 2.000 caracteres).
- **FR-002**: Una planificación MUST estar en uno de cuatro estados: borrador, enviada, con observaciones o
  aprobada. Se edita solo en borrador o con observaciones; se elimina solo en borrador.
- **FR-003**: Enviar a revisión MUST exigir los tres campos completos y pasar la planificación a enviada.
- **FR-004**: Solo la administradora MUST poder aprobar una planificación enviada, o devolverla (enviada o aprobada)
  con una observación obligatoria de hasta 1.000 caracteres. El docente MUST ver la última observación.
- **FR-005**: La administradora MUST ver una grilla de talleres por mes del año en vista con el estado de cada
  planificación, y poder filtrar las enviadas.
- **FR-006**: Una planificación MUST ser única por taller y mes.

**Bitácora**
- **FR-007**: El docente responsable y la administradora MUST poder escribir y editar la bitácora (hasta 2.000
  caracteres) de una clase no suspendida, de hoy o anterior, de un año no cerrado. Vaciarla la borra.
- **FR-008**: El texto de la bitácora MUST guardarse cifrado.
- **FR-009**: Las listas de clases MUST indicar cuáles tienen bitácora.

**Privacidad de los textos**
- **FR-010**: Los formularios de planificación y bitácora MUST mostrar el aviso de no identificar a estudiantes por
  nombre ni registrar información de salud.
- **FR-011**: Al guardar una planificación o una bitácora, el texto MUST rechazarse si contiene el nombre y primer
  apellido de un estudiante con inscripción activa en el taller (sin distinguir tildes ni mayúsculas) o un RUT.

**Transversales**
- **FR-012**: Un docente no MUST ver ni modificar planificaciones o bitácoras de talleres ajenos (404 auditado).
- **FR-013**: Todo lo de un año cerrado MUST ser de solo lectura.
- **FR-014**: Todas las entidades nuevas MUST quedar aisladas por colegio y cubiertas por la matriz de aislamiento.
- **FR-015**: MUST quedar en la auditoría, sin el contenido de los textos: crear, editar, enviar, aprobar, devolver
  y eliminar planificaciones, y guardar o borrar bitácoras.

### Key Entities *(include if feature involves data)*

- **Planificación**: taller, mes, habilidades, recursos, actividades, estado, última observación, quién la revisó y
  cuándo.
- **Bitácora**: clase, texto cifrado y quién la escribió por última vez.
- Se reutilizan **Taller**, **Clase**, **Inscripción** y **Estudiante**.

## Success Criteria *(mandatory)*

### Measurable Outcomes

- **SC-001**: Un docente crea y envía la planificación de un mes en menos de 5 minutos.
- **SC-002**: La administradora identifica en una sola pantalla qué planificaciones del año esperan revisión.
- **SC-003**: El 100 % de los textos probados con el nombre y apellido de un inscrito, o con un RUT, se rechazan.
- **SC-004**: Ningún texto de bitácora aparece legible en la base de datos ni en la auditoría.
- **SC-005**: Ninguna planificación enviada o aprobada se puede editar sin pasar por la devolución (100 % de los
  intentos probados).

## Assumptions

- Una planificación por taller y mes; no hay planificación por clase.
- No hay avisos por correo de envíos o devoluciones (spec de notificaciones futura).
- El control de nombres es una ayuda, no una garantía: no detecta apodos, iniciales ni nombres sueltos; el aviso del
  formulario sigue siendo necesario.

## Fuera de alcance

- Informes y exportes de planificaciones y bitácoras (spec 006).
- Historial de versiones de una planificación (solo queda la auditoría de cada cambio).
- Adjuntar archivos a la planificación.
