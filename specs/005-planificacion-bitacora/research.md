# Research: Planificación y bitácora

## R1. Dónde viven los modelos

- **Decision:** `Planificacion` y `Bitacora` en la app `clases` (D31 ya lo anticipaba), con servicios
  `planificaciones.py` y `bitacora.py` y un módulo de vistas `planificaciones.py`. La bitácora se escribe desde la
  pantalla de asistencia de la clase.
- **Rationale:** ambos cuelgan del taller y de la clase del año; una app más no aporta.

## R2. Un solo catálogo de estados: el de la revisión

- **Decision:** `estado` ∈ `borrador`, `enviada`, `observada`, `aprobada` (`TextChoices`). Transiciones:
  - borrador → enviada (enviar; exige los tres campos);
  - enviada → aprobada (aprobar, admin);
  - enviada | aprobada → observada (devolver con observación, admin);
  - observada → enviada (reenviar);
  - eliminar solo en borrador.
- **Rationale:** A-06 venía de dos vocabularios para una idea mal definida. La ejecución real de cada clase queda en
  la bitácora.
- **Alternatives considered:** conservar "No realizado/En desarrollo/Planificado" (ambiguo, no sirve para revisar).

## R3. Mes elegible

- **Decision:** `mes` entero 1–12; los meses elegibles son los que se cruzan con `anio.inicio`–`anio.termino`
  menos los que ya tienen planificación para el taller. Única por `(taller, mes)`; el año viene del taller.
- **Rationale:** F-09 y A-46 (la v1 forzaba "el siguiente" y mostraba "None" con los 10 meses usados).

## R4. Permisos

- **Decision:** reutilizar la regla de la spec 004 (R8): la administradora o el docente responsable del taller;
  cualquier otra persona, 404 auditado. Aprobar y devolver exigen `admin_colegio`.
- **Rationale:** una sola regla para todo lo que pertenece a un taller.

## R5. Bitácora cifrada, en su propia tabla

- **Decision:** `Bitacora(clase OneToOne, texto CampoCifrado, escrita_por)`. Guardar vacío la elimina. Mismas
  condiciones que la asistencia (no suspendida, hoy o antes, año no cerrado).
- **Rationale:**
  - es texto libre sobre una clase con niños: el aviso no basta (plan §3), y cifrarlo cuesta poco;
  - una tabla aparte deja `Clase` sin columnas cifradas y permite saber quién la escribió.
- **Alternatives considered:** un campo en `Clase` (como la v1), que mezcla calendario y contenido.

## R6. Control de nombres y RUT en los textos

- **Decision:** `textos.revisar(taller, **{campo: texto})` rechaza si algún texto, normalizado (sin tildes, minúsculas,
  espacios simples), contiene como palabras completas "<primer nombre> <primer apellido>" de un estudiante con
  inscripción activa en el taller, o calza con un RUT con guion (`\d{1,2}\.?\d{3}\.?\d{3} ?- ?[\dkK]`; el
  guion es obligatorio para no rechazar teléfonos u otros números de 9 dígitos). El mensaje nombra la
  coincidencia y sugiere iniciales.
- **Rationale:** convierte el aviso del plan §3 en un control verificable, sin falsos positivos frecuentes (un
  nombre suelto como "Rosa" o "Luz" no se rechaza).
- **Alternatives considered:**
  - solo el aviso: no deja nada que probar;
  - rechazar cualquier nombre de pila: demasiados falsos positivos;
  - un detector de entidades con IA: dependencia pesada y datos de niños hacia un tercero.
- **Límite conocido:** no detecta apodos, iniciales ni el nombre con el segundo apellido solo.

## R7. Grilla de la administradora

- **Decision:** `/planificaciones/` con el año en vista (spec 003): filas = talleres activos del año, columnas = meses
  del año, celda = estado con enlace; filtro `?estado=enviada`. Una consulta para las planificaciones del año,
  agrupadas en memoria.
- **Rationale:** SC-002 en una pantalla; con 30 talleres × 10 meses son 300 celdas.
