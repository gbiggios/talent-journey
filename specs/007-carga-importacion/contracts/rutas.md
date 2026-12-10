# Contrato de interfaz: rutas web y comando (spec 007)

**Rol:** administradora del colegio activo; POST con CSRF.

| Método | Ruta | Resultado |
|---|---|---|
| GET | `/estudiantes/carga/` | Instrucciones, enlace a la plantilla y formulario de subida |
| GET | `/estudiantes/carga/plantilla/` | `plantilla-estudiantes.xlsx` (hoja Estudiantes con encabezados + hoja Instrucciones) |
| POST | `/estudiantes/carga/revisar/` | `archivo` (.xlsx ≤ 2 MB) → resumen y tabla por fila + `token` oculto; archivo inválido → la misma pantalla con el error |
| POST | `/estudiantes/carga/confirmar/` | `token` → aplica y redirige a la lista de estudiantes con el resumen; token vencido, ajeno o alterado → mensaje y vuelta a la carga |

La lista de estudiantes suma el botón "Cargar desde Excel". Sin rutas con UUID: la matriz de aislamiento no cambia;
el token se ata al colegio y al usuario.

## Comando

```text
uv run python manage.py importar_v1 RUTA_SQLITE --colegio "<uuid o nombre>" --anio 2024
    [--inicio 2024-03-01] [--termino 2024-12-15] [--aplicar]
```

- Sin `--aplicar`: prueba completa dentro de una transacción que se revierte; imprime el resumen.
- Con `--aplicar`: guarda y registra el evento `importacion_v1`.
- Errores (archivo, esquema, colegio, año con talleres) → mensaje y código de salida distinto de 0, sin cambios.
