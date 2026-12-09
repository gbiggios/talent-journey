# Feature Specification: Reportes y exportes

**Feature Branch**: `v2-django`

**Created**: 2026-12-09

**Status**: Draft

**Input**: User description: "Spec 006 del roadmap v2: informe de asistencia por taller, mes y período; asistencia de cada estudiante en todos sus talleres; alertas de baja asistencia; exportes a Excel y CSV seguros (sin inyección de fórmulas) y auditados."

## Contexto

Con las clases y la asistencia (spec 004) ya hay datos; falta **mirarlos juntos y sacarlos del sistema**. La
administradora necesita saber cómo va cada taller en un mes o en un período, qué estudiantes están faltando mucho y
entregar esos números a la dirección o al apoderado. El docente necesita lo mismo para sus talleres.

Un exporte saca datos de niños, niñas y adolescentes (NNA) fuera del sistema, así que rige el
[plan de seguridad](../../memoria/plan-seguridad.md) §6 y §8:
- **inyección de fórmulas neutralizada**: un nombre como `=HYPERLINK(...)` no se ejecuta al abrir el archivo;
- **cada exporte queda en la auditoría** y solo lo hacen roles autorizados;
- **minimización**: el exporte lleva lo indispensable (nombre, curso y conteos), nunca RUT, correo, notas de
  inasistencia ni bitácoras.

Resuelve de la auditoría v1:
- A-47: exportes que fallaban con nombres de taller con `:` o `/`, hojas de más de 31 caracteres y
  `Content-Disposition` sin codificar;
- F-01: asistencia de cada estudiante en todos sus talleres, alertas de baja asistencia y "justificado" explícito;
- F-02: reportes por año y rango de fechas, y exporte del resumen de asistencia.

**Decisión de alcance:** una ausencia es **justificada** si tiene un motivo informado (salud, familiar u otro) y
**sin justificar** si el motivo es "sin informar". No se agrega un campo nuevo: el motivo ya existe desde la spec 004.

## User Scenarios & Testing *(mandatory)*

### User Story 1 - Informe de asistencia por período (Priority: P1)

La administradora abre "Reportes", elige el año y un período (un mes o un rango de fechas) y ve cada taller con sus
clases realizadas, las pendientes de registrar, las suspendidas, el porcentaje de asistencia y cuántos estudiantes
están bajo el umbral. Abre un taller y ve a cada estudiante con sus presentes, ausencias justificadas, ausencias
sin justificar y su porcentaje. El docente ve lo mismo, solo de sus talleres.

**Why this priority**: es la pregunta que la dirección hace cada mes; en la v1 solo había un total sin período
(F-02) que además contaba clases futuras y suspendidas (A-40).

**Independent Test**: con clases en abril y en mayo, pedir el informe de abril y comprobar que solo cuentan las de
abril; abrir el taller y ver los conteos por estudiante.

**Acceptance Scenarios**:

1. **Given** clases con asistencia en abril y mayo, **When** la administradora pide el informe de abril, **Then**
   cada taller muestra solo las clases de abril y su porcentaje.
2. **Given** el informe de un taller, **When** un estudiante faltó una vez con motivo "salud" y otra "sin
   informar", **Then** aparece con 1 ausencia justificada y 1 sin justificar.
3. **Given** un rango de fechas cuyo término es anterior al inicio, o fuera del año escolar, **When** se pide el
   informe, **Then** se rechaza con un mensaje y se muestra el período por defecto.
4. **Given** un docente, **When** abre "Reportes", **Then** solo ve sus talleres; **When** pide el informe de un
   taller ajeno, **Then** responde como si no existiera.
5. **Given** un estudiante dado de baja del taller, **When** se ve el informe, **Then** sus clases siguen contando y
   aparece marcado como "baja".

---

### User Story 2 - Asistencia de un estudiante en todos sus talleres (Priority: P1)

La administradora abre la ficha de un estudiante y ve, para cada taller en que estuvo inscrito, sus presentes, sus
ausencias (justificadas y sin justificar) y su porcentaje, además del porcentaje total del año.

**Why this priority**: es la pregunta de un apoderado o del profesor jefe ("¿cómo va en los talleres?"); en la v1
había que revisar taller por taller (F-01).

**Independent Test**: un estudiante en dos talleres con 3 de 4 y 1 de 2 presentes ve 75 %, 50 % y un total de 67 %.

**Acceptance Scenarios**:

1. **Given** un estudiante en dos talleres, **When** la administradora abre su ficha, **Then** ve cada taller con su
   porcentaje y el total del año.
2. **Given** un estudiante sin asistencia registrada, **When** se abre su ficha, **Then** el porcentaje se muestra
   como "—" y no como 0 %.
3. **Given** un estudiante bajo el umbral en un taller, **When** se abre su ficha, **Then** ese taller aparece
   marcado.

---

### User Story 3 - Alertas de baja asistencia (Priority: P2)

La administradora (o el docente, para sus talleres) abre "Alertas" y ve los estudiantes cuyo porcentaje en un
taller está bajo el umbral (75 % por defecto), ordenados del más bajo al más alto, para avisar a tiempo.

**Why this priority**: convierte el informe en acción; depende de US1.

**Independent Test**: un estudiante con 2 de 4 presentes aparece en las alertas con umbral 75 %; otro con 1 de 1 no
aparece (muy pocas clases para concluir).

**Acceptance Scenarios**:

1. **Given** un estudiante con 50 % en un taller y al menos 3 clases registradas, **When** se abren las alertas,
   **Then** aparece con su taller, su porcentaje y sus ausencias sin justificar.
2. **Given** un estudiante con menos de 3 clases registradas, **When** se abren las alertas, **Then** no aparece.
3. **Given** un umbral de 60 %, **When** se cambia en la pantalla, **Then** solo aparecen los que están bajo 60 %.
4. **Given** un estudiante dado de baja del taller o desactivado, **When** se abren las alertas, **Then** no
   aparece.
5. **Given** un docente, **When** abre las alertas, **Then** solo ve estudiantes de sus talleres.

---

### User Story 4 - Exportar a Excel o CSV (Priority: P1)

Desde el informe general, el de un taller o las alertas, la administradora o el docente descarga el mismo contenido
en Excel o en CSV para entregarlo o seguir trabajando.

**Why this priority**: la dirección y los apoderados piden los números en un archivo (F-02); los exportes de la v1
fallaban (A-47).

**Independent Test**: exportar el informe de un taller llamado "Arte: 5°/6°" con un estudiante llamado
"=HYPERLINK(...)", abrir el archivo y comprobar que la hoja existe, que la celda es texto y que queda el evento de
auditoría.

**Acceptance Scenarios**:

1. **Given** el informe general, **When** se exporta a Excel, **Then** el archivo trae una hoja de resumen, una hoja
   por taller y una hoja con el colegio, el período y la fecha de generación.
2. **Given** un taller con `:`, `/`, `?` o más de 31 caracteres en su nombre, o dos talleres que quedarían con la
   misma hoja, **When** se exporta, **Then** el archivo se genera con nombres de hoja válidos y distintos.
3. **Given** un nombre de estudiante, de taller o de docente que empieza con `=`, `+`, `-` o `@`, **When** se
   exporta a Excel o CSV, **Then** la celda queda como texto y no como fórmula.
4. **Given** cualquier exporte, **When** se descarga, **Then** queda un evento con quién, qué informe, el formato, el
   período y la cantidad de filas, sin nombres de estudiantes.
5. **Given** un exporte, **When** se inspecciona, **Then** no trae RUT, correo, notas de inasistencia ni bitácoras.
6. **Given** un docente, **When** intenta exportar un taller ajeno, **Then** responde como si no existiera.
7. **Given** el CSV, **When** se abre en Excel configurado en español, **Then** las columnas y las tildes se ven bien.

---

### Edge Cases

- Un período sin ninguna clase registrada: el informe muestra "—" en los porcentajes y el exporte sale con las
  filas en cero, no falla.
- Un nombre con caracteres de control (por ejemplo un tabulador vertical pegado desde otro programa): el exporte no
  falla; el carácter se omite.
- Un año sin talleres: el informe lo dice y el exporte sale solo con encabezados.
- Las clases suspendidas y las futuras nunca cuentan para el porcentaje (A-40).
- Un formato pedido que no existe (`?formato=pdf`): se rechaza con 400, sin evento de exporte.
- Un umbral fuera de 1–100 o no numérico: se usa el de defecto.
- El nombre del archivo no lleva nombres de estudiantes; lleva el informe, el taller (si aplica) y el período.

## Requirements *(mandatory)*

### Functional Requirements

**Informes**
- **FR-001**: La administradora MUST poder ver, para el año en vista y un período (mes o rango de fechas dentro del
  año), cada taller con clases con asistencia, clases pendientes de registrar, clases suspendidas, porcentaje de
  asistencia y cantidad de estudiantes bajo el umbral.
- **FR-002**: MUST poder ver el informe de un taller en un período: cada estudiante con presentes, ausencias
  justificadas, ausencias sin justificar, clases registradas y porcentaje, marcando las bajas y quienes están bajo
  el umbral.
- **FR-003**: El porcentaje MUST calcularse solo sobre asistencias registradas en clases no suspendidas del período;
  sin registros se muestra "—".
- **FR-004**: Una ausencia MUST contarse como justificada si tiene motivo informado y como sin justificar si su
  motivo es "sin informar".
- **FR-005**: La ficha del estudiante MUST mostrar su asistencia en cada taller y el total por año.
- **FR-006**: El docente MUST ver los informes, las alertas y los exportes solo de los talleres de los que es
  responsable; un taller ajeno responde 404 auditado.

**Alertas**
- **FR-007**: MUST listarse los estudiantes con inscripción activa cuyo porcentaje en un taller esté bajo el umbral
  (75 % por defecto, ajustable entre 1 y 100) y que tengan al menos 3 clases registradas, del más bajo al más alto.

**Exportes**
- **FR-008**: El informe general, el de un taller y las alertas MUST poder descargarse en Excel (`.xlsx`) y en CSV.
- **FR-009**: Todo texto exportado que empiece con `=`, `+`, `-`, `@`, tabulador o retorno de carro MUST llevar un
  apóstrofo delante; los números se exportan como números.
- **FR-010**: Los nombres de hoja MUST ser válidos para Excel (sin `[ ] : * ? / \`, hasta 31 caracteres, no vacíos,
  sin repetirse sin distinguir mayúsculas) y el nombre del archivo MUST ir codificado en la cabecera de descarga.
- **FR-011**: Los exportes MUST contener solo nombre, apellidos, curso, taller, docente y conteos: nunca RUT,
  correo, notas de inasistencia ni bitácoras.
- **FR-012**: Cada exporte MUST quedar en la auditoría con el informe, el formato, el período y la cantidad de filas,
  sin datos personales.
- **FR-013**: Las descargas MUST pedir al navegador que no las guarde en caché.

**Transversales**
- **FR-014**: Todo informe y exporte MUST considerar solo datos del colegio activo; las rutas nuevas con
  identificador MUST quedar en la matriz de aislamiento.

### Key Entities *(include if feature involves data)*

Sin entidades nuevas. Se leen **Taller**, **Clase**, **Asistencia**, **Inscripción** y **Estudiante**; se agrega una
acción de auditoría para los exportes.

## Success Criteria *(mandatory)*

### Measurable Outcomes

- **SC-001**: La administradora obtiene el porcentaje de asistencia de todos los talleres en un mes en menos de 30
  segundos y sin cálculos a mano.
- **SC-002**: El 100 % de los textos de prueba que empiezan con `=`, `+`, `-` o `@` quedan como texto en Excel y CSV.
- **SC-003**: El 100 % de los nombres de taller probados con caracteres inválidos o largos generan un Excel válido.
- **SC-004**: El 100 % de los exportes quedan en la auditoría.
- **SC-005**: Ningún exporte contiene RUT, correo, notas ni bitácoras (verificado en las pruebas).

## Assumptions

- El umbral y el mínimo de clases son los mismos para todo el colegio y se ajustan en la pantalla; un umbral
  configurable por colegio llega con la configuración de la plataforma (spec 009).
- Los exportes se generan al momento y no se guardan en el servidor.
- Las alertas se ven en pantalla; no se envían por correo (spec de notificaciones futura).

## Fuera de alcance

- Exportar los textos de planificaciones y bitácoras: quedan dentro del sistema; el exporte completo de los datos
  del colegio es de la spec 008.
- Gráficos.
- Informes en PDF.
- Alertas automáticas por correo a apoderados o profesores jefe.
