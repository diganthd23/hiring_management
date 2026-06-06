import datetime
from datetime import datetime as dt
from flask import Blueprint, request, jsonify
from flask_jwt_extended import jwt_required, get_jwt_identity
from app.models import db, Application, Job, Score, AuditLog
from app.services.scoring_service import calculate_final_score, get_hiring_decision
from app.auth.routes import role_required

scoring_bp = Blueprint('scoring', __name__)

@scoring_bp.route('/calculate', methods=['GET'])
@jwt_required()
def calculate_score():
    try:
        app_id = request.args.get('application_id')
        if not app_id:
            return jsonify({
                "success": False,
                "data": {},
                "message": "application_id query parameter is required."
            }), 400
            
        application = Application.query.get(app_id)
        if not application:
            return jsonify({
                "success": False,
                "data": {},
                "message": "Application not found."
            }), 404
            
        score_record = Score.query.filter_by(application_id=app_id).first()
        if not score_record:
            return jsonify({
                "success": False,
                "data": {},
                "message": "No score record found for this application."
            }), 404
            
        job = Job.query.get(application.job_id)
        
        # Calculate final weighted score
        final_score, weights = calculate_final_score(score_record, job)
        decision = get_hiring_decision(final_score)
        
        # Update Score and Application database records
        score_record.final_score = final_score
        
        # Only update status if HR hasn't overridden it already
        if not score_record.hr_override:
            score_record.status = decision
            application.status = decision
        else:
            # If overridden, application status aligns with HR override status
            application.status = score_record.status
            
        score_record.decided_at = dt.utcnow()
        db.session.commit()
        
        return jsonify({
            "success": True,
            "data": {
                "application_id": application.id,
                "scores": {
                    "resume": score_record.resume_score,
                    "aptitude": score_record.aptitude_score,
                    "technical": score_record.technical_score,
                    "behavioral": score_record.behavioral_score,
                    "adaptability": score_record.adaptability_score
                },
                "weights_used": weights,
                "final_score": final_score,
                "decision": decision,
                "current_status": application.status,
                "hr_override": score_record.hr_override
            },
            "message": "Scoring calculation updated successfully."
        }), 200
        
    except Exception as e:
        db.session.rollback()
        return jsonify({
            "success": False,
            "data": {},
            "message": f"Scoring calculation failed: {str(e)}"
        }), 500

@scoring_bp.route('/override', methods=['POST'])
@role_required('hr', 'admin')
def hr_override():
    try:
        hr_id = get_jwt_identity()
        data = request.get_json()
        if not data or 'application_id' not in data or 'new_status' not in data or 'reason' not in data:
            return jsonify({
                "success": False,
                "data": {},
                "message": "Missing application_id, new_status, or reason."
            }), 400
            
        app_id = data.get('application_id')
        new_status = data.get('new_status').lower() # 'selected', 'pending', 'rejected'
        reason = data.get('reason')
        
        # Validate reason is not empty
        if not reason or not reason.strip():
            return jsonify({
                "success": False,
                "data": {},
                "message": "Override reason cannot be empty."
            }), 400
        
        if new_status not in ['selected', 'pending', 'rejected']:
            return jsonify({
                "success": False,
                "data": {},
                "message": "Invalid status. Must be selected, pending, or rejected."
            }), 400
            
        application = Application.query.get(app_id)
        if not application:
            return jsonify({
                "success": False,
                "data": {},
                "message": "Application not found."
            }), 404
            
        score_record = Score.query.filter_by(application_id=app_id).first()
        if not score_record:
            return jsonify({
                "success": False,
                "data": {},
                "message": "Score record not found."
            }), 404
            
        original_status = score_record.status
        
        # Log audit entry
        audit = AuditLog(
            score_id=score_record.id,
            hr_user_id=hr_id,
            original_status=original_status,
            new_status=new_status,
            reason=reason
        )
        db.session.add(audit)
        
        # Update status
        score_record.status = new_status
        score_record.hr_override = True
        score_record.override_reason = reason
        score_record.decided_at = dt.utcnow()
        
        application.status = new_status
        
        db.session.commit()
        
        return jsonify({
            "success": True,
            "data": {
                "application_id": application.id,
                "original_status": original_status,
                "new_status": new_status,
                "reason": reason,
                "hr_override": True
            },
            "message": "HR Decision override successful and audited."
        }), 200
        
    except Exception as e:
        db.session.rollback()
        return jsonify({
            "success": False,
            "data": {},
            "message": f"HR override failed: {str(e)}"
        }), 500

@scoring_bp.route('/audit-logs/<int:application_id>', methods=['GET'])
@role_required('hr', 'admin')
def get_audit_logs(application_id):
    try:
        score_record = Score.query.filter_by(application_id=application_id).first()
        if not score_record:
            return jsonify({
                "success": False,
                "data": {},
                "message": "No score record found."
            }), 404
            
        logs = AuditLog.query.filter_by(score_id=score_record.id).order_by(AuditLog.timestamp.desc()).all()
        return jsonify({
            "success": True,
            "data": [log.to_dict() for log in logs],
            "message": "Audit logs retrieved successfully."
        }), 200
    except Exception as e:
        return jsonify({
            "success": False,
            "data": {},
            "message": f"Failed to retrieve audit logs: {str(e)}"
        }), 500


@scoring_bp.route('/submit-hr-score', methods=['POST'])
@role_required('hr', 'admin')
def submit_hr_score():
    try:
        data = request.get_json()
        if not data or 'application_id' not in data or 'hr_score' not in data:
            return jsonify({
                "success": False,
                "message": "Missing application_id or hr_score."
            }), 400
            
        app_id = data.get('application_id')
        try:
            hr_score = float(data.get('hr_score'))
        except ValueError:
            return jsonify({
                "success": False,
                "message": "hr_score must be a numeric value."
            }), 400
            
        if hr_score < 0.0 or hr_score > 100.0:
            return jsonify({
                "success": False,
                "message": "hr_score must be between 0 and 100."
            }), 400
            
        application = Application.query.get(app_id)
        if not application:
            return jsonify({
                "success": False,
                "message": "Application not found."
            }), 404
            
        score_record = Score.query.filter_by(application_id=app_id).first()
        if not score_record:
            return jsonify({
                "success": False,
                "message": "Score record not found."
            }), 404
            
        # Update HR score
        score_record.hr_interview_score = hr_score
        
        # Recalculate final score and update decision
        job = Job.query.get(application.job_id)
        final_score, weights = calculate_final_score(score_record, job)
        score_record.final_score = final_score
        
        # Only update status if HR hasn't overridden it already
        if not score_record.hr_override:
            decision = get_hiring_decision(final_score)
            score_record.status = decision
            application.status = decision
            
        score_record.decided_at = dt.utcnow()
        db.session.commit()
        
        return jsonify({
            "success": True,
            "data": {
                "application_id": application.id,
                "hr_interview_score": hr_score,
                "final_score": final_score,
                "status": application.status
            },
            "message": "HR interview score submitted and final score updated successfully."
        }), 200
        
    except Exception as e:
        db.session.rollback()
        return jsonify({
            "success": False,
            "message": f"Failed to submit HR score: {str(e)}"
        }), 500
