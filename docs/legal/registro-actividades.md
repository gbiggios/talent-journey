# Registro de actividades de tratamiento

> Borrador de portafolio, sin revisión legal. Base: inventario del plan de seguridad §3.

| Actividad | Datos | Titulares | Finalidad | Base | Retención | Encargados y subencargados |
|---|---|---|---|---|---|---|
| Gestión de talleres | Nombre, apellidos, curso; RUT y correo opcionales (cifrados) | Estudiantes (NNA) | Inscribir y organizar talleres | Función educativa del colegio | Año + retención del colegio; luego anonimización | Talent Journey; hosting |
| Asistencia | Presente/ausente, motivo por categoría, nota cifrada | Estudiantes (NNA) | Registrar y reportar asistencia | Función educativa del colegio | Ídem; notas borradas al vencer | Ídem |
| Registro pedagógico | Planificaciones y bitácoras (texto cifrado) | Docentes (pueden mencionar NNA) | Planificar y registrar las clases | Relación laboral / función educativa | Borradas al vencer la retención | Ídem |
| Cuentas | Nombre, correo, hash de clave, MFA cifrado | Docentes y personal | Acceso seguro | Ejecución del contrato | Mientras exista la cuenta | Ídem; correo |
| Auditoría | Acción, actor, IP, recurso (UUID), sin datos de NNA | Usuarios | Seguridad y trazabilidad | Interés legítimo / deber de seguridad | Inmutable mientras exista el colegio | Talent Journey |
| Respaldos | Copia cifrada de la base | Todos los anteriores | Continuidad | Deber de seguridad | 30 días | Talent Journey; almacenamiento externo |

Transferencias internacionales: ninguna en el ensayo (servidor propio en Chile). En un piloto real, según el
proveedor de hosting elegido.
