# Estado actual

*Última actualización: 2026-12-04*

## Dónde estamos

- **v2 (SaaS en Django), rama `v2-django`.** Specs cerradas:
  - **001**: base multi-colegio con aislamiento, salas, auditoría inmutable, CSP y CI;
  - **002**: cuentas y acceso. Invitaciones, MFA obligatorio para administradoras y operador, bloqueo por intentos,
    recuperación y cambio de clave, gestión de "Personas" y sesiones que vencen;
  - **003**: año escolar (preparación → activo → cerrado), estudiantes con RUT y correo **cifrados** e índice ciego,
    talleres con horario y detección de choques, inscripciones con cupo y "Mis talleres" del docente;
  - **004**: clases y asistencia. Feriados y vacaciones por colegio, clases generadas desde el horario,
    suspender/reactivar/editar/eliminar, pasar lista (docente y admin) sobre la nómina vigente, motivo por categoría
    con nota cifrada y porcentaje solo sobre clases registradas;
  - **005**: planificación mensual con revisión de la administradora (aprobar o devolver con observaciones),
    bitácora cifrada de cada clase y control que rechaza nombres de inscritos y RUT en los textos libres.

  Verificación: **292 pruebas**, guiones de navegador en verde y CI de GitHub. Detalle en el
  [historial](historial.md).
- **v1 (Flask)** congelada en el tag `v1-flask`.
- Cómo levantar y probar: [guias/desarrollo-v2.md](guias/desarrollo-v2.md).

## Qué sigue

1. Spec **006 — Reportes y exportes**:
   - informe por taller, mes y período; asistencia de cada estudiante en todos sus talleres;
   - alertas de baja asistencia;
   - exportes seguros (sin inyección de fórmulas) y auditados.

## Pendientes y riesgos conocidos

- **GitHub, a mano:** activar *Secret scanning* y *Push protection*.
- **Django:** subir a 6.2 LTS antes del piloto (D18).
- **Despliegue (spec 010):** SMTP real y la IP real del cliente detrás del proxy (para axes y la auditoría).
- **Llaves:** `INDICE_CIEGO_LLAVE` no se puede rotar sin recalcular todos los índices de RUT (comando pendiente,
  spec 008); perderla deja la búsqueda por RUT inservible, aunque los RUT siguen descifrables.
- **Nómina al reinscribir:** reinscribir a alguien reemplaza su fecha de alta, así que no aparece en clases de su
  primer período que aún no tienen asistencia (research R4 de la spec 004). Si molesta en el piloto, guardar el
  historial de altas y bajas.
- **Fuera del código:**
  - candidato a colegio piloto;
  - revisión legal (plan §9);
  - marcar el incidente de GitGuardian como falso positivo.
