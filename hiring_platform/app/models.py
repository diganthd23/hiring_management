from datetime import datetime
from flask_sqlalchemy import SQLAlchemy
import json

db = SQLAlchemy()

class User(db.Model):
    __tablename__ = 'users'
    
    id = db.Column(db.Integer, primary_key=True)
    name = db.Column(db.String(100), nullable=False)
    email = db.Column(db.String(120), unique=True, nullable=False)
    password_hash = db.Column(db.String(255), nullable=False)
    role = db.Column(db.String(20), nullable=False, default='candidate')  # candidate, hr, admin
    created_at = db.Column(db.DateTime, default=datetime.utcnow)
    
    applications = db.relationship('Application', backref='candidate', lazy=True, cascade="all, delete-orphan")
    overrides = db.relationship('AuditLog', backref='hr_user', lazy=True)

    def to_dict(self):
        return {
            'id': self.id,
            'name': self.name,
            'email': self.email,
            'role': self.role,
            'created_at': self.created_at.isoformat()
        }

class Company(db.Model):
    __tablename__ = 'companies'
    
    id = db.Column(db.Integer, primary_key=True)
    name = db.Column(db.String(100), nullable=False)
    logo_url = db.Column(db.String(255))
    description = db.Column(db.Text)
    
    jobs = db.relationship('Job', backref='company', lazy=True, cascade="all, delete-orphan")

    def to_dict(self):
        return {
            'id': self.id,
            'name': self.name,
            'logo_url': self.logo_url,
            'description': self.description
        }

class Job(db.Model):
    __tablename__ = 'jobs'
    
    id = db.Column(db.Integer, primary_key=True)
    company_id = db.Column(db.Integer, db.ForeignKey('companies.id'), nullable=False)
    title = db.Column(db.String(100), nullable=False)
    description = db.Column(db.Text, nullable=False)
    required_skills = db.Column(db.JSON, nullable=False, default=list)  # list of skills
    category = db.Column(db.String(50), nullable=False, default='technical')  # technical, management, non-technical
    score_weights = db.Column(db.JSON, nullable=True)  # custom category weights or default
    time_limit = db.Column(db.Integer, nullable=False, default=30)  # time limit in minutes for aptitude
    question_count = db.Column(db.Integer, nullable=False, default=10)
    resume_threshold = db.Column(db.Float, nullable=False, default=50.0)
    aptitude_threshold = db.Column(db.Float, nullable=False, default=50.0)
    hiring_limit = db.Column(db.Integer, nullable=True, default=None)
    
    applications = db.relationship('Application', backref='job', lazy=True, cascade="all, delete-orphan")

    @property
    def hired_count(self):
        from app.models import Application
        try:
            return Application.query.filter_by(job_id=self.id, status='selected').count()
        except Exception:
            return 0

    @property
    def is_closed(self):
        if self.hiring_limit is None:
            return False
        return self.hired_count >= self.hiring_limit

    def to_dict(self):
        return {
            'id': self.id,
            'company_id': self.company_id,
            'company_name': self.company.name if self.company else None,
            'title': self.title,
            'description': self.description,
            'required_skills': self.required_skills,
            'category': self.category,
            'score_weights': self.score_weights,
            'time_limit': self.time_limit,
            'question_count': self.question_count,
            'resume_threshold': self.resume_threshold,
            'aptitude_threshold': self.aptitude_threshold,
            'hiring_limit': self.hiring_limit,
            'hired_count': self.hired_count,
            'is_closed': self.is_closed
        }

class Application(db.Model):
    __tablename__ = 'applications'
    
    id = db.Column(db.Integer, primary_key=True)
    candidate_id = db.Column(db.Integer, db.ForeignKey('users.id'), nullable=False)
    job_id = db.Column(db.Integer, db.ForeignKey('jobs.id'), nullable=False)
    status = db.Column(db.String(50), nullable=False, default='applied')  
    # applied, resume_reviewed, aptitude_done, interview_scheduled, evaluated, selected, rejected, pending
    applied_at = db.Column(db.DateTime, default=datetime.utcnow)
    
    resume = db.relationship('Resume', backref='application', uselist=False, cascade="all, delete-orphan")
    aptitude_result = db.relationship('AptitudeResult', backref='application', uselist=False, cascade="all, delete-orphan")
    interview = db.relationship('Interview', backref='application', uselist=False, cascade="all, delete-orphan")
    score = db.relationship('Score', backref='application', uselist=False, cascade="all, delete-orphan")
    report = db.relationship('Report', backref='application', uselist=False, cascade="all, delete-orphan")

    def to_dict(self):
        return {
            'id': self.id,
            'candidate_id': self.candidate_id,
            'candidate_name': self.candidate.name if self.candidate else None,
            'candidate_email': self.candidate.email if self.candidate else None,
            'job_id': self.job_id,
            'job_title': self.job.title if self.job else None,
            'job_category': self.job.category if self.job else None,
            'status': self.status,
            'applied_at': self.applied_at.isoformat()
        }

class Resume(db.Model):
    __tablename__ = 'resumes'
    
    id = db.Column(db.Integer, primary_key=True)
    application_id = db.Column(db.Integer, db.ForeignKey('applications.id'), nullable=False, unique=True)
    file_url = db.Column(db.String(255), nullable=False)
    extracted_text = db.Column(db.Text)
    extracted_skills = db.Column(db.JSON, nullable=False, default=list)
    resume_score = db.Column(db.Float, default=0.0)
    feedback = db.Column(db.Text)

    def to_dict(self):
        return {
            'id': self.id,
            'application_id': self.application_id,
            'file_url': self.file_url,
            'extracted_skills': self.extracted_skills,
            'resume_score': self.resume_score,
            'feedback': self.feedback
        }

class AptitudeQuestion(db.Model):
    __tablename__ = 'aptitude_questions'
    
    id = db.Column(db.Integer, primary_key=True)
    job_category = db.Column(db.String(50), nullable=False)  # technical, management, non-technical
    text = db.Column(db.Text, nullable=False)
    options = db.Column(db.JSON, nullable=False)  # list of strings
    correct_answer = db.Column(db.String(255), nullable=False)
    difficulty = db.Column(db.String(20), nullable=False, default='medium')  # easy, medium, hard

    def to_dict(self):
        return {
            'id': self.id,
            'job_category': self.job_category,
            'text': self.text,
            'options': self.options,
            'correct_answer': self.correct_answer,
            'difficulty': self.difficulty
        }

class AptitudeResult(db.Model):
    __tablename__ = 'aptitude_results'
    
    id = db.Column(db.Integer, primary_key=True)
    application_id = db.Column(db.Integer, db.ForeignKey('applications.id'), nullable=False, unique=True)
    aptitude_score = db.Column(db.Float, default=0.0)
    integrity_score = db.Column(db.Float, default=100.0)
    frame_log = db.Column(db.JSON, nullable=False, default=list)  # [{'timestamp': str, 'face_detected': bool, 'details': str}]
    tab_switches = db.Column(db.Integer, default=0)
    time_taken = db.Column(db.Integer)  # in seconds
    submitted_at = db.Column(db.DateTime, default=datetime.utcnow)

    def to_dict(self):
        return {
            'id': self.id,
            'application_id': self.application_id,
            'aptitude_score': self.aptitude_score,
            'integrity_score': self.integrity_score,
            'frame_log': self.frame_log,
            'tab_switches': self.tab_switches,
            'time_taken': self.time_taken,
            'submitted_at': self.submitted_at.isoformat()
        }

class Interview(db.Model):
    __tablename__ = 'interviews'
    
    id = db.Column(db.Integer, primary_key=True)
    application_id = db.Column(db.Integer, db.ForeignKey('applications.id'), nullable=False, unique=True)
    scheduled_at = db.Column(db.DateTime, nullable=False)
    meeting_link = db.Column(db.String(255))
    recording_url = db.Column(db.String(255))
    transcript = db.Column(db.Text)
    technical_score = db.Column(db.Float, default=0.0)
    behavioral_score = db.Column(db.Float, default=0.0)
    adaptability_score = db.Column(db.Float, default=0.0)
    interview_integrity_score = db.Column(db.Float, default=100.0)
    scheduled_by = db.Column(db.Integer, db.ForeignKey('users.id'), nullable=True)

    scheduled_by_user = db.relationship('User', foreign_keys=[scheduled_by], backref='scheduled_interviews')

    def to_dict(self):
        return {
            'id': self.id,
            'application_id': self.application_id,
            'scheduled_at': self.scheduled_at.isoformat(),
            'meeting_link': self.meeting_link,
            'recording_url': self.recording_url,
            'transcript': self.transcript,
            'technical_score': self.technical_score,
            'behavioral_score': self.behavioral_score,
            'interview_integrity_score': self.interview_integrity_score,
            'adaptability_score': self.adaptability_score,
            'scheduled_by': self.scheduled_by,
            'scheduled_by_name': self.scheduled_by_user.name if self.scheduled_by_user else None
        }

class Score(db.Model):
    __tablename__ = 'scores'
    
    id = db.Column(db.Integer, primary_key=True)
    application_id = db.Column(db.Integer, db.ForeignKey('applications.id'), nullable=False, unique=True)
    resume_score = db.Column(db.Float, default=0.0)
    aptitude_score = db.Column(db.Float, default=0.0)
    technical_score = db.Column(db.Float, default=0.0)
    behavioral_score = db.Column(db.Float, default=0.0)
    adaptability_score = db.Column(db.Float, default=0.0)
    hr_interview_score = db.Column(db.Float, default=None, nullable=True)
    final_score = db.Column(db.Float, default=0.0)
    status = db.Column(db.String(20), nullable=False, default='pending')  # selected, pending, rejected
    decided_at = db.Column(db.DateTime, default=datetime.utcnow)
    hr_override = db.Column(db.Boolean, default=False)
    override_reason = db.Column(db.Text)

    audit_logs = db.relationship('AuditLog', backref='score', lazy=True, cascade="all, delete-orphan")

    def to_dict(self):
        return {
            'id': self.id,
            'application_id': self.application_id,
            'resume_score': self.resume_score,
            'aptitude_score': self.aptitude_score,
            'technical_score': self.technical_score,
            'behavioral_score': self.behavioral_score,
            'adaptability_score': self.adaptability_score,
            'hr_interview_score': self.hr_interview_score,
            'final_score': self.final_score,
            'status': self.status,
            'decided_at': self.decided_at.isoformat(),
            'hr_override': self.hr_override,
            'override_reason': self.override_reason
        }

class Report(db.Model):
    __tablename__ = 'reports'
    
    id = db.Column(db.Integer, primary_key=True)
    application_id = db.Column(db.Integer, db.ForeignKey('applications.id'), nullable=False, unique=True)
    report_url = db.Column(db.String(255))
    offer_letter_url = db.Column(db.String(255))
    generated_at = db.Column(db.DateTime, default=datetime.utcnow)

    def to_dict(self):
        return {
            'id': self.id,
            'application_id': self.application_id,
            'report_url': self.report_url,
            'offer_letter_url': self.offer_letter_url,
            'generated_at': self.generated_at.isoformat()
        }

class AuditLog(db.Model):
    __tablename__ = 'audit_logs'
    
    id = db.Column(db.Integer, primary_key=True)
    score_id = db.Column(db.Integer, db.ForeignKey('scores.id'), nullable=False)
    hr_user_id = db.Column(db.Integer, db.ForeignKey('users.id'), nullable=False)
    original_status = db.Column(db.String(20), nullable=False)
    new_status = db.Column(db.String(20), nullable=False)
    reason = db.Column(db.Text, nullable=False)
    timestamp = db.Column(db.DateTime, default=datetime.utcnow)

    def to_dict(self):
        return {
            'id': self.id,
            'score_id': self.score_id,
            'hr_user_id': self.hr_user_id,
            'hr_user_name': self.hr_user.name if self.hr_user else None,
            'original_status': self.original_status,
            'new_status': self.new_status,
            'reason': self.reason,
            'timestamp': self.timestamp.isoformat()
        }
