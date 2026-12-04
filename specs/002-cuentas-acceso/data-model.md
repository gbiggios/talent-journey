# Data Model: Cuentas y acceso

## Cambios a `cuentas.Usuario`

| Campo | Tipo | Reglas |
|---|---|---|
| `version_sesion` | entero ≥ 0 | Por defecto 0. Al subirlo se cierran todas las sesiones de la cuenta (R10) |

## colegios.Invitacion (hereda `ColegioModel`)

| Campo | Tipo | Reglas |
|---|---|---|
| `email` | email | Normalizado a minúsculas |
| `rol` | catálogo `Membresia.Rol` | |
| `token_hash` | texto 64 | SHA-256 del token; único; el token nunca se guarda |
| `expira` | datetime | creación o reenvío + 72 h |
| `creada_por` | FK → Usuario | `PROTECT` |
| `aceptada_en` | datetime nullable | |
| `aceptada_por` | FK → Usuario nullable | `PROTECT` |
| `revocada_en` | datetime nullable | |

**Estado derivado:**
- `aceptada` si tiene `aceptada_en`;
- `revocada` si tiene `revocada_en`;
- `vencida` si `expira` < ahora;
- si no, `pendiente`.

**Restricción:** a lo sumo **una invitación pendiente por (colegio, email)**, con un índice único parcial sobre
(`colegio`, `email`) donde `aceptada_en IS NULL AND revocada_en IS NULL`. Invitar de nuevo revoca la anterior.

## cuentas.DispositivoTOTP

| Campo | Tipo | Reglas |
|---|---|---|
| `id` | UUID | |
| `usuario` | OneToOne → Usuario | `CASCADE` (no es historial) |
| `secreto` | `CampoCifrado` | Base32; cifrado con MultiFernet |
| `confirmado` | bool | Activo solo tras ingresar un código correcto |
| `ultimo_paso` | entero | Paso TOTP del último código aceptado (anti-repetición) |
| `fallos` | entero | Fallos consecutivos |
| `bloqueado_hasta` | datetime nullable | 15 min tras 5 fallos |
| `creado` | datetime | |

## cuentas.CodigoRecuperacion

| Campo | Tipo | Reglas |
|---|---|---|
| `id` | UUID | |
| `usuario` | FK → Usuario | `CASCADE` |
| `codigo_hash` | texto 64 | HMAC-SHA256 del código normalizado; el código nunca se guarda |
| `usado_en` | datetime nullable | |

Se generan 10 por cuenta; regenerar borra los anteriores.

## axes (tablas de la librería)

`AccessAttempt` y `AccessLog` (cuenta, IP, agente, fecha). Retención: se limpian con el `cooloff` y el reset por
éxito; `AccessLog` desactivado (`AXES_DISABLE_ACCESS_LOG=True`) para no duplicar la auditoría propia.

## Auditoría: acciones nuevas

- **invitaciones:** `invitacion_creada`, `invitacion_reenviada`, `invitacion_revocada`, `invitacion_aceptada`,
  `invitacion_invalida`;
- **membresías:** `membresia_desactivada`, `membresia_reactivada`;
- **verificación en dos pasos:** `mfa_activado`, `mfa_desactivado`, `mfa_restablecido`, `mfa_verificado`,
  `mfa_fallido`, `codigos_recuperacion_generados`, `codigo_recuperacion_usado`;
- **cuenta:** `cuenta_bloqueada`;
- **contraseña:** `clave_recuperacion_solicitada`, `clave_restablecida`, `clave_cambiada`.

Los correos de invitaciones y recuperaciones van como `correo_hmac` en `detalle`, nunca en claro.
