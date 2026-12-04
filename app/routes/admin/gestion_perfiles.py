from flask import Blueprint, render_template, redirect, url_for, request, flash
from flask_login import login_required, current_user

from app.routes.admin.decorators import admin_required
from ...models import User
from ...extensions import db

gestion_perfiles_bp = Blueprint('perfiles_admin', __name__)

@gestion_perfiles_bp.route('/', endpoint='perfiles_admin_listar')
@login_required
@admin_required
def listar_perfiles():
    usuarios = User.query.all()
    return render_template('admin/perfiles.html', usuarios=usuarios)

# Crear y editar se envían desde los modales de admin/perfiles.html (solo POST)
@gestion_perfiles_bp.route('/editar/<int:user_id>', methods=['POST'], endpoint='perfiles_admin_editar')
@login_required
@admin_required
def editar_perfil(user_id):
    usuario = User.query.get_or_404(user_id)
    username = request.form['username'].strip()

    if User.query.filter(User.username == username, User.id != user_id).first():
        flash('Ese nombre de usuario ya existe.', 'danger')
        return redirect(url_for('.perfiles_admin_listar'))

    usuario.username = username
    if request.form.get('password'):
        usuario.set_password(request.form['password'])
    # No permitir que el admin se quite a sí mismo los permisos
    if usuario.id != current_user.id:
        usuario.is_admin = 'is_admin' in request.form
    db.session.commit()
    flash('Perfil actualizado exitosamente.', 'success')
    return redirect(url_for('.perfiles_admin_listar'))

@gestion_perfiles_bp.route('/eliminar/<int:user_id>', methods=['POST'], endpoint='perfiles_admin_eliminar')
@login_required
@admin_required
def eliminar_perfil(user_id):
    usuario = User.query.get_or_404(user_id)
    if usuario.id == current_user.id:
        flash('No puede eliminar su propio perfil.', 'danger')
        return redirect(url_for('.perfiles_admin_listar'))

    db.session.delete(usuario)
    db.session.commit()
    flash('Perfil eliminado correctamente.', 'success')
    return redirect(url_for('.perfiles_admin_listar'))

@gestion_perfiles_bp.route('/crear', methods=['POST'], endpoint='perfiles_admin_crear')
@login_required
@admin_required
def crear_perfil():
    username = request.form['username'].strip()

    if User.query.filter_by(username=username).first():
        flash('Ese nombre de usuario ya existe.', 'danger')
        return redirect(url_for('.perfiles_admin_listar'))

    nuevo_usuario = User(username=username, is_admin='is_admin' in request.form)
    nuevo_usuario.set_password(request.form['password'])
    db.session.add(nuevo_usuario)
    db.session.commit()

    flash('Perfil creado exitosamente.', 'success')
    return redirect(url_for('.perfiles_admin_listar'))
