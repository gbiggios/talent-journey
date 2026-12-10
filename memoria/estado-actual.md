# Estado actual

*Última actualización: 2026-12-09 (spec 010)*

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
    importación de una base de la v1 a un colegio con el comando `importar_v1`;
  - **008**: derechos de los titulares (descargar, bloquear, anonimizar a un estudiante), retención configurable,
    exporte completo del colegio, eliminación al terminar el contrato con constancia y rotación de llaves;
  - **009**: plataforma. Contrato aceptado en la app, modo soporte de solo lectura y auditado, límites del plan,
    paneles con indicadores, panel de plataforma con uso por colegio, umbral por colegio, búsqueda y paginación de
    talleres y personas, y enlace de restablecimiento de clave;
  - **010**: despliegue en ensayo. CT 117 del mini PC solo por Tailscale, nginx + gunicorn + PostgreSQL local,
    **RLS** en la base, respaldos cifrados con restauración probada, vigilancia horaria, escaneo ZAP y simulacro.

  **El roadmap v2 está completo.** Verificación: **469 pruebas** (con RLS activo), guiones de navegador en verde y CI de GitHub. Detalle en el
  [historial](historial.md).
- **v1 (Flask)** congelada en el tag `v1-flask`.
- Cómo levantar y probar: [guias/desarrollo-v2.md](guias/desarrollo-v2.md).

## Qué sigue

Nada obligatorio: es un proyecto de portafolio. Si algún día hubiera un piloto real, la lista está en
`deploy/README.md` §5:
- dominio, Let's Encrypt y correo real;
- copia de respaldos fuera del sitio y GlitchTip;
- Django 6.2 LTS;
- revisión legal de `docs/legal/`.

## Pendientes y riesgos conocidos

- **GitHub, a mano:** activar *Secret scanning* y *Push protection*.
- **Django:** subir a 6.2 LTS antes del piloto (D18).
- **Contrato:** el texto es un borrador; la versión revisada por un abogado cambia `CONTRATO_VERSION` y todos los
  colegios deben aceptarla de nuevo (D58).
- **Despliegue (spec 010):** SMTP real y la IP real del cliente detrás del proxy (para axes y la auditoría).
- **Llaves:** se rotan con `rotar_llaves` (spec 008). Perder `INDICE_CIEGO_LLAVE` no pierde datos (se recalcula
  desde los RUT); perder **todas** las llaves de `CIFRADO_LLAVES` sí: guardarlas fuera del servidor (spec 010).
- **Piloto (ensayo):**
  - **dónde:** CT 117 `talent-piloto` en 10.51.79.16, solo por Tailscale;
  - **llaves** fuera del servidor, en `build/piloto/llaves/` del PC (ignorada por git); conviene una copia en un
    pendrive, nunca en el mini PC;
  - **certificado** de una CA propia; vence en 397 días;
  - **IP compartida:** la auditoría ve la IP del router de Tailscale.
- **Nómina al reinscribir:** reinscribir a alguien reemplaza su fecha de alta, así que no aparece en clases de su
  primer período que aún no tienen asistencia (research R4 de la spec 004). Si molesta en el piloto, guardar el
  historial de altas y bajas.
- **Contrato y legales:** borradores de portafolio (`docs/legal/`), sin revisión legal.
- **PC de desarrollo sin virtualización:** desde el cambio al Ryzen 5700X, SVM está apagado en la BIOS y Docker no
  arranca. La base de desarrollo corre en el mini PC (CT 116, ver la guía). Para volver a Docker local, activar SVM.
- **Fuera del código:**
  - candidato a colegio piloto;
  - revisión legal (plan §9);
  - marcar el incidente de GitGuardian como falso positivo.
