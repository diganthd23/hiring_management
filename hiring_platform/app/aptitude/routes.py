from datetime import datetime
from flask import Blueprint, request, jsonify, current_app
from flask_jwt_extended import jwt_required, get_jwt_identity
from app.models import db, Application, Job, AptitudeQuestion, AptitudeResult, Score
from app.services.proctoring_service import proctoring_service
from app.auth.routes import role_required
import random

aptitude_bp = Blueprint('aptitude', __name__)

@aptitude_bp.route('/start', methods=['GET'])
@role_required('candidate')
def start_test():
    try:
        candidate_id = get_jwt_identity()
        job_id = request.args.get('job_id')
        
        if not job_id:
            return jsonify({
                "success": False,
                "data": {},
                "message": "job_id query parameter is required."
            }), 400
            
        # Get application
        application = Application.query.filter_by(candidate_id=candidate_id, job_id=job_id).first()
        if not application:
            return jsonify({
                "success": False,
                "data": {},
                "message": "No application found. You must upload your resume first."
            }), 400
            
        if application.status == 'rejected':
            return jsonify({
                "success": False,
                "data": {},
                "message": "Your application has already been rejected."
            }), 400
            
        # Ensure status is at least resume_reviewed
        if application.status == 'applied':
            return jsonify({
                "success": False,
                "data": {},
                "message": "Your resume is still being processed."
            }), 400
            
        job = Job.query.get(job_id)
        if not job:
            return jsonify({
                "success": False,
                "data": {},
                "message": "Job not found."
            }), 404
            
        # Fetch aptitude questions for job category
        questions = AptitudeQuestion.query.filter_by(job_category=job.category).all()
        
        if not questions:
            # Return error instead of using mismatched questions
            return jsonify({
                "success": False,
                "data": {},
                "message": f"No questions found for job category: {job.category}"
            }), 404
            
        # Shuffle and select job.question_count questions
        limit = job.question_count if job.question_count else 10
        selected_questions = random.sample(questions, min(len(questions), limit))
        
        # Initialize or reset AptitudeResult record
        aptitude_result = AptitudeResult.query.filter_by(application_id=application.id).first()
        if not aptitude_result:
            aptitude_result = AptitudeResult(
                application_id=application.id,
                aptitude_score=0.0,
                integrity_score=100.0,
                frame_log=[],
                tab_switches=0
            )
            db.session.add(aptitude_result)
        else:
            aptitude_result.aptitude_score = 0.0
            aptitude_result.integrity_score = 100.0
            aptitude_result.frame_log = []
            aptitude_result.tab_switches = 0
            aptitude_result.submitted_at = datetime.utcnow()
            
        db.session.commit()
        
        # Prepare questions for client (omit correct_answer)
        questions_data = []
        for q in selected_questions:
            questions_data.append({
                "id": q.id,
                "text": q.text,
                "options": q.options,
                "difficulty": q.difficulty
            })
            
        return jsonify({
            "success": True,
            "data": {
                "application_id": application.id,
                "time_limit": job.time_limit,  # in minutes
                "questions": questions_data
            },
            "message": "Aptitude test started. Proctoring is active."
        }), 200
        
    except Exception as e:
        return jsonify({
            "success": False,
            "data": {},
            "message": f"Failed to start aptitude test: {str(e)}"
        }), 500

@aptitude_bp.route('/frame', methods=['POST'])
@role_required('candidate')
def log_frame():
    try:
        data = request.get_json()
        if not data or 'application_id' not in data or 'frame' not in data:
            return jsonify({
                "success": False,
                "data": {},
                "message": "Missing application_id or frame in request payload."
            }), 400
            
        app_id = data.get('application_id')
        frame_base64 = data.get('frame')
        
        aptitude_result = AptitudeResult.query.filter_by(application_id=app_id).first()
        if not aptitude_result:
            return jsonify({
                "success": False,
                "data": {},
                "message": "Aptitude result record not found."
            }), 404
            
        # Detect face
        face_detected, message = proctoring_service.detect_face(frame_base64)
        
        # Update frame log
        log_entry = {
            "timestamp": datetime.utcnow().isoformat(),
            "face_detected": face_detected,
            "details": message
        }
        
        # Frame logs can grow large, so we load, append, and re-assign to trigger SQLAlchemy JSON detection
        frame_log = list(aptitude_result.frame_log)
        frame_log.append(log_entry)
        aptitude_result.frame_log = frame_log
        
        db.session.commit()
        
        return jsonify({
            "success": True,
            "data": {
                "face_detected": face_detected
            },
            "message": message
        }), 200
        
    except Exception as e:
        return jsonify({
            "success": False,
            "data": {},
            "message": f"Frame logging failed: {str(e)}"
        }), 500


@aptitude_bp.route('/interview-frame', methods=['POST'])
@role_required('candidate')
def interview_frame():
    try:
        data = request.get_json()
        if not data or 'application_id' not in data or 'frame' not in data:
            return jsonify({
                "success": False,
                "data": {},
                "message": "Missing application_id or frame in request payload."
            }), 400

        app_id = data.get('application_id')
        frame_base64 = data.get('frame')

        # Use proctoring service to detect face and whether it's centered
        face_detected, face_centered, message = proctoring_service.detect_face_centered(frame_base64, center_threshold=0.6)

        return jsonify({
            "success": True,
            "data": {
                "face_detected": face_detected,
                "face_centered": face_centered
            },
            "message": message
        }), 200
    except Exception as e:
        return jsonify({
            "success": False,
            "data": {},
            "message": f"Interview frame processing failed: {str(e)}"
        }), 500

@aptitude_bp.route('/tab-switch', methods=['POST'])
@role_required('candidate')
def log_tab_switch():
    try:
        data = request.get_json()
        if not data or 'application_id' not in data:
            return jsonify({
                "success": False,
                "data": {},
                "message": "Missing application_id."
            }), 400
            
        app_id = data.get('application_id')
        
        aptitude_result = AptitudeResult.query.filter_by(application_id=app_id).first()
        if not aptitude_result:
            return jsonify({
                "success": False,
                "data": {},
                "message": "Aptitude result record not found."
            }), 404
            
        aptitude_result.tab_switches += 1
        
        # Log tab switch in frame log
        log_entry = {
            "timestamp": datetime.utcnow().isoformat(),
            "face_detected": True, # assume true or neutral
            "details": "User switched tab / minimized window."
        }
        frame_log = list(aptitude_result.frame_log)
        frame_log.append(log_entry)
        aptitude_result.frame_log = frame_log
        
        db.session.commit()
        
        return jsonify({
            "success": True,
            "data": {
                "tab_switches": aptitude_result.tab_switches
            },
            "message": "Tab switch logged successfully."
        }), 200
        
    except Exception as e:
        return jsonify({
            "success": False,
            "data": {},
            "message": f"Tab switch logging failed: {str(e)}"
        }), 500

@aptitude_bp.route('/submit', methods=['POST'])
@role_required('candidate')
def submit_test():
    try:
        data = request.get_json()
        if not data or 'application_id' not in data or 'answers' not in data:
            return jsonify({
                "success": False,
                "data": {},
                "message": "Missing required test submission parameters."
            }), 400
            
        app_id = data.get('application_id')
        answers = data.get('answers')  # dict: {question_id: selected_option}
        time_taken = data.get('time_taken', 0)  # in seconds
        
        # Get application & job
        application = Application.query.get(app_id)
        if not application:
            return jsonify({
                "success": False,
                "data": {},
                "message": "Application not found."
            }), 404
            
        job = Job.query.get(application.job_id)
        aptitude_result = AptitudeResult.query.filter_by(application_id=app_id).first()
        
        if not aptitude_result:
            return jsonify({
                "success": False,
                "data": {},
                "message": "Test has not been initialized."
            }), 400
            
        # Grade questions
        correct_count = 0
        total_questions = len(answers)
        
        for q_id_str, selected_answer in answers.items():
            try:
                q_id = int(q_id_str)
                question = AptitudeQuestion.query.get(q_id)
                if question and question.correct_answer == selected_answer:
                    correct_count += 1
            except ValueError:
                continue
                
        aptitude_score = (correct_count / total_questions * 100) if total_questions > 0 else 0.0
        
        # Calculate Integrity Score
        # Formula: (frames_with_face / total_frames) * 70 + max(0, 30 - tab_switches * 5)
        frame_log = aptitude_result.frame_log or []
        total_frames = len([f for f in frame_log if "switched tab" not in f.get('details', '')])
        frames_with_face = len([f for f in frame_log if f.get('face_detected', False) and "switched tab" not in f.get('details', '')])
        
        face_ratio = (frames_with_face / total_frames) if total_frames > 0 else 1.0
        face_score = face_ratio * 70
        
        tab_penalty = max(0, 30 - aptitude_result.tab_switches * 5)
        integrity_score = face_score + tab_penalty
        
        # Save scores to result
        aptitude_result.aptitude_score = round(aptitude_score, 2)
        aptitude_result.integrity_score = round(max(0.0, min(100.0, integrity_score)), 2)
        aptitude_result.time_taken = time_taken
        aptitude_result.submitted_at = datetime.utcnow()
        
        # Update main score
        score_record = Score.query.filter_by(application_id=app_id).first()
        if not score_record:
            score_record = Score(application_id=app_id)
            db.session.add(score_record)
            
        score_record.aptitude_score = aptitude_result.aptitude_score
        
        # Integrity check threshold is 50%, Aptitude threshold is job-specific
        passed_aptitude = aptitude_result.aptitude_score >= job.aptitude_threshold
        passed_integrity = aptitude_result.integrity_score >= 50.0  # constant integrity baseline
        
        if passed_aptitude and passed_integrity:
            application.status = 'aptitude_done'
        else:
            application.status = 'rejected'
            score_record.status = 'rejected'
            score_record.final_score = 0.0
            
        db.session.commit()
        
        return jsonify({
            "success": True,
            "data": {
                "status": application.status,
                "aptitude_score": aptitude_result.aptitude_score,
                "integrity_score": aptitude_result.integrity_score,
                "passed_aptitude": passed_aptitude,
                "passed_integrity": passed_integrity
            },
            "message": "Aptitude test evaluated successfully."
        }), 200
        
    except Exception as e:
        db.session.rollback()
        return jsonify({
            "success": False,
            "data": {},
            "message": f"Failed to submit aptitude test: {str(e)}"
        }), 500
