# Plan de seguridad y protección de datos

*Versión 1.0 — 2026-12-04. Aplica a la v2 (SaaS multi-colegio en Django). Se revisa al cerrar cada spec que toque
datos personales y antes del piloto.*

Talent Journey va a guardar datos de **niños, niñas y adolescentes (NNA)** de varios colegios. Un error de
aislamiento expone a los alumnos de un colegio ante otro; una filtración no se puede deshacer. Por eso este plan
manda sobre la comodidad: ante la duda, se elige la opción más restrictiva.

> **Aviso:** este plan es técnico. Antes del piloto, un abogado debe revisar el contrato de encargo, la política de
> privacidad y la evaluación de impacto (§9).

---

## 1. Marco legal y roles

| Norma | Estado (verificado 2026-12-04) | Qué implica |
|---|---|---|
| **Ley 19.628** (vida privada) | Vigente hoy | Base actual: finalidad, confidencialidad, derechos de acceso/rectificación/cancelación |
| **Ley 21.719** (nueva ley de datos personales) | Publicada 13-12-2024. **Entra en vigencia el 15-10-2027** (postergada por la **Ley 21.855**, publicada 23-11-2026, que no cambia obligaciones) | Principios, derechos ARCO + portabilidad + bloqueo, deber de seguridad, reporte de vulneraciones a la **Agencia de Protección de Datos Personales**, régimen especial de NNA (art. 16 quáter), sanciones |

**Régimen de NNA (art. 16 quáter, Ley 21.719):** todo tratamiento atiende al **interés superior** y la **autonomía
progresiva** del NNA. Para **menores de 14 años** se exige consentimiento de padres, representantes o quien tenga su
cuidado personal, salvo que la ley lo autorice o mande; entre 14 y 17 rigen en general las reglas de adultos, con
reglas especiales para datos sensibles. La redacción tiene ambigüedades señaladas por la doctrina, así que **se
adopta la lectura restrictiva**.

**Roles:**
- **Cada colegio es el *responsable*** del tratamiento: decide para qué se usan los datos de sus alumnos y obtiene la
  base de licitud (matrícula, consentimiento de apoderados cuando corresponda).
- **Talent Journey es el *encargado***: trata los datos **solo por cuenta y según instrucciones** del colegio, bajo
  contrato (§9). Nunca usa los datos para fines propios: ni analítica cruzada entre colegios, ni marketing, ni
  entrenamiento de modelos.
- **Subencargados**: proveedor de hosting, servicio de correo y cualquier otro que toque datos. Se listan y se
  informan al colegio.

**Meta:** que el piloto cumpla la Ley 21.719 desde el primer día, aunque aún no esté vigente.

## 2. Principios de diseño

1. **Aislamiento entre colegios por defecto y a prueba de fallos.** Si el sistema no sabe a qué colegio pertenece
   una consulta, falla. Nunca devuelve "todo".
2. **Minimización.** Solo se guarda lo indispensable para gestionar talleres y asistencia. Cada campo personal nuevo
   requiere una justificación en su spec.
3. **Privacidad por diseño y por defecto.** Lo más restrictivo es la configuración inicial: roles mínimos, exportes
   limitados y retención acotada.
4. **Mínimo privilegio.** Cada rol ve y hace solo lo que necesita; el docente solo ve sus talleres.
5. **Defensa en profundidad.** Ningún control es el único: aplicación + base de datos + red + monitoreo.
6. **Trazabilidad.** Todo acceso sensible deja rastro inmutable.
7. **Sin datos reales fuera de producción.** Desarrollo, pruebas, demos y capturas usan solo datos sintéticos.

## 3. Inventario y clasificación de datos

| Dato | Titular | Clasificación | Tratamiento |
|---|---|---|---|
| Nombre, apellidos, curso | Estudiante (NNA) | **Restringido** | Necesario |
| RUT | Estudiante (NNA) | **Restringido** | Opcional por colegio (sirve para importar y evitar duplicados). **Cifrado en campo** + índice ciego (HMAC) para buscar y validar unicidad |
| Correo institucional | Estudiante (NNA) | **Restringido** | Opcional. Cifrado en campo |
| Asistencia (presente/ausente) | Estudiante (NNA) | **Restringido** | Necesario |
| Motivo de inasistencia | Estudiante (NNA) | **Restringido** (puede rozar dato **sensible** de salud) | **Categoría cerrada** (Salud / Familiar / Otro) + nota breve opcional con aviso "no registrar diagnósticos". Nota cifrada |
| Bitácora y planificación | Docente (puede mencionar NNA) | Confidencial | Aviso en la UI: "no identifique alumnos por nombre ni registre información de salud" |
| Nombre, RUT, teléfono, correo | Docente | Confidencial | RUT y teléfono cifrados en campo |
| Cuentas: correo, hash de clave, MFA | Usuarios | Confidencial | Hash Argon2; secretos MFA cifrados |
| Registro de auditoría | Usuarios | Confidencial | Sin datos personales de NNA: solo IDs y la acción |

**No se guardan, por diseño:** fotos, direcciones, datos de salud o diagnósticos, notas o calificaciones, datos de
apoderados (fuera del alcance hasta que una spec lo justifique y pase evaluación de impacto), geolocalización, ni
datos biométricos.

## 4. Aislamiento multi-colegio (D13)

**Capa 1 — Aplicación (spec 001):**
- Todo modelo con datos de un colegio hereda de `ColegioModel` (`colegio` FK NOT NULL, indexada).
- `ColegioManager` filtra por el colegio activo y **lanza una excepción si no hay colegio en contexto**. Para hacer
  una consulta global hay que usar explícitamente un manager `sin_aislamiento`, que solo existe para tareas de
  plataforma auditadas.
- El colegio activo se fija en un middleware **a partir de la membresía del usuario autenticado**, nunca a partir de
  un parámetro, header o subdominio controlable por el cliente sin validar contra esa membresía.
- Las restricciones de unicidad incluyen `colegio` (p. ej. RUT único **por colegio**).
- En URLs se usan **UUID**, no IDs secuenciales, para no revelar volumen ni permitir enumeración.
- Las claves de caché, los archivos generados (exportes) y las colas de tareas llevan el colegio en su clave y ruta.
- Un recurso de otro colegio responde **404**, no 403, para no confirmar que existe.

**Capa 2 — Base de datos (spec 010):** *Row-Level Security* de PostgreSQL en las tablas con datos de colegios. La
app fija `app.colegio_id` por transacción y las políticas impiden leer o escribir filas de otro colegio, aunque haya
un bug en la capa 1. El usuario de BD de la app no es dueño de las tablas (no puede saltarse RLS).

**Verificación (obligatoria en CI):**
- Prueba de contrato: todo modelo con datos personales hereda `ColegioModel` (la prueba falla si alguien agrega uno
  que no).
- Matriz de aislamiento: para **cada** URL con identificador, un usuario del colegio A pidiendo un objeto del
  colegio B recibe 404, en GET y POST.
- Prueba de que el manager falla sin contexto de colegio.

## 5. Identidad y acceso (spec 002)

- **Roles:** superadmin de plataforma · administrador de colegio · docente. Los permisos se verifican por acción y
  por objeto (el docente solo opera sobre sus talleres). Un usuario puede pertenecer a más de un colegio, con un rol
  distinto en cada uno; elige el colegio activo al entrar.
- **Sin contraseñas por defecto:** se acabó "clave = RUT". Las cuentas se crean por **invitación** con un enlace de
  un solo uso que vence en 72 h; el usuario define su clave.
- **Contraseñas:** hash **Argon2**; mínimo 12 caracteres; validadores de Django (similitud, comunes, numéricas);
  rechazo de claves filtradas conocidas (lista local, sin enviar la clave a terceros).
- **MFA (TOTP) obligatorio** para administradores de colegio y superadmin; opcional y recomendado para docentes.
  Códigos de recuperación de un solo uso.
- **Fuerza bruta:** bloqueo progresivo por usuario e IP (django-axes) + límite de tasa en el proxy. Respuestas y
  tiempos iguales exista o no el usuario.
- **Sesiones:** cookie `HttpOnly` + `Secure` + `SameSite=Lax`; se rota el ID al entrar; inactividad de 30 min para
  administradores y 8 h para docentes; al cambiar la clave o desactivar la cuenta **se cierran todas las sesiones**.
- **Recuperar clave:** token de un solo uso que vence en 1 h, y mensaje genérico ("si la cuenta existe, enviamos un
  correo").
- **Desactivar = efecto inmediato:** la cuenta no entra y sus sesiones mueren. La salida de un docente se hace
  desactivando, no borrando (se conserva el historial).

## 6. Seguridad de la aplicación

Línea base: **OWASP ASVS nivel 2**, con nivel 3 en autenticación, sesiones y control de acceso. Además
`manage.py check --deploy` sin advertencias.

- **Cabeceras:** HSTS (1 año, `includeSubDomains`), CSP estricta sin `unsafe-inline` (scripts con nonce; htmx y
  Bootstrap servidos desde el propio dominio, no desde CDN), `X-Frame-Options: DENY`, `X-Content-Type-Options`,
  `Referrer-Policy: same-origin` y `Permissions-Policy` restrictiva.
- **CSRF** en todo POST; htmx envía el token por header.
- **Entrada:** toda escritura pasa por formularios de Django con validación del lado del servidor; solo el ORM (sin
  SQL crudo salvo en migraciones revisadas); autoescape de plantillas sin `|safe` sobre datos de usuarios.
- **Archivos subidos** (solo la carga de Excel): `.xlsx` únicamente (sin macros `.xlsm`), máximo 2 MB, se procesan en
  memoria y **no se guardan**; filas y columnas limitadas; se valida cada fila.
- **Exportes:** se neutraliza la **inyección de fórmulas** (celdas que empiezan con `= + - @` llevan un apóstrofo
  delante). Cada exporte queda en la auditoría y solo lo pueden hacer roles autorizados.
- **Errores:** `DEBUG=False` en producción, páginas de error propias, nunca trazas ni SQL al usuario.
- **Admin de Django:** en una ruta no predecible, solo para superadmin, con MFA y accesible solo por la VPN de
  administración (Tailscale).
- **Dependencias:** versiones fijadas (archivo de bloqueo), `pip-audit` en CI y alertas de GitHub (Dependabot).
- **Análisis estático:** `bandit` en CI; revisión de seguridad en cada PR que toque autenticación, permisos o datos
  personales.

## 7. Protección de los datos

- **En tránsito:** TLS 1.2+ en todo (HTTPS obligatorio con HSTS); la conexión a la BD va por red interna, nunca
  expuesta a internet.
- **En reposo:**
  - disco cifrado en el servidor (LUKS o el equivalente del proveedor);
  - **cifrado de campo** (AES vía `cryptography`/Fernet, con `MultiFernet` para rotar llaves) para RUT, correos,
    teléfonos, notas de inasistencia y secretos MFA;
  - las llaves viven fuera de la BD (variables de entorno del servidor con permisos 600 o un gestor de secretos) y se
    rotan al menos una vez al año o ante sospecha.
- **Respaldos:** diarios, **cifrados** (age/GPG) antes de salir del servidor, copia fuera del sitio, retención de 30
  días y **prueba de restauración mensual** documentada. Al vencer, un respaldo se destruye, así las supresiones
  también llegan a los respaldos.
- **Retención:** la define cada colegio dentro de límites (por defecto: año escolar en curso + 2 años para asistencia
  y planificaciones). Al vencer, los datos se **anonimizan** (los conteos agregados quedan, sin identidad).
- **Fin del contrato:** el colegio descarga todos sus datos (exporte completo) y luego se eliminan de producción
  dentro de 30 días (y de los respaldos al vencer su retención), con constancia escrita de la eliminación.
- **Logs de aplicación:** sin datos personales (ni RUT ni nombres; solo UUIDs) y con retención de 90 días.

## 8. Auditoría y monitoreo

- **Bitácora de auditoría append-only** (tabla sin UPDATE/DELETE para el usuario de la app): quién, qué acción, sobre
  qué objeto (UUID), colegio, cuándo, IP y resultado. Se registra:
  - inicios de sesión (exitosos y fallidos) y cambios de clave o MFA;
  - altas, bajas y cambios de rol;
  - creación, edición y eliminación de datos de NNA;
  - **todo exporte e importación**;
  - accesos del superadmin a datos de un colegio.
- El administrador de cada colegio ve la auditoría de **su** colegio.
- **Modo soporte:** el superadmin no navega datos de colegios por defecto. Para dar soporte activa un acceso
  temporal (máximo 1 h), con un motivo escrito, que queda auditado y visible para el colegio.
- **Alertas:**
  - ráfagas de logins fallidos;
  - exportes masivos;
  - muchos 404 entre colegios (posible enumeración);
  - cualquier acción de superadmin;
  - errores 500 repetidos.
- **Monitoreo de errores** autoalojado (GlitchTip o Sentry self-hosted) con **limpieza de datos personales** antes de
  enviar el evento.

## 9. Gobernanza y cumplimiento

Antes del piloto deben existir estos documentos (plantillas en `docs/legal/`, revisadas por un abogado):

1. **Contrato de encargo de tratamiento** con cada colegio: finalidad, instrucciones, confidencialidad, medidas de
   seguridad (este plan), subencargados, aviso de incidentes, devolución y eliminación al término, y derecho del
   colegio a auditar.
2. **Política de privacidad** y **términos de servicio** de la plataforma.
3. **Aviso para apoderados** que el colegio puede entregar: qué datos se tratan, para qué, quién los trata y cómo
   ejercer derechos.
4. **Registro de actividades de tratamiento**: el inventario de §3 con finalidad, base, retención y subencargados.
5. **Evaluación de impacto en protección de datos (EIPD)**: obligatoria en la práctica por tratar datos de NNA a
   escala. Se actualiza en cada cambio relevante.
6. **Derechos de los titulares** (acceso, rectificación, supresión, oposición, portabilidad, bloqueo): el colegio los
   gestiona como responsable; la plataforma le da las herramientas (spec 008) para exportar, corregir, bloquear o
   anonimizar los datos de un estudiante, y Talent Journey responde a sus solicitudes en un plazo máximo de
   5 días hábiles.
7. **Responsable de seguridad y privacidad**: el desarrollador (rol nombrado), con contacto publicado.

## 10. Respuesta a incidentes

1. **Detectar:** alertas (§8), avisos de usuarios o terceros.
2. **Contener** (objetivo: < 1 h desde la detección). Interruptores disponibles:
   - suspender un colegio o una cuenta;
   - cerrar todas las sesiones;
   - rotar `SECRET_KEY` y las llaves de cifrado;
   - modo solo lectura.
3. **Evaluar:** qué datos, de qué colegios, cuántos titulares, si eran NNA y si hubo exfiltración.
4. **Avisar a cada colegio afectado** (responsable) **dentro de 24 h desde la confirmación**, con la información
   necesaria para que este notifique a la Agencia y, cuando corresponda, a los titulares o apoderados. La Ley 21.719
   exige reportar las vulneraciones que generen riesgo razonable; no se espera a confirmar todos los detalles para
   dar el primer aviso.
5. **Recuperar y corregir la causa;** prueba que cubra el caso.
6. **Postmortem escrito**, sin culpas, en `docs/incidentes/` (sin datos personales). Revisión de este plan.

Se ensaya un simulacro antes del piloto.

## 11. Infraestructura (spec 010)

- Contenedores Docker: imágenes mínimas, procesos sin root, sistema de archivos de solo lectura donde se pueda.
- Postgres sin puerto expuesto; el usuario de la app tiene privilegios mínimos (no es dueño de las tablas, así RLS
  aplica). Otro usuario se encarga de las migraciones.
- Proxy inverso (Caddy) con TLS automático y límite de tasa.
- Servidor: solo llaves SSH, sin root remoto, firewall que solo deja pasar 80/443, actualizaciones de seguridad
  automáticas, acceso de administración solo por Tailscale.
- Entornos separados (desarrollo/producción) con llaves distintas; nunca se copia la BD de producción a otro entorno.
- **Ubicación de los datos:** se elige un proveedor y una región documentados en el registro de tratamiento; si los
  datos salen de Chile, se revisan las reglas de transferencia internacional de la Ley 21.719 y se informa al colegio.

## 12. Verificación continua

- **CI en cada push** (falla si algo falla):
  - pruebas, incluida la matriz de aislamiento;
  - `bandit`, `pip-audit` y `detect-secrets`/`gitleaks`;
  - `makemigrations --check`;
  - `check --deploy` con la configuración de producción.
- **Protección de push de secretos** activada en GitHub.
- **Modelado de amenazas (STRIDE)** breve en el `plan.md` de cada spec que toque datos personales o permisos.
- **Escaneo con OWASP ZAP** contra el entorno de pruebas antes del piloto y en cada versión mayor; hallazgos altos
  bloquean la publicación.
- **Revisión de este plan** al cerrar cada spec que toque datos personales y una vez al año.

## 13. Dónde se implementa cada control

| Spec v2 | Controles de este plan |
|---|---|
| 001 Base Django | §4 capa 1 + pruebas de aislamiento, cabeceras y CSP (§6), auditoría base (§8), CI (§12), errores propios, settings por entorno |
| 002 Cuentas y acceso | §5 completo |
| 003 Año escolar y catálogos | §3 minimización, cifrado de campo (§7), desactivar en vez de borrar |
| 004 Clases y asistencia | Motivo de inasistencia como categoría (§3), auditoría de cambios de asistencia |
| 005 Planificación y bitácora | Avisos de no registrar datos de NNA ni de salud (§3) |
| 006 Reportes y exportes | Inyección de fórmulas, auditoría y permisos de exporte (§6, §8) |
| 007 Carga masiva e importación v1 | Archivos (§6), validación por fila, sin guardar el archivo |
| 008 Derechos y ciclo de vida | §7 retención, anonimización y fin de contrato; §9.6 derechos |
| 009 Plataforma | Modo soporte auditado (§8), alta de colegio con aceptación del contrato (§9) |
| 010 Despliegue del piloto | §4 capa 2 (RLS), §7 respaldos, §10 simulacro, §11 completo, ZAP (§12), documentos legales (§9) |

## Fuentes

- Ley 21.719 (texto): <https://www.bcn.cl/leychile/navegar?idNorma=1209272>
- Ley 21.855 (posterga la vigencia al 15-10-2027): <https://www.bcn.cl/leychile/navegar?idLey=21855> ·
  [Diario Constitucional](https://www.diarioconstitucional.cl/estudios-juridicos/alerta-legal-nueva-ley-de-proteccion-de-datos-personales-se-posterga-al-15-de-octubre-de-2027) ·
  [Garrigues](https://www.garrigues.com/es_ES/noticia/chile-aplaza-octubre-2027-entrada-vigencia-nueva-ley-proteccion-datos-personales-modifica)
- Régimen de NNA (art. 16 quáter):
  [Actualidad Jurídica DOE](https://actualidadjuridica.doe.cl/con-permiso-de-los-padres-la-estrecha-base-de-licitud-para-tratar-datos-de-ninos-y-ninas-en-la-nueva-ley-de-proteccion-de-datos-personales/)
- OWASP ASVS: <https://owasp.org/www-project-application-security-verification-standard/>
