# Estado actual

*Última actualización: 2026-12-04*

## Dónde estamos

- **v2 (SaaS en Django), rama `v2-django`:** la **spec 001 — Base Django y aislamiento — está cerrada.** Incluye:
  - colegios y membresías, con aislamiento falla-cerrada;
  - salas como primera entidad por colegio;
  - auditoría inmutable;
  - CSP estricta y páginas de error en español;
  - CI de seguridad.

  Verificación: 55 pruebas en verde, guion de navegador (14/14) y CI local completo. Detalle en el
  [historial](historial.md).
- **v1 (Flask)** congelada en el tag `v1-flask` (y en `main` hasta la fusión).
- Cómo levantar y probar: [guias/desarrollo-v2.md](guias/desarrollo-v2.md).

## Qué sigue

1. Spec **002 — Cuentas y acceso**:
   - invitaciones por correo (adiós a que el operador fije claves);
   - MFA para administradores;
   - bloqueo por intentos (django-axes);
   - recuperación de clave;
   - cierre de sesiones al cambiar la clave.

## Pendientes y riesgos conocidos

- **Riesgo aceptado hasta la spec 002:** sin bloqueo por intentos ni MFA (solo hay entorno local).
- **CI:** está escrito pero aún no corre en GitHub hasta hacer push de la rama. Revisar el primer run.
- **GitHub, a mano:** activar *Secret scanning* y *Push protection* (quickstart de la spec 001).
- **Django:** subir a 6.2 LTS cuando salga (abril 2027), antes del piloto (D18).
- **Fuera del código:**
  - candidato a colegio piloto;
  - revisión legal (plan §9);
  - marcar el incidente de GitGuardian como falso positivo.
