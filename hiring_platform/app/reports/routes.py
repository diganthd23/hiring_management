import os
from flask import Blueprint, request, jsonify, send_file, current_app
from flask_jwt_extended import jwt_required, get_jwt_identity, get_jwt
from app.models import db, Application, Score, Report
from app.services.report_service import generate_candidate_report, generate_offer_letter
from app.auth.routes import role_required

reports_bp = Blueprint('reports', __name__)

@reports_bp.route('/download', methods=['GET'])
@jwt_required()
def download_pdf():
    try:
        user_id = get_jwt_identity()
        claims = get_jwt()
        user_role = claims.get('role')
        
        app_id = request.args.get('application_id')
        pdf_type = request.args.get('type') # 'report' or 'offer'
        
        if not app_id or not pdf_type:
            return jsonify({
                "success": False,
                "data": {},
                "message": "application_id and type query parameters are required."
            }), 400
            
        if pdf_type not in ['report', 'offer']:
            return jsonify({
                "success": False,
                "data": {},
                "message": "Invalid type. Must be 'report' or 'offer'."
            }), 400
            
        # Get application
        application = Application.query.get(app_id)
        if not application:
            return jsonify({
                "success": False,
                "data": {},
                "message": "Application not found."
            }), 404
            
        # Security check: Candidate can only download their own reports
        if user_role == 'candidate' and str(application.candidate_id) != str(user_id):
            return jsonify({
                "success": False,
                "data": {},
                "message": "Unauthorized access to this candidate report."
            }), 403
            
        score_record = Score.query.filter_by(application_id=app_id).first()
        if not score_record:
            return jsonify({
                "success": False,
                "data": {},
                "message": "Evaluation scores not yet calculated for this application."
            }), 400
            
        # Generate paths
        output_dir = current_app.config['UPLOAD_FOLDER']
        
        # Verify Report model record exists
        report_record = Report.query.filter_by(application_id=app_id).first()
        if not report_record:
            report_record = Report(application_id=app_id)
            db.session.add(report_record)
            
        if pdf_type == 'report':
            pdf_path = generate_candidate_report(app_id, output_dir)
            report_record.report_url = pdf_path
            db.session.commit()
            
            return send_file(
                pdf_path,
                mimetype='application/pdf',
                as_attachment=True,
                download_name=f"Candidate_Evaluation_Report_{app_id}.pdf"
            )
            
        elif pdf_type == 'offer':
            # Check if selected
            if score_record.status != 'selected' and application.status != 'selected':
                return jsonify({
                    "success": False,
                    "data": {},
                    "message": "Offer letter is only available for Selected candidates."
                }), 403
                
            pdf_path = generate_offer_letter(app_id, output_dir)
            report_record.offer_letter_url = pdf_path
            db.session.commit()
            
            return send_file(
                pdf_path,
                mimetype='application/pdf',
                as_attachment=True,
                download_name=f"Employment_Offer_Letter_{app_id}.pdf"
            )
            
    except Exception as e:
        return jsonify({
            "success": False,
            "data": {},
            "message": f"Failed to generate report: {str(e)}"
        }), 500
