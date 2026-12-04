# Instrucciones para Claude — Talent Journey

- Toda definición, decisión o información importante del proyecto se guarda en `memoria/` en formato Markdown.
- Al iniciar el trabajo, primero se lee `memoria/README.md` (índice) y `memoria/estado-actual.md` para tener el contexto.
- Se actualiza el archivo existente que corresponda en vez de crear duplicados, y se mantiene al día el índice de `memoria/README.md`.
- Las decisiones nuevas se registran en `memoria/decisiones.md` con fecha, número (`Dnn`) y motivo.
- Al cerrar una sesión de trabajo se actualiza `memoria/estado-actual.md` (qué quedó hecho, qué sigue, qué quedó roto). Se mantiene corto: es el punto de retomada, no la historia.
- Al cerrar una spec, su resumen (qué se hizo, cómo se verificó, pendientes) va arriba de todo en `memoria/historial.md`, y se marcan con ✅ los `A-xx`/`F-xx` que cerró en `memoria/auditoria-2026-12.md`.
- Cómo hacer las cosas (levantar, probar, capturas, desplegar) va en `memoria/guias/`; si se descubre un truco o un problema del ambiente, se anota en la guía que corresponde.

## Spec Kit
- El proyecto usa Spec Kit (Spec-Driven Development). El flujo es: `/speckit-constitution`, luego `/speckit-specify`, `/speckit-clarify` (opcional), `/speckit-plan`, `/speckit-tasks` y por último `/speckit-implement`.
- Los principios del proyecto viven en `.specify/memory/constitution.md` y las especificaciones de cada funcionalidad en `specs/NNN-nombre/`.
- `memoria/` es el resumen de alto nivel: cuando se defina algo importante en la constitución o en una spec, se registra también en `memoria/` con un enlace al archivo de Spec Kit.
- El orden y el alcance de las specs está en `memoria/roadmap.md`. No se salta a una spec posterior sin cerrar (o diferir explícitamente) la anterior.

## Reglas técnicas que no se discuten en cada spec
- **Nada de secretos en el repo**, ni de ejemplo: claves, URLs con `usuario:clave`, tokens. Todo va en `.env` (no versionado) y se documenta en `.env.example` sin valores. Tampoco RUTs ni datos reales de personas.
- Todo `/admin` queda protegido por el `before_request` de `admin_bp`; toda vista del docente que reciba un ID de taller, clase o planificación valida la propiedad con `taller_del_docente_or_403` (`app/routes/user/permisos.py`).
- Todo formulario POST lleva `csrf_token`; el AJAX ya envía `X-CSRFToken` desde los layouts. jQuery y Bootstrap se cargan en el `<head>` de los layouts: las vistas no vuelven a incluirlos.
- Un flujo no está terminado si solo se probó con datos de `seed.py`: hay que crear desde la UI (POST real con CSRF) y tener una prueba en `tests/`.
- Desde la Spec 002, todo cambio de esquema va con su migración (Flask-Migrate). Nunca `db.create_all()` sobre una BD con datos.
- Interfaz y mensajes en español; toda acción muestra un mensaje visible de éxito o de error (nunca un 500 ni un fallo silencioso).
- Builds, capturas y artefactos van en el proyecto (`docs/capturas/` para el README, `build/` para lo demás), nunca en el escritorio.
- Commits sin línea `Co-Authored-By` de IA (repo académico). Se trabaja en `main` y se sube a `origin` (`talent-journey`); nunca se suben las ramas `legado-*` ni `respaldo-*`.
