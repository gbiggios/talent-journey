---
description: "Tareas de la spec 010"
---

# Tasks: Despliegue del piloto (ensayo)

**Tests**: obligatorios (constitución VI).

## Phase 1: En la app

- [x] T001 [US2] RLS: migración, `set_config` en el contexto, `plataforma()`, ajustes en los módulos de plataforma;
  tests `test_rls.py` (filas ajenas, sin contexto, escritura cruzada, contrato sobre todas las tablas)
- [x] T002 [US1] `IPRealMiddleware` + axes por `REMOTE_ADDR`; tests `test_ip_real.py`
- [x] T003 [US4] Comando `vigilar` + correo de errores 500; tests `test_vigilar.py`
- [x] T004 [US1] `gunicorn`; ajustes de producción (correo configurable, ADMINS, proxies)
- [x] T005 CI con un rol de Postgres sin superusuario

## Phase 2: Infraestructura

- [x] T006 [US1] `deploy/`: aprovisionar, desplegar, nginx, systemd, nftables
- [x] T007 [US1] CT 117 creado y piloto en línea por Tailscale; datos demo
- [x] T008 [US3] Respaldo cifrado + copia en otro disco + prueba de restauración en el CT 116

## Phase 3: Verificación y documentos

- [x] T009 [US5] Escaneo ZAP y correcciones
- [x] T010 [US5] Simulacro de incidente documentado
- [x] T011 [US6] Guía de despliegue y borradores legales
- [x] T012 Verificación automática completa + guion en el navegador contra el piloto
- [x] T013 Memoria + commit + push + **CI verificado por SHA**
