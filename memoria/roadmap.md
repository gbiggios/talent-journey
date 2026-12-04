# Roadmap

Orden de las specs. Cada una cierra hallazgos de la [auditoría](auditoria-2026-12.md). No se salta a una spec
posterior sin cerrar (o diferir explícitamente) la anterior.

**Por qué este orden:** primero que lo existente funcione (001); después migraciones, porque toda spec siguiente
cambia el esquema (002); el año escolar define cómo se guardan los datos que vienen (003); recién entonces cuentas,
cálculos y funciones nuevas; el despliegue al final, sobre algo estable.

| Spec | Nombre | Cierra | Estado |
|---|---|---|---|
| 001 | **Reparar flujos rotos** + base de pruebas con `pytest` | A-01…A-09, A-43, A-50, A-51, A-65 (parcial), A-66 | ⏳ siguiente |
| 002 | **Base de datos sólida**: Flask-Migrate, unicidad, política de borrado (desactivar en vez de borrar), FKs en SQLite, una sola credencial por usuario, catálogo de estados | A-62, A-10, A-11, A-12, A-14, A-17, A-06 (modelo) | planificada |
| 003 | **Año escolar**: periodo en planificaciones, inscripciones y talleres; vistas filtradas por año activo; cierre de año | A-30, F-09 (elegir mes) | planificada |
| 004 | **Cuentas y acceso**: cambio de clave obligatorio, inactivo bloquea, límite de intentos, política de claves, logout POST, RUT normalizado, reset por admin | A-20…A-25, F-08 | planificada |
| 005 | **Clases y asistencia correctas**: excluir suspendidas/futuras, suspensión completa, editar/eliminar clase, generar según horario, validaciones de asignación | A-40…A-42, A-44, A-45, A-15, A-16, F-10 | planificada |
| 006 | **Carga masiva y exportes**: Excel tolerante con resumen, plantilla servida por la app, hojas válidas | A-13, A-47, F-04 | planificada |
| 007 | **Reportes por alumno y por periodo** | F-01, F-02 | planificada |
| 008 | **Panel docente completo** | F-07, F-09 (resto) | planificada |
| 009 | **Panel admin**: indicadores, búsqueda, filtros, paginación, datos del taller | F-03, F-05, F-06, A-46, A-52, A-53 | planificada |
| 010 | **Listo para desplegar**: páginas de error, logging, WSGI, cookies seguras, TZ, README de despliegue, limpieza final | A-54, A-60, A-61, A-63, A-64, A-65 | planificada |
