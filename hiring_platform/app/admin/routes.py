from flask import Blueprint, request, jsonify
from flask_jwt_extended import jwt_required, get_jwt_identity
from app.models import db, User, Job, Company, Application, AptitudeQuestion, Score, Interview
from app.auth.routes import role_required
from sqlalchemy import or_, func
import datetime

admin_bp = Blueprint('admin', __name__)

# --- JOB CRUD ENDPOINTS ---

@admin_bp.route('/jobs', methods=['GET'])
@jwt_required()
def get_jobs():
    try:
        page = request.args.get('page', 1, type=int)
        per_page = request.args.get('per_page', 10, type=int)
        search = request.args.get('search', '')
        category = request.args.get('category', '')
        
        query = Job.query
        if search:
            query = query.filter(or_(Job.title.ilike(f'%{search}%'), Job.description.ilike(f'%{search}%')))
        if category:
            query = query.filter(Job.category == category)
            
        paginated_jobs = query.order_by(Job.id.desc()).paginate(page=page, per_page=per_page, error_out=False)
        
        return jsonify({
            "success": True,
            "data": {
                "jobs": [job.to_dict() for job in paginated_jobs.items],
                "total": paginated_jobs.total,
                "pages": paginated_jobs.pages,
                "current_page": paginated_jobs.page
            },
            "message": "Jobs retrieved successfully."
        }), 200
    except Exception as e:
        return jsonify({
            "success": False,
            "data": {},
            "message": f"Error retrieving jobs: {str(e)}"
        }), 500

@admin_bp.route('/jobs', methods=['POST'])
@role_required('hr', 'admin')
def create_job():
    try:
        data = request.get_json()
        title = data.get('title')
        description = data.get('description')
        required_skills = data.get('required_skills', []) # list
        category = data.get('category', 'technical')
        score_weights = data.get('score_weights') # optional JSON dict
        time_limit = data.get('time_limit', 30)
        question_count = data.get('question_count', 10)
        resume_threshold = data.get('resume_threshold', 50.0)
        aptitude_threshold = data.get('aptitude_threshold', 50.0)
        hiring_limit = data.get('hiring_limit', None)
        if hiring_limit == '':
            hiring_limit = None
        if hiring_limit is not None:
            try:
                hiring_limit = int(hiring_limit)
            except Exception:
                hiring_limit = None
        
        # Validation: title and description must not be empty
        if not title or not title.strip():
            return jsonify({
                "success": False,
                "data": {},
                "message": "Job title is required and cannot be empty."
            }), 400
            
        if not description or not description.strip():
            return jsonify({
                "success": False,
                "data": {},
                "message": "Job description is required and cannot be empty."
            }), 400
            
        if not required_skills or len(required_skills) == 0:
            return jsonify({
                "success": False,
                "data": {},
                "message": "At least one required skill must be specified."
            }), 400
        company = Company.query.first()
        if not company:
            company = Company(name="Talent Platform Inc.", description="Default hosting company")
            db.session.add(company)
            db.session.flush()
            
        job = Job(
            company_id=company.id,
            title=title,
            description=description,
            required_skills=required_skills,
            category=category,
            score_weights=score_weights,
            time_limit=time_limit,
            question_count=question_count,
            resume_threshold=resume_threshold,
            aptitude_threshold=aptitude_threshold,
            hiring_limit=hiring_limit
        )
        
        db.session.add(job)
        db.session.commit()
        
        return jsonify({
            "success": True,
            "data": job.to_dict(),
            "message": "Job created successfully."
        }), 201
        
    except Exception as e:
        db.session.rollback()
        return jsonify({
            "success": False,
            "data": {},
            "message": f"Job creation failed: {str(e)}"
        }), 500

@admin_bp.route('/jobs/<int:job_id>', methods=['PUT', 'DELETE'])
@role_required('hr', 'admin')
def modify_job(job_id):
    job = Job.query.get_or_404(job_id)
    
    if request.method == 'DELETE':
        try:
            db.session.delete(job)
            db.session.commit()
            return jsonify({
                "success": True,
                "data": {},
                "message": "Job deleted successfully."
            }), 200
        except Exception as e:
            db.session.rollback()
            return jsonify({
                "success": False,
                "data": {},
                "message": f"Delete failed: {str(e)}"
            }), 500
            
    # PUT update
    try:
        data = request.get_json()
        job.title = data.get('title', job.title)
        job.description = data.get('description', job.description)
        job.required_skills = data.get('required_skills', job.required_skills)
        job.category = data.get('category', job.category)
        job.score_weights = data.get('score_weights', job.score_weights)
        job.time_limit = data.get('time_limit', job.time_limit)
        job.question_count = data.get('question_count', job.question_count)
        job.resume_threshold = data.get('resume_threshold', job.resume_threshold)
        job.aptitude_threshold = data.get('aptitude_threshold', job.aptitude_threshold)
        # Update hiring_limit if provided
        if 'hiring_limit' in data:
            hl = data.get('hiring_limit')
            if hl == '':
                job.hiring_limit = None
            else:
                try:
                    job.hiring_limit = int(hl)
                except Exception:
                    # keep existing if conversion fails
                    job.hiring_limit = job.hiring_limit
        
        db.session.commit()
        
        return jsonify({
            "success": True,
            "data": job.to_dict(),
            "message": "Job updated successfully."
        }), 200
    except Exception as e:
        db.session.rollback()
        return jsonify({
            "success": False,
            "data": {},
            "message": f"Update failed: {str(e)}"
        }), 500

# --- QUESTION BANK CRUD ENDPOINTS ---

@admin_bp.route('/questions', methods=['GET'])
@role_required('hr', 'admin')
def get_questions():
    try:
        page = request.args.get('page', 1, type=int)
        per_page = request.args.get('per_page', 10, type=int)
        category = request.args.get('category', '')
        
        query = AptitudeQuestion.query
        if category:
            query = query.filter(AptitudeQuestion.job_category == category)
            
        paginated_q = query.order_by(AptitudeQuestion.id.desc()).paginate(page=page, per_page=per_page, error_out=False)
        
        return jsonify({
            "success": True,
            "data": {
                "questions": [q.to_dict() for q in paginated_q.items],
                "total": paginated_q.total,
                "pages": paginated_q.pages,
                "current_page": paginated_q.page
            },
            "message": "Questions retrieved successfully."
        }), 200
    except Exception as e:
        return jsonify({
            "success": False,
            "data": {},
            "message": f"Error retrieving questions: {str(e)}"
        }), 500

@admin_bp.route('/questions', methods=['POST'])
@role_required('hr', 'admin')
def create_question():
    try:
        data = request.get_json()
        job_category = data.get('job_category')
        text = data.get('text')
        options = data.get('options') # list of strings
        correct_answer = data.get('correct_answer')
        difficulty = data.get('difficulty', 'medium')
        
        if not job_category or not text or not options or not correct_answer:
            return jsonify({
                "success": False,
                "data": {},
                "message": "job_category, text, options, and correct_answer are required."
            }), 400
            
        q = AptitudeQuestion(
            job_category=job_category,
            text=text,
            options=options,
            correct_answer=correct_answer,
            difficulty=difficulty
        )
        db.session.add(q)
        db.session.commit()
        
        return jsonify({
            "success": True,
            "data": q.to_dict(),
            "message": "Question added to bank."
        }), 201
    except Exception as e:
        db.session.rollback()
        return jsonify({
            "success": False,
            "data": {},
            "message": f"Failed to add question: {str(e)}"
        }), 500

@admin_bp.route('/questions/<int:q_id>', methods=['PUT', 'DELETE'])
@role_required('hr', 'admin')
def modify_question(q_id):
    q = AptitudeQuestion.query.get_or_404(q_id)
    
    if request.method == 'DELETE':
        try:
            db.session.delete(q)
            db.session.commit()
            return jsonify({
                "success": True,
                "data": {},
                "message": "Question deleted successfully."
            }), 200
        except Exception as e:
            db.session.rollback()
            return jsonify({
                "success": False,
                "data": {},
                "message": f"Delete failed: {str(e)}"
            }), 500
            
    # PUT update
    try:
        data = request.get_json()
        q.job_category = data.get('job_category', q.job_category)
        q.text = data.get('text', q.text)
        q.options = data.get('options', q.options)
        q.correct_answer = data.get('correct_answer', q.correct_answer)
        q.difficulty = data.get('difficulty', q.difficulty)
        
        db.session.commit()
        
        return jsonify({
            "success": True,
            "data": q.to_dict(),
            "message": "Question updated successfully."
        }), 200
    except Exception as e:
        db.session.rollback()
        return jsonify({
            "success": False,
            "data": {},
            "message": f"Update failed: {str(e)}"
        }), 500

# --- CANDIDATE PIPELINE / LIST VIEW ---

@admin_bp.route('/candidates', methods=['GET'])
@role_required('hr', 'admin')
def get_candidates_pipeline():
    """
    Returns candidate applications with search, status filters, and pagination.
    """
    try:
        page = request.args.get('page', 1, type=int)
        per_page = request.args.get('per_page', 10, type=int)
        search = request.args.get('search', '')
        status = request.args.get('status', '') # applied, resume_reviewed, aptitude_done, etc.
        job_id = request.args.get('job_id', '', type=str)
        
        query = Application.query.join(User, Application.candidate_id == User.id).join(Job, Application.job_id == Job.id)
        
        if search:
            query = query.filter(or_(User.name.ilike(f'%{search}%'), User.email.ilike(f'%{search}%'), Job.title.ilike(f'%{search}%')))
        if status:
            query = query.filter(Application.status == status)
        if job_id:
            query = query.filter(Application.job_id == int(job_id))
            
        paginated_apps = query.order_by(Application.applied_at.desc()).paginate(page=page, per_page=per_page, error_out=False)
        
        results = []
        for app in paginated_apps.items:
            score = Score.query.filter_by(application_id=app.id).first()
            interview = Interview.query.filter_by(application_id=app.id).first()
            
            app_dict = app.to_dict()
            app_dict['resume_score'] = score.resume_score if score else 0.0
            app_dict['aptitude_score'] = score.aptitude_score if score else 0.0
            app_dict['technical_score'] = score.technical_score if score else 0.0
            app_dict['behavioral_score'] = score.behavioral_score if score else 0.0
            app_dict['adaptability_score'] = score.adaptability_score if score else 0.0
            app_dict['final_score'] = score.final_score if score else 0.0
            app_dict['score_status'] = score.status if score else 'pending'
            app_dict['hr_override'] = score.hr_override if score else False
            app_dict['interview_scheduled_at'] = interview.scheduled_at.isoformat() if interview else None
            app_dict['interview_meeting_link'] = interview.meeting_link if interview else None
            
            results.append(app_dict)
            
        return jsonify({
            "success": True,
            "data": {
                "candidates": results,
                "total": paginated_apps.total,
                "pages": paginated_apps.pages,
                "current_page": paginated_apps.page
            },
            "message": "Candidate pipeline retrieved."
        }), 200
    except Exception as e:
        return jsonify({
            "success": False,
            "data": {},
            "message": f"Error retrieving candidate pipeline: {str(e)}"
        }), 500

# --- HR ANALYTICS ENDPOINT ---

@admin_bp.route('/analytics', methods=['GET'])
@role_required('hr', 'admin')
def get_analytics():
    try:
        # 1. Score Distribution Histogram (final scores)
        # Groups: 0-54 (Rejected baseline), 55-74 (Pending), 75-100 (Selected)
        distribution = {
            "0-54": Score.query.filter(Score.final_score >= 0, Score.final_score < 55).count(),
            "55-74": Score.query.filter(Score.final_score >= 55, Score.final_score < 75).count(),
            "75-89": Score.query.filter(Score.final_score >= 75, Score.final_score < 90).count(),
            "90-100": Score.query.filter(Score.final_score >= 90, Score.final_score <= 100).count()
        }
        
        # 2. Funnel Rates per Stage
        funnel = {
            "applied": Application.query.count(),
            "resume_reviewed": Application.query.filter(Application.status != 'applied').count(),
            "aptitude_done": Application.query.filter(Application.status.in_(['aptitude_done', 'interview_scheduled', 'evaluated', 'selected', 'rejected', 'pending'])).count(),
            "interview_scheduled": Application.query.filter(Application.status.in_(['interview_scheduled', 'evaluated', 'selected', 'pending'])).count(),
            "evaluated": Application.query.filter(Application.status.in_(['evaluated', 'selected', 'pending'])).count(),
            "selected": Application.query.filter(Application.status == 'selected').count()
        }
        
        # 3. Top Candidates Ranked Table
        top_scores = Score.query.order_by(Score.final_score.desc()).limit(5).all()
        top_candidates = []
        for s in top_scores:
            app = Application.query.get(s.application_id)
            if app:
                top_candidates.append({
                    "name": app.candidate.name,
                    "job_title": app.job.title,
                    "final_score": s.final_score,
                    "status": app.status
                })
                
        # 4. Time to Hire Metric Cards
        # Calculate avg difference between applied_at and decided_at for 'selected' candidates
        selected_scores = Score.query.filter(Score.status == 'selected').all()
        times = []
        for s in selected_scores:
            app = Application.query.get(s.application_id)
            if app and s.decided_at:
                diff = s.decided_at - app.applied_at
                times.append(diff.total_seconds() / 3600.0) # hours
                
        avg_hours = sum(times) / len(times) if times else 0.0
        avg_days = round(avg_hours / 24.0, 1) if avg_hours > 0 else 3.5 # fallback mock avg
        
        total_jobs = Job.query.count()
        total_candidates = User.query.filter_by(role='candidate').count()
        
        return jsonify({
            "success": True,
            "data": {
                "score_distribution": distribution,
                "funnel": funnel,
                "top_candidates": top_candidates,
                "metrics": {
                    "avg_time_to_hire_days": avg_days if avg_days > 0 else 3.5,
                    "total_jobs": total_jobs,
                    "total_candidates": total_candidates,
                    "selected_count": funnel["selected"]
                }
            },
            "message": "Analytics dashboard payload generated."
        }), 200
        
    except Exception as e:
        return jsonify({
            "success": False,
            "data": {},
            "message": f"Analytics payload generation failed: {str(e)}"
        }), 500

# --- COMPANY CONFIGURATION ---

@admin_bp.route('/company', methods=['GET', 'POST'])
@role_required('hr', 'admin')
def manage_company():
    company = Company.query.first()
    if not company:
        company = Company(name="Talent Platform Inc.", description="Intelligent Hiring System")
        db.session.add(company)
        db.session.commit()
        
    if request.method == 'GET':
        return jsonify({
            "success": True,
            "data": company.to_dict(),
            "message": "Company configurations fetched."
        }), 200
        
    try:
        data = request.get_json()
        company.name = data.get('name', company.name)
        company.description = data.get('description', company.description)
        company.logo_url = data.get('logo_url', company.logo_url)
        db.session.commit()
        
        return jsonify({
            "success": True,
            "data": company.to_dict(),
            "message": "Company details updated."
        }), 200
    except Exception as e:
        db.session.rollback()
        return jsonify({
            "success": False,
            "data": {},
            "message": f"Failed to save settings: {str(e)}"
        }), 500
