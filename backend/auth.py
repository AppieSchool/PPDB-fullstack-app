import functools
import secrets
from datetime import datetime, timezone, timedelta

import jwt
from flask import request, jsonify, g
from flask_mail import Mail, Message
from phonenumbers import NumberParseException, PhoneNumberFormat, format_number, is_valid_number, parse
from werkzeug.security import generate_password_hash, check_password_hash

from config import config_data as config
from db import PasswordResetToken, User, EmailVerificationToken, db

# Mail instance — initialized via mail.init_app(app) in app.py
mail = Mail()

def normalize_optional_phone_number(phone_number_input):
    if phone_number_input is None:
        return {'success': True, 'phone_number': ''}
    if not isinstance(phone_number_input, str):
        return {'success': False, 'error': 'Phone number must be a string'}

    phone_number = phone_number_input.strip()
    if phone_number == '':
        return {'success': True, 'phone_number': ''}

    try:
        parsed = parse(phone_number, None)
    except NumberParseException:
        return {'success': False, 'error': 'Invalid phone number format'}

    if not is_valid_number(parsed):
        return {'success': False, 'error': 'Invalid phone number'}

    return {
        'success': True,
        'phone_number': format_number(parsed, PhoneNumberFormat.E164)
    }


# ---------------------------------------------------------------------------
# Email Verification
# ---------------------------------------------------------------------------

def send_verification_email(user, new_email=None):
    token = secrets.token_urlsafe(32)
    expires_at = datetime.now(timezone.utc) + timedelta(hours=24)

    verification_token = EmailVerificationToken(
        user_id=user.id,
        token=token,
        new_email=new_email,
        expires_at=expires_at
    )
    db.session.add(verification_token)
    db.session.commit()

    target_email = new_email if new_email else user.email
    verify_url = f"{config['frontend_url']}verify-email?token={token}"

    msg = Message(
        "Verifieer je e-mailadres / Verify your email address",
        sender=config['mail_sender'],
        recipients=[target_email]
    )
    msg.body = f"""Beste {user.first_name},

Bedankt voor het registreren! Klik op de onderstaande link om je e-mailadres te verifiëren:

{verify_url}

Deze link is 24 uur geldig.

Heb je dit niet zelf aangevraagd? Dan kun je deze e-mail veilig negeren.

---------------------------------------------------------------------------

Dear {user.first_name},

Thank you for registering! Please click on the link below to verify your email address:

{verify_url}

This link is valid for 24 hours.

If you did not request this, you can safely ignore this email.
"""
    mail.send(msg)

def verify_email_token(token):
    verification_token = EmailVerificationToken.query.filter_by(token=token, used=False).first()

    if not verification_token:
        return {"success": False, "error": "Invalid or already used token"}

    if verification_token.expires_at.replace(tzinfo=timezone.utc) < datetime.now(timezone.utc):
        return {"success": False, "error": "Token has expired"}

    user = db.session.get(User, verification_token.user_id)
    if not user:
        return {"success": False, "error": "User not found"}

    if verification_token.new_email:
        # Check if email is already in use by another user
        if User.query.filter_by(email=verification_token.new_email).first():
            return {"success": False, "error": "Email already in use"}
        user.email = verification_token.new_email

    user.is_verified = True
    verification_token.used = True

    try:
        db.session.commit()
        return {"success": True, "message": "Email verified successfully"}
    except Exception as e:
        db.session.rollback()
        return {"success": False, "error": str(e)}

# ---------------------------------------------------------------------------
# Registration
# ---------------------------------------------------------------------------

def register_user(last_name, first_name, password, bio, is_admin, date_of_birth, email, gender, phone_number):
    # email should have been validated in app.py register()
    password_hash = generate_password_hash(password)

    if User.query.filter_by(email=email).first():
        return {'success': False, 'error': 'Email already registered'}

    new_user = User(
        first_name=first_name,
        last_name=last_name,
        email=email,
        date_of_birth=date_of_birth,
        bio=bio,
        is_admin=is_admin,
        created_at=datetime.now(),
        password=password_hash,
        gender=gender,
        phone_number=phone_number,
    )

    try:
        db.session.add(new_user)
        db.session.commit()
        send_verification_email(new_user)
        return {'success': True, 'user_id': new_user.id}
    except Exception as e:
        db.session.rollback()
        return {'success': False, 'error': str(e)}


# ---------------------------------------------------------------------------
# Login
# ---------------------------------------------------------------------------

def _generate_token(user_id: int, email: str, first_name: str, is_admin: bool) -> str:
    """Create a signed JWT for the given user."""
    payload = {
        # JWT spec expects the subject ('sub') to be a string
        'sub': str(user_id),
        'email': email,
        'first_name': first_name,
        'is_admin': is_admin,
        'iat': datetime.now(timezone.utc),
        'exp': datetime.now(timezone.utc) + timedelta(hours=config['jwt_expiry_hours']),
    }
    return jwt.encode(payload, config['jwt_secret'], algorithm=config['jwt_algorithm'])


def login_user(email: str, password: str) -> dict:
    # email should have been validated in app.py in login()
    user = User.query.filter_by(email=email).first()

    # We use user.password because it is defined as such in your db.py model
    if user is None or not check_password_hash(user.password, password):
        return {'success': False, 'error': 'Invalid email or password'}

    if not user.is_verified:
        return {'success': False, 'error': 'Email not verified. Please check your inbox.'}

    token = _generate_token(user.id, user.email, user.first_name, user.is_admin)
    return {
        'success': True,
        'token': token,
        'name': f"{user.first_name} {user.last_name}",
        'user_id': user.id,
        'is_admin': user.is_admin
    }


# ---------------------------------------------------------------------------
# JWT middleware decorator
# ---------------------------------------------------------------------------

def token_required(f):
    """Decorator that validates the Authorization Bearer token.
    On success, ``g.current_user`` is set to the decoded JWT payload.
    """
    @functools.wraps(f)
    def decorated(*args, **kwargs):
        auth_header = request.headers.get('Authorization', '')
        if not auth_header.startswith('Bearer '):
            return jsonify({'error': 'Missing or invalid token'}), 401
        token = auth_header.split(' ', 1)[1]
        try:
            payload = jwt.decode(token, config['jwt_secret'], algorithms=[config['jwt_algorithm']])
            g.current_user = payload
        except jwt.ExpiredSignatureError:
            return jsonify({'error': 'Token has expired'}), 401
        except jwt.InvalidTokenError:
            return jsonify({'error': 'Invalid token'}), 401
        return f(*args, **kwargs)
    return decorated

def admin_required(f):
    """
    Decorator that checks if the current user is an admin.
    Must be used after @token_required to ensure g.current_user is set.
    """
    @functools.wraps(f)
    def decorated(*args, **kwargs):
        current_user = getattr(g, 'current_user', None)
        if not current_user or not current_user.get('is_admin', False):
            return jsonify({'error': 'Admin privileges required'}), 403
        return f(*args, **kwargs)
    return decorated

# ---------------------------------------------------------------------------
# Forgot password — step 1: request & send email
# ---------------------------------------------------------------------------

def request_password_reset(email: str) -> dict:
    """
    Initiates the password reset process by sending a bilingual reset email.

    Args:
        email (str): The user's email address.

    Returns:
        dict: A dictionary with 'success': True (always, for security).
    """
    user = User.query.filter_by(email=email).first()

    if user is None:
        return {'success': True}

    token = secrets.token_urlsafe(32)
    expires_at = datetime.now(timezone.utc) + timedelta(minutes=5)

    # Remove any old tokens
    PasswordResetToken.query.filter_by(user_id=user.id).delete()

    new_token = PasswordResetToken(
        user_id=user.id,
        token=token,
        expires_at=expires_at,
        created_at=datetime.now(timezone.utc)
    )

    db.session.add(new_token)
    db.session.commit()

    reset_url = f"{config['frontend_url']}reset-password?token={token}&view=reset-password"

    msg = Message(
        subject="Reset password — MatchUp",
        sender=config['mail_sender'],
        recipients=[email]
    )
    msg.body = f"""Hallo {user.first_name},

Je hebt een wachtwoordreset aangevraagd voor je MatchUp-account.

Klik op de onderstaande link om je wachtwoord in te stellen.
Deze link is 5 minuten geldig en kan maar één keer gebruikt worden.

{reset_url}

Heb je dit niet zelf aangevraagd? Dan kun je deze e-mail veilig negeren.
Je wachtwoord blijft ongewijzigd.

---

Hello {user.first_name},

You requested a password reset for your MatchUp account.

Click the link below to set your password.
This link is valid for 5 minutes and can only be used once.

{reset_url}

If you didn't request this, you can safely ignore this email.
Your password will remain unchanged.

— The MatchUp Team
"""
    mail.send(msg)
    return {'success': True}


# ---------------------------------------------------------------------------
# Forgot password — step 2: set new password
# ---------------------------------------------------------------------------

def reset_password_with_token(token: str, new_password: str) -> dict:
    """
    Resets the user's password using a valid reset token.

    Args:
        token (str): The password reset token.
        new_password (str): The new plain-text password.

    Returns:
        dict: A dictionary with 'success' (bool) and either None or 'error'.
    """
    reset_token = PasswordResetToken.query.filter_by(token=token).first()

    if reset_token is None:
        return {'success': False, 'error': 'Invalid or expired reset link.'}

    if reset_token.used:
        return {'success': False, 'error': 'This reset link has already been used.'}

    # 1. Combine the date/time from DB with UTC awareness
    # Note: We use .combine if it's still coming back as a date,
    # but with db.DateTime, it will be a datetime object.
    expires_at = reset_token.expires_at

    # Ensure it is a datetime object and add UTC info if missing
    if isinstance(expires_at, datetime):
        if expires_at.tzinfo is None:
            expires_at = expires_at.replace(tzinfo=timezone.utc)
    else:
        # Fallback if DB is still returning a date object
        expires_at = datetime.combine(expires_at, datetime.min.time()).replace(tzinfo=timezone.utc)

    # 2. Compare
    if datetime.now(timezone.utc) > expires_at:
        return {'success': False, 'error': 'This reset link has expired.'}

    # 3. Update password
    user = db.session.get(User, reset_token.user_id)
    if user:
        user.password = generate_password_hash(new_password)
        reset_token.used = True
        db.session.commit()
        return {'success': True}

    return {'success': False, 'error': 'User not found.'}

def change_user_email(user_id, new_email, password):
    """
    Initiates an email change for a user by sending a verification email to the new address.

    Args:
        user_id (int): The ID of the user.
        new_email (str): The new email address.
        password (str): The current password for verification.

    Returns:
        dict: A dictionary with 'success' (bool) and either 'message' or 'error'.
    """
    user = db.session.get(User, user_id)
    if not user:
        return {"success": False, "error": "User not found"}

    # Password check as in login_user
    if not check_password_hash(user.password, password):
        return {"success": False, "error": "Incorrect password"}

    if user.email == new_email:
        return {"success": False, "error": "New email is the same as current email"}

    # Check if the new email address already exists
    if db.session.query(User).filter(User.email == new_email).first():
        return {"success": False, "error": "Email already in use"}

    try:
        send_verification_email(user, new_email=new_email)
        return {"success": True, "message": "Verification email sent to new address"}
    except Exception as e:
        return {"success": False, "error": str(e)}

def change_user_name(user_id, new_first_name, new_last_name, password):
    """
    Updates the user's name.

    Args:
        user_id (int): The ID of the user.
        new_first_name (str): The new first name.
        new_last_name (str): The new last name.
        password (str): The current password for verification.

    Returns:
        dict: A dictionary with 'success' (bool) and either 'message' or 'error'.
    """
    user = db.session.get(User, user_id)
    if not user:
        return {"success": False, "error": "User not found"}

    # check password like with email
    if not check_password_hash(user.password, password):
        return {"success": False, "error": "Incorrect password"}

    # Check if the name is the same
    if (user.first_name.lower() == new_first_name.lower() and
        user.last_name.lower() == new_last_name.lower()):
        return {"success": False, "error": "New name is the same as current"}

    # Update the name
    user.first_name = new_first_name
    user.last_name = new_last_name
    try:
        db.session.commit()
        return {"success": True, "message": "Name updated successfully"}
    except Exception as e:
        db.session.rollback()
        return {"success": False, "error": str(e)}
def change_user_birthday(user_id, new_birthday, password):
    """
    Updates the user's date of birth.

    Args:
        user_id (int): The ID of the user.
        new_birthday (date): The new date of birth.
        password (str): The current password for verification.

    Returns:
        dict: A dictionary with 'success' (bool) and either 'message' or 'error'.
    """
    user = db.session.get(User, user_id)
    if not user:
        return {"success": False, "error": "User not found"}

    # Check password
    if not check_password_hash(user.password, password):
        return {"success": False, "error": "Incorrect password"}

    # Check if it is the same
    if user.date_of_birth == new_birthday:
        return {"success": False, "error": "New birthday is the same as current"}

    # Update birthday
    user.date_of_birth = new_birthday
    try:
        db.session.commit()
        return {"success": True, "message": "Birthday updated successfully"}
    except Exception as e:
        db.session.rollback()
        return {"success": False, "error": str(e)}
