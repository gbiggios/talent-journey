# Quickstart / guion de verificación: spec 009

## Preparación

`uv run python manage.py migrate` y `uv run python manage.py datos_demo` (registra el contrato aceptado en los
colegios demo que no lo tengan).

## Guion manual

1. **Contrato (US1):** crear un colegio en el panel de plataforma e invitar a su administradora; al entrar ve el
   contrato, lo acepta y llega al panel.
2. **Paneles (US2):** como `admin.aromos@ejemplo.cl`, ver los indicadores; como `docente.aromos@ejemplo.cl`, su clase
   de hoy y próximas; pasar lista con "Marcar todos presentes".
3. **Límites (US3):** en el panel de plataforma bajar el límite de estudiantes de Los Aromos al uso actual; crear uno
   → rechazo con el mensaje; restaurar el límite.
4. **Soporte (US4):** como operador, iniciar un soporte en Los Aromos; navegar; intentar guardar una sala (rechazo);
   terminar. Como administradora, verlo en "Actividad".
5. **Configuración y listas (US6, US7):** cambiar el umbral; buscar talleres; enviar el enlace de clave a un docente.
