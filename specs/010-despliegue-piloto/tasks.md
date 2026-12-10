---
description: "Tareas de la spec 010"
---

# Tasks: Despliegue del piloto (ensayo)

**Tests**: obligatorios (constitución VI).

## Phase 1: En la app

- [ ] T001 [US2] RLS: migración, `set_config` en el contexto, `plataforma()`, ajustes en los módulos de plataforma;
  tests `test_rls.py` (filas ajenas, sin contexto, escritura cruzada, contrato sobre todas las tablas)
- [ ] T002 [US1] `IPRealMiddleware` + axes por `REMOTE_ADDR`; tests `test_ip_real.py`
- [ ] T003 [US4] Comando `vigilar` + correo de errores 500; tests `test_vigilar.py`
- [ ] T004 [US1] `gunicorn`; ajustes de producción (correo configurable, ADMINS, proxies)
- [ ] T005 CI con un rol de Postgres sin superusuario

## Phase 2: Infraestructura

- [ ] T006 [US1] `deploy/`: aprovisionar, desplegar, nginx, systemd, nftables
- [ ] T007 [US1] CT 117 creado y piloto en línea por Tailscale; datos demo
- [ ] T008 [US3] Respaldo cifrado + copia en otro disco + prueba de restauración en el CT 116

## Phase 3: Verificación y documentos

- [ ] T009 [US5] Escaneo ZAP y correcciones
- [ ] T010 [US5] Simulacro de incidente documentado
- [ ] T011 [US6] Guía de despliegue y borradores legales
- [ ] T012 Verificación automática completa + guion en el navegador contra el piloto
- [ ] T013 Memoria + commit + push + **CI verificado por SHA**
