from flask import Blueprint, jsonify, request, g
from sqlalchemy import or_
from datetime import date
from db import Club, Match, Member, Score, Team, TeamMember, db, Gender, User, UserReminderSettings, MatchReminder
from auth import token_required, change_user_email, change_user_name, change_user_birthday, normalize_optional_phone_number
from email_validator import validate_email, EmailNotValidError
from utils import get_member_for_user

profile_bp = Blueprint('profile', __name__)
_ALLOWED_GENDERS = {gender.value for gender in Gender}
_REMINDER_DAYS = {1, 2, 3}
_REMINDER_HOURS = {7, 8, 9}
_REMINDER_CHANNELS = {"site", "email", "both"}


def _get_or_create_reminder_settings(user_id: int) -> UserReminderSettings:
    """
    Gets the reminder settings for a user, or creates them with defaults if they don't exist.

    Args:
        user_id (int): The ID of the user.

    Returns:
        UserReminderSettings: The user's reminder settings.
    """
    settings = db.session.get(UserReminderSettings, user_id)
    if settings:
        return settings
    settings = UserReminderSettings(
        user_id=user_id,
        enabled=True,
        days_before=1,
        remind_hour=7,
        channel="site",
    )
    db.session.add(settings)
    db.session.commit()
    return settings


def _serialize_reminder_settings(settings: UserReminderSettings) -> dict:
    """
    Serializes a UserReminderSettings object to a dictionary.

    Args:
        settings (UserReminderSettings): The settings object.

    Returns:
        dict: A dictionary representation of the settings.
    """
    return {
        "enabled": settings.enabled,
        "days_before": settings.days_before,
        "remind_hour": settings.remind_hour,
        "channel": settings.channel,
    }

@profile_bp.route("", methods=["GET"])
@token_required
def get_profile():
    """
    Fetches the profile details for the current user.

    HTTP Methods: GET
    Response Codes: 200 (OK), 404 (Not Found)

    Returns:
        Response: JSON response with user profile data and reminder settings.
    """
    user_id = g.current_user['sub']
    user = db.session.get(User, int(user_id))
    if not user:
        return jsonify({"error": "User not found"}), 404
    reminder_settings = _get_or_create_reminder_settings(int(user_id))
    return jsonify({
        "id": user.id,
        "first_name": user.first_name,
        "last_name": user.last_name,
        "email": user.email,
        "bio": user.bio or "",
        "photo_url": user.photo_url or "",
        "date_of_birth": user.date_of_birth.isoformat(),
        "gender": user.gender.value if user.gender else Gender.prefer_not_to_say.value,
        "phone_number": user.phone_number or "",
        "reminder_settings": _serialize_reminder_settings(reminder_settings),
    }), 200


@profile_bp.get("/reminder-settings")
@token_required
def get_reminder_settings():
    """
    Fetches the reminder settings for the current user.

    HTTP Methods: GET
    Response Codes: 200 (OK)

    Returns:
        Response: JSON response with reminder settings.
    """
    user_id = int(g.current_user["sub"])
    settings = _get_or_create_reminder_settings(user_id)
    return jsonify({"reminder_settings": _serialize_reminder_settings(settings)}), 200


@profile_bp.put("/reminder-settings")
@token_required
def update_reminder_settings():
    """
    Updates the reminder settings for the current user.

    HTTP Methods: PUT
    Response Codes: 200 (OK), 400 (Bad Request)

    Returns:
        Response: JSON response with updated reminder settings.
    """
    user_id = int(g.current_user["sub"])
    data = request.get_json() or {}
    settings = _get_or_create_reminder_settings(user_id)
    changed = False

    if "enabled" in data:
        if not isinstance(data["enabled"], bool):
            return jsonify({"error": "enabled must be a boolean"}), 400
        if settings.enabled != data["enabled"]:
            settings.enabled = data["enabled"]
            changed = True

    if "days_before" in data:
        if not isinstance(data["days_before"], int) or data["days_before"] not in _REMINDER_DAYS:
            return jsonify({"error": "days_before must be 1, 2, or 3"}), 400
        if settings.days_before != data["days_before"]:
            settings.days_before = data["days_before"]
            changed = True

    if "remind_hour" in data:
        if not isinstance(data["remind_hour"], int) or data["remind_hour"] not in _REMINDER_HOURS:
            return jsonify({"error": "remind_hour must be 7, 8, or 9"}), 400
        if settings.remind_hour != data["remind_hour"]:
            settings.remind_hour = data["remind_hour"]
            changed = True

    if "channel" in data:
        if not isinstance(data["channel"], str) or data["channel"] not in _REMINDER_CHANNELS:
            return jsonify({"error": "channel must be site, email, or both"}), 400
        if settings.channel != data["channel"]:
            settings.channel = data["channel"]
            changed = True

    if changed:
        db.session.query(MatchReminder).filter_by(user_id=user_id, sent=False).delete()
        db.session.commit()

    return jsonify({"reminder_settings": _serialize_reminder_settings(settings)}), 200

@profile_bp.route("", methods=["PUT"])
@token_required
def update_profile():
    """
    Updates the profile information for the current user.

    HTTP Methods: PUT
    Response Codes: 200 (OK), 400 (Bad Request), 404 (Not Found), 500 (Internal Server Error)

    Returns:
        Response: JSON response with success message or error.
    """
    user_id = g.current_user['sub']
    user = db.session.get(User, int(user_id))
    if not user:
        return jsonify({"error": "User not found"}), 404
    data = request.get_json()
    if not data:
        return jsonify({"error": "Invalid JSON"}), 400
    if 'bio' in data:
        user.bio = data['bio']
    if 'photo_url' in data:
        user.photo_url = data['photo_url']
    if 'gender' in data:
        gender = data['gender']
        if not isinstance(gender, str):
            return jsonify({"error": "Gender must be a string"}), 400
        if gender not in _ALLOWED_GENDERS:
            return jsonify({"error": "Invalid gender value"}), 400
        user.gender = Gender(gender)
    if 'phone_number' in data:
        normalized_phone = normalize_optional_phone_number(data['phone_number'])
        if not normalized_phone['success']:
            return jsonify({"error": normalized_phone['error']}), 400
        user.phone_number = normalized_phone['phone_number']
    try:
        db.session.commit()
        return jsonify({"message": "Profile updated successfully"}), 200
    except Exception as e:
        db.session.rollback()
        return jsonify({"error": str(e)}), 500

@profile_bp.get("/club-status")
@token_required
def club_status():
    """
    Fetches the current club and administrative status for the current user.

    HTTP Methods: GET
    Response Codes: 200 (OK)

    Returns:
        Response: JSON response with club status details.
    """
    user_id = int(g.current_user['sub'])
    member = get_member_for_user(user_id)

    if member and member.club_id:
        club = db.session.get(Club, member.club_id)
        return jsonify({
            "is_club_admin": member.is_admin,
            "club_id": member.club_id,
            "club_name": club.name if club else None,
        }), 200

    return jsonify({"is_club_admin": False, "club_id": None, "club_name": None}), 200

@profile_bp.route("/change-email", methods=["PUT"])
@token_required
def change_email():
    """
    Changes the email address for the current user.
    Requires password verification and sends a verification email to the new address.

    HTTP Methods: PUT
    Response Codes: 200 (OK), 400 (Bad Request)

    Returns:
        Response: JSON response with success message or error.
    """
    data = request.get_json()
    user_id = g.current_user['sub']
    if not data or 'new_email' not in data or 'password' not in data:
        return jsonify({"error": "new_email and password are required"}), 400

    new_email = data['new_email'].lower()
    try:
        res = validate_email(new_email)
        new_email = res.normalized
    except EmailNotValidError:
        return jsonify({"error": "New email is invalid!"}), 400

    result = change_user_email(user_id, new_email, data['password'])
    if result['success']:
        return jsonify({"message": result['message']}), 200
    else:
        return jsonify({"error": result['error']}), 400

@profile_bp.route("/change-name", methods=["PUT"])
@token_required
def change_name():
    """
    Changes the name of the current user. Requires password verification.

    HTTP Methods: PUT
    Response Codes: 200 (OK), 400 (Bad Request)

    Returns:
        Response: JSON response with success message or error.
    """
    user_id = g.current_user['sub']
    data = request.get_json()
    if not data or 'new_first_name' not in data or 'new_last_name' not in data or 'password' not in data:
        return jsonify({"error": "new_first_name, new_last_name, and password are required"}), 400

    result = change_user_name(user_id, data['new_first_name'], data['new_last_name'], data['password'])
    if result['success']:
        return jsonify({"message": result['message']}), 200
    else:
        return jsonify({"error": result['error']}), 400

@profile_bp.route("/change-birthday", methods=["PUT"])
@token_required
def change_birthday():
    """
    Changes the date of birth for the current user.
    Requires password verification and the user must be at least 6 years old.

    HTTP Methods: PUT
    Response Codes: 200 (OK), 400 (Bad Request)

    Returns:
        Response: JSON response with success message or error.
    """
    user_id = g.current_user['sub']
    data = request.get_json()

    if not data or 'new_birthday' not in data or 'password' not in data:
        return jsonify({"error": "new_birthday and password are required"}), 400

    # Convert string to date object, same as register_user
    try:
        new_birthday_date = date.fromisoformat(data['new_birthday'])
    except ValueError:
        return jsonify({"error": "Use YYYY-MM-DD"}), 400

    today = date.today()
    latest_accepting_date = date(today.year - 6, today.month, today.day)

    if new_birthday_date > latest_accepting_date:
        return jsonify(
            {"error": "Invalid date of birth. You have to be at least 6 years old to have an account!"}), 400

    result = change_user_birthday(user_id, new_birthday_date, data['password'])

    if result['success']:
        return jsonify({"message": result['message']}), 200
    else:
        return jsonify({"error": result['error']}), 400

@profile_bp.get("/stats")
@token_required
def get_stats():
    """
    Calculates and returns performance statistics for the current user.
    Includes ELO history, win rate, and recent match performance.

    HTTP Methods: GET
    Response Codes: 200 (OK)

    Returns:
        Response: JSON response with aggregated user statistics.
    """
    user_id = int(g.current_user['sub'])

    members = db.session.query(Member).filter_by(user_id=user_id).all()
    if not members:
        return jsonify({
            "current_elo": 0, "wins": 0, "losses": 0,
            "win_rate": 0, "points_per_game": 0, "points_per_set": 0,
            "total_matches": 0, "recent_matches": [], "elo_history": [],
        }), 200

    current_elo = max((m.elo or 0) for m in members)
    member_ids  = [m.id for m in members]

    team_member_rows = db.session.query(TeamMember).filter(
        TeamMember.member_id.in_(member_ids)
    ).all()
    team_ids = [tm.team_id for tm in team_member_rows]

    if not team_ids:
        return jsonify({
            "current_elo": current_elo, "wins": 0, "losses": 0,
            "win_rate": 0, "points_per_game": 0, "points_per_set": 0,
            "total_matches": 0, "recent_matches": [], "elo_history": [],
        }), 200

    all_matches = (
        db.session.query(Match)
        .filter(
            or_(
                Match.home_team_id.in_(team_ids),
                Match.away_team_id.in_(team_ids),
            )
        )
        .order_by(Match.date.asc(), Match.id.asc())
        .all()
    )

    # A match is considered completed when it has at least one Score row.
    # The Match model has no 'status' column, so we rely on scores instead.
    matches = [
        m for m in all_matches
        if not m.cancelled
        and db.session.query(Score).filter_by(match_id=m.id).first() is not None
    ]

    match_data = []
    for m in matches:
        scores = (
            db.session.query(Score)
            .filter_by(match_id=m.id)
            .order_by(Score.set.asc())
            .all()
        )
        if not scores:
            continue

        is_home   = m.home_team_id in team_ids
        home_total = sum(s.home_score for s in scores)
        away_total = sum(s.away_score for s in scores)

        my_points  = home_total if is_home else away_total
        opp_points = away_total if is_home else home_total
        won        = my_points > opp_points

        my_sets = sum(
            1 for s in scores
            if (is_home     and s.home_score > s.away_score)
            or (not is_home and s.away_score > s.home_score)
        )
        total_sets = len(scores)

        opp_team_id = m.away_team_id if is_home else m.home_team_id
        opp_team    = db.session.get(Team, opp_team_id)
        opp_name    = opp_team.name if opp_team else "Unknown"

        match_data.append({
            "match_id":   m.id,
            "date":       m.date.isoformat(),
            "won":        won,
            "my_points":  my_points,
            "opp_points": opp_points,
            "my_sets":    my_sets,
            "total_sets": total_sets,
            "opponent":   opp_name,
            "score_str":  f"{my_points}–{opp_points}",
        })

    # ── Reconstruct ELO history from current ELO ± 25 per match ──────────────
    starting_elo = current_elo
    for m in reversed(match_data):
        starting_elo -= (25 if m["won"] else -25)

    elo = starting_elo
    elo_history = [elo]
    for m in match_data:
        elo += 25 if m["won"] else -25
        elo_history.append(elo)

    # ── Aggregate stats ───────────────────────────────────────────────────────
    total_matches = len(match_data)
    wins          = sum(1 for m in match_data if m["won"])
    losses        = total_matches - wins
    win_rate      = round(wins / total_matches * 100, 1) if total_matches else 0

    total_points  = sum(m["my_points"]  for m in match_data)
    total_sets_   = sum(m["total_sets"] for m in match_data)
    ppg = round(total_points / total_matches, 1) if total_matches    else 0
    pps = round(total_points / total_sets_,   1) if total_sets_ else 0

    # ── Last 50 with aligned ELO snapshots ───────────────────────────────────
    last_50   = match_data[-50:]
    elo_slice = elo_history[-(len(last_50) + 1):]

    recent = [
        {**m, "elo_before": elo_slice[i], "elo_after": elo_slice[i + 1]}
        for i, m in enumerate(last_50)
    ]

    return jsonify({
        "current_elo":     current_elo,
        "wins":            wins,
        "losses":          losses,
        "win_rate":        win_rate,
        "points_per_game": ppg,
        "points_per_set":  pps,
        "total_matches":   total_matches,
        "recent_matches":  recent,
        "elo_history":     elo_slice,
    }), 200
