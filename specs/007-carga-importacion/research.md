# Research: Carga masiva e importación desde la v1

## R1. Dónde vive el código

- **Decision:**
  - la carga de Excel en `talent/catalogos/` (es de estudiantes): servicio `services/carga.py` y vistas
    `carga.py` bajo `/estudiantes/carga/`;
  - la lectura segura de `.xlsx` y el límite de subida en `talent/core/` (`planillas.py`, `subidas.py`), porque
    sirven a cualquier carga futura;
  - la importación de la v1 en un paquete propio `talent/importacion/` con el comando `importar_v1`.
- **Rationale:** la importación toca casi todas las apps; aislarla deja claro que es una herramienta de plataforma.

## R2. Dos pasos sin guardar nada en el servidor

- **Decision:** la revisión arma la lista de filas válidas y la manda de vuelta en el formulario de confirmación
  como un token Fernet (las llaves de `CIFRADO_LLAVES`), que lleva el propósito, el colegio, el usuario y las filas.
  Al confirmar se descifra con TTL de 30 minutos, se comprueban colegio, usuario y propósito, y **se vuelve a
  validar** cada fila contra la base.
- **Rationale:**
  - el plan §6 exige procesar en memoria y no guardar el archivo;
  - guardarlo en la sesión dejaría RUT en claro en la tabla de sesiones;
  - pedir subirlo dos veces es mala experiencia;
  - Fernet autentica: el navegador no puede leer ni alterar el contenido.
- **Alternatives considered:** archivo temporal en disco (contra el plan); sesión (datos en claro); una sola etapa
  sin revisión (F-04 pide validación previa).

## R3. Subidas solo en memoria

- **Decision:** `FILE_UPLOAD_HANDLERS` con un único manejador propio que guarda en memoria y descarta el archivo al
  pasar de 2 MB (marca la petición para mostrar el mensaje). Así ningún archivo se escribe en disco, sea del tamaño
  que sea.
- **Rationale:** con los manejadores de Django, un archivo de más de 2,5 MB va a un temporal en disco antes de que
  la vista pueda rechazarlo.

## R4. Leer el `.xlsx` con defensas

- **Decision:** antes de `openpyxl`:
  - comprobar que es un ZIP con `xl/workbook.xml`;
  - rechazar si trae `xl/vbaProject.bin` (macros);
  - rechazar si el contenido descomprimido supera 30 MB (bomba ZIP).

  Luego `load_workbook(read_only=True, data_only=True)`: valores calculados, nunca fórmulas. Primera hoja; la
  primera fila con datos es el encabezado; hasta 2.000 filas de datos y 20 columnas. Cualquier error de lectura se
  traduce a "no es un Excel válido".
- **Rationale:** el archivo es una entrada no confiable; cada defensa corresponde a una forma conocida de tirar el
  servidor o de colar contenido activo.

## R5. Columnas tolerantes

- **Decision:** los encabezados se normalizan (sin tildes, minúsculas, sin espacios, guiones ni guiones bajos) y se
  buscan en una tabla de sinónimos:
  - nombres: `nombres`, `nombre`;
  - apellidos: `apellidos`, `apellido`, o `apellidopaterno` + `apellidomaterno` (la planilla de la v1);
  - curso: `curso`;
  - RUT: `rut`, `rutestudiante`;
  - correo: `correo`, `correoinstitucional`, `email`.

  Las columnas que no se reconocen se ignoran y se informan.
- **Rationale:** A-13 (columnas mal nombradas → `KeyError`) y reusar las planillas que el colegio ya tiene.

## R6. Qué pasa con cada fila

- **Decision:**
  - con RUT que existe en el colegio → **se actualiza** (nombres, apellidos, curso y, si la celda trae algo, el
    correo; un inactivo se reactiva) o **sin cambios**;
  - con RUT nuevo → **se crea**;
  - sin RUT y con un estudiante del mismo nombre y apellidos (sin distinguir tildes ni mayúsculas) → **omitida**
    ("ya existe; agrega el RUT para actualizarlo");
  - sin RUT y sin coincidencia → **se crea**;
  - repetida dentro del archivo (mismo RUT, o mismo nombre sin RUT) → **omitida**.

  Al confirmar se vuelve a decidir cada fila contra la base (si en el intertanto otra persona registró el RUT,
  la fila lo actualiza en vez de duplicarlo) y se aplica fila por fila con `savepoint`: si aun así una choca, se
  omite y las demás siguen.
- **Rationale:** F-04 pide actualizar existentes; sin RUT no hay forma segura de saber si dos "Martina Soto" son la
  misma persona, así que no se adivina.

## R7. Auditoría de la carga

- **Decision:** un evento `estudiantes_importados` por carga confirmada con `filas`, `creados`, `actualizados`,
  `sin_cambios`, `omitidos` y las listas de UUID creados y actualizados. No un evento por estudiante.
- **Rationale:** plan §8 ("todo exporte e importación"); 500 eventos sueltos esconden el hecho importante.

## R8. Importación de la v1: comando de plataforma

- **Decision:** `manage.py importar_v1 RUTA --colegio <uuid o nombre> --anio 2024 [--inicio --termino] [--aplicar]`.
  - Sin `--aplicar` todo corre en una transacción que se revierte al final y se imprime el resumen.
  - Abre el SQLite en solo lectura (`mode=ro`) y verifica que estén las tablas y columnas de la v1.
  - El año se crea **cerrado** si no existe (es historial); si existe, no puede tener talleres.
- **Rationale:** el operador ve el efecto antes de escribir; una base de la v1 no se sube por la web (es un archivo
  completo de otro sistema y la importación crea cuentas).

## R9. Mapeo de la v1

| v1 | v2 | Notas |
|---|---|---|
| `sala` | `Sala` | Se reutiliza si ya hay una con el mismo nombre |
| `docente` | `Usuario` + `Membresia` docente | Usuario por correo (se reutiliza si existe), sin clave; RUT, teléfono y claves no se importan |
| `taller` | `Taller` + `BloqueHorario` | `horario` "Lunes 17:00-18:00" → bloque; si no se entiende, sin bloque y aviso; nombre repetido → " (2)" |
| `estudiantes` | `Estudiante` | Apellidos = paterno + materno; RUT inválido → sin RUT; RUT existente → se reutiliza; correo inválido → sin correo |
| `estudiante_taller` | `Inscripcion` | Alta al inicio del año, activa |
| `clase` | `Clase` | Horario del bloque del taller (o 16:00–17:00 con aviso); suspendida → motivo "otro"; dos el mismo día → una |
| `clase.comentario_bitacora` | `Bitacora` | Cifrada; se cuentan las que nombran a un inscrito (control de la spec 005) para revisarlas |
| `asistencia_estudiante` | `Asistencia` | Ausente con justificación → motivo por palabras clave (salud, familiar u otro) y el texto en la nota cifrada (200 caracteres); sin justificación → "sin informar" |
| `planificacion` | `Planificacion` | Mes por nombre; estado **borrador** (la v1 no tenía revisión, D37); mes repetido → la primera |
| `user` | — | No se importa |

- **Rationale:** cada fila llega con las mismas reglas que si se hubiera creado en la v2; lo que no se puede
  traer limpio se informa, no se inventa.

## R10. Auditoría de la importación

- **Decision:** un evento `importacion_v1` en el colegio, sin actor (lo corre el operador desde la consola), con
  los conteos y el año. Solo cuando se aplica.
