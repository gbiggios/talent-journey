<!--
Sync Impact Report
- Versión: (plantilla) → 1.0.0 (MAJOR: primera ratificación)
- Principios definidos: I. Flujos que funcionan de punta a punta · II. Integridad de los datos · III. Seguro por
  defecto · IV. Verificación con pruebas reales · V. El esquema evoluciona con migraciones · VI. Mensajes claros en
  español · VII. Desarrollo guiado por especificaciones · VIII. Simplicidad server-rendered
- Secciones agregadas: Restricciones técnicas, Flujo de desarrollo, Gobernanza
- Plantillas revisadas: plan-template.md ✅ (el Constitution Check se arma desde estos principios),
  spec-template.md ✅, tasks-template.md ✅ (sin cambios necesarios)
- Docs afectados: memoria/decisiones.md (D11), memoria/README.md, CLAUDE.md
-->

# Constitución del Proyecto — Talent Journey

## Principios fundamentales

### I. Flujos que funcionan de punta a punta (NO NEGOCIABLE)

Todo lo que la interfaz ofrece (un botón, un enlace, un formulario, un modal) funciona desde la UI hasta la base de
datos y de vuelta, para el rol que lo ve. Una funcionalidad no está terminada porque la pantalla muestre datos: los
datos de `seed.py` se escriben directo en la BD y pueden ocultar que crear o editar está roto. Si algo no se va a
implementar todavía, no se muestra. **Rationale:** la auditoría de 2026-12 encontró que crear clases, crear talleres,
editar planificaciones y pasar lista en una clase nueva eran imposibles aunque la app "se veía completa".

### II. Integridad de los datos (NO NEGOCIABLE)

La base de datos impone las reglas del dominio: claves foráneas activas (también en SQLite), restricciones de
unicidad donde el dominio las tiene (asistencia por clase y estudiante, inscripción por estudiante y taller,
planificación por taller, año y mes), valores de catálogo validados (estados, meses). Nunca se borra historial en
silencio: lo que tiene dependientes se **desactiva** o se bloquea con un mensaje que explica por qué. Una operación
que escribe varias filas es atómica (un solo commit o rollback completo). **Rationale:** un colegio confía en la
asistencia y las planificaciones como registro oficial; un dato corrupto o perdido no se recupera.

### III. Seguro por defecto

- Ningún secreto en el repositorio, ni de ejemplo; tampoco RUTs ni datos reales de personas.
- CSRF en todo POST (formularios y AJAX).
- Control por rol en un solo punto (`before_request` de `/admin`) y control por propiedad en cada vista del docente
  que recibe un ID.
- Las claves iniciales (hoy el RUT) se deben cambiar en el primer ingreso; una cuenta desactivada no entra.
- Las contraseñas se guardan solo como hash y en un solo lugar.

**Rationale:** el proyecto es público como portafolio y su repo original filtró credenciales; además maneja datos de
menores de edad.

### IV. Verificación con pruebas reales

Cada spec entrega pruebas automatizadas en `tests/` (`pytest` + `app.test_client()`) que ejercitan los flujos como
los usa una persona: login real, token CSRF real, POST con los mismos campos que envía la plantilla. Cada bug que se
corrige queda cubierto por una prueba que fallaba antes. Las pruebas corren contra una BD temporal, nunca contra la
del usuario. **Rationale:** el código original no tenía pruebas y los fallos pasaron dos años sin detectarse.

### V. El esquema evoluciona con migraciones

Desde la Spec 002, todo cambio de modelo va con su migración (Flask-Migrate/Alembic), con valores por defecto o
migración de datos para las filas existentes. Nunca se exige borrar la base de datos para actualizar. **Rationale:**
el año escolar, la unicidad y la política de borrado cambian el esquema de una BD que ya tiene datos.

### VI. Mensajes claros en español

Toda acción termina con un mensaje visible de éxito o de error, en español y comprensible para un docente o un
coordinador (no SQL, no tracebacks, no páginas de Werkzeug en inglés). Un error de validación dice qué campo
corregir y no borra lo que el usuario escribió. **Rationale:** los usuarios no son técnicos; un fallo silencioso o un
500 se interpreta como "la app no sirve".

### VII. Desarrollo guiado por especificaciones

Cada cambio nace de una spec: constitución → specify → (clarify) → plan → tasks → implement. Cada spec declara qué
hallazgos (`A-xx`/`F-xx`) de `memoria/auditoria-2026-12.md` cierra y su sección "Fuera de alcance". El orden está en
`memoria/roadmap.md`. **Rationale:** hay muchos problemas a la vez; atacarlos en specs acotadas evita reescribir todo
y romper lo que funciona.

### VIII. Simplicidad server-rendered

La app sigue siendo Flask + Jinja + Bootstrap con JavaScript mínimo (jQuery para modales y AJAX puntual). No se
introduce una SPA, otro framework de frontend ni servicios externos sin una spec que lo justifique. Se construye lo
que la spec pide (YAGNI). **Rationale:** es un proyecto de un desarrollador, para un colegio, que debe poder
mantenerse y desplegarse en un servidor modesto.

## Restricciones técnicas

- Python 3.13, Flask 3, Flask-SQLAlchemy 3 / SQLAlchemy 2, Flask-Login, Flask-WTF. Detalle en
  `memoria/stack-tecnologico.md`.
- BD: SQLite en desarrollo; el código no usa funciones propias de un motor (p. ej. `date_format`) para que también
  funcione en MySQL/PostgreSQL.
- Configuración solo por variables de entorno (`.env`); `SECRET_KEY` obligatoria.
- Un solo colegio, interfaz en español, responsive (computador y celular).
- Nombres de fechas y meses en español; el año escolar va de marzo a diciembre.

## Flujo de desarrollo

- Se trabaja en `main` del repo `talent-journey` (o en una rama `NNN-nombre` por spec si la spec es grande) y se
  integra cuando las pruebas están en verde y el guion de verificación de la spec se ejecutó en la app real.
- Commits sin línea `Co-Authored-By` de IA (repo académico). Nunca se suben las ramas `legado-*` ni `respaldo-*`.
- Al cerrar una spec se actualizan `memoria/estado-actual.md`, `memoria/historial.md`, `memoria/roadmap.md`, los
  `A-xx` cerrados en la auditoría y, si hubo decisiones, `memoria/decisiones.md`.
- Antes de publicar: `detect-secrets` sin hallazgos.

## Gobernanza

Esta constitución prevalece sobre cualquier otra práctica del proyecto. Modificarla requiere registrar la decisión en
`memoria/decisiones.md` con fecha y motivo, y subir la versión (semver: MAJOR si se elimina o redefine un principio,
MINOR si se agrega uno o se amplía materialmente su guía, PATCH si es redacción). El "Constitution Check" de cada
`plan.md` verifica estos principios; una violación solo se acepta si se justifica en la tabla "Complexity Tracking"
del plan.

**Versión**: 1.0.0 | **Ratificada**: 2026-12-04 | **Última modificación**: 2026-12-04
