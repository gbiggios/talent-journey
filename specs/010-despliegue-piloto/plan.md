# Implementation Plan: Despliegue del piloto (ensayo)

**Branch**: `v2-django` | **Date**: 2026-12-09 | **Spec**: [spec.md](spec.md)

## Summary

- **En la app:**
  - `gunicorn`;
  - IP real detrás del proxy;
  - RLS en PostgreSQL con colegio fijado por conexión y modo de plataforma;
  - comando `vigilar`;
  - correo de errores 500;
  - ajustes de producción.
- **En `deploy/`:** scripts de aprovisionamiento y despliegue, configuración de nginx, unidades systemd, respaldo y
  restauración.
- **En el mini PC:** CT 117 con el piloto, accesible solo por Tailscale.
- **Verificación:** escaneo ZAP, simulacro de incidente y borradores legales.

Detalle en [research.md](research.md).

## Technical Context

**Language/Version**: Python 3.13 · Django 6.1 · PostgreSQL 17 · nginx · gunicorn · Debian 12 (LXC)

**Primary Dependencies**: `gunicorn` (nueva); `age`, Mailpit y nftables en el servidor

**Testing**:
- pytest, con RLS activo en desarrollo y en CI (rol sin superusuario);
- en el piloto: curl con la CA, Playwright, ZAP y el simulacro.

**Constraints**:
- base solo local;
- acceso solo por Tailscale;
- secretos fuera de git;
- llave privada de respaldos fuera del servidor.

## Constitution Check

| Principio | Cumplimiento | Estado |
|---|---|---|
| I. Aislamiento | RLS forzado en la base, además de `ColegioManager`; prueba de contrato sobre todas las tablas | ✅ |
| II. Datos de menores | Solo datos sintéticos; respaldos cifrados; secretos fuera de git | ✅ |
| III. Seguro por defecto | DEBUG apagado, HTTPS, HSTS, red cerrada, base sin red | ✅ |
| IV. Punta a punta | Piloto desplegado y usado en el navegador; restauración real | ✅ |
| V. Integridad | Respaldos diarios con prueba de restauración | ✅ |
| VI. Pruebas | RLS, IP real y vigilancia con pruebas; ZAP y simulacro documentados | ✅ |
| VII. Migraciones | Migración de RLS reversible | ✅ |
| VIII. Español | Guía, alertas y documentos en español | ✅ |
| IX/X | Spec + STRIDE; infraestructura como código en `deploy/` | ✅ |

## Modelado de amenazas (STRIDE)

| Amenaza | Escenario | Mitigación |
|---|---|---|
| **S** | Un cliente suplanta su IP con `X-Forwarded-For` | Solo se confía en el proxy local; axes lee `REMOTE_ADDR` reescrito |
| **T** | Un error de código o una inyección lee o escribe en otro colegio | RLS forzado con `WITH CHECK` |
| **R** | Un ataque pasa inadvertido | Vigilancia horaria + correo de errores 500 |
| **I** | Respaldos legibles si se filtran | Cifrados con `age`; llave privada fuera del servidor |
| **I** | Base expuesta en la red | Postgres solo en `localhost`; nftables |
| **D** | Fuerza bruta o subidas enormes | Límite de tasa en `/entrar/`, `client_max_body_size`, axes |
| **E** | La app corre como root | gunicorn como `talent`; secretos 640 |

## Project Structure

```text
deploy/
├── README.md                    # guía de despliegue (A-63)
├── aprovisionar.sh              # paquetes, usuario, Postgres, CA, secretos (una vez)
├── desplegar.sh                 # código, dependencias, migraciones, estáticos, servicios (cada versión)
├── respaldo.sh · restaurar_prueba.sh
├── nginx/talent.conf
└── systemd/{talent-web.service, talent-tarea@.service, *.timer, mailpit.service}
talent/core/middleware.py        # + IPRealMiddleware
talent/colegios/contexto.py      # + set_config y plataforma()
talent/colegios/migrations/0006_rls.py
talent/core/management/commands/vigilar.py
docs/legal/*.md · memoria/simulacros/ · memoria/guias/despliegue.md
tests/test_rls.py · test_ip_real.py · test_vigilar.py
```

## Complexity Tracking

Sin violaciones.
