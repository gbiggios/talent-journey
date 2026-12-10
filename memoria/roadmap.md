# Roadmap

## v2 — SaaS multi-colegio en Django (rama `v2-django`)

Cada spec indica qué controles del [plan de seguridad](plan-seguridad.md) implementa (tabla §13) y qué hallazgos de
la [auditoría v1](auditoria-2026-12.md) resuelve. No se salta a una spec posterior sin cerrar (o diferir
explícitamente) la anterior.

**Por qué este orden:**
- el aislamiento y la seguridad base van primero, porque todo lo demás se construye encima;
- después las cuentas, porque nadie entra sin ellas;
- luego el dominio, en el orden en que un colegio lo usa;
- la importación desde la v1 y el ciclo de vida de los datos, antes de abrir la plataforma;
- el despliegue del piloto al final.

| Spec | Nombre | Incluye | De la auditoría v1 | Estado |
|---|---|---|---|---|
| 001 | **Base Django y aislamiento** | Proyecto Django + Docker Compose (Postgres), settings por entorno, `Colegio` (plan/límites/estado), `ColegioModel`/manager/middleware, matriz de aislamiento, auditoría base, cabeceras/CSP, páginas de error en español, CI de seguridad | A-24, A-60, A-61, A-62, A-64, A-66 | ✅ 2026-12-04 |
| 002 | **Cuentas y acceso** | Membresías y roles por colegio, invitaciones, Argon2, MFA para admins, axes, sesiones, recuperación de clave, desactivar | A-14, A-17, A-20…A-23, A-25 | ✅ 2026-12-04 |
| 003 | **Año escolar y catálogos** | `AnioEscolar`, docentes, estudiantes (cifrado de campo), salas, talleres (objetivo, cupo, horario), inscripciones por año, desactivar en vez de borrar | A-02, A-10…A-12, A-15, A-30, A-53, F-05 | ✅ 2026-12-04 |
| 004 | **Clases y asistencia** | Generar clases según el horario, crear/editar/suspender/reactivar, pasar lista (docente y admin) sobre la nómina vigente, motivo de inasistencia por categoría, % que excluye suspendidas y futuras | A-01, A-03, A-07, A-16, A-40…A-45, F-10 | ✅ 2026-12-04 |
| 005 | **Planificación y bitácora** | Planificación por año y mes elegible, estados de catálogo, revisión del admin, bitácora con avisos de privacidad | A-04…A-06, A-46, F-09 | ✅ 2026-12-04 |
| 006 | **Reportes y exportes** | Informe por taller/mes/periodo, asistencia por alumno, alertas de baja asistencia, exportes seguros y auditados | A-47, F-01, F-02 | ✅ 2026-12-09 |
| 007 | **Carga masiva e importación desde v1** | Excel tolerante con resumen, plantilla servida por la app, importador de una BD v1 a un colegio | A-13, F-04 | ✅ 2026-12-09 |
| 008 | **Derechos de titulares y ciclo de vida** | Exportar/rectificar/bloquear/anonimizar un estudiante, retención configurable, baja de colegio con exporte y eliminación | — | ✅ 2026-12-09 |
| 009 | **Plataforma** | Alta de colegio con aceptación del contrato, panel de superadmin, modo soporte auditado, planes y límites, panel del colegio con indicadores, búsqueda y paginación | A-52, F-03, F-06, F-07, F-08 | ✅ 2026-12-09 |
| 010 | **Despliegue del piloto** | Servidor endurecido, TLS, RLS en Postgres, respaldos cifrados con prueba de restauración, monitoreo, escaneo ZAP, simulacro de incidente, documentos legales | A-63 | ✅ 2026-12-09 (ensayo) |

Los hallazgos de la v1 que no aparecen (A-08, A-09, A-50, A-51, A-54, A-65) son de código que no pasa a la v2; su
lección queda en los principios IV y VIII de la constitución.

## v1 — Flask (congelada)

Tag `v1-flask`. No recibe funciones nuevas. El roadmap de reparación de la v1 (specs 001–010 en Flask) quedó
descartado por D12.
