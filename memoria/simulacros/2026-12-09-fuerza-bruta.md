# Simulacro de incidente: fuerza bruta contra una administradora (2026-12-09)

Ensayo del plan de respuesta a incidentes ([plan de seguridad](../plan-seguridad.md) §10) sobre el piloto desplegado
(spec 010). Datos sintéticos; atacante y defensor son el autor.

## Escenario

Alguien con el correo de la administradora de Altamira (`admin.altamira@ejemplo.cl`) intenta adivinar su clave
desde un equipo de la tailnet.

## Línea de tiempo (hora de Chile)

| Hora | Fase | Qué pasó |
|---|---|---|
| 23:17:20 | Ataque | 25 intentos en 1,8 s con claves equivocadas |
| 23:17:21 | Contención automática (nginx) | El límite de tasa de `/entrar/` respondió 429 desde el 5.º intento: 21 de 25 no llegaron a la app |
| 23:17–23:19 | Contención automática (app) | django-axes bloqueó la cuenta para esa IP tras los fallos; incluso la **clave correcta** recibió 429 durante los 15 minutos de espera |
| 23:19 | Ataque lento | 6 intentos espaciados (bajo el límite de nginx): todos rechazados por el bloqueo |
| 23:20 | Detección | `vigilar` (el mismo del temporizador horario) envió al operador "10 alertas de seguridad": ráfaga de 13 fallos desde 10.51.79.139 y 9 bloqueos |
| 23:22 | Contención manual | El operador desactivó la cuenta desde el panel de plataforma (evento `plataforma_usuario_cambiado`) |
| 23:24 | Recuperación | Cuenta reactivada, bloqueo de axes retirado y sesiones invalidadas (`version_sesion`); en un caso real, además, enlace de restablecimiento de clave desde Personas |

## Qué funcionó

- Dos capas de freno independientes: nginx (tasa) y la app (bloqueo por usuario e IP).
- La auditoría registró cada fallo y cada bloqueo sin datos personales; la vigilancia los convirtió en un correo
  al operador sin intervención.
- La contención desde el panel de plataforma quedó auditada.

## Hallazgos y cambios

1. **Alertas repetidas.** Los 9 bloqueos aparecían como 9 alertas. → `vigilar` ahora agrupa por acción, quién y
   dónde ("9 veces, la última el …") y muestra la IP cuando no hay actor.
2. **Ruido de escáneres.** Una petición con un `Host` inválido también llegaba por correo. → En producción el
   aviso de `DisallowedHost` queda solo en el registro.
3. **IP compartida en el ensayo.** Todo el tráfico de la tailnet llega con la IP del router de Tailscale, así que
   el bloqueo por intentos alcanza también a la administradora legítima si entra por la misma vía. Es una
   limitación del ensayo, documentada en `deploy/README.md`; en un piloto real nginx ve la IP pública de cada
   cliente.
4. **Aviso de error 500 probado en vivo.** Antes del simulacro, una cabecera `X-Real-IP` duplicada por la
   configuración de nginx produjo un error 500 al entrar: el operador recibió el correo del error, se corrigió nginx
   y la app ahora descarta cabeceras que no son una IP.

## Pendiente para un piloto real

- Aviso a la administradora afectada por un canal distinto del correo comprometido.
- Plantilla de comunicación al colegio (responsable) y, si hubiera vulneración de datos, a la Agencia de
  Protección de Datos Personales (Ley 21.719).
