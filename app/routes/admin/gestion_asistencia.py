from flask import Blueprint, render_template, redirect, url_for, request
from flask_login import login_required, current_user

from app.routes.admin.decorators import admin_required
from ...models import Clase, EstudianteTaller, AsistenciaEstudiante, Taller
from ...extensions import db

asistencias_bp = Blueprint('asistencias_admin', __name__)

@asistencias_bp.route('/', methods=['GET'], endpoint='asistencia_dashboard')
@login_required
@admin_required
def asistencia_dashboard():
    talleres = Taller.query.all()
    
    # Obtener el ID del taller que se va a mostrar inicialmente (por defecto, el primer taller)
    taller_id = request.args.get('taller_id', default=talleres[0].taller_id if talleres else None, type=int)
    selected_taller = Taller.query.get(taller_id) if taller_id else None
    
    report_data = []

    if selected_taller:
        clases = Clase.query.filter_by(taller_id=taller_id).all()
        for clase in clases:
            total_estudiantes = EstudianteTaller.query.filter_by(taller_id=taller_id).count()
            asistencias = AsistenciaEstudiante.query.filter_by(id_clase=clase.id_clase).all()
            presentes = sum(1 for a in asistencias if a.presencia)
            ausentes = total_estudiantes - presentes
            porcentaje_asistencia = (presentes / total_estudiantes) * 100 if total_estudiantes else 0

            report_data.append({
                'fecha': clase.fecha,
                'taller': selected_taller.nombre,
                'taller_id': selected_taller.taller_id,
                'clase_id': clase.id_clase,
                'total': total_estudiantes,
                'presentes': presentes,
                'ausentes': ausentes,
                'porcentaje_asistencia': porcentaje_asistencia
            })

    return render_template('admin/asistencias_dashboard.html', report_data=report_data, talleres=talleres, selected_taller=selected_taller)

@asistencias_bp.route('/<int:id_clase>', methods=['GET', 'POST'], endpoint='take_attendance')
@login_required
@admin_required
def take_attendance(id_clase):
    clase = Clase.query.get_or_404(id_clase)
    estudiantes_taller = EstudianteTaller.query.filter_by(taller_id=clase.taller_id).all()
    estudiantes = [et.estudiante for et in estudiantes_taller]

    if request.method == 'POST':
        for estudiante in estudiantes:
            presencia = f'presencia_{estudiante.id_estudiante}' in request.form
            justificacion = request.form.get(f'justificacion_{estudiante.id_estudiante}', '')

            asistencia = AsistenciaEstudiante.query.filter_by(id_clase=id_clase, id_estudiante=estudiante.id_estudiante).first()
            if asistencia:
                asistencia.presencia = presencia
                asistencia.justificacion = justificacion
            else:
                nueva_asistencia = AsistenciaEstudiante(
                    id_clase=id_clase,
                    id_estudiante=estudiante.id_estudiante,
                    presencia=presencia,
                    justificacion=justificacion
                )
                db.session.add(nueva_asistencia)
        
        comentario_bitacora = request.form.get('comentario_bitacora')
        clase.comentario_bitacora = comentario_bitacora
        db.session.commit()
        
        return redirect(url_for('admin.asistencias_admin.asistencia_dashboard'))

    asistencias = {a.id_estudiante: a for a in AsistenciaEstudiante.query.filter_by(id_clase=id_clase).all()}
    return render_template('admin/take_attendance.html', clase=clase, estudiantes=estudiantes, asistencias=asistencias)

@asistencias_bp.route('/attendance_details/<int:id_clase>', endpoint='attendance_details')
@login_required
@admin_required
def attendance_details(id_clase):
    clase = Clase.query.get_or_404(id_clase)
    # Consulta para obtener todas las asistencias con sus detalles
    asistencias = AsistenciaEstudiante.query.filter_by(id_clase=id_clase).all()
    
    return render_template(
        'admin/attendance_details.html',
        clase=clase,
        asistencias=asistencias
    )
