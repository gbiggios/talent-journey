<!--
Sync Impact Report
- Versión: 1.0.0 → 2.0.0 (MAJOR: el producto pasa a SaaS multi-colegio en Django; se agregan principios y se
  redefine el de simplicidad)
- Principios nuevos: I. Aislamiento entre colegios · II. Datos de menores protegidos por diseño
- Principios redefinidos: X. Simplicidad server-rendered → Django + plantillas + htmx + Bootstrap 5, con capa de
  servicios; III. Seguro por defecto se amplía (MFA, invitaciones, CSP, cifrado de campo)
- Principios que se mantienen (renumerados): Flujos de punta a punta, Integridad, Pruebas reales, Migraciones,
  Mensajes en español, Desarrollo guiado por specs
- Plantillas revisadas: plan-template.md ✅ (el Constitution Check incluye aislamiento y STRIDE), spec-template.md ✅,
  tasks-template.md ✅
- Docs afectados: memoria/decisiones.md (D12–D17), memoria/plan-seguridad.md, memoria/roadmap.md,
  memoria/stack-tecnologico.md, memoria/definicion-proyecto.md, CLAUDE.md
-->

# Constitución del Proyecto — Talent Journey

## Principios fundamentales

### I. Aislamiento entre colegios (NO NEGOCIABLE)

Un colegio nunca puede ver, modificar ni deducir la existencia de datos de otro. Todo modelo con datos de un colegio
hereda de `ColegioModel` y se consulta con un manager que **falla si no hay colegio en contexto** (nunca devuelve
"todo"). El colegio activo sale de la membresía del usuario autenticado, no de datos que controle el cliente. Un
recurso ajeno responde 404. Cada spec que agrega modelos o URLs agrega sus casos a la matriz de aislamiento en CI. En
producción, Row-Level Security de PostgreSQL es la segunda capa. **Rationale:** es el riesgo que define a un SaaS; un
solo fallo expone a menores de edad de un colegio ante otro.

### II. Datos de menores protegidos por diseño (NO NEGOCIABLE)

Se trata información de niños, niñas y adolescentes conforme a la Ley 19.628 y la Ley 21.719 (vigente desde el
15-10-2027; el piloto debe cumplirla desde el inicio). Se aplica el [plan de seguridad](../../memoria/plan-seguridad.md):
- **minimización:** cada campo personal nuevo se justifica en su spec;
- **cifrado de campo** para identificadores y contacto;
- **auditoría** de todo acceso sensible y de todo exporte;
- **retención** definida;
- **ningún dato real** fuera de producción;
- Talent Journey actúa solo como **encargado**, por instrucciones del colegio.

**Rationale:** una filtración de datos de menores no se puede deshacer y tiene consecuencias legales para el colegio
y la plataforma.

### III. Seguro por defecto

- Ningún secreto en el repositorio, ni de ejemplo; tampoco RUTs ni datos reales de personas.
- Sin contraseñas por defecto: las cuentas se crean por invitación, con hash Argon2 y MFA obligatorio para
  administradores.
- Sesiones seguras que se invalidan al cambiar la clave o al desactivar la cuenta.
- CSRF en todo POST; CSP estricta sin scripts inline; `check --deploy` limpio.
- Línea base OWASP ASVS nivel 2 (nivel 3 en autenticación, sesiones y control de acceso).

**Rationale:** el repositorio es público y el sistema anterior filtró credenciales.

### IV. Flujos que funcionan de punta a punta (NO NEGOCIABLE)

Todo lo que la interfaz ofrece funciona desde la UI hasta la base de datos para el rol que lo ve. Los datos de
`seed` no prueban que crear o editar funcione. Lo que no está implementado no se muestra. **Rationale:** en la v1,
crear clases, crear talleres y pasar lista en una clase nueva eran imposibles aunque la app "se veía completa".

### V. Integridad de los datos

La base de datos impone las reglas del dominio:
- claves foráneas;
- unicidad con alcance por colegio (asistencia por clase y estudiante, inscripción por estudiante y taller y año,
  planificación por taller, año y mes);
- catálogos validados.

Lo que tiene historial se **desactiva**, no se borra. Las operaciones de varias filas son atómicas. **Rationale:** la
asistencia es un registro oficial del colegio.

### VI. Verificación con pruebas reales

Cada spec entrega pruebas `pytest` que ejercitan los flujos como una persona: sesión real, CSRF real y los mismos
campos que envía la plantilla. Incluyen siempre casos de **permiso y aislamiento**: otro colegio, otro docente, sin
sesión, rol insuficiente. Todo bug corregido queda cubierto por una prueba. CI corre las pruebas, `bandit`,
`pip-audit`, el escaneo de secretos, `makemigrations --check` y `check --deploy`; si algo falla, no se integra.
**Rationale:** la v1 pasó dos años con fallos graves sin detectarse.

### VII. El esquema evoluciona con migraciones

Todo cambio de modelo va con su migración de Django, con valores por defecto o migración de datos para las filas
existentes. Nunca se exige borrar la base de datos. **Rationale:** con colegios en producción no hay "empezar de
cero".

### VIII. Mensajes claros en español

Toda acción termina con un mensaje visible de éxito o de error, en español y comprensible para un docente o un
coordinador. Un error de validación dice qué corregir y conserva lo escrito. Nunca un 500, un traceback ni un fallo
silencioso. **Rationale:** los usuarios no son técnicos.

### IX. Desarrollo guiado por especificaciones

Cada cambio nace de una spec: constitución → specify → (clarify) → plan → tasks → implement. Cada spec indica qué
controles del plan de seguridad implementa, qué hallazgos de la auditoría v1 resuelve y su sección "Fuera de
alcance". Si la spec toca datos personales o permisos, su `plan.md` incluye un modelado de amenazas STRIDE breve. El
orden está en `memoria/roadmap.md`. **Rationale:** un SaaS con datos de menores no se construye improvisando.

### X. Simplicidad server-rendered

La app usa Django con plantillas, htmx y Bootstrap 5, servidos desde el propio dominio (sin CDN), sin SPA ni
frontend separado. La lógica de negocio vive en una **capa de servicios** separada de las vistas, para poder exponer
una API (Django REST Framework) sin reescribir si una spec futura lo justifica (p. ej. app móvil del docente). Se
construye lo que la spec pide (YAGNI). **Rationale:** menos superficie de ataque, un solo despliegue y un proyecto
que un desarrollador puede mantener.

## Restricciones técnicas

- Python 3.13, Django 5.x LTS o superior, PostgreSQL 16+ (Docker Compose en desarrollo y producción), htmx,
  Bootstrap 5. Detalle en `memoria/stack-tecnologico.md`.
- Configuración por variables de entorno; settings separados por entorno; nada sensible en el código.
- Interfaz en español, responsive. Año escolar de marzo a diciembre, meses y fechas en español, zona horaria
  `America/Santiago`.
- La v1 (Flask) queda congelada en el tag `v1-flask`; no se le agregan funciones.

## Flujo de desarrollo

- La v2 se construye en la rama `v2-django` del repo `talent-journey`; se fusiona a `main` cuando iguala las
  funciones de la v1. Desde entonces, una rama por spec si la spec es grande.
- Commits sin línea `Co-Authored-By` de IA (repo académico). Nunca se suben las ramas `legado-*` ni `respaldo-*`.
- Al cerrar una spec se actualizan:
  - `memoria/estado-actual.md`, `historial.md` y `roadmap.md`;
  - si hubo decisiones, `memoria/decisiones.md`;
  - si cambió un control, `memoria/plan-seguridad.md`.

## Gobernanza

Esta constitución prevalece sobre cualquier otra práctica del proyecto. Modificarla requiere registrar la decisión en
`memoria/decisiones.md` con fecha y motivo, y subir la versión (semver: MAJOR si se elimina o redefine un principio,
MINOR si se agrega uno o se amplía materialmente su guía, PATCH si es redacción). Los principios I y II no se pueden
relajar para cumplir un plazo. El "Constitution Check" de cada `plan.md` verifica estos principios; una violación solo
se acepta si se justifica en la tabla "Complexity Tracking" del plan.

**Versión**: 2.0.0 | **Ratificada**: 2026-12-04 | **Última modificación**: 2026-12-04
