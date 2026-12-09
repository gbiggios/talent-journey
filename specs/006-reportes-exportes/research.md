# Research: Reportes y exportes

## R1. Dónde vive el código

- **Decision:** un paquete nuevo `talent/reportes/` sin modelos:
  - `services.py`: los cálculos (resumen por taller, informe de un taller, alertas, asistencia de un estudiante);
  - `exportes.py`: neutralización de fórmulas, nombres de hoja, armado de `.xlsx` y CSV y la respuesta de descarga;
  - `views.py`: vistas, formulario del período y `urlpatterns` bajo `/reportes/`.
- **Rationale:** los informes leen de `catalogos` y `clases` pero no les pertenecen; sin modelos no necesita estar
  en `APPS_DE_COLEGIO` y los datos siguen aislados porque toda consulta pasa por `ColegioManager`.
- **Alternatives considered:** sumarlo a `clases` (la app ya mezcla calendario, asistencia y planificación).

## R2. El informe del taller reemplaza al resumen de la spec 004

- **Decision:** `/reportes/taller/<uuid>/` reemplaza a `/clases/taller/<uuid>/resumen/`. `resumen_taller` pasa a
  `reportes.services.informe_taller(taller, desde, hasta)` con las ausencias justificadas y sin justificar; los
  enlaces de "Mis talleres", el detalle del taller y las clases del taller apuntan al informe.
- **Rationale:** dos páginas casi iguales se separan con el tiempo. La regla del porcentaje (A-40) queda en un solo
  lugar.

## R3. Período

- **Decision:** el informe trabaja sobre el **año en vista** (spec 003) y un período `desde`–`hasta` dentro de sus
  fechas. Por defecto, del inicio del año a hoy (o al término, si ya pasó). Un selector de mes llena el rango con
  ese mes recortado al año. `desde > hasta` o fuera del año → error en el formulario y período por defecto.
- **Rationale:** F-02 pide año y rango; el mes es el caso más común y no merece otra pantalla.

## R4. Justificada y sin justificar

- **Decision:** se deriva del `motivo` de la spec 004: `sin_informar` = sin justificar; `salud`, `familiar` y
  `otro` = justificada. Sin campo nuevo.
- **Rationale:** F-01 pide "justificado explícito"; el dato ya existe como categoría cerrada y no requiere migrar.

## R5. Alertas

- **Decision:** umbral 75 % por defecto (`?umbral=` entre 1 y 100; otro valor → defecto) y mínimo de **3** clases
  registradas. Solo inscripciones activas de estudiantes activos. Se calculan en el mismo período que el informe.
- **Rationale:** con 1 o 2 clases un porcentaje bajo es ruido; 75 % es el criterio habitual de asistencia mínima en
  Chile para promoción, conocido por los colegios.
- **Alternatives considered:** umbral por colegio (requiere la configuración de la spec 009).

## R6. Consultas

- **Decision:** cada informe usa un número fijo de consultas agregadas (`values().annotate(Count(..., filter=Q()))`)
  y combina en memoria: asistencias por taller, por taller y estudiante, y clases por taller. Nada de consultas por
  fila.
- **Rationale:** 30 talleres × 30 estudiantes × 40 clases son unas 36.000 asistencias al año; agregadas en la base
  responden en milisegundos.

## R7. Formatos y biblioteca

- **Decision:** `openpyxl` para `.xlsx` (ya prevista en `memoria/stack-tecnologico.md`) y `csv` de la biblioteca
  estándar. El CSV va en UTF-8 con BOM y separador `;`, que es lo que espera Excel configurado en español; así se
  ven bien las tildes y las columnas.
- **Rationale:** sin BOM Excel abre el UTF-8 como Latin-1; con `,` mete todo en una columna en configuración
  regional chilena.

## R8. Inyección de fórmulas

- **Decision:** una función `celda(valor)` aplicada a **todo** valor exportado: los textos que empiezan con `=`,
  `+`, `-`, `@`, tabulador o retorno de carro llevan un apóstrofo delante (OWASP, CSV Injection); además se quitan
  los caracteres de control que `openpyxl` rechaza. Los enteros pasan como números.
- **Rationale:**
  - `openpyxl` guarda como fórmula cualquier texto que empieza con `=`;
  - en el CSV, Excel interpreta `=`, `+`, `-` y `@` al abrirlo;
  - un nombre de docente lo escribe el propio docente, y desde la spec 007 los estudiantes vendrán de un Excel
    externo: son entradas no confiables;
  - un carácter de control en un nombre haría fallar `openpyxl` (error 500), el mismo tipo de error que A-47.

## R9. Nombres de hoja y de archivo (A-47)

- **Decision:**
  - `nombre_hoja(texto, usados)`: reemplaza `[ ] : * ? / \` por `-`, quita apóstrofos en los extremos, recorta a
    31 caracteres, usa "Taller" si queda vacío, evita "History" (reservado por Excel) y agrega " (2)", " (3)"…
    sin pasar de 31 si se repite sin distinguir mayúsculas;
  - el nombre del archivo es `slugify` del informe, el taller y el período (sin nombres de estudiantes) y va en la
    cabecera con `content_disposition_header` de Django, que codifica lo no ASCII (RFC 6266).
- **Rationale:** cada punto corresponde a un error real de la v1 o a una regla de Excel que hace fallar la apertura.

## R10. Auditoría y caché

- **Decision:** una acción nueva `exporte_descargado` con `detalle = {informe, formato, desde, hasta, filas}`
  (más `umbral` en las alertas) y el taller o el año como recurso. Respuesta con `Cache-Control: no-store`.
  Ver un informe en pantalla no se audita (no saca datos del sistema).
- **Rationale:** plan §8 ("todo exporte e importación"); `no-store` evita que el archivo quede en cachés
  intermedias o del navegador compartido.

## R11. Qué se exporta

- **Decision:** nombre, apellidos y curso del estudiante; taller y docente; conteos y porcentaje. Una hoja final
  "Acerca de" con el colegio, el período, quién lo generó, cuándo, y el aviso "Contiene datos de estudiantes: no lo
  compartas fuera del colegio". Sin RUT, correo, notas ni bitácoras.
- **Rationale:** minimización (plan §3); el aviso recuerda que el archivo sale del sistema con datos de NNA.
