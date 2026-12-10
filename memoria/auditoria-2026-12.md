# Auditoría 2026-12

Auditoría completa del 2026-12-04: panel admin, panel docente, modelo de datos y temas transversales. Cada
hallazgo se **reprodujo** con `app.test_client()` y CSRF real contra una BD desechable creada con `seed.py --reset`
(salvo los marcados *sin verificar*). Los críticos se comprobaron además leyendo el código.

Cada spec del [roadmap](roadmap.md) indica qué `A-xx` / `F-xx` cierra. Al cerrar uno, marcarlo con ✅ y la spec.

> **Desde D12 (reescritura en Django) esta auditoría es de la v1 congelada.** Ya no se corrige la v1: cada hallazgo
> se usa como **requisito de diseño** de la v2 (el roadmap v2 indica en qué spec se resuelve). Lo marcado aquí con ✅
> significa "resuelto en la v2 y cubierto por una prueba".

## Rotos: flujos que no se pueden completar desde la UI

- ✅ *(v2, spec 004)* **A-01 · Crear clases es imposible.** Los botones de `admin/clases.html:11-12` abren `#crearClaseModal` y
  `#crearMultipleClasesModal`, que no existen. Además `gestion_clases.py:41` guarda `fecha` como string → 500 en
  SQLite ("SQLite Date type only accepts Python date objects").
- ✅ *(v2, spec 003)* **A-02 · Crear taller siempre da 500.** `Taller.objetivo_general` es NOT NULL y ni el modal ni
  `gestion_talleres.py:30` lo envían.
- ✅ *(v2, spec 004)* **A-03 · El docente no puede pasar lista en una clase nueva.** `user/docente_clases.py:19` solo lista y actualiza
  filas `AsistenciaEstudiante` existentes; una clase creada por el admin no tiene ninguna (0 casillas). Un alumno
  inscrito después tampoco aparece en clases ya creadas. Fix: armar la lista desde `EstudianteTaller` y hacer upsert
  por (clase, estudiante), como `take_attendance` del admin.
- ✅ *(v2, spec 005)* **A-04 · El docente no puede editar planificaciones.** `user/gestionar_planificaciones_docente.html:36` usa
  `planificacion.id` (no existe; es `id_planificacion`) → `data-id=""` → 404.
- ✅ *(v2, spec 005)* **A-05 · El admin no puede editar planificaciones.** `gestionar_planificaciones.py:118` lee `taller_id` y `mes`
  del form, pero el modal no los envía → 400.
- ✅ *(v2, spec 005)* **A-06 · Dos vocabularios de estado.** Plantillas: "Planificada"; `PlanificacionForm` y BD: "Planificado". Al editar,
  el select queda sin opción, `estado` llega vacío → IntegrityError → 500. Crear guarda "Planificada".
- ✅ *(v2, spec 004)* **A-07 · Guardar el Historial de Asistencia borra todas las justificaciones** (la plantilla no tiene esos campos)
  y crea registros "ausente" en clases futuras y suspendidas (`historial_asistencia.py:43,51`).
- **A-08 · Eliminar docente da 500** (`gestion_docentes.py:113`, endpoint sin prefijo `admin.`) después de borrar;
  su `User` queda vivo con `id_docente=None` y sigue entrando a `/docente`.
- **A-09 · Mensajes y errores invisibles.** El panel docente y 6 plantillas admin (salas, clases, asistencias,
  planificaciones, historial) no muestran flashes; se acumulan y salen después en el login. Los errores de validación
  no se muestran (estudiantes renderiza tabla vacía sin mensaje; docentes los deja en modales cerrados; talleres
  pierde los select).

## Integridad de datos

- ✅ *(v2, spec 003)* **A-10 · Borrar con dependientes da 500**: sala con talleres, taller con clases, estudiante con asistencias,
  docente con talleres. Sin `cascade`/`ondelete`; en SQLite `PRAGMA foreign_keys` está apagado (huérfanos posibles).
- ✅ *(v2, spec 003)* **A-11 · Faltan restricciones de unicidad**: planificación (taller, mes) — se crean dos "marzo" y una desaparece de
  la vista; asistencia (clase, estudiante); inscripción (estudiante, taller). `mes` y `estado` aceptan cualquier texto.
- ✅ *(v2, spec 003)* **A-12 · Duplicados dan 500** en vez de un mensaje: RUT de estudiante (crear/editar), RUT de docente al editar.
- ✅ *(v2, spec 007)* **A-13 · Carga Excel todo-o-nada**: un RUT existente → 500 y no carga ninguna fila; columnas mal nombradas →
  `KeyError`; archivo corrupto → `ValueError`; sin rollback; el archivo queda en `uploads/`; RUT sin normalizar.
- ✅ *(v2, spec 002)* **A-14 · Credenciales duplicadas y desincronizadas.** `DOCENTE.contraseña` no se usa para entrar (columna muerta)
  y cada edición la pisa con el hash del RUT; editar el RUT no cambia `User.username` (no puede entrar con el nuevo);
  crear docente hace dos commits (si falla el segundo queda docente sin usuario y se muestra el SQL crudo).
- ✅ *(v2, spec 003)* **A-15 · Asignaciones sin validar**: `taller_id` o estudiantes inexistentes crean huérfanos que luego dan 500 en
  `load_students`; no avisa choque de horario (mismo alumno en dos talleres a la misma hora).
- ✅ *(v2, spec 004)* **A-16 · "Crear múltiples clases" sin validar**: duplica clases si se repite el rango; día fuera de la lista → 500;
  fin < inicio no avisa; acepta un día distinto al horario del taller; sin mensaje de éxito.
- ✅ *(v2, spec 002)* **A-17 · Perfiles aceptan usuario/clave vacíos**; no se puede vincular un perfil a un docente; un usuario sin
  rol entra a `/docente`.

## Cuentas y seguridad

- ✅ *(v2, spec 002)* **A-20 · Clave inicial = RUT, sin cambio obligatorio**, y el docente no tiene enlace a "Cambiar contraseña".
- ✅ *(v2, spec 002)* **A-21 · Docente desactivado sigue entrando** (`activo` no se revisa en ningún lado) y aparece en los select.
- ✅ *(v2, spec 002)* **A-22 · Login sin límite de intentos** y con enumeración por tiempo (~700 ms usuario existente vs ~2 ms inexistente).
- ✅ *(v2, spec 002)* **A-23 · Cambio de clave sin política** (acepta "1"); POST sin campos → 400; no invalida otras sesiones.
- ✅ *(v2, spec 001)* **A-24 · Logout por GET** (CSRF de logout).
- ✅ *(v2, spec 002)* **A-25 · Login no normaliza el RUT** (puntos, espacios, `k`) ni respeta `?next=`.

## Modelo

- ✅ *(v2, spec 003)* **A-30 · No existe el año escolar.** `Planificacion.mes` sin año: tras crear diciembre ya no se puede crear nada y al
  año siguiente solo se pisa lo anterior. Inscripciones, talleres y reportes tampoco tienen periodo.

## Clases, asistencia y reportes

- ✅ *(v2, spec 004)* **A-40 · El % de asistencia incluye clases suspendidas y futuras**; `ausentes = inscritos actuales − presentes`
  cuenta a quien no tiene registro o se inscribió después (dashboard, historial, informe).
- ✅ *(v2, spec 004)* **A-41 · Suspensión a medias**: se puede suspender varias veces (reenvía correos), no se ve en las listas (admin ni
  docente), se puede pasar lista en una clase suspendida, no hay reactivar.
- ✅ *(v2, spec 004)* **A-42 · Ciclo de vida de clase incompleto**: no hay editar fecha ni eliminar; `take_attendance` del admin no tiene
  ningún enlace en la UI.
- ✅ *(v2, spec 004)* **A-43 · Justificación del docente** solo aparece si el alumno ya estaba ausente al cargar la página.
- ✅ *(v2, spec 004)* **A-44 · Lista de clases del docente** sin orden, con `clase.nombre` inexistente, sin paginar ni indicar si tiene
  asistencia/bitácora.
- ✅ *(v2, spec 004)* **A-45 · Historial**: columnas sin ordenar y en ISO; desasignar a un alumno lo saca del historial pero sigue
  contando en el informe general.
- ✅ *(v2, spec 005)* **A-46 · Planificaciones admin**: con los 10 meses creados muestra "Crear Planificación para None"; `puede_crear`
  es código muerto; el form se mete en la URL de redirección.
- ✅ *(v2, spec 006)* **A-47 · Exportes Excel**: nombre de taller con `:` o `/` → 500 (nombre de hoja inválido); hojas de más de 31
  caracteres; `Content-Disposition` sin codificar.

## Interfaz menor

- **A-50 · Navbar docente sin nombre** (`current_user.nombre` no existe).
- **A-51 · HTML mal cerrado** en `user/docente_dashboard.html` (8 `<div>`, 6 `</div>`).
- ✅ *(v2, spec 009)* **A-52 · Paginación de docentes pierde el filtro.**
- ✅ *(v2, spec 003)* **A-53 · Varios**: salas duplicadas, objetivo general vacío, `GET /admin/salas/<id>/edit` solo muestra la lista,
  `talleres/detalle` sin id, `attendance_details` no lista inscritos sin registro.
- **A-54 · Código muerto restante**: `user/planificaciones_taller.html`, segunda instancia `Mail()` en
  `extensions.py`, `Cache` sin uso, `AsistenciaEstudianteForm`/`BitacoraForm` instanciados sin validar,
  `Query.get` deprecado.

## Operación

- ✅ *(v2, spec 001)* **A-60 · `logging.basicConfig(DEBUG)` al importar** `historial_asistencia.py`: todo el logging en DEBUG.
- ✅ *(v2, spec 001)* **A-61 · Sin páginas de error en español** (403/404/500/CSRF muestran Werkzeug en inglés); el token CSRF caduca a
  1 h y se pierde el texto de una bitácora larga (*sin verificar en tiempo real*).
- ✅ *(v2, spec 001)* **A-62 · Sin migraciones**: cualquier cambio de esquema obliga a borrar la BD.
- ✅ *(v2, spec 010)* **A-63 · No listo para desplegar**: sin servidor WSGI, cookies sin `Secure`/`SameSite`, sin `ProxyFix`, README sin
  instrucciones de despliegue.
- ✅ *(v2, spec 001)* **A-64 · Fechas dependen de la zona horaria del servidor** (`datetime.now()`/`date.today()` sin TZ) (*sin verificar*).
- **A-65 · README promete funciones que hoy no funcionan** (asistencia y planificación del docente, cambio de clave).
- ✅ *(v2, spec 001)* **A-66 · Sin pruebas automatizadas versionadas.**

## Funcionalidades que faltan

- ✅ *(v2, spec 006)* **F-01 · Asistencia por alumno** (su % en todos sus talleres), alertas de baja asistencia, "justificado" explícito.
- ✅ *(v2, spec 006)* **F-02 · Reportes por año y rango de fechas**; export del dashboard de asistencias.
- ✅ *(v2, spec 009)* **F-03 · Listas que crecen**: búsqueda, filtro por curso y paginación en estudiantes y talleres; buscador en la
  asignación (hoy lista como "disponibles" a los ya inscritos); cupos y conteo de inscritos por taller.
- ✅ *(v2, spec 007)* **F-04 · Carga masiva**: plantilla servida por la app (hoy es un link a un Drive personal), validación previa,
  resumen "N cargados / M omitidos", actualizar existentes, validar formato de RUT.
- ✅ *(v2, spec 003)* **F-05 · Datos del taller**: objetivo general en el modal, cupo, horarios fuera de la lista fija; detectar
  conflictos de sala, docente o estudiante en el mismo horario.
- ✅ *(v2, spec 009)* **F-06 · Dashboard admin con indicadores**: clases de hoy, % de asistencia del mes, planificaciones pendientes.
- ✅ *(v2, spec 009)* **F-07 · Panel docente**: clase de hoy y próximas, alumnos del taller con curso y contacto, "todos presentes",
  exportar su asistencia/bitácora, ver su perfil.
- ✅ *(v2, spec 009)* **F-08 · Cuentas**: recuperar clave por correo, admin resetea la clave de un docente.
- ✅ *(v2, spec 005)* **F-09 · Planificación**: elegir el mes (no "el siguiente" forzado), borrar, comentario/aprobación del admin.
- ✅ *(v2, spec 004)* **F-10 · Generar clases según el horario del taller** y considerar feriados.
