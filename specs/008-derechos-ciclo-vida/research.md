# Research: Derechos de los titulares y ciclo de vida

## R1. Dónde vive el código

- **Decision:** un paquete `talent/privacidad/` sin modelos, con:
  - `services/titulares.py` (datos, bloqueo, anonimización, menciones);
  - `services/retencion.py`, `services/exporte.py`, `services/eliminacion.py` y `services/llaves.py`;
  - `views.py` bajo `/privacidad/` (configuración, exporte completo y las acciones sobre un estudiante);
  - comandos `aplicar_retencion`, `eliminar_colegio` y `rotar_llaves`.
- **Rationale:** el ciclo de vida cruza todas las apps; juntarlo deja en un lugar lo que borra o anonimiza.

## R2. Suprimir = anonimizar

- **Decision:** `nombres = "Estudiante"`, `apellidos = "anonimizado"`, `curso = "—"`, sin RUT ni índice ni correo,
  `activo = False`, sin bloqueo, `anonimizado_en = ahora`; notas de sus asistencias en `NULL`; inscripciones activas
  dadas de baja. Se conservan presente/ausente y el motivo (categoría), que sin identidad no dicen de quién.
- **Rationale:** borrar la fila quitaría asistencias de los porcentajes históricos (cambian los informes ya
  entregados) y dejaría eventos de auditoría apuntando a nada. La ley acepta la anonimización como supresión si es
  irreversible: no queda dato que permita reidentificar.
- **Alternatives considered:** borrado en cascada; seudonimizar con una llave (reversible, no es supresión).

## R3. Bloqueo

- **Decision:** `bloqueado`, `bloqueo_motivo` (solicitud del titular, datos en verificación, otro) y
  `bloqueado_en`. Se excluye en:
  - la nómina (`asistencia.nomina`);
  - `inscribir` y los candidatos;
  - las cargas desde Excel (fila omitida);
  - los reportes (`reportes.services._asistencias`), los exportes y las alertas;
  - los inscritos que ve el docente.

  La ficha y la corrección siguen para la administradora.
- **Rationale:** bloquear es "suspender el tratamiento"; corregir es justamente lo que lo resuelve.

## R4. Menciones antes de anonimizar

- **Decision:** buscar en las bitácoras y planificaciones de los talleres en que estuvo inscrito el texto
  normalizado "<primer nombre> <primer apellido>" (la función `normalizar` del control de nombres, D38) y
  listarlas con enlace. No se editan solas.
- **Rationale:** reescribir texto libre automáticamente puede romper el sentido o fallar; la persona decide.

## R5. Retención

- **Decision:** `Colegio.retencion_anios` (1–10, por defecto 2). Un año vence si está **cerrado** y
  `anio + retención < año en curso` (2024 con 2 años vence en 2027). Al vencer:
  - se borran sus bitácoras y planificaciones;
  - sus asistencias quedan sin nota;
  - se anonimiza a quien tenga todas sus inscripciones en años vencidos.

  Un comando `aplicar_retencion` (prueba salvo `--aplicar`) recorre los colegios; la pantalla de privacidad usa la
  misma función para mostrar la vista previa.
- **Rationale:** plan §7 ("año en curso + 2 años", anonimizar al vencer). Solo años cerrados: un año abierto
  antiguo es un error de gestión que no debe costar datos.

## R6. Exporte completo

- **Decision:** POST con la contraseña actual (paso de seguridad adicional; un intento fallido queda como
  `exporte_completo` denegado). ZIP en memoria con un JSON por entidad, referencias por UUID y un `LEEME.txt`.
  - Incluye RUT y correo descifrados: es la devolución al responsable.
  - Incluye la auditoría del colegio.
  - `Cache-Control: no-store`.
- **Rationale:** plan §7 y §9.1. JSON conserva tipos y relaciones; un ZIP de CSV pierde tipos y anidación.

## R7. Eliminación del colegio

- **Decision:** `eliminar_colegio <uuid> --confirmar "<nombre>" [--sin-exporte] [--constancia ruta] [--aplicar]`:
  - exige el colegio **suspendido** y un evento `exporte_completo` exitoso (o `--sin-exporte`);
  - borra en orden de dependencias todos sus datos y sus invitaciones y membresías;
  - anonimiza las cuentas sin otra membresía y que no son del operador: correo `eliminada-<uuid>@cuentas.invalid`,
    nombre "Cuenta eliminada", sin clave, inactiva, sesiones invalidadas, sin MFA;
  - deja el colegio en estado `eliminado` con `eliminado_en`, porque la auditoría (inmutable) lo referencia;
  - registra `colegio_eliminado` e imprime la constancia (o la guarda en un archivo).
- **Rationale:** la auditoría es append-only (spec 001) y protege sus referencias; las cuentas aparecen como actor
  en ella, así que se vacían en vez de borrarse.

## R8. Rotación de llaves

- **Decision:** `rotar_llaves [--aplicar]` reescribe cada campo cifrado (`Estudiante.rut` y `correo`,
  `Asistencia.nota`, `Bitacora.texto`, `DispositivoTOTP.secreto`) con `update()`, que cifra con la primera llave
  de `CIFRADO_LLAVES`, y recalcula `rut_indice` con `INDICE_CIEGO_LLAVE`. Por colegio con `en_colegio`.
- **Rationale:** MultiFernet descifra con cualquier llave de la lista y cifra con la primera; reescribir basta.
  El índice ciego se recalcula siempre desde el RUT descifrado, así que cambiar su llave es seguro.
