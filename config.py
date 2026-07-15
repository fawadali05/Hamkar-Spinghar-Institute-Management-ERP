import os

class Config:
    SECRET_KEY = os.environ.get('SECRET_KEY') or 'hamkar_spinghar_secret_key_2026'
    
    # Database Configuration
    BASE_DIR = os.path.abspath(os.path.dirname(__file__))
    
    # Ensure required runtime directories exist locally on startup
    REQUIRED_FOLDERS = [
        'instance',
        os.path.join('static', 'uploads'),
        os.path.join('static', 'uploads', 'students'),
        os.path.join('static', 'uploads', 'staff'),
        os.path.join('static', 'uploads', 'repairs'),
        os.path.join('static', 'uploads', 'logo'),
        'backups',
        'reports'
    ]
    for folder in REQUIRED_FOLDERS:
        path = os.path.join(BASE_DIR, folder)
        if not os.path.exists(path):
            os.makedirs(path)
            
    SQLALCHEMY_DATABASE_URI = 'sqlite:///' + os.path.join(BASE_DIR, 'instance', 'institute_erp.db')
    SQLALCHEMY_TRACK_MODIFICATIONS = False
    
    UPLOAD_FOLDER = os.path.join(BASE_DIR, 'static', 'uploads')
    MAX_CONTENT_LENGTH = 8 * 1024 * 1024  # 8MB limit
    ALLOWED_EXTENSIONS = {'png', 'jpg', 'jpeg', 'gif', 'pdf'}
    
    BACKUP_DIR = os.path.join(BASE_DIR, 'backups')
    REPORTS_DIR = os.path.join(BASE_DIR, 'reports')
