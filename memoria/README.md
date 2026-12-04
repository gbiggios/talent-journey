# Memoria del proyecto — Talent Journey

Aquí se guardan las definiciones, decisiones y la información importante del proyecto. Cada archivo cubre un
tema: si hay que actualizar algo, se edita el que corresponde en vez de crear uno duplicado.

## Empieza aquí

- [**Estado actual**](estado-actual.md): dónde vamos, qué sigue y qué falla. **Léelo primero.**
- [Roadmap](roadmap.md): las specs planificadas, en orden, con los hallazgos de la auditoría que cubre cada una.

## El proyecto

- [Definición](definicion-proyecto.md): qué es, para quién, objetivos, alcance y no-objetivos.
- [Stack tecnológico](stack-tecnologico.md): Flask 3 + SQLAlchemy + Jinja/Bootstrap 4, SQLite local.
- [Glosario](glosario.md): términos del dominio (ACLE, taller, clase, bitácora, planificación…).

## Registros

- [Decisiones](decisiones.md): registro `Dnn` con fecha y motivo.
- [Historial](historial.md): qué se hizo en cada spec o sesión y cómo se verificó.
- [Auditoría 2026-12](auditoria-2026-12.md): hallazgos `A-xx` (bugs, integridad, seguridad, funcionalidades
  faltantes) que alimentan el roadmap. Cada spec indica qué `A-xx` cierra.

## Guías

- [Desarrollo](guias/desarrollo.md): levantar la app, datos de demo, pruebas, capturas, variables de entorno.

## Specs

Cada una vive en [`specs/NNN-nombre/`](../specs/) (spec, plan, tasks, checklists). Estado en el
[roadmap](roadmap.md).

## Metodología

- Constitución: [`.specify/memory/constitution.md`](../.specify/memory/constitution.md) (v1.0.0).
- Flujo Spec Kit: `/speckit-constitution` → `/speckit-specify` → `/speckit-clarify` (opcional) →
  `/speckit-plan` → `/speckit-tasks` → `/speckit-implement`.
- Spec Kit 1.2.4.dev0 instalado con `specify init --here --integration claude --script ps`
  (skills en `.claude/skills/`, scripts PowerShell en `.specify/scripts/powershell/`).
