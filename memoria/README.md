# Memoria del proyecto — Talent Journey

Aquí se guardan las definiciones, decisiones y la información importante del proyecto. Cada archivo cubre un
tema: si hay que actualizar algo, se edita el que corresponde en vez de crear uno duplicado.

## Empieza aquí

- [**Estado actual**](estado-actual.md): dónde vamos, qué sigue y qué falla. **Léelo primero.**
- [Roadmap](roadmap.md): specs de la v2 (SaaS en Django), en orden.
- [**Plan de seguridad**](plan-seguridad.md): protección de datos de menores, aislamiento entre colegios, Ley 21.719.
  Toda spec lo respeta.

## El proyecto

- [Definición](definicion-proyecto.md): SaaS multi-colegio; usuarios, objetivos, alcance del piloto y no-objetivos.
- [Stack tecnológico](stack-tecnologico.md): v2 Django + PostgreSQL + htmx; v1 Flask congelada en `v1-flask`.
- [Glosario](glosario.md): términos del dominio y del SaaS (colegio, aislamiento, responsable/encargado…).

## Registros

- [Decisiones](decisiones.md): registro `Dnn` con fecha y motivo.
- [Historial](historial.md): qué se hizo en cada spec o sesión y cómo se verificó.
- [Auditoría 2026-12](auditoria-2026-12.md): hallazgos `A-xx`/`F-xx` de la v1; el roadmap v2 indica dónde se
  resuelve cada uno.

## Guías

- [Desarrollo v2](guias/desarrollo-v2.md): levantar (Docker + uv), usuarios de demo, verificar como CI, reglas al
  agregar código (aislamiento, matriz, CSP), capturas.
- [Desarrollo v1](guias/desarrollo.md): la versión Flask congelada en `v1-flask`.

## Specs

Cada una vive en [`specs/NNN-nombre/`](../specs/) (spec, plan, tasks, checklists). Estado en el
[roadmap](roadmap.md).

## Metodología

- Constitución: [`.specify/memory/constitution.md`](../.specify/memory/constitution.md) (v2.0.0).
- Flujo Spec Kit: `/speckit-constitution` → `/speckit-specify` → `/speckit-clarify` (opcional) →
  `/speckit-plan` → `/speckit-tasks` → `/speckit-implement`.
- Spec Kit 1.2.4.dev0 instalado con `specify init --here --integration claude --script ps`
  (skills en `.claude/skills/`, scripts PowerShell en `.specify/scripts/powershell/`).
