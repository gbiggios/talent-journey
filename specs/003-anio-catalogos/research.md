# Research: Año escolar y catálogos

## R1. Índice ciego del RUT

- **Decision:** `rut_indice = HMAC-SHA256(INDICE_CIEGO_LLAVE, "<colegio_id>:<rut_normalizado>")` en hexadecimal,
  con unicidad (`colegio`, `rut_indice`) solo cuando el RUT viene informado (índice parcial). El RUT va además
  cifrado con `CampoCifrado` (para mostrarlo). La búsqueda exacta calcula el mismo HMAC.
- **Rationale:**
  - permite unicidad y búsqueda sin descifrar (FR-008);
  - la llave es distinta de la de cifrado y de la de auditoría (una filtración de una no compromete las otras);
  - **incluir el colegio** impide cruzar índices entre colegios si la base se filtra (no se puede deducir que el
    mismo niño está en dos colegios).
- **Alternatives considered:**
  - HMAC sin el colegio: permite enlazar entre colegios;
  - descifrar todo para buscar: no escala y expone los datos en memoria;
  - pgcrypto en la base: la llave quedaría al alcance de la base.
- **Límite conocido:** no hay búsqueda por fragmentos del RUT (aceptado en la spec).

## R2. RUT

- **Decision:** `talent/core/rut.py` con estas funciones:
  - `normalizar`: quita puntos y espacios y pone la K en mayúscula; acepta el RUT con o sin guion;
  - `validar`: dígito verificador módulo 11;
  - `formatear`: muestra `12.345.678-5`.
- **Rationale:** FR-007; un solo lugar para las reglas.

## R3. Año escolar

- **Decision:** `AnioEscolar(ColegioModel)` con `anio`, `inicio`, `termino` y `estado`
  (`preparacion` | `activo` | `cerrado`).
  - **Restricciones:** únicos (`colegio`, `anio`) y un único activo por colegio (índice parcial).
  - **Activar:** en una transacción con `select_for_update` sobre los años del colegio; el activo anterior pasa a
    cerrado.
  - **Año que se muestra:** el de la sesión (`anio_vista`, elegido con un selector y validado contra el colegio
    activo) o, si no hay, el activo.
  - **Solo lectura:** los servicios rechazan los cambios en años cerrados (`AnioCerrado`), y las vistas no muestran
    los botones.
- **Rationale:** FR-001 a FR-004; un índice parcial garantiza "un activo" incluso con concurrencia.

## R4. Choques de horario

- **Decision:** dos bloques chocan si son del mismo día y `inicio < otro_fin` y `otro_inicio < fin` (bloques que solo
  se tocan no chocan).
  - **Consultas:** se filtran los bloques del mismo año, de talleres activos, de otro taller, y que compartan sala
    (choque de sala) o docente (choque de docente).
  - **Inscripción:** los bloques del taller contra los bloques de los talleres en que la persona tiene inscripciones
    activas ese año.
  - **Carreras:** los cambios de horario se serializan por año (`select_for_update` sobre el `AnioEscolar`) y las
    inscripciones por taller (`select_for_update` sobre el `Taller`), así el cupo no se puede pasar.
- **Rationale:** FR-014, FR-017, sin condiciones de carrera.

## R5. Docente = membresía

- **Decision:** `Taller.docente` → FK a `Membresia` (`PROTECT`); el formulario ofrece solo las membresías activas
  del colegio.
  - **Mis talleres:** el docente ve `taller.docente.usuario == request.user`.
  - **Taller ajeno:** responde 404 y genera un evento `acceso_rol_denegado`.
- **Rationale:** minimización (sin ficha de docente con RUT o teléfono); la spec 002 ya maneja las personas.

## R6. Organización del código

- **Decision:** la app `catalogos` crece así:
  - **servicios:** un paquete `services/` con `salas.py` (lo que había), `anios.py`, `estudiantes.py` y
    `talleres.py`;
  - **vistas, formularios y URLs:** `anios.py`, `estudiantes.py`, `talleres.py` y `mis_talleres.py` (mismo patrón
    que `colegios/personas.py`).
- **Rationale:** módulos chicos por área, lógica fuera de las vistas (constitución X).

## R7. Búsqueda y paginación

- **Decision:** `Paginator` de Django (50 por página).
  - **Por nombre:** `icontains` sobre nombres y apellidos.
  - **Por RUT:** si el texto parece un RUT completo válido, se busca por índice ciego.
  - **Candidatos para inscribir:** se buscan con htmx (`hx-get` con retardo), devolviendo un fragmento con hasta 10
    estudiantes activos que no estén inscritos.
- **Límite conocido:** la búsqueda distingue tildes ("Martin" no encuentra "Martín"). La extensión `unaccent` de
  Postgres requiere privilegios de superusuario en la base; se evaluará en la spec 009 (búsqueda y paginación).

## R8. Copiar talleres

- **Decision:** servicio transaccional `copiar_talleres(origen, destino)`:
  - el destino debe estar en preparación;
  - se omiten los talleres cuyo nombre ya existe;
  - se copian los bloques validando los choques y se omiten los que chocan;
  - se devuelve un resumen de lo copiado y lo omitido;
  - el origen por defecto es el año activo (o el cerrado más reciente).
- **Rationale:** FR-005, SC-001.
