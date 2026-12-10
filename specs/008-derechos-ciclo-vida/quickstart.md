# Quickstart / guion de verificación: spec 008

## Automático

`uv run pytest` y el resto del bloque de CI. **Esperado:** todo en verde, incluida la matriz ampliada.

## Guion manual

1. **Acceso (US1):** como `admin.aromos@ejemplo.cl`, ficha de un estudiante → "Descargar sus datos" en Excel y JSON.
2. **Bloqueo (US2):** bloquear a un inscrito de Orquesta → como `docente.aromos@ejemplo.cl`, no aparece en "Pasar
   lista" ni en los inscritos; desbloquear → vuelve.
3. **Anonimizar (US3):** un estudiante con bitácoras que lo nombran → la confirmación las lista → escribir
   ANONIMIZAR → la ficha queda anonimizada; el % del taller no cambia.
4. **Privacidad (US4, US5):** "Privacidad" → cambiar la retención; descargar el exporte completo con la contraseña
   (y probar una incorrecta).
5. **Comandos (US4, US6, US7):** `aplicar_retencion`, `eliminar_colegio` sobre el colegio de prueba importado y
   `rotar_llaves`, primero sin `--aplicar`.
