import os
from flask import Blueprint, request, jsonify, current_app
from flask_jwt_extended import jwt_required, get_jwt_identity
from werkzeug.utils import secure_filename
from app.models import db, Application, Job, Resume, Score, Interview, Report
from app.services.nlp_service import extract_text, extract_skills, score_resume
from app.auth.routes import role_required

resume_bp = Blueprint('resume', __name__)

def allowed_file(filename):
    return '.' in filename and \
           filename.rsplit('.', 1)[1].lower() in current_app.config['ALLOWED_EXTENSIONS']

@resume_bp.route('/upload', methods=['POST'])
@role_required('candidate')
def upload_resume():
    try:
        candidate_id = get_jwt_identity()
        
        # Check if the multipart form has the file part and job_id
        if 'file' not in request.files:
            return jsonify({
                "success": False,
                "data": {},
                "message": "No file part in the request."
            }), 400
            
        file = request.files['file']
        job_id = request.form.get('job_id')
        
        if file.filename == '':
            return jsonify({
                "success": False,
                "data": {},
                "message": "No file selected."
            }), 400
            
        if not job_id:
            return jsonify({
                "success": False,
                "data": {},
                "message": "job_id is required."
            }), 400
        
        # Convert job_id to integer
        try:
            job_id = int(job_id)
        except (ValueError, TypeError):
            return jsonify({
                "success": False,
                "data": {},
                "message": "Invalid job_id format. Must be an integer."
            }), 400
            
        # Verify job exists
        job = Job.query.get(job_id)
        if not job:
            return jsonify({
                "success": False,
                "data": {},
                "message": "Selected Job does not exist."
            }), 404

        # Block applications to closed/filled jobs
        if getattr(job, 'is_closed', False):
            return jsonify({
                "success": False,
                "data": {},
                "message": f"This position has been filled. {job.hiring_limit} candidate(s) have already been hired for this role."
            }), 400
            
        if not file or not allowed_file(file.filename):
            return jsonify({
                "success": False,
                "data": {},
                "message": "Unsupported file format. Supported: PDF, DOCX, DOC, MP3, MP4, WAV."
            }), 400
            
        # Create application if it doesn't exist, or use the existing one
        application = Application.query.filter_by(candidate_id=candidate_id, job_id=job_id).first()
        if not application:
            application = Application(
                candidate_id=candidate_id,
                job_id=job_id,
                status='applied'
            )
            db.session.add(application)
            db.session.flush() # gets the application.id
            
        # Secure filename and save
        safe_filename = secure_filename(file.filename)
        filename_on_disk = f"app_{application.id}_{safe_filename}"
        file_path = os.path.join(current_app.config['UPLOAD_FOLDER'], filename_on_disk)
        file.save(file_path)
        
        # Extract text and skills
        extracted_text = extract_text(file_path)
        candidate_skills = extract_skills(extracted_text)
        
        # Validate that skills were extracted
        if not candidate_skills or len(candidate_skills) == 0:
            return jsonify({
                "success": False,
                "data": {},
                "message": "No recognizable skills found in the resume. Please ensure your resume contains relevant technical skills."
            }), 400
        
        # Score the resume against job skills
        req_skills = job.required_skills or []
        res_score = score_resume(candidate_skills, req_skills)
        
        # Compute gap feedback (required skills not in candidate skills)
        missing_skills = [skill for skill in req_skills if skill.lower() not in [c.lower() for c in candidate_skills]]
        
        feedback = ""
        if res_score >= job.resume_threshold:
            feedback = f"Great match! You match {len(req_skills) - len(missing_skills)} of the {len(req_skills)} required skills."
            if missing_skills:
                feedback += f" Consider learning: {', '.join(missing_skills)} to improve your profile."
            application.status = 'resume_reviewed'
        else:
            feedback = f"Application rejected due to low resume skill match score ({res_score:.1f}%). "
            if missing_skills:
                feedback += f"Significant skill gaps identified: {', '.join(missing_skills)}."
            else:
                feedback += "Try refining your resume highlight terms."
            application.status = 'rejected'
            
        # Save resume record
        resume = Resume.query.filter_by(application_id=application.id).first()
        if resume:
            resume.file_url = file_path
            resume.extracted_text = extracted_text
            resume.extracted_skills = candidate_skills
            resume.resume_score = res_score
            resume.feedback = feedback
        else:
            resume = Resume(
                application_id=application.id,
                file_url=file_path,
                extracted_text=extracted_text,
                extracted_skills=candidate_skills,
                resume_score=res_score,
                feedback=feedback
            )
            db.session.add(resume)
            
        # Update or create the main Score record
        score_record = Score.query.filter_by(application_id=application.id).first()
        if not score_record:
            score_record = Score(application_id=application.id)
            db.session.add(score_record)
            
        score_record.resume_score = res_score
        if application.status == 'rejected':
            score_record.status = 'rejected'
            score_record.final_score = 0.0
            
        db.session.commit()
        
        return jsonify({
            "success": True,
            "data": {
                "application_id": application.id,
                "status": application.status,
                "resume_score": res_score,
                "extracted_skills": candidate_skills,
                "feedback": feedback,
                "missing_skills": missing_skills
            },
            "message": "Resume uploaded and analyzed successfully."
        }), 200
        
    except Exception as e:
        db.session.rollback()
        return jsonify({
            "success": False,
            "data": {},
            "message": f"Resume analysis failed: {str(e)}"
        }), 500

@resume_bp.route('/my-applications', methods=['GET'])
@role_required('candidate')
def get_my_applications():
    try:
        candidate_id = get_jwt_identity()
        applications = Application.query.filter_by(candidate_id=candidate_id).order_by(Application.applied_at.desc()).all()
        
        results = []
        for app in applications:
            score = Score.query.filter_by(application_id=app.id).first()
            interview = Interview.query.filter_by(application_id=app.id).first()
            report = Report.query.filter_by(application_id=app.id).first()
            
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
            app_dict['interview_recording_url'] = interview.recording_url if interview else None
            
            app_dict['report_url'] = report.report_url if report else None
            app_dict['offer_letter_url'] = report.offer_letter_url if report else None
            
            results.append(app_dict)
            
        return jsonify({
            "success": True,
            "data": results,
            "message": "Applications fetched successfully."
        }), 200
    except Exception as e:
        return jsonify({
            "success": False,
            "data": {},
            "message": f"Failed to retrieve applications: {str(e)}"
        }), 500

