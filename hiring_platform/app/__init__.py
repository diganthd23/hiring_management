import os
from flask import Flask, render_template
from flask_cors import CORS
from flask_bcrypt import Bcrypt
from flask_jwt_extended import JWTManager
from app.models import db
from config import Config

bcrypt = Bcrypt()
jwt = JWTManager()

def create_app(config_class=Config):
    app = Flask(__name__)
    app.config.from_object(config_class)
    
    # Initialize Extensions
    db.init_app(app)
    bcrypt.init_app(app)
    jwt.init_app(app)
    CORS(app)

    # Ensure database tables exist and apply small schema fixups
    with app.app_context():
        try:
            db.create_all()
            # Ensure interviews.scheduled_by column exists (add if missing)
            from sqlalchemy import inspect, text
            ins = inspect(db.engine)
            if 'interviews' in ins.get_table_names():
                col_names = [c['name'] for c in ins.get_columns('interviews')]
                if 'scheduled_by' not in col_names:
                    try:
                        # SQLite supports adding simple columns; use session execute for SQLAlchemy 2.0 compatibility
                        db.session.execute(text('ALTER TABLE interviews ADD COLUMN scheduled_by INTEGER'))
                        db.session.commit()
                        print('Added interviews.scheduled_by column')
                    except Exception as _e:
                        print('Could not add scheduled_by column:', _e)
                # Ensure interview_integrity_score column exists for new proctoring feature
                if 'interview_integrity_score' not in col_names:
                    try:
                        db.session.execute(text('ALTER TABLE interviews ADD COLUMN interview_integrity_score FLOAT DEFAULT 100.0'))
                        db.session.commit()
                        print('Added interviews.interview_integrity_score column')
                    except Exception as _e:
                        print('Could not add interview_integrity_score column:', _e)
            
            if 'scores' in ins.get_table_names():
                score_cols = [c['name'] for c in ins.get_columns('scores')]
                if 'hr_interview_score' not in score_cols:
                    try:
                        db.session.execute(text('ALTER TABLE scores ADD COLUMN hr_interview_score FLOAT DEFAULT NULL'))
                        db.session.commit()
                        print('Added scores.hr_interview_score column')
                    except Exception as _e:
                        print('Could not add hr_interview_score column:', _e)
        except Exception as _e:
            print('Database initialization error:', _e)
    
    # Create upload directory if it does not exist
    os.makedirs(app.config['UPLOAD_FOLDER'], exist_ok=True)
    
    # Register API Blueprints
    from app.auth.routes import auth_bp
    from app.resume.routes import resume_bp
    from app.aptitude.routes import aptitude_bp
    from app.interview.routes import interview_bp
    from app.scoring.routes import scoring_bp
    from app.reports.routes import reports_bp
    from app.admin.routes import admin_bp
    
    app.register_blueprint(auth_bp, url_prefix='/api/auth')
    app.register_blueprint(resume_bp, url_prefix='/api/resume')
    app.register_blueprint(aptitude_bp, url_prefix='/api/aptitude')
    app.register_blueprint(interview_bp, url_prefix='/api/interview')
    app.register_blueprint(scoring_bp, url_prefix='/api/scoring')
    app.register_blueprint(reports_bp, url_prefix='/api/reports')
    app.register_blueprint(admin_bp, url_prefix='/api/admin')
    
    # Main Page Router Blueprint
    from flask import Blueprint
    main_bp = Blueprint('main', __name__)
    
    @main_bp.route('/')
    def index():
        return render_template('index.html')
        
    @main_bp.route('/login')
    def login():
        return render_template('auth/login.html')
        
    @main_bp.route('/register')
    def register():
        return render_template('auth/register.html')
        
    @main_bp.route('/candidate/dashboard')
    def candidate_dashboard():
        return render_template('candidate/dashboard.html')
        
    @main_bp.route('/candidate/test/<int:job_id>')
    def candidate_test(job_id):
        return render_template('candidate/test.html', job_id=job_id)
        
    @main_bp.route('/candidate/report/<int:app_id>')
    def candidate_report(app_id):
        return render_template('candidate/report.html', app_id=app_id)
        
    @main_bp.route('/hr/dashboard')
    def hr_dashboard():
        return render_template('hr/dashboard.html')
        
    @main_bp.route('/admin/dashboard')
    def admin_dashboard():
        return render_template('admin/dashboard.html')
        
    app.register_blueprint(main_bp)
    
    # Error handlers for missing templates and other issues
    @app.errorhandler(404)
    def not_found(error):
        return render_template('404.html', error=str(error)), 404
    
    @app.errorhandler(500)
    def internal_error(error):
        db.session.rollback()
        return render_template('500.html', error=str(error)), 500
    
    # JWT Error handlers customization for API responses
    @jwt.expired_token_loader
    def expired_token_callback(jwt_header, jwt_payload):
        return {
            'success': False,
            'data': {},
            'message': 'The token has expired.'
        }, 401

    @jwt.invalid_token_loader
    def invalid_token_callback(error):
        return {
            'success': False,
            'data': {},
            'message': 'Signature verification failed.'
        }, 401

    @jwt.unauthorized_loader
    def missing_token_callback(error):
        return {
            'success': False,
            'data': {},
            'message': 'Request does not contain an active access token.'
        }, 401
    
    return app
