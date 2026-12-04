"""Crea las tablas y carga datos de demo en la base local.

Uso:
    python seed.py          # crea tablas y datos si la BD está vacía
    python seed.py --reset  # borra todo y vuelve a cargar

Usuarios creados:
    admin                            (administrador; clave = DEMO_ADMIN_PASSWORD del .env
                                      o una generada al azar que se muestra al terminar)
    11111111-1 / 11111111-1          (docente: usuario y clave = RUT)
"""
import os
import random
import secrets
import sys
from datetime import date, timedelta

from app import create_app
from app.extensions import db
from app.models import (
    AsistenciaEstudiante, Clase, DOCENTE, EstudianteTaller, Estudiantes,
    Planificacion, Sala, Taller, User,
)


NOMBRES = ['Juan', 'María', 'Pedro', 'Ana', 'Luis', 'Sofía', 'Diego', 'Valentina', 'Tomás', 'Isidora',
           'Benjamín', 'Florencia', 'Matías', 'Josefa', 'Vicente', 'Antonia', 'Martín', 'Catalina',
           'Agustín', 'Emilia', 'Joaquín', 'Trinidad', 'Lucas', 'Fernanda']
APELLIDOS = ['Pérez', 'Ramírez', 'González', 'Fernández', 'López', 'Vargas', 'Muñoz', 'Rojas', 'Díaz',
             'Soto', 'Contreras', 'Silva', 'Martínez', 'Sepúlveda', 'Morales', 'Araya']
BITACORAS = ['Calentamiento y repaso de lo visto la semana pasada.', 'Trabajo por grupos; buena participación.',
             'Se introdujo un contenido nuevo; costó al inicio pero avanzaron.', 'Ensayo general para la muestra.',
             'Clase práctica con evaluación formativa.', 'Retroalimentación individual y cierre de la unidad.']
MESES = ['marzo', 'abril', 'mayo', 'junio', 'julio', 'agosto', 'septiembre', 'octubre', 'noviembre']


def cargar_demo(clave_admin):
    rnd = random.Random(2024)  # datos reproducibles

    salas = [Sala(nombre_sala=n) for n in ['Sala de Música', 'Gimnasio', 'Laboratorio de Ciencias', 'Sala de Arte']]
    db.session.add_all(salas)

    admin = User(username='admin', is_admin=True)
    admin.set_password(clave_admin)
    db.session.add(admin)

    docentes = []
    for rut, nombre, ap, am in [
        ('11111111-1', 'Camila', 'Rojas', 'Soto'),
        ('22222222-2', 'Felipe', 'Muñoz', 'Pérez'),
        ('33333333-3', 'Javiera', 'Contreras', 'Lagos'),
    ]:
        docente = DOCENTE(rut_docente=rut, nombre=nombre, apellido_paterno=ap,
                          apellido_materno=am, telefono='912345678',
                          correo=f'{nombre.lower()}@colegio.cl', activo=True)
        docente.set_password(rut)
        db.session.add(docente)
        db.session.flush()
        usuario = User(username=rut, id_docente=docente.id_docente)
        usuario.set_password(rut)
        db.session.add(usuario)
        docentes.append(docente)

    talleres = [
        Taller(nombre='Orquesta', horario='Lunes 17:00-18:00', sala=salas[0], docente=docentes[0],
               objetivo_general='Desarrollar la práctica instrumental en conjunto'),
        Taller(nombre='Coro', horario='Jueves 17:00-18:00', sala=salas[0], docente=docentes[0],
               objetivo_general='Fortalecer la técnica vocal y el canto a varias voces'),
        Taller(nombre='Básquetbol', horario='Miércoles 17:00-18:00', sala=salas[1], docente=docentes[1],
               objetivo_general='Fomentar la actividad física y el trabajo en equipo'),
        Taller(nombre='Ciencias Entretenidas', horario='Martes 17:00-18:00', sala=salas[2], docente=docentes[2],
               objetivo_general='Despertar la curiosidad científica mediante experimentos'),
    ]
    db.session.add_all(talleres)

    estudiantes = []
    for i, nombre in enumerate(NOMBRES, start=1):
        ap, am = rnd.sample(APELLIDOS, 2)
        estudiantes.append(Estudiantes(
            rut_estudiante=f'{21000000 + i * 137}-{i % 10}', nombre=nombre,
            apellido_paterno=ap, apellido_materno=am, curso=f'{rnd.randint(5, 8)}° Básico',
            correo_institucional=f'{nombre.lower()}.{ap.lower()}@colegio.cl'))
    db.session.add_all(estudiantes)
    db.session.flush()

    # Clases semanales de marzo a la fecha, con asistencia (cada taller con su propia tasa)
    hoy = date.today()
    for t, taller in enumerate(talleres):
        grupo = rnd.sample(estudiantes, rnd.randint(7, 10))
        for est in grupo:
            db.session.add(EstudianteTaller(id_estudiante=est.id_estudiante, taller_id=taller.taller_id))

        tasa = [0.9, 0.82, 0.75, 0.86][t]
        fecha = date(hoy.year, 3, 2) + timedelta(days=t)
        while fecha < hoy:
            clase = Clase(taller=taller, fecha=fecha, comentario_bitacora=rnd.choice(BITACORAS))
            db.session.add(clase)
            db.session.flush()
            for est in grupo:
                presente = rnd.random() < tasa
                db.session.add(AsistenciaEstudiante(
                    id_clase=clase.id_clase, id_estudiante=est.id_estudiante, presencia=presente,
                    justificacion=None if presente else rnd.choice([None, 'Certificado médico', 'Viaje familiar'])))
            fecha += timedelta(weeks=1)

        # Planificaciones de marzo a noviembre
        for m, mes in enumerate(MESES):
            db.session.add(Planificacion(
                taller_id=taller.taller_id, mes=mes,
                habilidades='Trabajo en equipo, perseverancia y expresión',
                recursos='Materiales del taller y proyector',
                actividades=f'Unidad {m + 1}: {rnd.choice(BITACORAS).lower()}',
                estado='En desarrollo' if mes == 'noviembre' else 'No realizado' if m == t + 3 else 'Planificado'))

    db.session.commit()


def main():
    app = create_app()
    with app.app_context():
        os.makedirs(app.config['UPLOAD_FOLDER'], exist_ok=True)
        if '--reset' in sys.argv:
            db.drop_all()
        db.create_all()
        if User.query.first():
            print('La BD ya tiene datos; usa --reset para recargar.')
            return
        # La clave del admin nunca va en el código: viene del .env o se genera
        clave_admin = os.getenv('DEMO_ADMIN_PASSWORD') or secrets.token_urlsafe(9)
        cargar_demo(clave_admin)
        print(f'BD lista. Admin: admin / {clave_admin} | Docente: 11111111-1 / 11111111-1')


if __name__ == '__main__':
    main()
