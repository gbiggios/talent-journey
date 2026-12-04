# Definición del proyecto

## Qué es

**Talent Journey** es una aplicación web para gestionar los talleres extraprogramáticos (ACLE) de un colegio:
docentes, estudiantes, salas, talleres, clases, asistencia, bitácoras y planificaciones mensuales.

Nació como proyecto de título de **Analista Programador, INACAP (2024)**, hecho para un colegio real y desplegado
en su momento en Render + AWS RDS (exigencia del ramo de usar "cloud"). Esa base de datos ya no existe.

## Por qué se retoma

1. Dejarlo **funcional de verdad**: que un colegio pueda usarlo un año escolar completo y el siguiente.
2. Que sirva como **pieza de portafolio**: código limpio, seguro, documentado y con capturas.

## Usuarios

- **Administrador** (coordinación ACLE / UTP): gestiona docentes, estudiantes, salas, talleres, clases, asistencia,
  planificaciones, perfiles y reportes.
- **Docente** (monitor del taller): ve solo sus talleres; pasa lista, escribe la bitácora de cada clase y la
  planificación mensual.

## Objetivos

- Todo flujo que la interfaz ofrece funciona de punta a punta y tiene una prueba automatizada.
- Los datos no se corrompen: sin duplicados, sin huérfanos, sin borrados que rompan el historial.
- Soporta varios años escolares sin perder ni pisar datos.
- Seguro por defecto: CSRF, control por rol y por propiedad, sin secretos en el código, claves iniciales que se
  deben cambiar.
- Reportes de asistencia correctos (por taller, por mes y por alumno) y exportables a Excel.

## Alcance

Un solo colegio, en español, interfaz web renderizada en el servidor (Flask + Jinja). Uso desde computador y
celular (Bootstrap responsive).

## No-objetivos

- Multi-colegio / multi-tenant.
- App móvil nativa o SPA.
- Portal para apoderados o estudiantes (puede evaluarse después de las specs planificadas).
- Integración con sistemas externos del colegio (libro de clases, SIGE).
