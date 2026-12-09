# Contrato de interfaz: rutas web (spec 006)

**Roles:**
- "admin o docente" = la administradora ve todos los talleres del año; el docente, solo los suyos;
- "admin o responsable" = la administradora o el docente responsable del taller; otra persona del colegio → 404
  auditado;
- recurso de otro colegio → 404 auditado.

**Parámetros comunes (GET):** `desde`, `hasta` (AAAA-MM-DD), `mes` (1–12, reemplaza el rango), `umbral` (1–100,
por defecto 75), `anio` (UUID; cambia el año en vista). Exportes: `formato` = `xlsx` (por defecto) o `csv`; otro
valor → 400.

| Método | Ruta | Rol | Resultado |
|---|---|---|---|
| GET | `/reportes/` | admin o docente | Informe general: talleres del año con realizadas, pendientes, suspendidas, % y en alerta |
| GET | `/reportes/exportar/` | admin o docente | `.xlsx` (Resumen + una hoja por taller + Acerca de) o CSV (resumen) |
| GET | `/reportes/taller/<uuid>/` | admin o responsable | Informe del taller por estudiante |
| GET | `/reportes/taller/<uuid>/exportar/` | admin o responsable | `.xlsx` (taller + Acerca de) o CSV |
| GET | `/reportes/alertas/` | admin o docente | Estudiantes bajo el umbral |
| GET | `/reportes/alertas/exportar/` | admin o docente | `.xlsx` o CSV de las alertas |

Descargas: `Content-Disposition: attachment` con el nombre codificado y `Cache-Control: no-store`.

Cambios en rutas existentes:
- **se elimina** `/clases/taller/<uuid>/resumen/` (`clases:resumen`), reemplazada por `reportes:taller`;
- `/estudiantes/<uuid>/` suma la asistencia por taller y el total por año;
- el menú suma "Reportes" (administradora y docente).

**Matriz de aislamiento:** se agregan `reportes:taller` y `reportes:exportar_taller`; sale `clases:resumen`.
