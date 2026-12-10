# Estado actual

*Última actualización: 2026-12-10*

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
    bitácora cifrada de cada clase y control que rechaza nombres de inscritos y RUT en los textos libres;
  - **006**: reportes de asistencia por período (general, por taller y por estudiante), alertas de baja asistencia
    y exportes a Excel y CSV sin inyección de fórmulas, sin datos de más y auditados;
  - **007**: carga de estudiantes desde Excel (plantilla, revisión por fila, confirmación sin guardar el archivo) e
    importación de una base de la v1 a un colegio con el comando `importar_v1`.

  Verificación: **399 pruebas**, guiones de navegador en verde y CI de GitHub. Detalle en el
  [historial](historial.md).
- **v1 (Flask)** congelada en el tag `v1-flask`.
- Cómo levantar y probar: [guias/desarrollo-v2.md](guias/desarrollo-v2.md).

## Qué sigue

1. Spec **008 — Derechos de titulares y ciclo de vida**:
   - exportar, rectificar, bloquear y anonimizar los datos de un estudiante;
   - retención configurable y baja de colegio con exporte completo y eliminación.

## Pendientes y riesgos conocidos

- **GitHub, a mano:** activar *Secret scanning* y *Push protection*.
- **Django:** subir a 6.2 LTS antes del piloto (D18).
- **Despliegue (spec 010):** SMTP real y la IP real del cliente detrás del proxy (para axes y la auditoría).
- **Llaves:** `INDICE_CIEGO_LLAVE` no se puede rotar sin recalcular todos los índices de RUT (comando pendiente,
  spec 008); perderla deja la búsqueda por RUT inservible, aunque los RUT siguen descifrables.
- **Nómina al reinscribir:** reinscribir a alguien reemplaza su fecha de alta, así que no aparece en clases de su
  primer período que aún no tienen asistencia (research R4 de la spec 004). Si molesta en el piloto, guardar el
  historial de altas y bajas.
- **PC de desarrollo sin virtualización:** desde el cambio al Ryzen 5700X, SVM está apagado en la BIOS y Docker no
  arranca. La base de desarrollo corre en el mini PC (CT 116, ver la guía). Para volver a Docker local, activar SVM.
- **Fuera del código:**
  - candidato a colegio piloto;
  - revisión legal (plan §9);
  - marcar el incidente de GitGuardian como falso positivo.
