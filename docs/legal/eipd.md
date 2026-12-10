# Evaluación de impacto en protección de datos (EIPD)

> Borrador de portafolio, sin revisión legal. Se actualiza en cada cambio relevante (plan §9.5).

## 1. Descripción

Plataforma multi-colegio para talleres extraprogramáticos. Trata datos de niños, niñas y adolescentes (NNA) a
escala de varios colegios: régimen especial de la Ley 21.719 (art. 16 quáter). Ver el inventario del plan §3 y el
[registro de actividades](registro-actividades.md).

## 2. Necesidad y proporcionalidad

- Solo lo indispensable; RUT y correo opcionales.
- Motivo de inasistencia por categoría, sin diagnósticos.
- El docente ve solo nombre y curso de sus estudiantes.
- Exportes sin RUT, correo, notas ni bitácoras.
- Retención acotada y anonimización.

## 3. Riesgos y medidas

| Riesgo | Prob. | Impacto | Medidas (spec) | Riesgo residual |
|---|---|---|---|---|
| Un colegio ve datos de otro | Baja | Alto | `ColegioManager` + matriz de aislamiento (001), RLS en la base (010) | Muy bajo |
| Robo de cuenta de administradora | Media | Alto | Clave robusta, MFA obligatorio, bloqueo por intentos, límite de tasa, sesiones que vencen (002, 010) | Bajo |
| Filtración de la base o de un respaldo | Baja | Alto | Cifrado de campos y de respaldos, llaves fuera del servidor (003, 010) | Bajo |
| Datos de salud o nombres en textos libres | Media | Medio | Avisos, control de nombres y RUT, cifrado (005) | Medio: el control no detecta apodos |
| Exporte que sale del colegio | Media | Medio | Exportes mínimos, auditados, vigilancia de exportes masivos (006, 010) | Medio: depende del colegio |
| Acceso del personal de la plataforma | Baja | Alto | Modo soporte temporal, solo lectura, auditado y visible (009) | Bajo |
| Datos guardados de más | Media | Medio | Retención y anonimización (008) | Bajo |
| Imposibilidad de atender derechos | Baja | Medio | Herramientas de acceso, rectificación, bloqueo y supresión (008) | Bajo |

## 4. Conclusión

Con las medidas implementadas, el riesgo residual es aceptable para un piloto con un colegio, condicionado a:
- revisión legal de los documentos;
- monitoreo de errores y copia de respaldos fuera del sitio;
- capacitación de la administradora en el uso de exportes y textos libres.
