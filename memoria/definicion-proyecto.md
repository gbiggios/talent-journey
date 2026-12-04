# Definición del proyecto

## Qué es

**Talent Journey** es una plataforma web (SaaS) para que **colegios** gestionen sus talleres extraprogramáticos
(ACLE): docentes, estudiantes, salas, talleres, clases, asistencia, bitácoras, planificaciones mensuales y reportes.
Cada colegio trabaja en su propio espacio, aislado de los demás.

## Historia

- **v1 (2024):** proyecto de título de **Analista Programador, INACAP**, en Flask, hecho para un solo colegio real
  y desplegado en Render + AWS RDS. Rescatado, auditado y congelado en el tag `v1-flask` (2026-12-04).
- **v2 (2026→):** reescritura en Django como SaaS multi-colegio (D12), con seguridad y protección de datos de menores
  como requisito central (D17, [plan de seguridad](plan-seguridad.md)).

## Usuarios

- **Superadmin de plataforma:** da de alta colegios, gestiona planes y presta soporte con acceso temporal auditado.
  No navega los datos de los colegios por defecto.
- **Administrador de colegio** (coordinación ACLE / UTP): gestiona docentes, estudiantes, salas, talleres, clases,
  asistencia, planificaciones y reportes de **su** colegio; invita usuarios; atiende los derechos de los titulares.
- **Docente** (monitor del taller): ve solo sus talleres; pasa lista, escribe la bitácora y la planificación mensual.

Un usuario puede pertenecer a más de un colegio (por ejemplo, un monitor que trabaja en dos), con un rol en cada uno.

## Objetivos

1. **Aislamiento total entre colegios**, verificado por pruebas automatizadas y reforzado en la base de datos.
2. **Cumplir la Ley 21.719** desde el piloto: minimización, cifrado, auditoría, retención y derechos de los titulares.
3. Todo flujo que la interfaz ofrece funciona de punta a punta y tiene prueba.
4. Soporta varios años escolares sin perder ni pisar datos.
5. Reportes correctos (por taller, mes, alumno y periodo) y exportables.
6. Que un colegio nuevo pueda partir solo: alta, invitación de su equipo e importación de estudiantes desde Excel.

## Alcance del piloto

Uno a tres colegios, gratis (D15), en español, web responsive (computador y celular).

## No-objetivos (por ahora)

- Cobro y facturación: el modelo de datos queda preparado, pero no hay integración de pagos.
- Portal para apoderados o estudiantes.
- App móvil nativa o SPA (D16). Una API para una app del docente se evalúa con su propia spec.
- Integración con sistemas externos (SIGE, libro de clases digital).
- Datos de salud, fotos, calificaciones o datos de apoderados ([plan de seguridad §3](plan-seguridad.md)).
