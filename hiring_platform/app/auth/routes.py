from flask import Blueprint, request, jsonify
from flask_jwt_extended import create_access_token, jwt_required, get_jwt_identity, get_jwt
from app.models import db, User, Job
from app import bcrypt
from functools import wraps

auth_bp = Blueprint('auth', __name__)

# Custom decorator for role validation
def role_required(*roles):
    def decorator(fn):
        @wraps(fn)
        def wrapper(*args, **kwargs):
            try:
                from flask_jwt_extended import verify_jwt_in_request
                verify_jwt_in_request()

                claims = get_jwt()
                user_role = claims.get('role')

                if user_role not in roles:
                    return jsonify({
                        "success": False,
                        "data": {},
                        "message": f"Access denied. Required roles: {', '.join(roles)}. Your role: {user_role}"
                    }), 403

                return fn(*args, **kwargs)
            except Exception as e:
                return jsonify({
                    "success": False,
                    "data": {},
                    "message": f"Authentication error: {str(e)}"
                }), 401
        return wrapper
    return decorator

@auth_bp.route('/register', methods=['POST'])
def register():
    try:
        data = request.get_json()
        if not data:
            return jsonify({
                "success": False,
                "data": {},
                "message": "Missing JSON body."
            }), 400

        name = data.get('name')
        email = data.get('email')
        password = data.get('password')
        role = data.get('role', 'candidate')

        if not name or not email or not password:
            return jsonify({
                "success": False,
                "data": {},
                "message": "Name, email, and password are required fields."
            }), 400

        if role not in ['candidate', 'hr', 'admin']:
            return jsonify({
                "success": False,
                "data": {},
                "message": "Invalid role specified. Role must be candidate, hr, or admin."
            }), 400

        existing_user = User.query.filter_by(email=email).first()
        if existing_user:
            return jsonify({
                "success": False,
                "data": {},
                "message": "User with this email already registered."
            }), 400

        password_hash = bcrypt.generate_password_hash(password).decode('utf-8')
        user = User(
            name=name,
            email=email,
            password_hash=password_hash,
            role=role
        )

        db.session.add(user)
        db.session.commit()

        return jsonify({
            "success": True,
            "data": user.to_dict(),
            "message": "User registered successfully."
        }), 201

    except Exception as e:
        db.session.rollback()
        return jsonify({
            "success": False,
            "data": {},
            "message": f"An error occurred during registration: {str(e)}"
        }), 500

@auth_bp.route('/login', methods=['POST'])
def login():
    try:
        data = request.get_json()
        if not data:
            return jsonify({
                "success": False,
                "data": {},
                "message": "Missing credentials in request."
            }), 400

        email = data.get('email')
        password = data.get('password')
        requested_role = data.get('role')  # role selected on login page
        
        # Validate email format
        if not email or '@' not in email:
            return jsonify({
                "success": False,
                "data": {},
                "message": "Valid email address is required."
            }), 400

        if not password or len(password) < 6:
            return jsonify({
                "success": False,
                "data": {},
                "message": "Password is required."
            }), 400

        user = User.query.filter_by(email=email).first()
        if not user or not bcrypt.check_password_hash(user.password_hash, password):
            return jsonify({
                "success": False,
                "data": {},
                "message": "Incorrect email or password."
            }), 401

        # Validate that the selected role matches actual user role
        if requested_role and user.role != requested_role:
            return jsonify({
                "success": False,
                "data": {},
                "message": f"This account is not registered as {requested_role}. Please select the correct role."
            }), 403

        access_token = create_access_token(
            identity=str(user.id),
            additional_claims={
                "role": user.role,
                "name": user.name,
                "email": user.email
            }
        )

        return jsonify({
            "success": True,
            "data": {
                "token": access_token,
                "user": user.to_dict()
            },
            "message": "Logged in successfully."
        }), 200

    except Exception as e:
        return jsonify({
            "success": False,
            "data": {},
            "message": f"An error occurred during login: {str(e)}"
        }), 500

@auth_bp.route('/profile', methods=['GET'])
@jwt_required()
def profile():
    try:
        current_user_id = get_jwt_identity()
        user = User.query.get(current_user_id)
        if not user:
            return jsonify({
                "success": False,
                "data": {},
                "message": "User not found."
            }), 404

        return jsonify({
            "success": True,
            "data": user.to_dict(),
            "message": "Profile fetched successfully."
        }), 200
    except Exception as e:
        return jsonify({
            "success": False,
            "data": {},
            "message": f"Error fetching profile: {str(e)}"
        }), 500


# --- PUBLIC JOBS ENDPOINT (no admin role needed) ---
@auth_bp.route('/jobs', methods=['GET'])
@jwt_required(optional=True)
def get_public_jobs():
    """
    Public endpoint — any logged-in user (candidate, hr, admin) can fetch
    all jobs. Used by the candidate dashboard dropdown.
    """
    try:
        jobs = Job.query.order_by(Job.id.desc()).all()
        return jsonify({
            "success": True,
            "data": {
                "jobs": [job.to_dict() for job in jobs]
            },
            "message": "Jobs fetched successfully."
        }), 200
    except Exception as e:
        return jsonify({
            "success": False,
            "data": {},
            "message": f"Failed to fetch jobs: {str(e)}"
        }), 500
