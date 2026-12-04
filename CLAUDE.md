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

## Versiones
- **v2 (activa): SaaS multi-colegio en Django**, rama `v2-django`. Todo trabajo nuevo va aquí.
- **v1 (congelada): Flask**, tag `v1-flask` (y `main` hasta que la v2 la reemplace). No se le agregan funciones.

## Reglas técnicas que no se discuten en cada spec (v2)
- **Seguridad primero:** se tratan datos de menores de edad de varios colegios. `memoria/plan-seguridad.md` manda; ante la duda, la opción más restrictiva. Toda spec que toque datos personales o permisos incluye un STRIDE breve en su `plan.md`.
- **Aislamiento entre colegios:** todo modelo con datos de un colegio hereda de `ColegioModel` y se consulta con su manager (que falla sin colegio en contexto). Nunca se filtra "a mano" por colegio en una vista, ni se usa el manager sin aislamiento fuera de tareas de plataforma auditadas. El colegio activo sale de la membresía del usuario, jamás de un parámetro del cliente. Recurso ajeno → 404.
- Toda URL nueva con identificador agrega sus casos a la **matriz de aislamiento** y de permisos en `tests/`.
- IDs en URLs: UUID. Datos identificadores y de contacto (RUT, correo, teléfono, notas de inasistencia): **cifrado de campo**. Nada de datos personales en logs.
- **Nada de secretos en el repo**, ni de ejemplo (ni URLs con `usuario:clave`). Todo va en variables de entorno y se documenta en `.env.example` sin valores. **Nunca datos reales de personas** en el repo, en seeds, en pruebas ni en capturas: solo datos sintéticos.
- La lógica de negocio va en servicios (`services.py` de cada app), no en las vistas.
- Plantillas de Django + htmx + Bootstrap 5 servidos desde el propio dominio (sin CDN, CSP sin `unsafe-inline`). Sin SPA ni frontend separado.
- Todo cambio de modelo va con su migración. Nunca borrar la BD para actualizar.
- Un flujo no está terminado si solo se probó con datos de seed: hay que ejercitarlo como usuario (sesión y CSRF reales) y tener su prueba.
- Interfaz y mensajes en español; toda acción muestra un mensaje visible de éxito o de error (nunca un 500 ni un fallo silencioso).
- Builds, capturas y artefactos van en el proyecto (`docs/capturas/` para el README, `build/` para lo demás), nunca en el escritorio.
- Commits sin línea `Co-Authored-By` de IA (repo académico). Nunca se suben las ramas `legado-*` ni `respaldo-*`.
