---
description: "Tareas de la spec 002"
---

# Tasks: Cuentas y acceso

**Tests**: obligatorios (constitución VI).

## Phase 1: Setup

- [ ] T001 Agregar django-axes, pyotp, segno y cryptography (`uv add`); `CIFRADO_LLAVES`, `DEFAULT_FROM_EMAIL`, `EMAIL_*` y plazos en settings y `.env.example`; correo de consola en dev y `locmem` en pruebas
- [ ] T002 `talent/core/cifrado.py` (MultiFernet, `CampoCifrado`) + comando `generar_llave_cifrado` + pruebas de cifrado y rotación

## Phase 2: Foundational

- [ ] T003 `Usuario.version_sesion` + `VersionSesionMiddleware` + servicio `cerrar_sesiones(usuario)`; desactivar una cuenta (panel) sube la versión
- [ ] T004 Acciones nuevas de auditoría en `Evento.Accion` + migración
- [ ] T005 Configuración de axes (backend, middleware, parámetros, username normalizado, vista de bloqueo 429, señal → `cuenta_bloqueada`)
- [ ] T006 `ExpiracionSesionMiddleware` (30 min admins/operador, 8 h docentes)

## Phase 3: US2: Verificación en dos pasos (P1) 🎯

- [ ] T007 [US2] Tests `tests/test_mfa.py`:
  - obligatoria para admin y operador; las rutas bloqueadas redirigen a configurar o verificar;
  - configurar con código correcto/incorrecto; códigos de recuperación de un solo uso;
  - anti-repetición; bloqueo tras 5 fallos;
  - opcional para el docente (activar y desactivar); la admin no puede desactivar;
  - regenerar códigos; el secreto se guarda cifrado; auditoría.
- [ ] T008 [US2] Modelos `DispositivoTOTP` y `CodigoRecuperacion` + servicio `talent/cuentas/mfa.py`
- [ ] T009 [US2] `SegundoPasoMiddleware` + vistas de configurar, verificar, desactivar y códigos + plantillas (QR SVG con segno, sin `style`)
- [ ] T010 [US2] Panel de plataforma: acción "Restablecer verificación" (auditada, cierra sesiones)

## Phase 4: US1: Invitaciones (P1)

- [ ] T011 [US1] Tests `tests/test_invitaciones.py`:
  - invitar (correo enviado, token solo como hash);
  - aceptar con cuenta nueva y con cuenta existente; con la sesión de otra cuenta;
  - inválida (usada, revocada, vencida, token falso) con el mismo mensaje;
  - doble aceptación; miembro activo; reenviar invalida el anterior;
  - operador invita a la primera admin; auditoría con HMAC.
- [ ] T012 [US1] Modelo `Invitacion(ColegioModel)` con índice único parcial + migración
- [ ] T013 [US1] Servicio `talent/cuentas/invitaciones.py` y correo `templates/correos/invitacion.txt`
- [ ] T014 [US1] Vista de aceptación (`/invitacion/<token>/`) + formulario de alta + plantillas
- [ ] T015 [US1] Panel de plataforma: "Invitar administradora" en `ColegioAdmin`; `UsuarioAdmin` sin alta ni claves

## Phase 5: US3: Bloqueo por intentos (P1)

- [ ] T016 [US3] Tests `tests/test_bloqueo.py`:
  - 5 fallos → el 6.º se bloquea con la clave correcta (429 en español);
  - el bloqueo es por cuenta + IP (desde otra IP no se bloquea);
  - mensaje idéntico para cuenta existente e inexistente;
  - evento `cuenta_bloqueada` sin correo en claro;
  - el éxito reinicia el contador.

## Phase 6: US4: Recuperar y cambiar clave (P2)

- [ ] T017 [US4] Tests `tests/test_clave.py`:
  - recuperar: mensaje genérico; correo solo a cuentas activas; enlace de un solo uso; vencido;
  - la clave nueva sigue la política;
  - otras sesiones cerradas al recuperar y al cambiar (la actual sigue);
  - auditoría.
- [ ] T018 [US4] Vistas de Django configuradas (`PasswordResetView` y siguientes, `PasswordChangeView`) con plantillas en español, señales → auditoría y `PASSWORD_RESET_TIMEOUT=3600`
- [ ] T019 [US4] Página "Mi cuenta" (`/cuenta/`)

## Phase 7: US5: Personas del colegio (P2)

- [ ] T020 [US5] Tests `tests/test_personas.py`:
  - lista solo del colegio; invitar desde la página;
  - desactivar con efecto inmediato; reactivar;
  - no a sí misma; no a la última admin;
  - docente → 403; matriz para las 4 rutas nuevas.
- [ ] T021 [US5] `talent/colegios/personas.py` (vistas + servicio) + `templates/colegios/personas.html` + enlace en el menú; ampliar `tests/rutas_con_id.py` y la lista de módulos autorizados para `sin_aislamiento`

## Phase 8: US6: Expiración por inactividad (P3)

- [ ] T022 [US6] Tests `tests/test_sesiones.py`:
  - expiración según el rol;
  - `version_sesion` cierra sesiones;
  - la cuenta desactivada en el panel pierde el acceso;
  - el `next` externo se ignora tras el login.

## Phase 9: Polish

- [ ] T023 Ajustar `datos_demo` (sin cambios de claves) y la guía de desarrollo (cifrado, correos en la consola, MFA en dev)
- [ ] T024 Todo el bloque de verificación automática (ruff, pytest, bandit, pip-audit, detect-secrets, migraciones, `check --deploy`)
- [ ] T025 Guion en el navegador (Edge + Playwright) con capturas en `build/capturas/`
- [ ] T026 Memoria: estado, historial, roadmap, decisiones (D22–D24), stack, auditoría (A-xx cerrados), plan de seguridad §13; commit y push; CI verde

## Dependencies

- Setup → Foundational → US2 (MFA) → US1 (invitaciones, que usa el MFA tras aceptar como admin) → US3 → US4 → US5
  → US6 → Polish.
- T005 (axes) bloquea a T016.
