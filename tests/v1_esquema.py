"""Una base SQLite con el esquema real de la v1 (tag `v1-flask`, según su SQLAlchemy) y datos sintéticos."""

import sqlite3

ESQUEMA = """
CREATE TABLE docente (
    id_docente INTEGER NOT NULL, rut_docente VARCHAR(20) NOT NULL, nombre VARCHAR(50) NOT NULL,
    apellido_paterno VARCHAR(50) NOT NULL, apellido_materno VARCHAR(50) NOT NULL,
    telefono VARCHAR(20) NOT NULL, correo VARCHAR(100) NOT NULL, "contraseña" VARCHAR(150) NOT NULL,
    activo BOOLEAN,
    PRIMARY KEY (id_docente), UNIQUE (rut_docente));
CREATE TABLE sala (id_sala INTEGER NOT NULL, nombre_sala VARCHAR(50) NOT NULL, PRIMARY KEY (id_sala));
CREATE TABLE estudiantes (
    id_estudiante INTEGER NOT NULL, rut_estudiante VARCHAR(20) NOT NULL, nombre VARCHAR(50) NOT NULL,
    apellido_paterno VARCHAR(50) NOT NULL, apellido_materno VARCHAR(50) NOT NULL, curso VARCHAR(20),
    correo_institucional VARCHAR(100), PRIMARY KEY (id_estudiante), UNIQUE (rut_estudiante));
CREATE TABLE user (
    id INTEGER NOT NULL, username VARCHAR(150) NOT NULL, password VARCHAR(150) NOT NULL, is_admin BOOLEAN,
    id_docente INTEGER, PRIMARY KEY (id), UNIQUE (username),
    FOREIGN KEY(id_docente) REFERENCES docente (id_docente));
CREATE TABLE taller (
    taller_id INTEGER NOT NULL, nombre VARCHAR(100) NOT NULL, horario VARCHAR(50) NOT NULL,
    id_sala INTEGER NOT NULL, id_docente INTEGER NOT NULL, objetivo_general VARCHAR(200) NOT NULL,
    PRIMARY KEY (taller_id));
CREATE TABLE estudiante_taller (
    id_taller_estudiante INTEGER NOT NULL, id_estudiante INTEGER NOT NULL, taller_id INTEGER NOT NULL,
    PRIMARY KEY (id_taller_estudiante));
CREATE TABLE clase (
    id_clase INTEGER NOT NULL, taller_id INTEGER NOT NULL, fecha DATE NOT NULL, comentario_bitacora TEXT,
    suspendida BOOLEAN, PRIMARY KEY (id_clase));
CREATE TABLE planificacion (
    id_planificacion INTEGER NOT NULL, taller_id INTEGER NOT NULL, mes VARCHAR(50) NOT NULL, habilidades TEXT,
    recursos TEXT, actividades TEXT, estado VARCHAR(20) NOT NULL, PRIMARY KEY (id_planificacion));
CREATE TABLE asistencia_estudiante (
    id_asistencia INTEGER NOT NULL, id_clase INTEGER NOT NULL, id_estudiante INTEGER NOT NULL,
    presencia BOOLEAN NOT NULL, justificacion TEXT, PRIMARY KEY (id_asistencia));
"""

DATOS = {
    "sala": [(1, "Sala de Música"), (2, "Gimnasio")],
    "docente": [
        (1, "11111111-1", "Camila", "Rojas", "Soto", "912345678", "camila@colegio.cl", "pbkdf2:x", 1),
        (2, "22222222-2", "Felipe", "Muñoz", "Pérez", "912345678", "felipe@colegio.cl", "pbkdf2:x", 1),
    ],
    "user": [(1, "admin", "pbkdf2:x", 1, None), (2, "11111111-1", "pbkdf2:x", 0, 1)],
    "taller": [
        (1, "Orquesta", "Lunes 17:00-18:00", 1, 1, "Tocar en conjunto"),
        (2, "Coro", "A convenir", 1, 1, "Cantar a varias voces"),
        (3, "orquesta", "Martes 17:00-18:00", 2, 2, "Segunda orquesta"),
    ],
    "estudiantes": [
        (1, "12.345.678-5", "Martina", "Soto", "Díaz", "5° Básico", "martina@colegio.cl"),
        (2, "21000137-1", "Tomás", "Muñoz", "Rojas", "6° Básico", "tomás@colegio.cl"),
        (3, "9.876.543-3", "Ana", "Pérez", "Silva", "5° Básico", None),
    ],
    "estudiante_taller": [(1, 1, 1), (2, 2, 1), (3, 3, 1), (4, 1, 2), (5, 1, 2)],
    "clase": [
        (1, 1, "2025-04-07", "Ensayo general del repertorio", 0),
        (2, 1, "2025-04-07", None, 0),
        (3, 1, "2025-04-14", "Martina Soto tocó el violín", 0),
        (4, 2, "2025-04-08", None, 1),
    ],
    "asistencia_estudiante": [
        (1, 1, 1, 1, None),
        (2, 1, 2, 0, "Certificado médico"),
        (3, 1, 3, 0, None),
        (4, 2, 1, 1, None),
        (5, 3, 1, 0, "Viaje familiar"),
        (6, 3, 2, 0, "Se quedó dormido"),
        (7, 3, 3, 1, None),
    ],
    "planificacion": [
        (1, 1, "abril", "Ritmo", "Atriles", "Ensayos", "Planificado"),
        (2, 1, "Abril", "Otra", "Otra", "Otra", "En desarrollo"),
        (3, 1, "Primer semestre", "x", "x", "x", "No realizado"),
        (4, 2, "mayo", "Voces", "Piano", "Ensayos", "Planificado"),
    ],
}


def crear_base_v1(ruta, **cambios):
    """`cambios`: tabla → filas que reemplazan las de DATOS."""
    conexion = sqlite3.connect(ruta)
    conexion.executescript(ESQUEMA)
    for tabla, filas in {**DATOS, **cambios}.items():
        for fila in filas:
            conexion.execute(f'INSERT INTO "{tabla}" VALUES ({", ".join("?" * len(fila))})', fila)  # noqa: S608
    conexion.commit()
    conexion.close()
    return ruta
