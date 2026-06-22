from flask import jsonify, request, Blueprint, current_app
from datetime import date
from db import Gender
from auth import register_user, login_user, request_password_reset, reset_password_with_token, normalize_optional_phone_number, verify_email_token
from email_validator import validate_email, EmailNotValidError

auth_bp = Blueprint('auth', __name__)

_ALLOWED_GENDERS = {gender.value for gender in Gender}

@auth_bp.route("/verify-test-user", methods=["POST"])
def verify_test_user():
    """
    Directly verifies a test user's email. Only available in debug or testing modes.

    HTTP Methods: POST
    Response Codes: 200 (OK), 403 (Forbidden), 404 (Not Found)

    Returns:
        Response: JSON response with success status.
    """
    # Only allow this in debug/test mode to not break playwright tests
    if not current_app.debug and not current_app.testing:
        return jsonify({"error": "Forbidden"}), 403
    data = request.get_json()
    from db import User, db
    user = User.query.filter_by(email=data.get('email')).first()
    if user:
        user.is_verified = True
        db.session.commit()
        return jsonify({"success": True}), 200
    return jsonify({"error": "User not found"}), 404

@auth_bp.route("/verify-email", methods=["POST"])
def verify_email():
    """
    Verifies a user's email address using a token.

    HTTP Methods: POST
    Response Codes: 200 (OK), 400 (Bad Request)

    Returns:
        Response: JSON response with success message or error.
    """
    data = request.get_json()
    if not data or 'token' not in data:
        return jsonify({"error": "Token is required"}), 400

    result = verify_email_token(data['token'])

    if result['success']:
        return jsonify({"message": result['message']}), 200
    else:
        return jsonify({"error": result['error']}), 400

@auth_bp.route("/login", methods=["POST"])
def login():
    """
    Authenticates a user and returns a JWT.

    HTTP Methods: POST
    Response Codes: 200 (OK), 400 (Bad Request), 401 (Unauthorized)

    Returns:
        Response: JSON response with token and user details.
    """
    data = request.get_json()
    if not data or 'email' not in data or 'password' not in data:
        return jsonify({"error": "Email and password are required"}), 400

    email = data['email'].lower()
    try:
        res = validate_email(email)
        email = res.normalized
    except EmailNotValidError:
        return jsonify({"error": "Invalid e-mail."}), 400

    result = login_user(email, data['password'])

    if result['success']:
        return jsonify({
            "token": result['token'],
            "name": result['name'],
            "user_id": result['user_id'],
            "is_admin": result['is_admin']
        }), 200
    else:
        return jsonify({"error": result['error']}), 401

@auth_bp.route("/register", methods=["POST"])
def register():
    """
    Registers a new user and sends a verification email.

    HTTP Methods: POST
    Response Codes: 201 (Created), 400 (Bad Request)

    Returns:
        Response: JSON response with success message or error.
    """
    data = request.get_json(silent=True)
    required_fields = ['first_name', 'last_name', 'email', 'date_of_birth', 'password']
    if not data:
        return jsonify({"error": "Invalid request format"}), 400
    for field in required_fields:
        if field not in data:
            return jsonify({"error": f"Missing field: {field}"}), 400

    try:
        parsed_dob = date.fromisoformat(data['date_of_birth'])
    except ValueError:
        return jsonify({"error": "Invalid date of birth!"}), 400

    email = data['email'].lower()
    try:
        res = validate_email(email)
        email = res.normalized
    except EmailNotValidError:
        return jsonify({"error": "Invalid e-mail."}), 400

    gender_input = data.get('gender', Gender.prefer_not_to_say.value)
    if not isinstance(gender_input, str):
        return jsonify({"error": "Gender must be a string"}), 400
    if gender_input not in _ALLOWED_GENDERS:
        return jsonify({"error": "Invalid gender value"}), 400

    normalized_phone = normalize_optional_phone_number(data.get('phone_number', ''))
    if not normalized_phone['success']:
        return jsonify({"error": normalized_phone['error']}), 400

    today = date.today()
    latest_accepting_date = date(today.year - 6, today.month, today.day)

    if parsed_dob > latest_accepting_date:
        return jsonify(
            {"error": "Invalid date of birth. You have to be at least 6 years old to have an account!"}), 400

    result = register_user(
        last_name=data['last_name'],
        first_name=data['first_name'],
        password=data['password'],
        bio=data.get('bio', ''),
        is_admin=data.get('is_admin', False),
        date_of_birth=parsed_dob,
        email=email,
        gender=Gender(gender_input),
        phone_number=normalized_phone['phone_number'],
    )

    if result['success']:
        return jsonify({"message": "User registered successfully. Please check your email to verify your account."}), 201
    else:
        return jsonify({"error": result['error']}), 400

@auth_bp.route("/forgot-password", methods=["POST"])
def forgot_password():
    """
    Sends a password reset link to the specified email address.

    HTTP Methods: POST
    Response Codes: 200 (OK), 400 (Bad Request)

    Returns:
        Response: JSON response with success message.
    """
    data = request.get_json()
    if not data or 'email' not in data:
        return jsonify({"error": "Email is required"}), 400

    request_password_reset(data['email'])

    return jsonify({
        "message": "If this email address is known to us, you will receive a reset link within a few minutes."
    }), 200

@auth_bp.route("/reset-password", methods=["POST"])
def reset_password():
    """
    Resets the user's password using a token.

    HTTP Methods: POST
    Response Codes: 200 (OK), 400 (Bad Request)

    Returns:
        Response: JSON response with success message or error.
    """
    data = request.get_json()
    if not data or 'token' not in data or 'new_password' not in data:
        return jsonify({"error": "Token and new password are required"}), 400

    if len(data['new_password']) < 8:
        return jsonify({"error": "Password must be at least 8 characters long"}), 400

    result = reset_password_with_token(data['token'], data['new_password'])

    if result['success']:
        return jsonify({"message": "Password changed successfully! You can now log in."}), 200
    else:
        return jsonify({"error": result['error']}), 400
