# Research: Clases y asistencia

## R1. App nueva `clases`

- **Decision:** `talent/clases/` con `PeriodoSinClases`, `Clase` y `Asistencia`, todos con `ColegioModel`. Se suma
  `"clases"` a `APPS_DE_COLEGIO` para que el contrato de aislamiento la revise sola.
- **Rationale:** `catalogos` ya tiene cinco modelos y su propio ritmo (se prepara una vez al año); clases y
  asistencia cambian cada semana y crecerán con la bitácora (spec 005). Separarlas mantiene los servicios pequeños.
- **Alternatives considered:** todo en `catalogos` (archivo de modelos y servicios demasiado grandes).

## R2. Feriados como períodos sin clases del colegio

- **Decision:** `PeriodoSinClases(anio, desde, hasta, descripcion)`, administrado por cada colegio. Al crearlo, las
  clases programadas sin asistencia en esas fechas se suspenden con el motivo `feriado`. Quitarlo no reactiva nada.
- **Rationale:**
  - F-10 pide "considerar feriados";
  - los feriados chilenos cambian por ley (feriados nuevos, interferiados) y las vacaciones de invierno dependen de
    la región y del colegio;
  - un rango sirve igual para un feriado (desde = hasta) que para vacaciones.
- **Alternatives considered:**
  - librería `holidays`: otra dependencia en la cadena de suministro, sin vacaciones ni interferiados del colegio;
  - tabla de feriados nacionales mantenida por el operador: trabajo manual cada año y igual faltan las vacaciones.

## R3. Generar clases

- **Decision:** `generar(taller, desde, hasta)` recorre los días del rango; para cada bloque cuyo día coincide crea
  una `Clase(fecha, inicio, fin)` con la hora del bloque. Omite los días de períodos sin clases y las clases que ya
  existen. Restricción única `(taller, fecha, inicio)`, `bulk_create(ignore_conflicts=True)` y `select_for_update`
  sobre el taller. Devuelve `{creadas, existentes, sin_clases}`. La versión por año llama a la del taller para cada
  taller activo.
- **Rationale:**
  - idempotente (A-16: repetir el rango duplicaba);
  - la clase copia la hora del bloque: cambiar el horario después no reescribe la historia;
  - unas 2.400 filas al año para 30 talleres: `bulk_create` en una transacción es suficiente.
- **Alternatives considered:**
  - clases "virtuales" calculadas desde el horario: la asistencia necesita una fila a la que apuntar, y las
    suspensiones y clases extra rompen el cálculo;
  - generar automáticamente al activar el año: oculta el paso y no permite registrar antes los feriados.

## R4. Nómina vigente

- **Decision:** la nómina de una clase son las inscripciones del taller con `alta` (fecha local) ≤ fecha de la clase
  y sin baja o con `baja` (fecha local) > fecha de la clase, de estudiantes activos; **unidas** con los estudiantes
  que ya tienen asistencia en esa clase.
- **Rationale:**
  - resuelve A-03 (clase nueva sin filas) y A-40 (se contaba a quien se inscribió después);
  - la unión garantiza que nada registrado desaparece de la vista.
- **Límite conocido:** reinscribir a alguien reemplaza su fecha de alta (spec 003), así que en clases de su primer
  período que aún no tienen asistencia ya no aparece. Se acepta: el caso es raro y la asistencia ya registrada no se
  pierde.

## R5. Formulario de asistencia

- **Decision:** formulario propio, no un formset. Por estudiante de la nómina: `estado_<id>` (presente/ausente),
  `motivo_<id>` y `nota_<id>`. Por defecto, presente. El servicio:
  - bloquea la clase (`select_for_update`);
  - ignora identificadores fuera de la nómina;
  - hace upsert por `(clase, estudiante)`;
  - solo escribe las filas que cambian (presente, motivo o nota), y al marcar presente borra motivo y nota;
  - audita `asistencia_registrada` (primera vez) o `asistencia_modificada` con la cantidad y los UUID de los
    estudiantes que cambiaron.
- **Rationale:**
  - la nómina se calcula en el momento: un formset de modelo no encaja con filas que aún no existen;
  - escribir solo lo que cambia evita lo de la v1 (A-07: guardar borraba las justificaciones).
- **Alternatives considered:** `modelformset_factory` (exige crear las filas antes de mostrar la lista).

## R6. Motivo e inasistencia

- **Decision:** `motivo` con categorías `sin_informar`, `salud`, `familiar` y `otro` (vacío si está presente);
  `nota` con `CampoCifrado`, máximo 200 caracteres, con el aviso del plan §3 junto al campo.
- **Rationale:** el motivo puede rozar datos de salud (plan §3): la categoría permite reportes sin texto libre, y la
  nota cifrada protege lo que alguien escriba de todos modos.

## R7. Porcentaje

- **Decision:** se calcula en la base con `Count(filter=...)` sobre `Asistencia` de clases no suspendidas, agrupado
  por estudiante (y en total para el taller). Clases pendientes = pasadas, no suspendidas y sin ninguna asistencia.
  Sin asistencias: "—".
- **Rationale:** como solo hay filas para quienes estaban en la nómina y las clases suspendidas o futuras no admiten
  asistencia, el cálculo sobre filas existentes cumple A-40 sin reglas extra.

## R8. Permisos de la asistencia

- **Decision:** una sola vista de asistencia para ambos roles: la administradora del colegio o el docente
  responsable del taller. Cualquier otra persona del colegio recibe 404 y un evento `acceso_rol_denegado` (igual que
  "Mis talleres" en la spec 003). El resto de la gestión de clases exige `admin_colegio`.
- **Rationale:** FR-010 y FR-013 con un solo lugar donde se decide.

## R9. Choques de clases con fecha

- **Decision:** al crear o editar una clase individual se buscan clases no suspendidas del mismo día que se
  superponen (`inicio < otro_fin` y `otro_inicio < fin`) en talleres con la misma sala o el mismo docente. El mensaje
  nombra el taller. Las clases generadas no se revisan: vienen de bloques ya validados (spec 003).
- **Rationale:** la misma regla de la spec 003, aplicada a una fecha concreta.

## R10. Una clase con asistencia ya ocurrió

- **Decision:** si una clase tiene al menos una asistencia, no se puede suspender, cambiar de fecha u hora ni
  eliminar.
- **Rationale:** evita estados contradictorios (asistencia en una clase suspendida o futura) y que se pierda
  historia. Si la asistencia se registró en la clase equivocada, se corrige marcando a todos de nuevo en la clase
  correcta; el caso se documenta.

## R11. "Hoy"

- **Decision:** `timezone.localdate()` con `TIME_ZONE = "America/Santiago"`.
- **Rationale:** la fecha del colegio, no la del servidor en UTC (a las 21:00 en Chile ya es mañana en UTC).
