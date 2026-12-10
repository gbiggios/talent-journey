# Talent Journey

Plataforma web (SaaS) para que **colegios** gestionen sus talleres extraprogramáticos (ACLE): docentes, estudiantes,
salas, talleres, clases, asistencia, bitácoras y planificaciones. Cada colegio trabaja en su propio espacio,
**aislado de los demás**, y la plataforma se diseña para cumplir la ley chilena de protección de datos personales
(Ley 21.719), porque trata datos de menores de edad.

> **Estado:** v2 completa (rama `v2-django`, specs 001–010) y desplegada como ensayo de piloto en un servidor propio,
> accesible solo por Tailscale. Es un proyecto de portafolio con datos 100 % sintéticos. La **v1** —mi proyecto de
> título de Analista Programador, INACAP 2024, hecho en Flask para un solo colegio— está congelada en el tag
> [`v1-flask`](https://github.com/gbiggios/talent-journey/tree/v1-flask).

## Qué hace

| Spec | Funcionalidad |
|---|---|
| 001 | Base multi-colegio con aislamiento que falla cerrado, auditoría inmutable, CSP estricta, CI |
| 002 | Cuentas: invitaciones, verificación en dos pasos obligatoria para administradoras, bloqueo por intentos |
| 003 | Año escolar, estudiantes (RUT y correo cifrados), talleres con horario y choques, inscripciones con cupo |
| 004 | Clases generadas desde el horario, feriados, pasar lista, porcentaje solo sobre clases registradas |
| 005 | Planificación mensual con revisión, bitácora cifrada, control que rechaza nombres y RUT en textos libres |
| 006 | Reportes por período, alertas de baja asistencia, exportes Excel/CSV sin inyección de fórmulas |
| 007 | Carga de estudiantes desde Excel sin guardar el archivo; importación de la base de la v1 |
| 008 | Derechos de los titulares (acceso, bloqueo, anonimización), retención, exporte completo, eliminación, rotación de llaves |
| 009 | Contrato aceptado en la app, modo soporte auditado y de solo lectura, límites del plan, paneles con indicadores |
| 010 | Despliegue: nginx + gunicorn, Row Level Security en PostgreSQL, respaldos cifrados con restauración probada, vigilancia |

## Seguridad, en capas

- **Aislamiento entre colegios en dos capas:**
  - en la app, toda consulta exige el colegio activo; una matriz de pruebas recorre cada ruta como usuario de otro
    colegio;
  - en la base, PostgreSQL aplica políticas de fila (RLS) forzadas: sin colegio activo no entrega filas.
- **Datos de menores:**
  - minimización;
  - cifrado de campos (RUT, correos, notas, bitácoras) con llaves rotables;
  - exportes mínimos y auditados;
  - derechos de los titulares y retención con anonimización.
- **Cuentas:** MFA obligatorio para administradoras, bloqueo por intentos, sesiones que vencen, invitaciones de un
  solo uso.
- **Web:** CSP con nonce sin `unsafe-inline` ni CDN, HSTS, cookies `__Host-`, subidas solo en memoria.
- **Operación:**
  - auditoría inmutable (trigger de PostgreSQL) y vigilancia horaria con alertas;
  - respaldos cifrados con `age` y prueba de restauración;
  - simulacro de incidente y escaneo OWASP ZAP sin alertas altas, medias ni bajas.
- **Proceso:** cada spec con modelado de amenazas (STRIDE), pruebas por requisito y **pruebas de mutación** (se
  desactiva cada control y se comprueba que alguna prueba falle).

## Stack

Python 3.13 · Django 6.1 · PostgreSQL 17 · htmx 2 · Bootstrap 5 · uv · pytest · nginx · gunicorn · systemd.
Server-rendered, sin frontend separado ([por qué](memoria/decisiones.md)).

## Correr en local

Requisitos: PostgreSQL 17 (Docker Compose o un servidor propio) y [uv](https://docs.astral.sh/uv/).

```bash
cp .env.example .env              # completar los valores aleatorios (ver comentarios del archivo)
uv run python manage.py generar_llave_cifrado   # pegar el resultado en CIFRADO_LLAVES
docker compose up -d db           # o apuntar POSTGRES_HOST a un PostgreSQL 17 con un rol sin superusuario
uv sync
uv run python manage.py migrate
uv run python manage.py datos_demo # colegios, usuarios, talleres y estudiantes 100 % ficticios
uv run python manage.py runserver  # http://127.0.0.1:8000
uv run pytest                      # 469 pruebas, incluidas la matriz de aislamiento y RLS
```

## Desplegar

[`deploy/README.md`](deploy/README.md): aprovisionar un contenedor Debian 12, desplegar, operar y lo que cambia en un
piloto real.

## Documentación

- [`memoria/`](memoria/README.md): estado, decisiones, roadmap, historial y el
  [**plan de seguridad y protección de datos**](memoria/plan-seguridad.md).
- [`specs/`](specs/): especificaciones con Spec Kit (spec, plan, tareas y modelado de amenazas por funcionalidad).
- [`docs/legal/`](docs/legal/README.md): borradores de contrato, política de privacidad, aviso para apoderados,
  registro de actividades y evaluación de impacto.
- [`memoria/simulacros/`](memoria/simulacros/): simulacros de incidente.
