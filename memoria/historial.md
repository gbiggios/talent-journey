# Historial

Lo más nuevo arriba. Cada entrada: qué se hizo, cómo se verificó y qué quedó pendiente.

## 2026-12-04 — Rescate y publicación (antes de Spec Kit)

**Hecho**
- Clonado el repo original, base en `master` (D01). Fuera del repo: `venv/` (~21 mil archivos), `__pycache__`, `.env`.
- Configuración por `.env` + SQLite local (D02, D03); `requirements.txt` en UTF-8 solo con lo usado; `seed.py` con un
  año escolar de demo (4 talleres, 3 docentes, 24 estudiantes, clases semanales marzo→hoy, planificaciones).
- Eliminado código muerto: carpetas `backup/`, 13 plantillas sin uso, módulo `gestion_bitacora`, rutas sin enlaces,
  scripts de `Utilites/` (tenían RUTs reales).
- Reparado: jQuery/Bootstrap cargaban después del JS de cada vista (modales y AJAX no funcionaban); CSRF faltante en
  Tomar asistencia, Perfiles y AJAX; Perfiles (500 tras guardar, validaciones); carga de estudiantes por taller (AJAX);
  editar taller y carga Excel solo POST; cambiar contraseña (plantilla inexistente); suspender clase sin correo
  configurado (500); justificación vacía mostraba "None"; informe general (año fijo 2024, meses en inglés, Excel que
  no promediaba el mes, "—" en meses sin clases).
- Seguridad: `/admin` completo solo para admin (D05); control por propiedad del docente (D06); sin sesión → login.
- Publicado como `github.com/gbiggios/talent-journey` (D04, D07, D08) con README y 6 capturas (`docs/capturas/`).

**Verificado**
- Pruebas con `app.test_client()` y CSRF real: las 48 rutas de `/admin` dan 403 al docente y redirigen al login sin
  sesión; perfiles, editar taller, carga Excel, AJAX de estudiantes, tomar asistencia y control por propiedad.
- Recorrido de enlaces de todas las páginas sin errores 500.
- Clon limpio siguiendo el README: crea la BD y entra con la clave generada. `detect-secrets` sin hallazgos.

**Pendiente**
- Las pruebas de ese día eran scripts sueltos (no versionados): pasarlas a `pytest` en la Spec 001.
- Todo lo de la [auditoría](auditoria-2026-12.md).
