# Talent Journey

Plataforma web (SaaS) para que **colegios** gestionen sus talleres extraprogramáticos (ACLE): docentes, estudiantes,
salas, talleres, clases, asistencia, bitácoras y planificaciones. Cada colegio trabaja en su propio espacio,
**aislado de los demás**, y la plataforma se diseña para cumplir la ley chilena de protección de datos personales
(Ley 21.719), porque trata datos de menores de edad.

> **Estado:** v2 en construcción (rama `v2-django`). La **v1** —mi proyecto de título de Analista Programador,
> INACAP 2024, hecho en Flask para un solo colegio— está congelada en el tag
> [`v1-flask`](https://github.com/gbiggios/talent-journey/tree/v1-flask).

## Qué hay hoy (specs 001 y 002)

- **Multi-colegio con aislamiento falla-cerrada.** Toda consulta de datos de un colegio exige saber de qué colegio es
  y, si no lo sabe, se rechaza. Un recurso de otro colegio responde 404.
- **Pruebas que lo verifican en cada push:**
  - una matriz de aislamiento recorre todas las rutas con identificador como usuario de otro colegio;
  - una prueba de contrato falla si alguien agrega una entidad sin protección.
- **Auditoría inmutable:** la aplicación no permite modificar eventos, y un trigger de PostgreSQL rechaza `UPDATE`
  y `DELETE`.
- **Cuentas (spec 002):**
  - invitaciones por correo con enlace de un solo uso (nadie fija claves ajenas);
  - **verificación en dos pasos obligatoria** para administradoras, con secreto cifrado y códigos de recuperación;
  - bloqueo tras 5 intentos fallidos;
  - recuperación y cambio de clave que cierran las demás sesiones;
  - sesiones que vencen por inactividad;
  - una persona puede trabajar en varios colegios.
- **Protecciones del navegador:** CSP estricta sin `unsafe-inline` (Django 6 nativo, con nonce) y sin CDN.
- **Interfaz:** páginas de error y mensajes en español.
- **Panel de plataforma:** reservado al operador, en una ruta no predecible.
- **CI:** pruebas, ruff, bandit, pip-audit, detect-secrets, migraciones y `check --deploy`.

## Stack

Python 3.13 · Django 6.1 · PostgreSQL 17 · htmx 2 · Bootstrap 5 · uv · pytest · Docker Compose.
Server-rendered, sin frontend separado ([por qué](memoria/decisiones.md)).

## Correr en local

Requisitos: Docker Desktop y [uv](https://docs.astral.sh/uv/).

```bash
cp .env.example .env              # completar los valores aleatorios (ver comentarios del archivo)
uv run python manage.py generar_llave_cifrado   # pegar el resultado en CIFRADO_LLAVES
docker compose up -d db
uv sync
uv run python manage.py migrate
uv run python manage.py datos_demo # colegios, usuarios, talleres y estudiantes 100 % ficticios
uv run python manage.py runserver  # http://127.0.0.1:8000
uv run pytest                      # pruebas, incluida la matriz de aislamiento
```

## Documentación

- [`memoria/`](memoria/README.md): estado, decisiones, roadmap y el
  [**plan de seguridad y protección de datos**](memoria/plan-seguridad.md).
- [`specs/`](specs/): especificaciones con Spec Kit (spec, plan, tareas y modelado de amenazas por funcionalidad).
