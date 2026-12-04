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
- **Bitácora**: comentario del docente sobre lo que pasó en una clase (`Clase.comentario_bitacora`).
- **Planificación** (`Planificacion`): plan mensual de un taller (habilidades, recursos, actividades, estado).
  Los meses del año escolar van de marzo a diciembre.
- **Estado de planificación**: hoy `No realizado`, `En desarrollo`, `Planificado` (ver A-06: hay inconsistencia).
- **Informe general**: % de asistencia por taller y mes del año escolar.
- **Historial de asistencia**: grilla estudiantes × clases de un taller, editable por el admin.
- **RUT**: identificador nacional chileno (`12345678-9`); el dígito verificador puede ser `K`.
