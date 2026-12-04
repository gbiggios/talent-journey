# Implementation Plan: Cuentas y acceso

**Branch**: `v2-django` | **Date**: 2026-12-04 | **Spec**: [spec.md](spec.md)

**Input**: Feature specification from `specs/002-cuentas-acceso/spec.md`

## Summary

Cerrar el §5 del plan de seguridad:
- invitaciones por correo con token de un solo uso (solo se guarda su SHA-256);
- verificación en dos pasos TOTP propia, con secreto cifrado (MultiFernet) y códigos de recuperación con HMAC,
  obligatoria para administradores y operador;
- bloqueo por intentos con django-axes;
- recuperación y cambio de clave con las vistas de Django;
- `version_sesion` para cerrar todas las sesiones de una cuenta;
- expiración por inactividad según el rol;
- gestión de "Personas" del colegio.

Detalle en [research.md](research.md).

## Technical Context

**Language/Version**: Python 3.13

**Primary Dependencies**: Django 6.1. Nuevas: django-axes 9.1, pyotp 2.12, segno 1.6 (QR SVG), cryptography 51.

**Storage**: PostgreSQL 17; tablas nuevas `Invitacion`, `DispositivoTOTP`, `CodigoRecuperacion` y las de axes

**Testing**: pytest + pytest-django con CSRF real; correo `locmem`; `freezegun` no hace falta (se manipulan las
fechas de los modelos)

**Target Platform / Project Type**: igual que la spec 001

**Performance Goals**: login < 1 s (Argon2 en producción)

**Constraints**:
- secretos MFA cifrados;
- tokens y códigos solo como hash;
- mensajes sin enumeración;
- CSP estricta (QR como SVG en línea sin `style`).

**Scale/Scope**: unas 15 rutas nuevas; 3 modelos nuevos

## Constitution Check

| Principio | Cómo lo cumple | Estado |
|---|---|---|
| I. Aislamiento | `Invitacion` hereda `ColegioModel`; las vistas de Personas usan el colegio activo; matriz ampliada con 4 rutas; aceptar la invitación usa `sin_aislamiento` solo en `cuentas/invitaciones.py` (módulo autorizado, auditado) | ✅ |
| II. Datos de menores | Sin datos de NNA en esta spec; correos de adultos con HMAC en la auditoría; intentos de axes con retención corta | ✅ |
| III. Seguro por defecto | Sin claves fijadas por terceros, MFA obligatorio para admins, bloqueo por intentos, sesiones que vencen, tokens hasheados, secretos cifrados | ✅ |
| IV. Punta a punta | Cada flujo (invitar → aceptar → MFA → panel) se prueba con POST reales y en el navegador | ✅ |
| V. Integridad | Única invitación pendiente por colegio y correo (índice parcial); aceptación atómica con `select_for_update`; al menos una admin activa | ✅ |
| VI. Pruebas reales | Pruebas de cada FR, incluidos permisos, aislamiento, repetición de códigos y concurrencia | ✅ |
| VII. Migraciones | Migraciones nuevas; `version_sesion` con valor por defecto | ✅ |
| VIII. Español | Correos, páginas de bloqueo y errores en español | ✅ |
| IX. Specs | Esta spec + STRIDE | ✅ |
| X. Simplicidad | Vistas de Django y piezas pequeñas en vez de allauth (R1) | ✅ |

## Modelado de amenazas (STRIDE)

| Amenaza | Escenario | Mitigación |
|---|---|---|
| **S** | Robo de contraseña de una administradora | TOTP obligatorio; anti-repetición; bloqueo de 15 min tras 5 códigos fallidos |
| **S** | Fuerza bruta del login | axes por cuenta + IP; mensajes y tiempos iguales (el hasher corre aunque el usuario no exista) |
| **S** | Interceptar o reutilizar un enlace de invitación | Token de 256 bits, solo su SHA-256 en la BD, 72 h, un solo uso, se invalida al reenviar; aceptar con cuenta existente exige entrar con esa cuenta |
| **T** | Aceptar una invitación dos veces o para otra cuenta | `select_for_update` + transacción; el correo de la cuenta debe coincidir |
| **R** | Negar haber invitado o desactivado a alguien | Eventos con actor, colegio y recurso |
| **I** | Enumerar correos por login, recuperación o invitación | Mensajes genéricos; la recuperación responde igual; la página de invitación inválida no distingue la causa |
| **I** | Filtración de la BD | Secretos TOTP cifrados (llaves fuera de la BD); códigos y tokens solo como hash |
| **D** | Bloquear a otra persona adivinando su correo | Bloqueo por cuenta **y** IP; cooloff corto |
| **E** | Un docente se invita a sí mismo como admin o gestiona Personas | `requiere_rol(ADMIN)` en Personas; la matriz cubre el acceso entre colegios; el rol de la invitación lo fija la admin |
| **E** | El operador ve o fija claves | El panel ya no crea usuarios ni fija contraseñas; el restablecimiento de MFA queda auditado |

## Project Structure

```text
talent/core/cifrado.py                      # MultiFernet + CampoCifrado
talent/core/management/commands/generar_llave_cifrado.py
talent/cuentas/
├── models.py          # + version_sesion, DispositivoTOTP, CodigoRecuperacion
├── mfa.py             # servicio TOTP: crear, confirmar, verificar, códigos, requiere_mfa()
├── middleware.py      # VersionSesion, ExpiracionSesion, SegundoPaso
├── invitaciones.py    # servicio: invitar, reenviar, revocar, aceptar (único módulo con sin_aislamiento)
├── views.py / forms.py / urls.py
├── axes.py            # username normalizado, vista de bloqueo, señal → auditoría
└── admin.py           # sin alta de usuarios; acción de restablecer MFA
talent/colegios/
├── models.py          # + Invitacion
├── personas.py        # vistas y servicio de Personas (membresías del colegio activo)
└── admin.py           # vista "Invitar administradora"
templates/cuentas/{cuenta,clave_*,verificacion_*,invitacion_*,bloqueado}.html
templates/colegios/personas.html
templates/correos/{invitacion,recuperar_clave}.txt
tests/test_invitaciones.py, test_mfa.py, test_bloqueo.py, test_clave.py, test_personas.py, test_sesiones.py
```

## Complexity Tracking

Sin violaciones.
