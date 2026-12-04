# Estado actual

*Última actualización: 2026-12-04*

## Dónde estamos

- **v2 (SaaS en Django), rama `v2-django`.** Specs cerradas:
  - **001**: base multi-colegio con aislamiento, salas, auditoría inmutable, CSP y CI;
  - **002**: cuentas y acceso. Invitaciones, MFA obligatorio para administradoras y operador, bloqueo por intentos,
    recuperación y cambio de clave, gestión de "Personas" y sesiones que vencen.

  Verificación: **127 pruebas**, guiones de navegador en verde y CI de GitHub. Detalle en el
  [historial](historial.md).
- **v1 (Flask)** congelada en el tag `v1-flask`.
- Cómo levantar y probar: [guias/desarrollo-v2.md](guias/desarrollo-v2.md).

## Qué sigue

1. Spec **003 — Año escolar y catálogos**:
   - `AnioEscolar`;
   - docentes, estudiantes con **cifrado de campos** (RUT, correo) e índice ciego;
   - talleres (objetivo, cupo, horario);
   - inscripciones por año;
   - desactivar en vez de borrar.

## Pendientes y riesgos conocidos

- **GitHub, a mano:** activar *Secret scanning* y *Push protection*.
- **Django:** subir a 6.2 LTS antes del piloto (D18).
- **Despliegue (spec 010):** SMTP real y la IP real del cliente detrás del proxy (para axes y la auditoría).
- **Fuera del código:**
  - candidato a colegio piloto;
  - revisión legal (plan §9);
  - marcar el incidente de GitGuardian como falso positivo.
