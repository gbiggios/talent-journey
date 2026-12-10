# Feature Specification: Carga masiva e importación desde la v1

**Feature Branch**: `v2-django`

**Created**: 2026-12-09

**Status**: Draft

**Input**: User description: "Spec 007 del roadmap v2: carga masiva de estudiantes desde Excel, tolerante a errores, con plantilla servida por la app, revisión previa y resumen de cargados y omitidos; importador de una base de datos de la v1 a un colegio."

## Contexto

Un colegio nuevo parte con cientos de estudiantes que hoy están en una planilla. Escribirlos uno por uno no es
viable, y la carga de la v1 era todo o nada: un RUT repetido daba error 500 y no cargaba ninguna fila (A-13); la
plantilla era un enlace a un Drive personal (F-04). Además, el colegio que usó la v1 tiene su historial (talleres,
clases, asistencia, planificaciones) en una base SQLite que hay que traer a la v2.

Subir un archivo y traer datos de otro sistema son entradas no confiables con datos de niños, niñas y adolescentes
(NNA), así que rige el [plan de seguridad](../../memoria/plan-seguridad.md) §6 y §8:
- solo `.xlsx` (sin macros), de hasta 2 MB, procesado **en memoria** y **nunca guardado**;
- validación fila por fila;
- cada importación queda en la auditoría, sin datos personales.

Resuelve de la auditoría v1:
- A-13: la carga ya no es todo o nada, no da 500 con RUT repetidos, columnas mal nombradas ni archivos corruptos,
  no deja el archivo en el servidor y normaliza el RUT;
- F-04: plantilla servida por la app, validación previa, resumen "N cargados / M omitidos", actualización de
  existentes y validación del RUT.

**Decisiones de alcance:**
- La carga es en **dos pasos**: primero se revisa el archivo y se ve qué pasará con cada fila; después se confirma.
  Entre un paso y otro el servidor no guarda nada.
- La importación de la v1 la hace el **operador de la plataforma** con un comando, no la administradora desde la
  web: lee un archivo de base de datos completo y crea cuentas de docentes.

## User Scenarios & Testing *(mandatory)*

### User Story 1 - Cargar estudiantes desde Excel (Priority: P1)

La administradora descarga la plantilla, pega su lista de estudiantes y la sube. La app le muestra cuántos se van a
crear, cuántos se actualizan, cuántos quedan igual y cuáles tienen errores (con la fila y el motivo). Confirma y ve
el resumen.

**Why this priority**: es lo primero que hace un colegio nuevo (definición del proyecto, objetivo 6); sin esto, el
alta de estudiantes no escala.

**Independent Test**: subir una planilla con 3 filas buenas, una con RUT inválido y una sin curso; ver 3 por crear y
2 con error; confirmar y ver los 3 estudiantes en la lista.

**Acceptance Scenarios**:

1. **Given** la plantilla con 3 estudiantes válidos, **When** la administradora la sube, **Then** ve "3 por crear"
   y, al confirmar, los 3 quedan creados y un resumen lo dice.
2. **Given** una fila con RUT de dígito verificador incorrecto y otra sin curso, **When** se revisa, **Then** esas
   filas aparecen con su número y motivo, y las demás se pueden cargar igual.
3. **Given** un estudiante ya registrado con RUT 12.345.678-5, **When** la planilla trae ese RUT con otro curso,
   **Then** aparece como "se actualiza" y, al confirmar, cambia su curso sin duplicarlo.
4. **Given** una fila sin RUT con el mismo nombre y apellidos que un estudiante existente, **When** se revisa,
   **Then** se omite con el motivo "ya existe; agrega el RUT para actualizarlo".
5. **Given** una planilla con columnas "nombre", "apellido_paterno", "apellido_materno", "curso" y "rut_estudiante"
   (la de la v1), **When** se sube, **Then** se reconoce sin cambiar nada.
6. **Given** una planilla sin la columna de curso, **When** se sube, **Then** se rechaza diciendo qué columnas
   faltan y no se procesa ninguna fila.
7. **Given** un archivo `.xls`, `.xlsm`, un `.xlsx` corrupto, uno de más de 2 MB o con más de 2.000 filas, **When**
   se sube, **Then** se rechaza con un mensaje claro y sin error del servidor.
8. **Given** la revisión de una planilla, **When** la administradora cancela o no confirma, **Then** no queda nada
   guardado de ese archivo en el servidor.

---

### User Story 2 - Plantilla oficial (Priority: P1)

Desde la pantalla de carga, la administradora descarga una plantilla Excel con las columnas correctas y una hoja de
instrucciones.

**Why this priority**: sin plantilla cada colegio inventa columnas; la de la v1 estaba en un Drive personal (F-04).

**Independent Test**: descargar la plantilla, llenarla y subirla sin tocar los encabezados.

**Acceptance Scenarios**:

1. **Given** la pantalla de carga, **When** se descarga la plantilla, **Then** trae las columnas Nombres, Apellidos,
   Curso, RUT y Correo institucional, y una hoja con instrucciones; no trae datos de ejemplo de personas.

---

### User Story 3 - Importar la base de la v1 (Priority: P2)

El operador de la plataforma recibe la base SQLite de un colegio que usaba la v1 y la importa a ese colegio en un año
escolar: salas, docentes, talleres con su horario, estudiantes, inscripciones, clases, asistencia, bitácoras y
planificaciones. Primero la prueba sin guardar y ve el resumen; después la aplica.

**Why this priority**: es para un colegio (el de la v1); el resto parte desde Excel.

**Independent Test**: importar la base generada por la v1 en un colegio vacío y comprobar que el informe de
asistencia del año muestra los mismos totales que la v1.

**Acceptance Scenarios**:

1. **Given** una base de la v1 y un colegio sin ese año, **When** el operador la prueba sin aplicar, **Then** ve el
   resumen de lo que se crearía y la base queda igual.
2. **Given** la misma base, **When** la aplica, **Then** se crean las salas, los docentes (con cuenta sin clave y
   membresía de docente), los talleres con sus bloques, los estudiantes, las inscripciones, las clases, la
   asistencia, las bitácoras (cifradas) y las planificaciones.
3. **Given** un estudiante de la v1 con RUT de dígito verificador incorrecto, **When** se importa, **Then** queda sin
   RUT y el resumen lo cuenta.
4. **Given** un estudiante cuyo RUT ya existe en el colegio, **When** se importa, **Then** se reutiliza en vez de
   duplicarlo.
5. **Given** una ausencia de la v1 con la justificación "Certificado médico", **When** se importa, **Then** queda
   con motivo "salud" y el texto original en la nota cifrada.
6. **Given** un año que ya tiene talleres en el colegio, **When** se intenta importar en él, **Then** se rechaza
   sin cambios.
7. **Given** un archivo que no es una base de la v1, **When** se intenta importar, **Then** se rechaza con un
   mensaje claro.

---

### Edge Cases

- Filas vacías dentro de la planilla: se ignoran sin contarlas como error.
- RUT con puntos, espacios o `k` minúscula: se normaliza.
- RUT escrito como número (sin guion ni dígito verificador): error de formato en esa fila.
- El mismo RUT dos veces en la planilla: la segunda fila es error.
- Celdas con fórmulas: se usa el valor calculado; si no lo hay, la celda se trata como vacía.
- Un estudiante inactivo que vuelve a aparecer en la planilla (por RUT): se reactiva.
- La confirmación llega después de 30 minutos, desde otra cuenta o de otro colegio: se rechaza y hay que volver a
  subir el archivo.
- Entre la revisión y la confirmación otra persona registra el mismo RUT: al confirmar se revalida y esa fila
  actualiza al estudiante recién registrado en vez de duplicarlo.
- Importación v1: horario que no se entiende ("A convenir") → taller sin bloque y clases con horario por defecto,
  informado; dos clases el mismo día → se importa una; nombre de taller repetido → se le agrega " (2)"; mes de
  planificación que no se entiende → se omite, informado.

## Requirements *(mandatory)*

### Functional Requirements

**Carga desde Excel**
- **FR-001**: La administradora MUST poder descargar una plantilla `.xlsx` con las columnas de la carga y una hoja
  de instrucciones, sin datos de personas.
- **FR-002**: MUST aceptar solo `.xlsx` sin macros, de hasta 2 MB y 2.000 filas de datos, y rechazar cualquier otro
  archivo con un mensaje, sin error del servidor.
- **FR-003**: MUST reconocer las columnas por su nombre sin distinguir mayúsculas, tildes, espacios ni guiones bajos,
  incluidas las de la planilla de la v1 (apellido paterno y materno por separado). Si falta una obligatoria
  (nombres, apellidos, curso), MUST rechazar el archivo diciendo cuál.
- **FR-004**: MUST validar cada fila (obligatorios, largos, RUT con dígito verificador, correo) y mostrar, antes de
  guardar, qué pasará con cada una: se crea, se actualiza, sin cambios u omitida con su motivo.
- **FR-005**: Un estudiante existente MUST reconocerse por su RUT; si la fila no trae RUT y ya existe uno con el mismo
  nombre y apellidos, la fila MUST omitirse para no duplicarlo.
- **FR-006**: Al confirmar, MUST guardarse las filas válidas aunque otras tengan errores, y mostrar el resumen de
  creados, actualizados, sin cambios y omitidos.
- **FR-007**: El archivo MUST procesarse en memoria y no guardarse en el servidor, ni siquiera entre la revisión y la
  confirmación; la confirmación MUST valer solo para el mismo usuario y colegio, por 30 minutos.
- **FR-008**: Cada carga confirmada MUST quedar en la auditoría con los conteos y los identificadores de los
  estudiantes creados y actualizados, sin nombres ni RUT.

**Importación de la v1**
- **FR-009**: El operador MUST poder importar una base SQLite de la v1 a un colegio y año escolar con un comando,
  probándola primero sin guardar.
- **FR-010**: MUST crear o reutilizar salas, docentes, talleres con bloques, estudiantes, inscripciones, clases,
  asistencia, bitácoras y planificaciones, y mostrar un resumen con conteos y advertencias.
- **FR-011**: MUST rechazar un año que ya tenga talleres en el colegio, y un archivo que no tenga el esquema de la
  v1.
- **FR-012**: Los datos MUST llegar con las protecciones de la v2: RUT validado y cifrado (inválido → sin RUT),
  correos validados, notas y bitácoras cifradas, motivos de inasistencia por categoría. El RUT y el teléfono de los
  docentes y las claves de la v1 MUST no importarse.
- **FR-013**: La importación MUST quedar en la auditoría del colegio con sus conteos.

**Transversales**
- **FR-014**: Todo lo cargado MUST quedar en el colegio activo (Excel) o en el indicado (v1), sin tocar otros
  colegios.

### Key Entities *(include if feature involves data)*

Sin entidades nuevas: se crean **Estudiante** (Excel) y, desde la v1, **Sala**, **Usuario** y **Membresía** de
docentes, **Año escolar**, **Taller**, **Bloque de horario**, **Inscripción**, **Clase**, **Asistencia**,
**Bitácora** y **Planificación**. Dos acciones nuevas de auditoría.

## Success Criteria *(mandatory)*

### Measurable Outcomes

- **SC-001**: Una administradora carga 500 estudiantes desde la plantilla en menos de 5 minutos.
- **SC-002**: El 100 % de los archivos inválidos probados (formato, tamaño, filas, columnas, corrupto) se rechazan
  con un mensaje y sin error del servidor.
- **SC-003**: Una fila con error nunca impide cargar las demás (100 % de los casos probados).
- **SC-004**: Ningún archivo subido queda en el disco del servidor.
- **SC-005**: La importación de la base de la v1 reproduce los conteos de estudiantes, inscripciones, clases y
  asistencias de origen, salvo los descartes que el resumen informa.

## Assumptions

- La planilla tiene los encabezados en la primera fila con datos.
- Se importa una base de la v1 por colegio y año; el colegio ya existe (su alta es de la spec 009).
- Los docentes importados entran usando "Olvidé mi contraseña" con el correo que tenían en la v1.

## Fuera de alcance

- Cargar inscripciones, talleres o docentes desde Excel.
- Subir la base de la v1 desde la web.
- Deshacer una carga (los estudiantes se editan o desactivan uno por uno).
