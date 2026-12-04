# Decisiones

Registro `Dnn` con fecha y motivo. Las más nuevas abajo.

## Rescate del proyecto (2026-12-04)

- **D01 — Base de trabajo: rama `master` del repo original.** Era más nueva que `main` (commits del 16-12-2024 con
  arreglos finales de interfaz). *Motivo:* es la última versión entregada.
- **D02 — SQLite local por defecto.** La BD original (AWS RDS) ya no existe y solo se usó por exigencia del ramo.
  `SQLALCHEMY_DATABASE_URI` permite otro motor. *Motivo:* correr sin infraestructura.
- **D03 — Configuración solo desde `.env`.** `config.py` sin valores sensibles; `SECRET_KEY` obligatoria (falla al
  arrancar si falta); variables vacías usan el valor por defecto. *Motivo:* el repo original tenía la URL de RDS con
  clave y la clave de Gmail versionadas.
- **D04 — Repo de portafolio nuevo y limpio (`talent-journey`), el original queda privado como `legado`.**
  *Motivo:* el historial original tiene credenciales; limpiar uno nuevo es más simple que reescribir dos años.
- **D05 — Todo `/admin` exige rol admin en un solo punto** (`before_request` en `admin_bp`, `app/routes/admin/admin.py`).
  *Motivo:* Salas e Historial no tenían el decorador y un docente podía borrar salas; con un solo punto una ruta
  nueva no queda expuesta por olvido. `admin_required` se mantiene en las rutas como defensa adicional.
- **D06 — Control por propiedad en el panel docente** con `taller_del_docente_or_403` (`app/routes/user/permisos.py`).
  *Motivo:* un docente podía ver y modificar clases y planificaciones ajenas cambiando el ID.
- **D07 — Sin contraseñas en el código, ni de demo.** La clave del admin de `seed.py` sale de `DEMO_ADMIN_PASSWORD`
  o se genera al azar. *Motivo:* GitGuardian marcó `admin123` y el ejemplo `usuario:clave@host` como credenciales.
- **D08 — Historial del repo público reescrito a un solo commit** (`--force-with-lease`), respaldo local en la rama
  `respaldo-pre-squash`. *Motivo:* sacar del historial público los falsos positivos de GitGuardian; el repo era del
  mismo día y nadie lo había clonado.
- **D09 — Commits sin línea `Co-Authored-By` de IA.** *Motivo:* repo académico (misma regla que los repos de la U).
- **D10 — Informe de asistencia agrupa por mes en Python y con meses en español.** *Motivo:* `date_format` es solo
  de MySQL; el año estaba fijo en 2024 y los meses en inglés.
- **D11 — Metodología: `memoria/` + Spec Kit 1.2.4.dev0 (scripts PowerShell).** *Motivo:* mismo flujo que los demás
  proyectos personales; la auditoría define el roadmap de specs.
