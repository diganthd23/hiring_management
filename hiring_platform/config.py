import os
from dotenv import load_dotenv

# Load environment variables from .env file
load_dotenv()

class Config:
    # Validate production environment security
    FLASK_ENV = os.environ.get('FLASK_ENV', 'development')
    if FLASK_ENV == 'production':
        secret_key = os.environ.get('SECRET_KEY')
        jwt_secret = os.environ.get('JWT_SECRET_KEY')
        if not secret_key or secret_key == 'super-secret-key-change-in-production':
            raise RuntimeError("CRITICAL: SECRET_KEY must be set in production environment")
        if not jwt_secret or jwt_secret == 'your-secret-key':
            raise RuntimeError("CRITICAL: JWT_SECRET_KEY must be set in production environment")
    
    SECRET_KEY = os.environ.get('SECRET_KEY', 'super-secret-key-change-in-production')
    JWT_SECRET_KEY = os.environ.get('JWT_SECRET_KEY', 'your-secret-key')
    
    # Database Configuration (Fallback to SQLite if PostgreSQL not configured)
    DATABASE_URL = os.environ.get('DATABASE_URL')
    if DATABASE_URL:
        # Support older postgres:// URIs from platforms like Heroku which SQLAlchemy doesn't support directly
        if DATABASE_URL.startswith("postgres://"):
            SQLALCHEMY_DATABASE_URI = DATABASE_URL.replace("postgres://", "postgresql://", 1)
        else:
            SQLALCHEMY_DATABASE_URI = DATABASE_URL
    else:
        # Fallback to local SQLite database
        base_dir = os.path.abspath(os.path.dirname(__file__))
        SQLALCHEMY_DATABASE_URI = f"sqlite:///{os.path.join(base_dir, 'hiring_db.sqlite')}"
        
    SQLALCHEMY_TRACK_MODIFICATIONS = False
    
    # JWT Settings
    JWT_TOKEN_LOCATION = ['headers', 'cookies']
    JWT_HEADER_NAME = 'Authorization'
    JWT_HEADER_TYPE = 'Bearer'
    JWT_ACCESS_TOKEN_EXPIRES = 86400  # 1 day in seconds
    
    # Cloudinary Config (for storing video/audio interviews)
    CLOUDINARY_CLOUD_NAME = os.environ.get('CLOUDINARY_CLOUD_NAME')
    CLOUDINARY_API_KEY = os.environ.get('CLOUDINARY_API_KEY')
    CLOUDINARY_API_SECRET = os.environ.get('CLOUDINARY_API_SECRET')
    
    # OpenAI Config (Optional, Whisper fallback is provided if not present)
    OPENAI_API_KEY = os.environ.get('OPENAI_API_KEY')
    
    # File Upload Directory
    UPLOAD_FOLDER = os.path.join(os.path.abspath(os.path.dirname(__file__)), 'uploads')
    ALLOWED_EXTENSIONS = {'pdf', 'docx', 'mp3', 'mp4', 'wav'}
    MAX_CONTENT_LENGTH = 50 * 1024 * 1024  # 50 MB
    
    # Category Weights for final score calculations
    SCORE_WEIGHTS = {
        "technical": {
            "resume": 0.25,
            "aptitude": 0.25,
            "technical": 0.25,
            "behavioral": 0.15,
            "adaptability": 0.10
        },
        "management": {
            "resume": 0.20,
            "aptitude": 0.20,
            "technical": 0.20,
            "behavioral": 0.20,
            "adaptability": 0.20
        },
        "non-technical": {
            "resume": 0.15,
            "aptitude": 0.35,
            "technical": 0.10,
            "behavioral": 0.25,
            "adaptability": 0.15
        }
    }
