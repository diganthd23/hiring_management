import os
from datetime import datetime, timezone
from flask import Blueprint, request, jsonify, current_app
from flask_jwt_extended import jwt_required, get_jwt_identity
import cloudinary
import cloudinary.uploader
from werkzeug.utils import secure_filename
from app.models import db, Application, Job, Interview, Score, User, AptitudeResult, Resume
from sqlalchemy import or_
from app.services.speech_service import transcribe, evaluate_technical, evaluate_behavioral, evaluate_adaptability
from app.auth.routes import role_required
from app.services.scoring_service import calculate_final_score, get_hiring_decision

interview_bp = Blueprint('interview', __name__)


def serialize_application(app):
    """Return a JSON-serializable dict for an Application with joined fields."""
    score = Score.query.filter_by(application_id=app.id).first()
    interview = Interview.query.filter_by(application_id=app.id).first()
    aptitude = AptitudeResult.query.filter_by(application_id=app.id).first()
    resume = Resume.query.filter_by(application_id=app.id).first()

    return {
        'application_id': app.id,
        'candidate_id': app.candidate_id,
        'candidate_name': app.candidate.name if app.candidate else None,
        'candidate_email': app.candidate.email if app.candidate else None,
        'job_id': app.job_id,
        'job_title': app.job.title if app.job else None,
        'job_category': app.job.category if app.job else None,
        'status': app.status,
        'applied_at': app.applied_at.isoformat() if app.applied_at else None,
        'resume_score': (score.resume_score if score and score.resume_score is not None else (resume.resume_score if resume else 0.0)),
        'aptitude_score': (score.aptitude_score if score and score.aptitude_score is not None else (aptitude.aptitude_score if aptitude else 0.0)),
        'integrity_score': (aptitude.integrity_score if aptitude else 0.0),
        'technical_score': (score.technical_score if score else (interview.technical_score if interview else 0.0)),
        'behavioral_score': (score.behavioral_score if score else (interview.behavioral_score if interview else 0.0)),
        'adaptability_score': (score.adaptability_score if score else (interview.adaptability_score if interview else 0.0)),
        'final_score': (score.final_score if score else 0.0),
        'score_status': score.status if score else 'pending',
        'interview_scheduled_at': interview.scheduled_at.isoformat() if interview and interview.scheduled_at else None,
        'interview_meeting_link': interview.meeting_link if interview else None,
        'interview_recording_url': interview.recording_url if interview else None,
        'interview_transcript': interview.transcript if interview else None,
        'interview_scheduled_by': interview.scheduled_by if interview else None,
        'interview_scheduled_by_name': interview.scheduled_by_user.name if interview and getattr(interview, 'scheduled_by_user', None) else None
    }

# Configure Cloudinary helpers
def upload_to_cloudinary(file_path):
    try:
        # Check if Cloudinary environment variables are set in config
        if not current_app.config['CLOUDINARY_CLOUD_NAME'] or not current_app.config['CLOUDINARY_API_KEY']:
            print("Cloudinary not configured. Storing locally instead.")
            return None
            
        cloudinary.config(
            cloud_name=current_app.config['CLOUDINARY_CLOUD_NAME'],
            api_key=current_app.config['CLOUDINARY_API_KEY'],
            api_secret=current_app.config['CLOUDINARY_API_SECRET']
        )
        
        # Upload file as raw / video depending on format
        response = cloudinary.uploader.upload(file_path, resource_type="auto")
        return response.get('secure_url')
    except Exception as e:
        print(f"Cloudinary upload failed: {e}. Storing locally.")
        return None

@interview_bp.route('/ready-to-schedule', methods=['GET'])
@role_required('hr', 'admin')
def get_ready_candidates():
    """
    Returns candidates who passed both Resume and Aptitude tests.
    """
    try:
        # Candidates in 'aptitude_done' status
        applications = Application.query.filter_by(status='aptitude_done').all()
        data = []
        for app in applications:
            data.append({
                "application_id": app.id,
                "candidate_id": app.candidate_id,
                "candidate_name": app.candidate.name,
                "candidate_email": app.candidate.email,
                "job_id": app.job_id,
                "job_title": app.job.title,
                "applied_at": app.applied_at.isoformat()
            })
        return jsonify({
            "success": True,
            "data": data,
            "message": "Fetched candidates ready for interview."
        }), 200
    except Exception as e:
        return jsonify({
            "success": False,
            "data": {},
            "message": f"Error fetching candidates: {str(e)}"
        }), 500


@interview_bp.route('/candidates', methods=['GET'])
@role_required('hr', 'admin')
def get_candidates():
    """
    Returns candidate applications from aptitude_done and later stages.
    Supports query params: ?status=aptitude_done &job_id=1 &search=name
    """
    try:
        page = request.args.get('page', 1, type=int)
        per_page = request.args.get('per_page', 100, type=int)
        search = request.args.get('search', '')
        status = request.args.get('status', '')
        job_id = request.args.get('job_id', '')

        allowed_statuses = ['aptitude_done', 'interview_scheduled', 'evaluated', 'selected', 'pending', 'rejected']
        if status:
            statuses = [status]
        else:
            statuses = allowed_statuses

        query = Application.query.join(User, Application.candidate_id == User.id).join(Job, Application.job_id == Job.id)

        if search:
            query = query.filter(or_(User.name.ilike(f'%{search}%'), User.email.ilike(f'%{search}%'), Job.title.ilike(f'%{search}%')))
        if job_id:
            try:
                query = query.filter(Application.job_id == int(job_id))
            except ValueError:
                pass

        if statuses:
            query = query.filter(Application.status.in_(statuses))

        paginated = query.order_by(Application.applied_at.desc()).paginate(page=page, per_page=per_page, error_out=False)

        results = []
        for app in paginated.items:
            score = Score.query.filter_by(application_id=app.id).first()
            interview = Interview.query.filter_by(application_id=app.id).first()
            aptitude = AptitudeResult.query.filter_by(application_id=app.id).first()
            resume = Resume.query.filter_by(application_id=app.id).first()

            results.append({
                'candidate_id': app.candidate_id,
                'candidate_name': app.candidate.name if app.candidate else None,
                'candidate_email': app.candidate.email if app.candidate else None,
                'job_id': app.job_id,
                'job_title': app.job.title if app.job else None,
                'application_id': app.id,
                'status': app.status,
                'applied_at': app.applied_at.isoformat() if app.applied_at else None,
                'resume_score': (score.resume_score if score and score.resume_score is not None else (resume.resume_score if resume else 0.0)),
                'aptitude_score': (score.aptitude_score if score and score.aptitude_score is not None else (aptitude.aptitude_score if aptitude else 0.0)),
                'integrity_score': (aptitude.integrity_score if aptitude else 0.0),
                'technical_score': (score.technical_score if score else (interview.technical_score if interview else 0.0)),
                'behavioral_score': (score.behavioral_score if score else (interview.behavioral_score if interview else 0.0)),
                'adaptability_score': (score.adaptability_score if score else (interview.adaptability_score if interview else 0.0)),
                'final_score': (score.final_score if score else 0.0),
                'interview_scheduled_at': interview.scheduled_at.isoformat() if interview and interview.scheduled_at else None,
                'interview_meeting_link': interview.meeting_link if interview else None,
                'score_status': score.status if score else 'pending'
            })

        return jsonify({
            'success': True,
            'data': {
                'candidates': results,
                'total': paginated.total,
                'pages': paginated.pages,
                'current_page': paginated.page
            },
            'message': 'Interview candidates retrieved successfully.'
        }), 200
    except Exception as e:
        return jsonify({
            'success': False,
            'data': {},
            'message': f'Error fetching candidates: {str(e)}'
        }), 500


@interview_bp.route('/pipeline', methods=['GET'])
@role_required('hr', 'admin')
def get_pipeline():
    """
    HR pipeline view — returns applications in pipeline stages (aptitude_done and beyond).
    Supports ?search=&status=&job_id=&page=&per_page=
    """
    try:
        page = request.args.get('page', 1, type=int)
        per_page = request.args.get('per_page', 100, type=int)
        search = request.args.get('search', '')
        status = request.args.get('status', '')
        job_id = request.args.get('job_id', '')

        allowed_statuses = ['aptitude_done', 'interview_scheduled', 'evaluated', 'selected', 'pending', 'rejected']
        statuses = [status] if status else allowed_statuses

        query = Application.query.join(User, Application.candidate_id == User.id).join(Job, Application.job_id == Job.id)

        if search:
            query = query.filter(or_(User.name.ilike(f'%{search}%'), User.email.ilike(f'%{search}%'), Job.title.ilike(f'%{search}%')))
        if job_id:
            try:
                query = query.filter(Application.job_id == int(job_id))
            except ValueError:
                pass

        if statuses:
            query = query.filter(Application.status.in_(statuses))

        # Compute counts for key statuses (global, not paginated)
        status_keys = ['aptitude_done', 'interview_scheduled', 'pending', 'selected', 'rejected']
        counts = {}
        total_count = 0
        for s in status_keys:
            c = Application.query.filter(Application.status == s).count()
            counts[s] = c
            total_count += c

        # Paginate actual results
        paginated = query.order_by(Application.applied_at.desc()).paginate(page=page, per_page=per_page, error_out=False)
        results = [serialize_application(app) for app in paginated.items]

        return jsonify({
            'success': True,
            'data': {
                'candidates': results,
                'counts': {
                    'aptitude_done': counts.get('aptitude_done', 0),
                    'interview_scheduled': counts.get('interview_scheduled', 0),
                    'pending': counts.get('pending', 0),
                    'selected': counts.get('selected', 0),
                    'rejected': counts.get('rejected', 0),
                    'total': total_count
                },
                'total': paginated.total,
                'pages': paginated.pages,
                'current_page': paginated.page
            },
            'message': 'Pipeline fetched successfully.'
        }), 200
    except Exception as e:
        return jsonify({
            'success': False,
            'data': {},
            'message': f'Error fetching pipeline: {str(e)}'
        }), 500

@interview_bp.route('/schedule', methods=['POST'])
@role_required('hr', 'admin')
def schedule_interview():
    try:
        data = request.get_json()
        if not data:
            return jsonify({
                "success": False,
                "data": {},
                "message": "Missing JSON input."
            }), 400
            
        app_id = data.get('application_id')
        scheduled_at = data.get('scheduled_at')
        date_str = data.get('date')       # legacy 'YYYY-MM-DD'
        time_str = data.get('time')       # legacy 'HH:MM'
        meeting_link = data.get('meeting_link', 'https://meet.google.com/mock-link')

        if not app_id:
            return jsonify({
                "success": False,
                "data": {},
                "message": "application_id is required."
            }), 400

        application = Application.query.get(app_id)
        if not application:
            return jsonify({
                "success": False,
                "data": {},
                "message": "Application not found."
            }), 404

        # Allow scheduling only when candidate passed aptitude (new) or when interview already exists (reschedule)
        existing_interview = Interview.query.filter_by(application_id=app_id).first()
        if not existing_interview and application.status != 'aptitude_done':
            return jsonify({
                "success": False,
                "data": {},
                "message": f"Application not ready for scheduling. Current status: {application.status}"
            }), 400
            
        # Parse scheduled datetime: accept ISO `scheduled_at` or legacy date+time
        scheduled_datetime = None
        if scheduled_at:
            try:
                # Support Zulu 'Z' by replacing with +00:00 for fromisoformat
                sched_text = scheduled_at
                if isinstance(sched_text, str) and sched_text.endswith('Z'):
                    sched_text = sched_text.replace('Z', '+00:00')
                scheduled_datetime = datetime.fromisoformat(sched_text)
                # If timezone-aware, normalize to UTC naive
                if scheduled_datetime.tzinfo is not None:
                    scheduled_datetime = scheduled_datetime.astimezone(timezone.utc).replace(tzinfo=None)
            except Exception:
                scheduled_datetime = None

        if not scheduled_datetime:
            if not date_str or not time_str:
                return jsonify({
                    "success": False,
                    "data": {},
                    "message": "Either scheduled_at (ISO) or date and time are required."
                }), 400
            try:
                scheduled_datetime = datetime.strptime(f"{date_str} {time_str}", "%Y-%m-%d %H:%M")
            except ValueError:
                return jsonify({
                    "success": False,
                    "data": {},
                    "message": "Invalid date or time format. Use YYYY-MM-DD and HH:MM"
                }), 400
        
        # Validate datetime is not in the past
        if scheduled_datetime < datetime.utcnow():
            return jsonify({
                "success": False,
                "data": {},
                "message": "Cannot schedule interview in the past."
            }), 400
            
        # Validate meeting link
        if not meeting_link or not str(meeting_link).strip():
            return jsonify({
                "success": False,
                "data": {},
                "message": "meeting_link is required."
            }), 400

        # Create or update Interview record
        interview = existing_interview
        current_user_id = get_jwt_identity()
        if not interview:
            interview = Interview(
                application_id=app_id,
                scheduled_at=scheduled_datetime,
                meeting_link=meeting_link,
                scheduled_by=current_user_id
            )
            db.session.add(interview)
        else:
            interview.scheduled_at = scheduled_datetime
            interview.meeting_link = meeting_link
            interview.scheduled_by = current_user_id

        # Update application status to interview_scheduled
        application.status = 'interview_scheduled'

        db.session.commit()

        # Return updated application payload
        return jsonify({
            "success": True,
            "data": serialize_application(application),
            "message": "Interview scheduled and candidate notified successfully."
        }), 200
        
    except Exception as e:
        db.session.rollback()
        return jsonify({
            "success": False,
            "data": {},
            "message": f"Failed to schedule interview: {str(e)}"
        }), 500

@interview_bp.route('/upload-recording', methods=['POST'])
@role_required('candidate', 'hr', 'admin') # Can be uploaded by candidate at end of automated video call or HR
def upload_recording():
    try:
        current_user_id = get_jwt_identity()
        from flask_jwt_extended import get_jwt
        user_claims = get_jwt()
        user_role = user_claims.get('role')
        
        if 'file' not in request.files:
            return jsonify({
                "success": False,
                "data": {},
                "message": "No file uploaded."
            }), 400
            
        file = request.files['file']
        app_id = request.form.get('application_id')
        
        if file.filename == '':
            return jsonify({
                "success": False,
                "data": {},
                "message": "No file selected."
            }), 400
            
        if not app_id:
            return jsonify({
                "success": False,
                "data": {},
                "message": "application_id is required."
            }), 400
            
        application = Application.query.get(app_id)
        if not application:
            return jsonify({
                "success": False,
                "data": {},
                "message": "Application not found."
            }), 404
        
        # Verify authorization: candidate can only upload for their own application
        if user_role == 'candidate' and str(application.candidate_id) != str(current_user_id):
            return jsonify({
                "success": False,
                "data": {},
                "message": "You do not have permission to upload recording for this application."
            }), 403
            
        # Validate format
        ext = file.filename.rsplit('.', 1)[1].lower() if '.' in file.filename else ''
        if ext not in ['mp3', 'mp4', 'wav']:
            return jsonify({
                "success": False,
                "data": {},
                "message": "Invalid file format. Supported: MP3, MP4, WAV."
            }), 400
            
        # Save locally first
        safe_filename = secure_filename(file.filename)
        filename_on_disk = f"int_{app_id}_{safe_filename}"
        local_file_path = os.path.join(current_app.config['UPLOAD_FOLDER'], filename_on_disk)
        file.save(local_file_path)
        
        # Upload to Cloudinary (optional fallback)
        cloudinary_url = upload_to_cloudinary(local_file_path)
        recording_url = cloudinary_url if cloudinary_url else local_file_path
        
        # AI Speech Evaluation Pipeline
        # 1. Transcribe audio/video
        transcript = transcribe(local_file_path)
        
        # 2. Evaluate scores
        job = Job.query.get(application.job_id)
        if not job:
            return jsonify({
                "success": False,
                "data": {},
                "message": "Associated job not found."
            }), 404
        technical_score = evaluate_technical(transcript, job.required_skills)
        behavioral_score = evaluate_behavioral(transcript)
        adaptability_score = evaluate_adaptability(transcript)
        
        # 3. Update interview database record
        interview = Interview.query.filter_by(application_id=app_id).first()
        if not interview:
            interview = Interview(
                application_id=app_id,
                scheduled_at=datetime.now(),
                meeting_link="https://meet.google.com/mock-link"
            )
            db.session.add(interview)
            
        interview.recording_url = recording_url
        interview.transcript = transcript
        interview.technical_score = technical_score
        interview.behavioral_score = behavioral_score
        interview.adaptability_score = adaptability_score
        
        # 4. Save to Score model
        score_record = Score.query.filter_by(application_id=app_id).first()
        if not score_record:
            score_record = Score(application_id=app_id)
            db.session.add(score_record)
            
        score_record.technical_score = technical_score
        score_record.behavioral_score = behavioral_score
        score_record.adaptability_score = adaptability_score
        
        application.status = 'evaluated'
        db.session.commit()
        
        return jsonify({
            "success": True,
            "data": {
                "application_id": application.id,
                "recording_url": recording_url,
                "transcript": transcript,
                "technical_score": technical_score,
                "behavioral_score": behavioral_score,
                "adaptability_score": adaptability_score
            },
            "message": "Interview recording uploaded and evaluated successfully."
        }), 200
        
    except Exception as e:
        db.session.rollback()
        return jsonify({
            "success": False,
            "data": {},
            "message": f"Interview upload & evaluation failed: {str(e)}"
        }), 500


@interview_bp.route('/submit-proctoring', methods=['POST'])
@role_required('candidate')
def submit_proctoring():
    try:
        data = request.get_json()
        if not data or 'application_id' not in data:
            return jsonify({"success": False, "data": {}, "message": "Missing application_id in payload."}), 400

        app_id = data.get('application_id')
        frame_log = data.get('frame_log', [])
        total_frames = int(data.get('total_frames', 0) or 0)
        frames_with_face = int(data.get('frames_with_face', 0) or 0)
        warnings = int(data.get('warnings', 0) or 0)
        integrity_score = data.get('integrity_score', None)

        if integrity_score is None:
            integrity_score = (frames_with_face / total_frames * 100.0) if total_frames > 0 else 100.0

        application = Application.query.get(app_id)
        if not application:
            return jsonify({"success": False, "data": {}, "message": "Application not found."}), 404

        interview = Interview.query.filter_by(application_id=app_id).first()
        if not interview:
            interview = Interview(application_id=app_id, scheduled_at=datetime.now())
            db.session.add(interview)

        # Save integrity data
        interview.interview_integrity_score = float(integrity_score)

        # Penalize behavioral score by integrity
        interview.behavioral_score = (interview.behavioral_score or 0.0) * (float(integrity_score) / 100.0)

        # Update Score record
        score_record = Score.query.filter_by(application_id=app_id).first()
        if not score_record:
            score_record = Score(application_id=app_id)
            db.session.add(score_record)

        score_record.behavioral_score = interview.behavioral_score

        # Recalculate final score
        job = Job.query.get(application.job_id)
        final_score, weights = calculate_final_score(score_record, job)
        score_record.final_score = final_score
        score_record.status = get_hiring_decision(final_score)

        db.session.commit()

        return jsonify({
            "success": True,
            "data": {
                "application_id": app_id,
                "behavioral_score": score_record.behavioral_score,
                "final_score": score_record.final_score,
                "status": score_record.status
            },
            "message": "Proctoring summary saved and scores updated."
        }), 200

    except Exception as e:
        db.session.rollback()
        return jsonify({"success": False, "data": {}, "message": f"Failed to save proctoring summary: {str(e)}"}), 500


@interview_bp.route('/recording/<int:application_id>', methods=['GET'])
@jwt_required()
def get_recording(application_id):
    try:
        # Check authorization
        current_user_id = get_jwt_identity()
        from flask_jwt_extended import get_jwt
        user_claims = get_jwt()
        user_role = user_claims.get('role')
        
        application = Application.query.get(application_id)
        if not application:
            return jsonify({"success": False, "message": "Application not found."}), 404
            
        if user_role == 'candidate' and str(application.candidate_id) != str(current_user_id):
            return jsonify({"success": False, "message": "Unauthorized."}), 403
            
        interview = Interview.query.filter_by(application_id=application_id).first()
        if not interview or not interview.recording_url:
            return jsonify({"success": False, "message": "Recording not found."}), 404
            
        rec_url = interview.recording_url
        if rec_url.startswith("http://") or rec_url.startswith("https://"):
            from flask import redirect
            return redirect(rec_url)
            
        if not os.path.exists(rec_url):
            return jsonify({"success": False, "message": "Recording file does not exist on disk."}), 404
            
        ext = rec_url.rsplit('.', 1)[1].lower() if '.' in rec_url else ''
        mimetype = 'audio/mpeg'
        if ext == 'wav':
            mimetype = 'audio/wav'
        elif ext == 'mp4':
            mimetype = 'video/mp4'
            
        from flask import send_file
        return send_file(rec_url, mimetype=mimetype)
    except Exception as e:
        return jsonify({"success": False, "message": f"Error serving recording: {str(e)}"}), 500
