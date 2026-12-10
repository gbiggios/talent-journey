# Decisiones

Registro `Dnn` con fecha y motivo. Las más nuevas abajo.

## Rescate del proyecto (2026-12-04)

- **D01 — Base de trabajo: rama `master` del repo original.** Era más nueva que `main` (commits del 16-12-2024 con
  arreglos finales de interfaz). *Motivo:* es la última versión entregada.
- **D02 — SQLite local por defecto.** La BD original (AWS RDS) ya no existe y solo se usó por exigencia del ramo.
  `SQLALCHEMY_DATABASE_URI` permite otro motor. *Motivo:* correr sin infraestructura.
- **D03 — Configuración solo desde `.env`.** `config.py` sin valores sensibles; `SECRET_KEY` obligatoria (falla al
  arrancar si falta); variables vacías usan el valor por defecto. *Motivo:* el repo original tenía la URL de RDS con
  clave y la clave de Gmail versionadas.
- **D04 — Repo de portafolio nuevo y limpio (`talent-journey`), el original queda privado como `legado`.**
  *Motivo:* el historial original tiene credenciales; limpiar uno nuevo es más simple que reescribir dos años.
- **D05 — Todo `/admin` exige rol admin en un solo punto** (`before_request` en `admin_bp`, `app/routes/admin/admin.py`).
  *Motivo:* Salas e Historial no tenían el decorador y un docente podía borrar salas; con un solo punto una ruta
  nueva no queda expuesta por olvido. `admin_required` se mantiene en las rutas como defensa adicional.
- **D06 — Control por propiedad en el panel docente** con `taller_del_docente_or_403` (`app/routes/user/permisos.py`).
  *Motivo:* un docente podía ver y modificar clases y planificaciones ajenas cambiando el ID.
- **D07 — Sin contraseñas en el código, ni de demo.** La clave del admin de `seed.py` sale de `DEMO_ADMIN_PASSWORD`
  o se genera al azar. *Motivo:* GitGuardian marcó `admin123` y el ejemplo `usuario:clave@host` como credenciales.
- **D08 — Historial del repo público reescrito a un solo commit** (`--force-with-lease`), respaldo local en la rama
  `respaldo-pre-squash`. *Motivo:* sacar del historial público los falsos positivos de GitGuardian; el repo era del
  mismo día y nadie lo había clonado.
- **D09 — Commits sin línea `Co-Authored-By` de IA.** *Motivo:* repo académico (misma regla que los repos de la U).
- **D10 — Informe de asistencia agrupa por mes en Python y con meses en español.** *Motivo:* `date_format` es solo
  de MySQL; el año estaba fijo en 2024 y los meses en inglés.
- **D11 — Metodología: `memoria/` + Spec Kit 1.2.4.dev0 (scripts PowerShell).** *Motivo:* mismo flujo que los demás
  proyectos personales; la auditoría define el roadmap de specs.

## v2: SaaS multi-colegio (2026-12-04)

- **D12 — El producto pasa a ser un SaaS multi-colegio y se reescribe en Django.** La v1 Flask queda congelada en el
  tag `v1-flask`; la v2 se construye en la rama `v2-django` del mismo repo y reemplaza a `main` al igualar funciones.
  *Motivo:* un SaaS necesita migraciones, autenticación completa (invitaciones, recuperación, MFA), panel de
  plataforma y formularios con validación; Django los trae y el desarrollador ya lo maneja (KRHO). La auditoría de la
  v1 mostró que reparar Flask era casi reescribirlo. Mismo repo para que el portafolio cuente la evolución completa.
- **D13 — Aislamiento: una BD compartida con `colegio` en cada tabla**, `ColegioManager` que falla sin contexto, y
  Row-Level Security de PostgreSQL como segunda capa en producción. *Motivo:* es el modelo más simple que se puede
  probar exhaustivamente; un esquema por colegio (`django-tenants`) agrega complejidad operativa que hoy no se
  justifica. Se reevalúa si hay muchos colegios o un requisito contractual.
- **D14 — PostgreSQL desde el inicio**, con Docker Compose en desarrollo y producción. *Motivo:* desarrollo igual a
  producción, RLS disponible y concurrencia real.
- **D15 — Piloto gratuito, sin integración de pagos.** `Colegio` tiene desde el inicio `plan`, límites y estado
  (activo/suspendido). *Motivo:* validar con colegios reales antes de invertir en cobro, boletas y contratos
  comerciales; el modelo queda listo para cuando llegue.
- **D16 — Sin frontend separado:** plantillas de Django + htmx + Bootstrap 5 servidos desde el propio dominio, con la
  lógica en una capa de servicios. *Motivo:* menos superficie de ataque (cookie `HttpOnly` + CSRF nativo, sin tokens
  en el navegador ni CORS), un solo despliegue, y la app es de formularios y tablas. Si se necesita una app móvil
  para el docente, se agrega una API con DRF sobre los mismos servicios.
- **D17 — Plan de seguridad y protección de datos obligatorio** ([plan-seguridad.md](plan-seguridad.md)): el piloto
  cumple la Ley 21.719 desde el primer día aunque entre en vigencia el **15-10-2027** (postergada por la Ley 21.855,
  publicada el 23-11-2026). Talent Journey actúa como encargado y cada colegio como responsable. *Motivo:* se tratan
  datos de menores de edad de varios colegios.

## Spec 001 (2026-12-04)

- **D18 — Django 6.1 con CSP nativa; subir a 6.2 LTS antes del piloto.** *Motivo:* Django 6 trae Content Security
  Policy con nonce sin dependencias extra; 6.1 tiene parches hasta después de 6.2 LTS (abril 2027).
- **D19 — En la rama `v2-django` se retira el código Flask** (sigue íntegro en el tag `v1-flask`). *Motivo:* dos apps
  en la misma raíz confunden pytest, ruff y CI; la importación de la v1 (spec 007) lee su base SQLite, no su código.
- **D20 — CI sin secretos literales:** las claves de CI se generan al azar en cada ejecución y el Postgres efímero
  usa `trust`. *Motivo:* los valores "ficticios" en el YAML los marcan los escáneres de secretos (y GitGuardian),
  igual que pasó con las claves de demo (D07).
- **D21 — Frontend vendorizado byte a byte** (`static/vendor/`, hashes en `VERSIONS.md`, `.gitattributes` sin
  conversión de finales de línea). *Motivo:* CSP `'self'` sin CDN; la conversión CRLF de git cambiaría los hashes.

## Spec 002 (2026-12-04)

- **D22 — Cuentas con piezas pequeñas en vez de django-allauth:**
  - vistas de Django para recuperar y cambiar la clave;
  - invitaciones propias;
  - django-axes 9.1 para el bloqueo;
  - TOTP propio con pyotp + segno (QR SVG).

  *Motivo:* allauth trae registro público y login social que no se quieren, sin invitaciones nativas, y con más
  plantillas para la CSP.
- **D23 — TOTP propio en vez de django-otp, con el secreto cifrado** (MultiFernet, llaves en `CIFRADO_LLAVES`).
  *Motivo:* el plan §7 exige secretos de MFA cifrados y django-otp los guarda en claro. El cifrado de campos queda
  listo para la spec 003 (RUT y contactos).
- **D24 — `Usuario.version_sesion` para cerrar todas las sesiones de una cuenta** (desactivar o restablecer el MFA),
  en vez de recorrer la tabla de sesiones. *Motivo:* escala y no depende del backend de sesiones.
- **D25 — Correo con `MAILERS` de Django 6.1** (los settings `EMAIL_*` están deprecados). Producción exige SMTP real
  (`check --deploy` falla si no). *Motivo:* invitaciones y recuperación dependen del correo.

## Spec 003 (2026-12-04)

- **D26 — Índice ciego del RUT por colegio:** `HMAC-SHA256(INDICE_CIEGO_LLAVE, "<colegio_id>:<rut>")`, con una
  llave distinta de las de cifrado. *Motivo:* permite exigir unicidad y buscar por RUT sin descifrar, y el mismo
  estudiante en dos colegios produce índices distintos, así que no se pueden cruzar entre colegios.
- **D27 — Un docente es una membresía activa del colegio**, no una tabla aparte. *Motivo:* la v1 duplicaba
  credenciales en `DOCENTE` (A-14); así desactivar a la persona la saca también de las opciones de talleres.
- **D28 — Año escolar con tres estados (preparación, activo, cerrado)**, uno activo a la vez (índice único parcial).
  Activar uno cierra el anterior; un año cerrado no se reabre y sus talleres e inscripciones son de solo lectura.
  Copiar talleres a un año en preparación no copia inscripciones. *Motivo:* A-30 (la v1 no tenía año y se trababa
  en diciembre) y conservar la historia intacta.
- **D29 — Choques de horario validados en el servicio**, con `select_for_update` sobre el año (bloques) y sobre el
  taller (inscripciones), en vez de una *exclusion constraint* de Postgres. *Motivo:* el mensaje debe nombrar el
  taller con el que choca, y cambiar la sala o el docente o reactivar un taller también debe revalidar.
- **D30 — Los estudiantes de `datos_demo` no llevan RUT ni correo.** *Motivo:* un RUT "inventado" pero válido puede
  ser el de una persona real.

## Spec 004 (2026-12-04)

- **D31 — App `clases` aparte de `catalogos`** para clases, asistencia y períodos sin clases. *Motivo:* cambian
  cada semana (los catálogos, una vez al año) y crecerán con la bitácora de la spec 005.
- **D32 — Los feriados son "períodos sin clases" que registra cada colegio**, sin calendario oficial ni librería.
  Registrar uno suspende las clases de esas fechas que aún no tienen asistencia. *Motivo:* los feriados cambian por
  ley y las vacaciones de invierno e interferiados dependen de la región y del colegio; una librería sumaba una
  dependencia y no resolvía las vacaciones.
- **D33 — Las clases son filas generadas desde el horario** (idempotente, única por taller, fecha y hora de
  inicio) que copian la hora del bloque. *Motivo:* la asistencia necesita una fila a la que apuntar, y cambiar el
  horario después no debe reescribir la historia.
- **D34 — La nómina de una clase se calcula** con las fechas de alta y baja de las inscripciones, más quien ya
  tiene asistencia en esa clase. *Motivo:* resuelve A-03 y A-40 sin copiar listas. Límite aceptado: reinscribir
  reemplaza la fecha de alta.
- **D35 — Una clase con asistencia ya ocurrió**: no se suspende, no se mueve ni se elimina. *Motivo:* evita
  asistencia en clases suspendidas o futuras y que se pierda historia.
- **D36 — Motivo de inasistencia por categoría** (sin informar, salud, familiar, otro) y nota opcional de hasta
  200 caracteres, **cifrada**, con aviso de no registrar diagnósticos. *Motivo:* plan §3; el motivo puede rozar
  datos de salud.

## Spec 005 (2026-12-04)

- **D37 — El estado de la planificación es el de su revisión** (borrador, enviada, con observaciones, aprobada), un
  solo catálogo. Se descarta el estado de ejecución de la v1. *Motivo:* A-06 venía de dos vocabularios para una idea
  ambigua; lo que ocurrió en cada clase queda en la bitácora.
- **D38 — Control de nombres y RUT en los textos libres** (planificación y bitácora): se rechaza el nombre y primer
  apellido de un inscrito activo del taller, sin tildes ni mayúsculas, o un RUT con guion, con la sugerencia de usar
  iniciales. Un nombre suelto no se rechaza. *Motivo:* el plan §3 solo pedía un aviso; así queda un control que se
  puede probar, sin falsos positivos frecuentes ni enviar textos a un tercero.
- **D39 — La bitácora va en su propia tabla y cifrada.** *Motivo:* es texto libre sobre una clase con niños; el
  aviso no basta y cifrar cuesta poco.
- **D40 — El menú principal se colapsa bajo 1.200 px** (`navbar-expand-xl` con el colapso de Bootstrap, sin JS en
  línea) y el nombre del colegio va bajo la marca. *Motivo:* con "Planificaciones" el menú de la administradora ya
  no cabía en una línea y en el celular no había menú usable.

## Spec 006 (2026-12-09)

- **D41 — Justificada = motivo informado.** Una ausencia con motivo salud, familiar u otro es justificada; "sin
  informar" no. *Motivo:* F-01 pedía "justificado explícito" y el motivo ya es una categoría cerrada (spec 004);
  no hace falta otro campo ni migrar datos.
- **D42 — Alertas con umbral 75 % y mínimo de 3 clases**, ajustable por consulta entre 1 y 100. Solo inscripciones
  activas de estudiantes activos. *Motivo:* con 1 o 2 clases un porcentaje bajo es ruido; un umbral por colegio
  necesita la configuración de la spec 009.
- **D43 — Exportes:** `.xlsx` (openpyxl) y CSV en UTF-8 con BOM y `;` (Excel en español). Todo texto que empieza con
  `= + - @`, tabulador o retorno de carro lleva un apóstrofo; se quitan los caracteres de control; nombres de hoja
  saneados y únicos; nombre de archivo sin estudiantes y codificado; `Cache-Control: no-store`; solo nombre, curso
  y conteos (sin RUT, correo, notas ni bitácoras); un evento `exporte_descargado` por descarga. *Motivo:* plan §6 y
  §8, y A-47.
- **D44 — El informe del taller reemplaza al resumen de la spec 004** (`/reportes/taller/<uuid>/`; sale
  `clases:resumen`). La regla del porcentaje vive solo en `talent/reportes/services.py`. *Motivo:* dos páginas casi
  iguales se separan con el tiempo.
- **D45 — Los textos de planificaciones y bitácoras no se exportan.** *Motivo:* minimización; el exporte completo
  de los datos del colegio es parte de la spec 008.
- **D46 — Base de desarrollo en el mini PC** (CT 116 `talent-db`, PostgreSQL 17, UTF-8) mientras la PC no tenga
  virtualización. Solo acepta al usuario `talent` por SSL desde la PC de desarrollo y desde el router de Tailscale
  (CT 111), por donde pasa el tráfico de la PC a la LAN. *Motivo:* Docker Desktop necesita SVM, apagado en la
  BIOS tras el cambio de procesador; CI sigue con su propio Postgres.

## Spec 007 (2026-12-09)

- **D47 — Carga en dos pasos sin guardar nada en el servidor.** La revisión manda de vuelta las filas aplicables
  en un token Fernet (llaves de `CIFRADO_LLAVES`) atado al propósito, al colegio y al usuario, que vence a los 30
  minutos; al confirmar se revalida cada fila contra la base. *Motivo:* el plan §6 exige no guardar el archivo;
  la sesión dejaría RUT en claro en su tabla y pedir el archivo dos veces es mala experiencia.
- **D48 — Columnas tolerantes y coincidencia solo por RUT.** Encabezados sin tildes, mayúsculas ni separadores,
  con sinónimos (incluida la planilla de la v1). Con RUT se crea o actualiza; sin RUT y con un estudiante del mismo
  nombre se omite; con RUT nuevo y un homónimo sin RUT, se le agrega el RUT. Un RUT sin guion es error (podría ser
  un número sin dígito verificador). *Motivo:* A-13 y F-04; sin RUT no se adivina si dos "Martina Soto" son la misma.
- **D49 — Toda subida queda en memoria.** `FILE_UPLOAD_HANDLERS` con un manejador propio que descarta el archivo al
  pasar de 2 MB; además, solo `.xlsx`, sin `vbaProject.bin`, hasta 30 MB descomprimido, 2.000 filas y 20 columnas,
  y `openpyxl` con `data_only` (nunca fórmulas). *Motivo:* con los manejadores de Django un archivo grande pasa por
  un temporal en disco antes de que la vista pueda rechazarlo.
- **D50 — La importación de la v1 es un comando del operador** (`importar_v1`), en prueba salvo `--aplicar`, a un
  año vacío (si no existe se crea cerrado), con el SQLite abierto en solo lectura y consultas fijas. *Motivo:* trae
  un sistema completo y crea cuentas; no es una tarea para la web de un colegio.
- **D51 — Mapeo de la v1 con las reglas de la v2.** Docentes → cuenta sin clave + membresía de docente (entran con
  "Olvidé mi contraseña"); sin su RUT, teléfono ni claves. RUT o correo inválido → se descarta el dato, no el
  estudiante. Justificación → motivo por palabras clave y el texto en la nota cifrada. Planificaciones en borrador
  (la v1 no tenía revisión, D37). Bitácoras cifradas, contando las que nombran a un inscrito para revisarlas.
  *Motivo:* lo que no se puede traer limpio se informa, no se inventa.

## Spec 008 (2026-12-09)

- **D52 — Suprimir es anonimizar.** Nombre "Estudiante anonimizado", sin RUT, índice, correo, curso ni notas,
  inactivo e inscripciones dadas de baja; se conservan presente/ausente y el motivo de catálogo. Irreversible, con
  confirmación escrita (ANONIMIZAR) y la lista de bitácoras y planificaciones que lo nombran para revisarlas a mano.
  *Motivo:* borrar la fila cambiaría los porcentajes ya informados y dejaría la auditoría apuntando a nada.
- **D53 — Bloquear suspende el tratamiento, no la corrección.** El bloqueado sale de la nómina, las inscripciones,
  las cargas, los reportes y exportes y las vistas del docente; la administradora puede corregirlo y descargar sus
  datos. *Motivo:* el bloqueo existe mientras se resuelve una solicitud, que muchas veces es una corrección.
- **D54 — Retención por colegio (1–10 años, 2 por defecto) solo sobre años cerrados:** al vencer se borran
  bitácoras, planificaciones y notas, y se anonimiza a quien solo participó en años vencidos. Comando diario en
  prueba salvo `--aplicar`. *Motivo:* plan §7; un año abierto antiguo es un error de gestión que no debe costar datos.
- **D55 — Exporte completo con contraseña:** ZIP en memoria con un JSON por entidad (RUT, correos y notas
  descifrados), la auditoría del colegio y un LÉEME; cada intento auditado. *Motivo:* es la devolución al
  responsable y la acción más sensible de la app: pide un paso adicional.
- **D56 — Eliminar un colegio deja una lápida.** Comando del operador que exige el colegio suspendido, el nombre
  exacto y un exporte completo previo (o `--sin-exporte`). Borra todos sus datos y membresías, vacía las cuentas
  que solo eran suyas (y sus intentos de login en django-axes), deja el colegio "eliminado" y emite la constancia.
  El panel de plataforma ya no ofrece "eliminado" ni edita la retención. *Motivo:* la auditoría es inmutable y
  referencia al colegio y a las cuentas.
- **D57 — Rotación de llaves reescribiendo los campos** (`rotar_llaves`): cifra con la primera llave de
  `CIFRADO_LLAVES` y recalcula los índices ciegos. *Motivo:* plan §7 (rotación anual); deja resuelto el pendiente
  de rotar `INDICE_CIEGO_LLAVE`.

## Spec 009 (2026-12-09)

- **D58 — El contrato se acepta en la app y es requisito para usarla.** `Colegio.contrato_version` debe ser
  `CONTRATO_VERSION`; si no, el middleware de colegio lleva todo a `/contrato/`, donde solo la administradora
  acepta (queda quién, cuándo, versión e IP). El texto actual es un borrador derivado del plan §9.1. *Motivo:* sin
  contrato no hay base para tratar datos de NNA; versionarlo obliga a aceptar los cambios.
- **D59 — Modo soporte de solo lectura con membresía sintética.** El operador lo inicia desde el panel de
  plataforma (motivo + hasta 60 minutos); el middleware le da una membresía de administradora sin guardar, rechaza
  toda escritura y los exportes (403 + evento), audita cada página y lo cierra al vencer. El colegio lo ve en
  "Actividad". *Motivo:* plan §8; las acciones quedan a nombre del operador y no puede cambiar datos que el colegio
  responde.
- **D60 — Límites del plan en un solo servicio** (`catalogos/services/limites.py`): estudiantes activos no
  anonimizados y talleres activos por año; se aplican en crear, reactivar, cargar (filas que exceden, omitidas) y
  copiar. La importación de la v1 (operador) no se limita. *Motivo:* D15 los guardaba desde la spec 001.
- **D61 — Panel de plataforma solo con conteos** (estudiantes, talleres, contrato, última actividad), con
  `sin_aislamiento` permitido en `colegios/admin.py`. El operador no edita la retención, el umbral ni el contrato.
- **D62 — Umbral de alerta por colegio** (75 por defecto) en "Configuración"; los reportes lo usan por defecto y
  el parámetro `?umbral=` lo sigue cambiando para una consulta.
- **D63 — "Olvidé mi contraseña" también para cuentas sin clave con membresía vigente.** Corrige un defecto de la
  spec 007: los docentes importados de la v1 no recibían el enlace. La administradora puede enviarlo desde
  "Personas" (F-08). *Motivo:* no hay SSO; las cuentas vaciadas al eliminar un colegio quedan inactivas y siguen
  fuera.

## Spec 010 (2026-12-09)

- **D64 — Despliegue en ensayo en el mini PC, solo por Tailscale.** CT 117 Debian 12 con nginx, gunicorn,
  PostgreSQL 17 local, Mailpit y temporizadores systemd. nginx y nftables aceptan solo al router de Tailscale.
  Certificado de una CA propia. *Motivo:* es un proyecto de portafolio; se ensaya todo lo del piloto sin exponer
  nada a internet.
- **D65 — RLS forzado en todas las tablas de colegio.**
  - Cómo: `fijar_colegio` escribe `app.colegio_id` en la conexión, y `plataforma()` es la única excepción, en los
    módulos que ya podían cruzar colegios.
  - Requisitos: la app y las pruebas usan un rol sin superusuario (también en CI); `refresh_from_db` relee en el
    colegio del propio objeto.
  - *Motivo:* defensa en profundidad del principio I; si la app olvida filtrar, la base no entrega nada.
- **D66 — IP real solo desde proxies de confianza** (`IPRealMiddleware` + `PROXIES_CONFIABLES`), validando que sea
  una IP. nginx define las cabeceras una sola vez (el `proxy_params` de Debian duplicaba `X-Real-IP` y daba 500).
- **D67 — Respaldos cifrados con `age`:**
  - el volcado lo hace el superusuario por socket local, porque RLS se lo ocultaría al rol de la app;
  - copia en otro disco y 30 días de retención;
  - la llave privada vive fuera del servidor y la restauración la recibe por stdin.
  - *Motivo:* plan §7.
- **D68 — Vigilancia por la auditoría** (`vigilar` cada hora) con alertas agrupadas y correo al operador; errores
  500 por `AdminEmailHandler`; `DisallowedHost` solo al registro. *Motivo:* plan §8 sin montar un servicio de
  monitoreo para el ensayo.
- **D69 — Documentos legales como borradores de portafolio** en `docs/legal/`, marcados como no revisados.

