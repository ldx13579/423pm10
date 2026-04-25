import os

basedir = os.path.abspath(os.path.dirname(__file__))

class Config:
    SECRET_KEY = os.environ.get('SECRET_KEY') or 'canteen-ordering-system-secret-key-2024'
    SQLALCHEMY_DATABASE_URI = os.environ.get('DATABASE_URL') or \
        'sqlite:///' + os.path.join(basedir, 'canteen.db')
    SQLALCHEMY_TRACK_MODIFICATIONS = False
    
    UPLOAD_FOLDER = os.path.join(basedir, 'static', 'uploads')
    MAX_CONTENT_LENGTH = 16 * 1024 * 1024
    
    ORDER_STATUS_PENDING = 'pending'
    ORDER_STATUS_PREPARING = 'preparing'
    ORDER_STATUS_READY = 'ready'
    ORDER_STATUS_COMPLETED = 'completed'
    ORDER_STATUS_CANCELLED = 'cancelled'
    
    USER_ROLE_STUDENT = 'student'
    USER_ROLE_STAFF = 'staff'
    USER_ROLE_ADMIN = 'admin'
    
    MAX_NEGATIVE_REVIEWS = 3
