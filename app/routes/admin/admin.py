from flask import Blueprint, render_template, abort
from flask_login import login_required, current_user
from app.models import Taller, EstudianteTaller
from app.routes.admin.decorators import admin_required  # Importar el decorador desde el archivo adecuado

# Crear el Blueprint
admin_bp = Blueprint('admin', __name__)


# Todo /admin (incluidos los sub-blueprints) exige sesión de administrador,
# así una ruta nueva no queda expuesta si se olvida el decorador
@admin_bp.before_request
@login_required
def solo_administradores():
    if not current_user.is_admin:
        abort(403)

# Ruta para el dashboard de administrador
@admin_bp.route('/dashboard')
@login_required
@admin_required  # Aplicar el decorador
def dashboard():
    
    return render_template('admin/admin_dashboard.html')
