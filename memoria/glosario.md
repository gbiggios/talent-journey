# Glosario

- **ACLE**: Actividades Curriculares de Libre Elección. Talleres extraprogramáticos del colegio (música, deporte,
  ciencias…).
- **Taller** (`Taller`): una actividad ACLE con nombre, horario fijo semanal, sala, docente y objetivo general.
- **Sala** (`Sala`): espacio físico donde se dicta un taller.
- **Docente** (`DOCENTE`): quien dicta el taller (monitor). Tiene un `User` asociado para entrar; su usuario es el RUT.
- **Perfil** (`User`): cuenta de acceso. `is_admin` = administrador; `id_docente` = cuenta de un docente.
- **Inscripción / asignación** (`EstudianteTaller`): un estudiante inscrito en un taller.
- **Clase** (`Clase`): una sesión concreta de un taller en una fecha. Puede estar **suspendida**.
- **Asistencia** (`AsistenciaEstudiante`): presente/ausente de un estudiante en una clase, con **justificación**
  opcional cuando falta.
- **Bitácora**: registro del docente sobre lo que pasó en una clase. En la v2 es `Bitacora` (una por clase, texto
  cifrado, spec 005); en la v1 era `Clase.comentario_bitacora`.
- **Planificación** (`Planificacion`): plan mensual de un taller (habilidades, recursos, actividades), una por
  taller y mes del año escolar.
- **Estado de planificación** (v2): el de su revisión: borrador, enviada, con observaciones o aprobada (D37). La v1
  usaba `No realizado`, `En desarrollo` y `Planificado`, con dos vocabularios distintos (A-06).
- **Control de nombres**: rechazo de un texto libre que contiene el nombre y primer apellido de un inscrito del
  taller, o un RUT (D38).
- **Carga masiva** (v2): alta o actualización de estudiantes desde una planilla `.xlsx`, en dos pasos (revisar y
  confirmar), con plantilla servida por la app (D47, D48).
- **RLS (Row Level Security)**: políticas de PostgreSQL que limitan las filas visibles al colegio fijado en la
  conexión (`app.colegio_id`); segunda capa de aislamiento (D65).
- **Modo plataforma**: `plataforma()`, la excepción explícita y acotada a RLS para los módulos que deben ver entre
  colegios (auditar un acceso ajeno, invitaciones, panel de plataforma).
- **Ensayo del piloto**: despliegue completo en el CT 117 del mini PC, accesible solo por Tailscale (D64).
- **Contrato de encargo**: contrato entre el colegio (responsable) y Talent Journey (encargado); el colegio acepta
  la versión vigente en la app antes de usarla (D58). Hoy es un borrador pendiente de revisión legal.
- **Modo soporte**: acceso temporal (≤ 60 min) y de solo lectura del operador a un colegio, con motivo, auditado
  por página y visible para el colegio en "Actividad" (D59).
- **Límites del plan**: máximo de estudiantes activos y de talleres activos por año de cada colegio (D60).
- **Umbral de alerta**: % de asistencia bajo el cual un estudiante aparece en alertas; por colegio, 75 por
  defecto (D62).
- **Bloqueo** (Ley 21.719): suspensión temporal del tratamiento de los datos de un estudiante mientras se resuelve
  una solicitud; sale de la nómina, inscripciones, cargas, reportes y vistas del docente (D53).
- **Anonimización**: supresión irreversible de la identidad de un estudiante; quedan solo conteos sin identidad
  (D52). Es como la v2 atiende el derecho de supresión y la retención.
- **Retención**: años que se guardan los datos de un año escolar cerrado (2 por defecto, 1 a 10 por colegio, D54).
- **Exporte completo**: ZIP con todos los datos del colegio, con contraseña; es la devolución al terminar el
  contrato (D55).
- **Importación v1**: traspaso de una base SQLite de la v1 a un colegio y año de la v2 con el comando
  `importar_v1`, en prueba salvo `--aplicar` (D50, D51).
- **Informe general**: % de asistencia por taller y mes del año escolar. En la v2 (spec 006) es el informe por
  período: cada taller del año con sus clases con asistencia, pendientes, suspendidas, % y estudiantes en alerta.
- **Ausencia justificada / sin justificar** (v2): una ausencia con motivo informado (salud, familiar u otro) es
  justificada; con motivo "sin informar", sin justificar (D41).
- **Alerta de baja asistencia**: inscrito activo con al menos 3 clases registradas y % bajo el umbral (75 % por
  defecto) en un taller (D42).
- **Inyección de fórmulas** (CSV/Excel injection): texto que empieza con `= + - @` y que Excel ejecuta como
  fórmula al abrir el archivo. Los exportes le anteponen un apóstrofo (D43).
- **Historial de asistencia**: grilla estudiantes × clases de un taller, editable por el admin.
- **RUT**: identificador nacional chileno (`12345678-9`); el dígito verificador puede ser `K`.

## v2 (SaaS)

- **Colegio** (`Colegio`): cliente de la plataforma; dueño de todos sus datos. Tiene plan, límites y estado.
- **Aislamiento**: garantía de que un colegio no ve ni modifica datos de otro (`ColegioModel`, `ColegioManager`, RLS).
- **Membresía**: relación usuario–colegio con un rol (administrador de colegio o docente).
- **Superadmin**: operador de la plataforma; no ve datos de colegios salvo en *modo soporte* temporal y auditado.
- **Año escolar** (`AnioEscolar`): periodo marzo–diciembre al que pertenecen inscripciones, clases y planificaciones.
- **Responsable / encargado** (Ley 21.719): el colegio decide sobre los datos (responsable); Talent Journey los trata
  por su cuenta (encargado).
- **NNA**: niños, niñas y adolescentes; sus datos tienen régimen especial (art. 16 quáter).
- **Índice ciego**: HMAC de un dato cifrado (p. ej. RUT) que permite buscarlo y exigir unicidad sin descifrarlo.
