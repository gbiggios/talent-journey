from flask_sqlalchemy import SQLAlchemy
from flask_wtf.csrf import CSRFProtect
from flask_login import LoginManager

db = SQLAlchemy()
csrf = CSRFProtect()
login_manager = LoginManager()
login_manager.login_view = 'auth.login'  # Sin sesión: redirigir al login en vez de 401
login_manager.login_message = 'Inicie sesión para continuar.'

from flask_mail import Mail

mail = Mail()  # Instancia de Flask-Mail