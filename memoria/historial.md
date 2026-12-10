# Historial

Lo más nuevo arriba. Cada entrada: qué se hizo, cómo se verificó y qué quedó pendiente.

## 2026-12-09 — Spec 010 (v2): Despliegue del piloto (ensayo) ✅

Spec: [`specs/010-despliegue-piloto/`](../specs/010-despliegue-piloto/spec.md). Aplica el plan de seguridad
§6–§10. **Con esto el roadmap v2 queda completo.**

**Hecho**
- **En la app:**
  - **RLS** forzado en las 12 tablas de colegio (D65);
  - IP real tras el proxy (D66);
  - comando `vigilar` y errores 500 por correo (D68);
  - gunicorn y ajustes de producción;
  - CI con un rol sin superusuario.
- **Infraestructura como código** en `deploy/`:
  - `aprovisionar.sh` y `desplegar.sh`;
  - nginx (TLS 1.2+, límite de tasa en `/entrar/`, solo el router de Tailscale);
  - nftables;
  - unidades y temporizadores systemd (respaldo, retención, vigilancia, sesiones);
  - respaldo y prueba de restauración.
- **Piloto en línea:** CT 117 `talent-piloto` (10.51.79.16) en el Proxmox, con datos demo sintéticos; llaves de la
  CA, de respaldos y de la app fuera del servidor (D64, D67).
- Guía de despliegue, informe del simulacro, borradores legales (D69) y README del portafolio actualizado.

**Verificado**
- **469 pruebas**, ahora con RLS activo en desarrollo y en CI. Nuevas:
  - RLS: filas ajenas, sin contexto, escritura cruzada, contrato sobre todas las tablas y rol sin superusuario;
  - IP real, incluida la cabecera duplicada;
  - `vigilar`.
- **RLS destapó dos pruebas que pasaban vacías** (leían la base cruda y comprobaban que algo "no aparece"): ahora
  leen en modo plataforma y exigen filas.
- **Piloto:**
  - 14 de 14 comprobaciones HTTPS con el certificado verificado (TLS 1.3, HSTS, CSP, cookies `__Host-`, TLS 1.1
    rechazado, 301 a HTTPS, `Host` inválido 400);
  - conexiones desde la LAN sin Tailscale bloqueadas;
  - 7 de 7 en Edge, con la auditoría registrando la IP del router aunque el navegador enviara una `X-Real-IP` falsa.
- **Respaldo y restauración:** el respaldo cifrado se restauró en el CT 116 con la llave enviada por stdin y los
  conteos de las 32 tablas coinciden.
- **ZAP** (araña + escaneo activo): 0 altas, 0 medias, 0 bajas y 6 informativas, explicadas en
  `deploy/README.md`.
- **Simulacro de fuerza bruta** ([informe](simulacros/2026-12-09-fuerza-bruta.md)):
  - nginx frenó 21 de 25 intentos y axes bloqueó la cuenta;
  - `vigilar` avisó al operador y él la desactivó desde el panel (auditado);
  - dejó tres mejoras aplicadas.
- **Bug real del despliegue:** `X-Real-IP` duplicada por `proxy_params` daba 500 al entrar. El correo de error
  llegó al operador; se corrigieron nginx y la app.

**Pendiente** (solo para un piloto real): dominio y Let's Encrypt, correo real, respaldos fuera del sitio,
GlitchTip, Django 6.2 LTS y revisión legal.

## 2026-12-09 — Spec 009 (v2): Plataforma ✅

Spec: [`specs/009-plataforma/`](../specs/009-plataforma/spec.md). Aplica el §8 (soporte auditado) y el §9.1
(contrato) del plan de seguridad.

**Hecho**
- **Contrato de encargo** aceptado en la app antes de usarla, versionado (D58); el docente ve un aviso mientras
  tanto.
- **Paneles con indicadores** (F-06, F-07):
  - administradora: clases de hoy, sin pasar lista, % del mes, alertas, planificaciones por revisar y uso del plan;
  - docente: hoy y los próximos 7 días con el botón de pasar lista, planificaciones con observaciones y alertas;
  - "todos presentes" ya existía desde la spec 004 (pasar lista parte con todos marcados); se fijó con una prueba.
- **Límites del plan** en todas las vías de alta (D60).
- **Modo soporte** de solo lectura, auditado y visible en la nueva página **Actividad** del colegio (D59).
- **Panel de plataforma** con uso por colegio, contrato y última actividad (D61); el operador ya no edita
  retención, umbral ni contrato.
- **Configuración** del colegio con el umbral de alerta (D62).
- **Listas:**
  - talleres con búsqueda, estado, paginación e inscritos frente a cupo (F-03);
  - personas con búsqueda y paginación que la conserva (A-52).
- **Claves:**
  - "Enviar enlace de clave" desde Personas (F-08);
  - "Olvidé mi contraseña" ahora sirve a los docentes importados sin clave (D63, defecto de la spec 007).
- El formulario de estudiante muestra los errores generales (antes no tenía dónde mostrar el límite del plan).

**Verificado**
- **452 pruebas** pytest (25 nuevas). La matriz de aislamiento suma `personas:enlace_clave`.
- **Mutación:** las 13 mutaciones fallan al menos una prueba:
  - contrato no exigido o aceptado por el docente;
  - soporte que escribe, descarga, no audita, no vence o entra a colegios suspendidos;
  - límites ignorados en el alta, la carga o la copia;
  - recuperación para cualquier cuenta sin clave;
  - enlace de clave a uno mismo;
  - panel que cuenta clases con asistencia como pendientes.
- ruff, bandit, pip-audit, detect-secrets, migraciones y `check --deploy` en verde.
- **Navegador real** (Edge + Playwright): 20 de 21 checks y 0 violaciones de CSP.
  - Altamira y Los Aromos aceptaron el contrato desde la app; el docente vio el aviso antes.
  - Paneles con datos reales: 1 clase hoy, 4 sin pasar lista, 88 % del mes, 2 en alerta. El menú sigue en una
    línea.
  - Umbral 80 aplicado en los reportes; búsqueda de talleres con "7 de 20"; enlace de clave enviado.
  - Soporte: franja visible, lectura sí, guardar y exportar no (403), terminar vuelve al panel de plataforma. La
    administradora lo ve en Actividad con sus páginas y rechazos.
  - El check que falló buscaba "Estudiantes activos" en la lista del panel de plataforma, que Django muestra en
    mayúsculas por CSS; la captura muestra las columnas correctas y las pruebas lo cubren.
- El operador entra por el login del panel de plataforma: desde la spec 002, `/entrar/` rechaza cuentas sin colegio.
- Capturas `47`–`52` en `build/capturas/`.

**Pendiente**
- El contrato revisado por un abogado (spec 010).

## 2026-12-09 — Spec 008 (v2): Derechos de los titulares y ciclo de vida ✅

Spec: [`specs/008-derechos-ciclo-vida/`](../specs/008-derechos-ciclo-vida/spec.md). Aplica el §7 (retención y fin
del contrato) y el §9.6 (derechos) del plan de seguridad.

**Hecho**
- **Derechos sobre un estudiante** (ficha → "Derechos del titular"):
  - descargar sus datos en Excel o JSON (acceso y portabilidad);
  - bloquear con motivo y desbloquear (D53);
  - anonimizar con confirmación escrita y la lista de textos que lo nombran (D52);
  - la corrección sigue siendo "Editar".
- **Privacidad** (tarjeta en el panel de la administradora): retención de 1 a 10 años con vista previa (D54) y
  exporte completo con contraseña (D55).
- **Comandos del operador**, en prueba salvo `--aplicar`:
  - `aplicar_retencion`;
  - `eliminar_colegio`, con constancia (D56);
  - `rotar_llaves` (D57).
- El panel de plataforma ya no permite marcar un colegio como eliminado ni editar su retención.
- El panel del docente enlaza a "Mis talleres"; antes decía "muy pronto" desde la spec 001.

**Verificado**
- **427 pruebas** pytest (28 nuevas), con lectura cruda de la base para la anonimización, la eliminación y la
  rotación. La matriz de aislamiento suma 4 rutas.
- **Mutación:** las 13 mutaciones fallan al menos una prueba:
  - nómina, reportes o carga que ignoran el bloqueo;
  - anonimizar sin borrar notas o curso;
  - menciones sin planificaciones;
  - exporte sin contraseña;
  - retención sobre años abiertos o que anonimiza a quien sigue vigente;
  - eliminar un colegio activo, vaciar al operador o dejar los intentos de axes;
  - rotar sin recalcular el índice.
- ruff, bandit, pip-audit, detect-secrets, migraciones y `check --deploy` en verde.
- **Navegador real** (Edge + Playwright): 19 de 19 checks y 0 violaciones de CSP en la primera corrida:
  - descarga en Excel y JSON;
  - bloqueo: fuera del informe, de los inscritos y de la lista del docente; vuelve al desbloquear;
  - anonimización con confirmación mal y bien escrita, con el % de Robótica igual (89 %);
  - retención cambiada; exporte con clave incorrecta rechazado y correcto descargado (24 estudiantes, 1.297
    asistencias).
- **Comandos sobre la base de desarrollo:**
  - `aplicar_retencion` en prueba: sin años vencidos;
  - `rotar_llaves --aplicar`: 9 estudiantes, 145 notas, 262 bitácoras y 2 secretos MFA, todo legible después;
  - `eliminar_colegio` del colegio importado (spec 007), después de su exporte completo: 1.297 asistencias, 24
    estudiantes y 4 cuentas, con la constancia en `build/privacidad/`; Los Aromos intacto.
- Capturas `43`–`46` en `build/capturas/`.

**Pendiente**
- Programar `aplicar_retencion` a diario y custodiar las llaves fuera del servidor (spec 010).

## 2026-12-09 — Spec 007 (v2): Carga masiva e importación desde la v1 ✅

Spec: [`specs/007-carga-importacion/`](../specs/007-carga-importacion/spec.md). Aplica el §6 (archivos) y el §8
(auditoría) del plan de seguridad.

**Hecho**
- **Carga de estudiantes desde Excel** ("Estudiantes" → "Cargar desde Excel"):
  - plantilla servida por la app, con hoja de instrucciones y sin datos de personas;
  - revisión antes de guardar: cada fila con "se crea", "se actualiza", "sin cambios" o "se omite" y su motivo;
  - columnas tolerantes, incluida la planilla de la v1 (D48); coincidencia por RUT;
  - confirmar guarda las filas válidas aunque otras fallen, con el resumen "N creados, M actualizados…";
  - el archivo nunca se guarda: subida solo en memoria (D49) y confirmación con un token cifrado (D47);
  - un evento `estudiantes_importados` por carga, con conteos y UUID.
- **Importación de la v1** con el comando `importar_v1` (D50, D51): salas, docentes, talleres con bloques,
  estudiantes, inscripciones, clases, asistencia, bitácoras y planificaciones; en prueba salvo `--aplicar`; evento
  `importacion_v1`.

**Verificado**
- **399 pruebas** pytest (54 nuevas), con archivos maliciosos (macros, bomba ZIP, corrupto, más de 2 MB o de
  2.000 filas), token alterado, vencido o ajeno, y una base con el esquema real de la v1.
- **Mutación:** las 11 mutaciones fallan al menos una prueba:
  - sin revisar macros;
  - sin límite de descompresión;
  - subida sin límite;
  - manejadores de subida de Django en vez del propio;
  - token sin atar o sin vencimiento;
  - homónimo sin RUT creado igual;
  - confirmar sin revalidar;
  - prueba v1 que guarda;
  - v1 en un año con talleres;
  - v1 sin validar RUT.
- ruff, bandit (sin excepciones: las consultas al SQLite son constantes), pip-audit, detect-secrets, migraciones y
  `check --deploy` en verde.
- **Navegador real** (Edge + Playwright): 14 de 14 checks y 0 violaciones de CSP en la primera corrida:
  - plantilla descargada, llenada y subida: 3 se crean, 1 se actualiza (se le agrega el RUT), 3 se omiten con su
    motivo;
  - al confirmar, el resumen; subirla de nuevo no duplica;
  - `.csv`, un `.xlsx` falso y uno de más de 2 MB rechazados con su mensaje, sin temporales en disco;
  - el docente recibe 403.
- **Importación real:** una base generada con el `seed.py` del tag `v1-flask` (24 estudiantes, 4 talleres, 162
  clases, 1.297 asistencias, 36 planificaciones) importada a un colegio de prueba. Los reportes muestran el mismo
  83 % de asistencia que da la v1, con los mismos porcentajes por taller. Los 24 RUT del seed tienen dígito
  verificador inventado: quedan sin RUT y el resumen lo informa.
- Capturas `39`–`42` en `build/capturas/`.

**Pendiente**
- Derechos de titulares y ciclo de vida (spec 008).

## 2026-12-09 — Spec 006 (v2): Reportes y exportes ✅

Spec: [`specs/006-reportes-exportes/`](../specs/006-reportes-exportes/spec.md). Aplica el §6 (exportes) y el §8
(auditoría) del plan de seguridad.

**Hecho**
- **Reportes** (`talent/reportes/`, menú "Reportes" para la administradora y el docente):
  - informe general del año en vista por período (mes o rango): cada taller con clases con asistencia, pendientes,
    suspendidas, % y estudiantes bajo el umbral;
  - informe de un taller por estudiante: presentes, ausencias justificadas y sin justificar (D41), %, bajas y
    alertas. Reemplaza al resumen de la spec 004 (D44);
  - el docente ve solo sus talleres; un taller ajeno responde 404 auditado.
- **Ficha del estudiante:** su asistencia en cada taller y el total por año.
- **Alertas** (D42): inscritos activos con 3 o más clases y % bajo el umbral, del más bajo al más alto.
- **Exportes** (D43): Excel y CSV del informe general, de un taller y de las alertas; fórmulas neutralizadas,
  nombres de hoja válidos (A-47), sin RUT, correo, notas ni bitácoras, `no-store` y un evento por descarga.
- `datos_demo` deja a dos estudiantes de Los Aromos bajo el 75 % para que las alertas tengan contenido.
- La PC ya no tiene virtualización (SVM apagado tras el cambio a Ryzen): la base de desarrollo pasó al mini PC
  (CT 116, D46).

**Verificado**
- **345 pruebas** pytest (53 nuevas). La matriz de aislamiento suma `reportes:taller` y `reportes:exportar_taller`
  y pierde `clases:resumen`. Las pruebas vuelven a abrir cada archivo con openpyxl y `csv`.
- **Mutación:** cada control desactivado hace fallar pruebas:
  - sin neutralizar fórmulas: 8;
  - sin sanear nombres de hoja: 4;
  - el docente ve todos los talleres: 3;
  - exporte sin auditar: 1;
  - sin mínimo de clases en las alertas: 1;
  - porcentaje con clases suspendidas: al principio 0, porque la app no deja suspender una clase con asistencia.
    Como la v1 sí lo permitía (A-41) y esos datos llegarán al importar (spec 007), se agregó una prueba con ese
    caso y ahora falla 1.
- ruff, bandit, pip-audit, detect-secrets, migraciones y `check --deploy` en verde.
- **Navegador real** (Edge + Playwright): 18 de 19 checks en verde y 0 violaciones de CSP:
  - informe general, por mes y con rango inválido;
  - informe de un taller con la marca de alerta y las columnas de justificación;
  - Excel del taller y general (hojas y sin RUT ni correo) y CSV con BOM y `;`, descargados y abiertos;
  - alertas y umbral; ficha del estudiante;
  - docente: solo sus talleres, también en su CSV.

  El check que falló buscaba "No encontramos" en el 404 del docente: con `DEBUG` Django muestra su página técnica.
  El estado 404 se comprobó aparte en el navegador y la página en español está cubierta por la matriz de pytest.
  Las 12 descargas de las corridas dejaron 12 eventos `exporte_descargado` sin datos de estudiantes. Capturas
  `34`–`38` en `build/capturas/`.

**Pendiente**
- Umbral de alerta por colegio (spec 009) y avisos por correo (spec de notificaciones).
- Importación de la v1 y carga masiva (spec 007).

## 2026-12-04 — Spec 005 (v2): Planificación y bitácora ✅

Spec: [`specs/005-planificacion-bitacora/`](../specs/005-planificacion-bitacora/spec.md). Aplica el §3 del plan de
seguridad a los textos libres.

**Hecho**
- **Planificación mensual** (D37):
  - una por taller y mes del año escolar; el mes se elige entre los libres;
  - un solo catálogo de estados: borrador → enviada → aprobada, o devuelta "con observaciones" y reenviada;
  - editar solo en borrador o con observaciones; eliminar solo el borrador; enviar exige los tres campos;
  - la escriben el docente responsable o la administradora; solo la administradora aprueba y devuelve, con
    observación obligatoria.
- **Grilla de la administradora:** talleres × meses del año con el estado de cada planificación y la lista "Por
  revisar".
- **Bitácora** (D39): una por clase, cifrada, en la misma pantalla de la asistencia; vaciarla la borra; las listas
  de clases la marcan.
- **Control de nombres y RUT** (D38) en planificaciones y bitácoras, además del aviso. Si se rechaza, no se pierde
  lo escrito.
- **Menú colapsable** bajo 1.200 px y nombre del colegio bajo la marca (D40).
- Auditoría de todo con mes, campos o UUID, sin el contenido de los textos; `datos_demo` con planificaciones en
  todos los estados y bitácoras.

**Verificado**
- **292 pruebas** pytest. La matriz de aislamiento suma 9 rutas nuevas. Se comprueba en la tabla que la bitácora no
  queda en claro.
- **Mutación:**
  - sin el control de nombres fallan 6 pruebas;
  - sin exigir la observación en el servicio, la primera vez no falló ninguna (el formulario ya la exigía). Se agregó
    una prueba directa al servicio y ahora falla 1.
- ruff, bandit, pip-audit, detect-secrets, migraciones y `check --deploy` en verde.
- **Navegador real** (Edge + Playwright), en dos corridas: 17 checks en verde y 0 violaciones de CSP. Cubre:
  - grilla y "Por revisar";
  - control de nombres en la planificación y luego con iniciales;
  - enviar, devolver sin y con observación, corregir, reenviar y aprobar;
  - RUT en la bitácora rechazado sin perder lo escrito; bitácora guardada y marcada en la lista;
  - 403 en la grilla y 404 en un taller ajeno para el docente.

  Aparte, el menú a 1.280 px (una línea) y a 390 px (colapsado, sin scroll horizontal, se abre con el botón).
  Capturas `28`–`33` en `build/capturas/`.

**Pendiente**
- El control de nombres no detecta apodos, iniciales ni nombres sueltos (aceptado; el aviso sigue).
- Reportes y exportes (spec 006).

## 2026-12-04 — Spec 004 (v2): Clases y asistencia ✅

Spec: [`specs/004-clases-asistencia/`](../specs/004-clases-asistencia/spec.md). Aplica el §3 del plan de
seguridad al motivo de inasistencia.

**Hecho**
- **Calendario** (D32): períodos sin clases por año (feriados, vacaciones); registrar uno suspende las clases de
  esas fechas que aún no tienen asistencia.
- **Clases** (D33, D35):
  - generar desde el horario, por taller o para todos los talleres del año, sin feriados y sin duplicar, con un
    resumen de lo creado y lo omitido;
  - clase extra con detección de choques de sala y de docente ese día (el mensaje nombra el taller);
  - editar fecha y hora, suspender con motivo (una sola vez), reactivar y eliminar, solo si no tiene asistencia;
  - listas ordenadas por fecha, en formato dd-mm-aaaa y con estado (programada, suspendida, con asistencia o
    pendiente de registrar).
- **Asistencia** (D34, D36):
  - nómina vigente a la fecha de la clase, más quien ya tiene registro;
  - presentes por defecto; motivo por categoría y nota cifrada con aviso;
  - solo se escriben las filas que cambian (no se borran motivos, A-07);
  - la registran la administradora y el docente responsable, desde "Mis talleres" (otro docente → 404 auditado);
  - no en clases futuras, suspendidas ni de años cerrados.
- **Resumen por taller:** porcentaje por estudiante y del taller solo sobre asistencias registradas, y clases
  pendientes aparte.
- Auditoría de todo lo anterior con UUID y cantidades; `datos_demo` con feriados, clases del año y asistencia.

**Verificado**
- **246 pruebas** pytest. La matriz de aislamiento suma 13 rutas nuevas y la app `clases` entra al contrato
  automático. Se comprueba en la tabla que la nota no queda en claro.
- **Mutación:**
  - sin el filtro de fecha de alta en la nómina, falla 1 prueba;
  - sin el control de año cerrado al pasar lista, falla 1.
- ruff, bandit, pip-audit, detect-secrets, migraciones y `check --deploy` en verde.
- **Navegador real** (Edge + Playwright): 18/18 checks y 0 violaciones de CSP. Cubre:
  - feriado que suspende una clase y generar sin duplicar;
  - estados, suspender, reactivar, clase extra y choque del docente;
  - clase con asistencia sin acciones;
  - el docente pasa lista desde "Mis talleres" y la ausencia y el motivo se conservan;
  - resumen; 404 en un taller ajeno y 403 en la gestión de clases.

  Capturas `23`–`27` en `build/capturas/`.

**Pendiente**
- Reinscribir reemplaza la fecha de alta (D34).
- Planificación y bitácora (spec 005).

## 2026-12-04 — Spec 003 (v2): Año escolar y catálogos ✅

Spec: [`specs/003-anio-catalogos/`](../specs/003-anio-catalogos/spec.md). Primeros datos de estudiantes (NNA):
aplica el §3 (minimización) y el §7 (cifrado de campo) del plan de seguridad.

**Hecho**
- **Año escolar** (D28):
  - estados preparación, activo y cerrado, con un solo activo por colegio;
  - activar cierra el anterior, y un año cerrado no se reabre ni se modifica;
  - copiar talleres y horarios a un año en preparación, sin inscripciones, con un resumen de lo omitido;
  - selector del año en vista en Talleres.
- **Estudiantes:**
  - solo nombres, apellidos, curso, RUT opcional y correo institucional opcional;
  - RUT validado con módulo 11 y normalizado (`talent/core/rut.py`);
  - RUT y correo **cifrados** con `CampoCifrado`;
  - unicidad y búsqueda por RUT con **índice ciego por colegio** (D26, `INDICE_CIEGO_LLAVE`);
  - búsqueda por palabras del nombre, filtro por curso y estado, paginación de 50;
  - desactivar en vez de borrar. La auditoría solo guarda los nombres de los campos editados.
- **Talleres:**
  - objetivo obligatorio, nombre único por año, cupo opcional;
  - sala activa y docente = membresía activa (D27);
  - bloques de horario con detección de choques de sala, de docente y del propio taller (D29);
  - el mensaje nombra el taller con el que choca, y los bloques que solo se tocan no chocan;
  - cambiar la sala o el docente, o reactivar el taller, revalida su horario;
  - el cupo no puede bajar de los inscritos activos.
- **Inscripciones:**
  - búsqueda de candidatos con htmx;
  - control de cupo con bloqueo de fila, sin duplicados, choque de horario del estudiante y estudiante o taller
    inactivo;
  - la baja conserva la fila y reinscribir la reactiva.
- **Mis talleres (docente):** solo sus talleres del año activo y, de sus inscritos, solo nombre y curso. Un taller
  ajeno del mismo colegio responde 404 y queda en la auditoría.
- Servicios en el paquete `catalogos/services/`. `datos_demo` amplía la demo con el año 2026, talleres e
  inscripciones (D30: sin RUT ni correo).

**Verificado**
- **198 pruebas** pytest. La matriz de aislamiento cubre ahora **23 rutas** (16 nuevas); además se comprueba en las
  tablas que el RUT, el correo y el índice no contienen el dato en claro.
- **Mutación:**
  - con el control de año cerrado desactivado fallan 2 pruebas;
  - con el índice ciego sin el colegio falla 1.
- ruff, bandit, pip-audit, detect-secrets, migraciones y `check --deploy` en verde.
- **Navegador real** (Edge + Playwright): 17/17 checks y 0 violaciones de CSP. Cubre:
  - crear 2027 y copiar los talleres;
  - el choque de docente con el nombre del taller;
  - el taller lleno y la inscripción vía htmx;
  - el RUT inválido, la búsqueda por RUT y el RUT formateado en el detalle;
  - "Mis talleres" sin RUT, 403 en la gestión y 404 en un taller ajeno.

  Capturas `16`–`22` en `build/capturas/`.

**Pendiente**
- Rotar `INDICE_CIEGO_LLAVE` exige recalcular los índices (comando en la spec 008).
- Clases y asistencia (spec 004).

## 2026-12-04 — Spec 002 (v2): Cuentas y acceso ✅

Spec: [`specs/002-cuentas-acceso/`](../specs/002-cuentas-acceso/spec.md). Cierra el §5 del plan de seguridad.

**Hecho**
- **Invitaciones por correo:**
  - token de 256 bits, del que solo se guarda el SHA-256; 72 h; un solo uso; aceptación atómica;
  - al reenviar se invalida el enlace anterior; solo una pendiente por correo;
  - la cuenta existente confirma su clave en la misma página; con la sesión de otra cuenta, se rechaza;
  - el operador invita a la primera administradora y ya no crea cuentas ni fija claves.
- **Verificación en dos pasos TOTP propia:**
  - secreto **cifrado** (MultiFernet) y QR SVG compatible con la CSP;
  - 10 códigos de recuperación guardados solo como HMAC;
  - anti-repetición, ±1 paso de tolerancia y bloqueo de 15 min tras 5 fallos;
  - **obligatoria** para administradoras y operador, opcional para docentes;
  - el operador puede restablecerla (auditado, cierra sesiones);
  - el menú se oculta mientras falta el segundo paso.
- **Bloqueo por intentos** con django-axes: 5 intentos por cuenta + IP, 15 min, página 429 en español y mensajes
  idénticos exista o no la cuenta.
- **Contraseñas:**
  - recuperar (enlace de 1 h, mensaje genérico, solo cuentas activas) y cambiar;
  - ambas cierran las demás sesiones.
- **Personas del colegio:** invitar, revocar, reenviar, desactivar y reactivar membresías. No a sí misma; siempre al
  menos una admin.
- **Sesiones:** `version_sesion` para cerrar todas las sesiones de una cuenta, y expiración por inactividad
  (30 min admins y operador, 8 h docentes).
- **Cifrado de campos** (`CampoCifrado`) listo para la spec 003; correo con `MAILERS` de Django 6.1.

**Verificado**
- **127 pruebas** pytest. La matriz de aislamiento creció a 7 rutas (salas, invitaciones, membresías).
- **Mutación:** al quitar el middleware del segundo paso fallan 10 pruebas.
- ruff, bandit, pip-audit, detect-secrets, migraciones y `check --deploy` (que ahora exige SMTP en producción) en
  verde.
- **Navegador real** (Edge + Playwright): 22/22 checks y 0 violaciones de CSP. Cubre:
  - configurar el MFA con el QR y la clave;
  - invitar y aceptar; desactivar con efecto inmediato;
  - recuperar la clave y cierre de sesiones;
  - bloqueo en el 6.º intento;
  - el operador forzado a usar MFA;
  - la auditoría sin correos en claro.
- **Bugs atrapados y corregidos:**
  - el middleware de expiración iba antes de `MessageMiddleware` (500 al vencer la sesión);
  - un hueco de diseño: dejar exento todo `/cuenta/verificacion/` permitía desactivar el MFA de un docente con solo
    la contraseña (ahora `/cuenta/seguridad/…` exige el segundo paso, con prueba);
  - un bucle: el operador sin colegio no podía llegar a configurar su MFA.

- **CI:** el primer push de la spec falló en `ruff format --check` porque la checklist quedó en cp1252. Se reportó en
  verde por error: se había revisado el run anterior. Se corrigió (commit `eb8eaec5`, CI en verde verificado por
  SHA) y quedó la regla en la guía.

**Pendiente**
- WebAuthn (llaves físicas) queda para después del piloto.
- Proveedor SMTP real en la spec 010.

## 2026-12-04 — Spec 001 (v2): Base Django y aislamiento ✅

Spec: [`specs/001-base-aislamiento/`](../specs/001-base-aislamiento/spec.md).

**Hecho**
- **Proyecto:** Django 6.1 + Postgres 17 (Docker Compose) + uv. El código Flask se retiró de la rama (D19).
- **Usuario propio:** entra con correo (sin distinguir mayúsculas), hash Argon2 y clave de 12 caracteres como mínimo.
- **Colegios y membresías:**
  - `Colegio` (estado, plan y límites) y `Membresia` (rol por colegio);
  - `ColegioModel` + `ColegioManager`, que **falla sin colegio en contexto**;
  - middleware que revalida la membresía en cada petición;
  - `obtener_del_colegio_o_404` audita los intentos entre colegios.
- **Salas** con interfaz completa: crear, renombrar, desactivar y reactivar (htmx), con unicidad normalizada por
  colegio.
- **Auditoría inmutable:** el modelo la protege y un trigger de Postgres rechaza UPDATE, DELETE y TRUNCATE. Los
  logins fallidos se guardan con un HMAC del correo, nunca el correo en claro.
- **Panel de plataforma:** solo para el operador, en una ruta secreta, con la auditoría en solo lectura y las salas
  sin registrar. Los cambios del operador quedan auditados.
- **Protecciones del navegador:** CSP nativa con nonce, `Permissions-Policy` y demás cabeceras; frontend vendorizado
  (D21).
- **Errores y registros:** páginas 403/404/500/CSRF en español; filtro de logging que enmascara correos y RUT.
- **CI:** ruff, pytest, migraciones, `check --deploy`, bandit, pip-audit y detect-secrets con una baseline auditada.
  Las claves de CI se generan al azar en cada ejecución (D20).

**Verificado**
- **55 pruebas** pytest con CSRF real, que incluyen:
  - la matriz de aislamiento (todas las rutas con UUID, en GET y POST, como usuario de otro colegio → 404 sin cambios
    y con evento);
  - la prueba de contrato de modelos;
  - el control de uso de `sin_aislamiento`.
- **Prueba de mutación:** al quitar el filtro de colegio, la matriz falla en las 4 rutas.
- `ruff`, `bandit`, `pip-audit` (sin vulnerabilidades), `detect-secrets`, `makemigrations --check` y
  `check --deploy` en verde.
- **CI de GitHub Actions:** el primer run (Postgres 17 efímero, claves aleatorias) pasó todos los pasos.
- **Navegador real** (Edge + Playwright, `DEBUG=0`): 14/14 checks del guion del quickstart, 0 violaciones de CSP,
  y panel de plataforma con la auditoría poblada. Capturas en `build/capturas/` (local).
- **Bugs atrapados por las pruebas y corregidos:**
  - el login distinguía mayúsculas en el correo;
  - cerrar sesión no redirigía al login;
  - un POST vacío no mostraba el error del formulario.

**Pendiente**
- MFA, bloqueo por intentos, invitaciones y recuperación de clave (spec 002).
- Activar *Push protection* en el repo.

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
