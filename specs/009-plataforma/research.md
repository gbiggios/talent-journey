# Research: Plataforma

## R1. Contrato aceptado en el colegio

- **Decision:** `Colegio.contrato_version`, `contrato_aceptado_en` y `contrato_aceptado_por`, más un evento
  `contrato_aceptado` con la versión y la IP (la auditoría es el historial). La versión vigente es una constante
  (`CONTRATO_VERSION`) y el texto vive en una plantilla versionada. El `ColegioActivoMiddleware` redirige a
  `/contrato/` todo lo del colegio mientras la versión aceptada no sea la vigente.
- **Rationale:** un solo punto de control para todas las vistas; cambiar la versión obliga a aceptar de nuevo sin
  migrar datos.

## R2. Modo soporte de solo lectura

- **Decision:** modelo `AccesoSoporte` (colegio, operador, motivo, inicio, fin, cerrado_en), en la app `colegios`
  como `Membresia` (dato de plataforma sobre un colegio, no dato del colegio). Flujo:
  - el operador lo inicia desde la ficha del colegio en el panel de plataforma;
  - el middleware, para un operador con un acceso vigente en la sesión, usa una **membresía sintética de
    administradora** sin guardar y marca `request.soporte`;
  - en `process_view` rechaza (403 + evento) todo método que no sea GET/HEAD y las vistas de exporte, salvo
    terminar el soporte;
  - registra `soporte_pagina` por cada vista;
  - al vencer, lo cierra solo;
  - una franja en `base.html` lo muestra.
- **Rationale:** plan §8 (acceso temporal ≤ 1 h, motivo, auditado, visible). Solo lectura evita que el operador
  cambie datos que el colegio responde.
- **Alternatives considered:** que el operador se agregue una membresía real (deja rastro ambiguo y puede quedar
  olvidada); impersonar a la administradora (las acciones quedarían a su nombre).

## R3. Actividad visible para el colegio

- **Decision:** `/actividad/` (solo administradora): accesos de soporte arriba y eventos del colegio paginados de a
  50, filtrables por grupo (sesiones, estudiantes, asistencia, exportes, soporte, …). Se muestra actor, acción,
  recurso (tipo), resultado y fecha; el `detalle` no lleva datos personales (regla desde la spec 001).
- **Rationale:** plan §8 ("el administrador de cada colegio ve la auditoría de su colegio").

## R4. Límites del plan

- **Decision:** `talent/catalogos/services/limites.py` con `exigir_cupo_estudiantes(n)` y `exigir_cupo_talleres(anio,
  n)`, que lanzan `LimitePlan` (un `Rechazo`). Estudiantes activos = `activo=True` y no anonimizados; talleres =
  activos del año. Se aplican en crear y reactivar estudiante, en la carga (las filas a crear que exceden se omiten
  con motivo, en la revisión y al confirmar), y en crear, reactivar y copiar talleres. La importación de la v1 (la
  corre el operador) no se limita.
- **Rationale:** D15 guardó los límites desde la spec 001; un solo lugar para contar.

## R5. Paneles

- **Decision:** `talent/colegios/panel.py` con `indicadores_admin(request)` e `indicadores_docente(request)` sobre el
  año activo, reutilizando `reportes.services` (resumen del mes y alertas) y `clases.services.con_estado`. Número
  fijo de consultas.
- **Rationale:** F-06 y F-07; la regla del porcentaje sigue en un solo lugar (D44).

## R6. "Todos presentes"

- **Decision:** no se agrega nada: desde la spec 004 la pantalla de pasar lista parte con todos marcados presentes
  (los que no tienen registro) y el docente cambia solo las ausencias. Se agrega una prueba que lo fija.
- **Rationale:** F-07 ya estaba cubierto; un botón extra no aporta.

## R7. Umbral por colegio

- **Decision:** `Colegio.umbral_alerta` (1–100, 75 por defecto) en `/configuracion/`; `reportes.services.umbral_de`
  recibe el valor por defecto del colegio. La página muestra además plan, uso y contrato.

## R8. Recuperar la clave sin clave previa

- **Decision:** `RecuperarClaveForm.get_users` acepta cuentas activas con clave inutilizable **si tienen una
  membresía vigente** (docentes importados de la v1). La administradora usa el mismo formulario para enviar el enlace
  a un docente desde "Personas" (evento `clave_enlace_enviado`).
- **Rationale:** Django excluye las cuentas sin clave porque suelen ser de SSO; aquí no hay SSO y las cuentas
  vaciadas al eliminar un colegio (D56) quedan inactivas, así que siguen fuera.

## R9. Listas

- **Decision:** talleres con `q` (nombre o docente), `estado` (activos, inactivos, todos), 25 por página y
  `Count` de inscripciones activas; personas con `q` y 25 por página. Los enlaces de página arman la consulta con
  `urlencode` de los filtros vigentes.
