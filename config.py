import os

from dotenv import load_dotenv

load_dotenv()  # Carga las variables desde el archivo .env (no se versiona)

BASE_DIR = os.path.abspath(os.path.dirname(__file__))

# Por defecto usa SQLite local; para otra BD definir SQLALCHEMY_DATABASE_URI en .env
# (con "or" para que una variable vacía en .env también use el valor por defecto)
SQLALCHEMY_DATABASE_URI = (
    os.getenv('SQLALCHEMY_DATABASE_URI')
    or 'sqlite:///' + os.path.join(BASE_DIR, 'instance', 'talent_journey.db')
)
SQLALCHEMY_TRACK_MODIFICATIONS = False
UPLOAD_FOLDER = os.path.join(BASE_DIR, 'instance', 'uploads')
SECRET_KEY = os.getenv('SECRET_KEY')
WTF_CSRF_ENABLED = os.getenv('WTF_CSRF_ENABLED', 'True').lower() in ['true', '1', 't']

# Configuración de correo (opcional)
MAIL_SERVER = os.getenv('MAIL_SERVER', 'smtp.gmail.com')
MAIL_PORT = int(os.getenv('MAIL_PORT') or 587)
MAIL_USE_TLS = True
MAIL_USERNAME = os.getenv('MAIL_USERNAME')
MAIL_PASSWORD = os.getenv('MAIL_PASSWORD')
MAIL_DEFAULT_SENDER = MAIL_USERNAME

if not SECRET_KEY:
    raise RuntimeError('Falta SECRET_KEY: copia .env.example a .env y completa los valores.')
