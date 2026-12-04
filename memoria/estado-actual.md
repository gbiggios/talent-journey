# Estado actual

*Última actualización: 2026-12-04*

## Dónde estamos

- **v1 (Flask)** rescatada, auditada y congelada en el tag `v1-flask` (rama `main` del repo
  `github.com/gbiggios/talent-journey`). Funciona en local, pero varios flujos centrales están rotos
  ([auditoría](auditoria-2026-12.md)).
- **Decisión (D12–D17):** el producto pasa a ser un **SaaS multi-colegio en Django**. Se trabaja en la rama
  `v2-django`.
- Listos: constitución **v2.0.0**, [plan de seguridad](plan-seguridad.md) y [roadmap v2](roadmap.md). Aún no hay
  código Django ni specs creadas.
- Ley 21.719: entra en vigencia el **15-10-2027** (Ley 21.855). La meta es que el piloto ya la cumpla.

## Qué sigue

1. Spec **001 — Base Django y aislamiento**: proyecto, Docker Compose con Postgres, `Colegio` + `ColegioModel` +
   middleware, matriz de aislamiento, auditoría, cabeceras/CSP y CI de seguridad.
2. Spec 002 — Cuentas y acceso.

## Pendientes fuera del código

- Contactar al colegio original (o a otro) como candidato a piloto.
- Revisión legal del contrato de encargo y la política de privacidad antes del piloto (plan §9).
- En GitGuardian, marcar como falso positivo el incidente de las claves de demo.
