from flask import jsonify, request, g, Blueprint, current_app
from db import Club, ClubRequest, Ladder, Match, Member, Sport, Team, TeamMember, User, db
from auth import token_required, admin_required
from clubs import _auto_delete_if_no_admin, delete_club
from app import mail
from utils import get_member_for_user, get_team_member_rows, summarize_team_members

admin_bp = Blueprint('admin', __name__)

@admin_bp.route("/users", methods=["GET"])
@token_required
@admin_required
def list_users():
    """
    Lists all registered users in the system.
    Only accessible by global administrators.

    HTTP Methods: GET
    Response Codes: 200 (OK)

    Returns:
        Response: JSON list of user objects.
    """
    current_app.logger.info("Admin user is accessing the user list")
    users = db.session.query(
        User.id,
        User.first_name,
        User.last_name,
        User.email,
        User.date_of_birth,
        User.created_at
    ).all()

    user_list = []
    for user in users:
        user_list.append({
            "id": user.id,
            "first_name": user.first_name,
            "last_name": user.last_name,
            "email": user.email,
            "date_of_birth": user.date_of_birth.isoformat(),
            "created_at": user.created_at.isoformat()
        })
    return jsonify(user_list), 200

@admin_bp.route("/users/<int:user_id>", methods=["DELETE"])
@token_required
@admin_required
def delete_user(user_id):
    """
    Deletes a user from the system.
    Handles cleanup of reported matches and club administrative roles.
    Administrators cannot delete themselves.

    HTTP Methods: DELETE
    Response Codes: 200 (OK), 400 (Bad Request), 404 (Not Found), 500 (Internal Server Error)

    Args:
        user_id (int): The ID of the user to delete.

    Returns:
        Response: JSON response with success message or error.
    """
    user = db.session.get(User, user_id)
    if not user:
        return jsonify({"error": "User not found"}), 404

    current_admin_id = int(g.current_user['sub'])
    if user.id == current_admin_id:
        return jsonify({"error": "You cannot delete yourself"}), 400

    user_name = f"{user.first_name} {user.last_name}"

    try:
        members = Member.query.filter_by(user_id=user_id).all()
        administered_club_ids = [m.club_id for m in members if m.is_admin and m.club_id]

        Match.query.filter_by(reported_by=user_id).update({Match.reported_by: None}, synchronize_session=False)

        db.session.delete(user)
        db.session.flush()

        for club_id in administered_club_ids:
            _auto_delete_if_no_admin(club_id)

        db.session.commit()

        return jsonify({"message": f"User {user_name} deleted successfully"}), 200
    except Exception as e:
        db.session.rollback()
        return jsonify({"error": str(e)}), 500

@admin_bp.route("/users/<int:user_id>/details", methods=["GET"])
@token_required
@admin_required
def get_user_details(user_id):
    """
    Fetches the current club and team IDs for a specific user.

    HTTP Methods: GET
    Response Codes: 200 (OK), 404 (Not Found)

    Args:
        user_id (int): The ID of the user.

    Returns:
        Response: JSON response with club_id and team_id.
    """
    user = db.session.get(User, user_id)
    if not user:
        return jsonify({"error": "User not found"}), 404

    member = get_member_for_user(user_id)

    club_id = None
    team_id = None

    if member:
        club_id = member.club_id
        team_member = db.session.query(TeamMember).filter_by(member_id=member.id).first()
        if team_member:
            team_id = team_member.team_id

    return jsonify({"club_id": club_id, "team_id": team_id}), 200

@admin_bp.route("/clubs", methods=["GET"])
@token_required
@admin_required
def list_all_clubs():
    """
    Fetches all clubs in the system. Used for administrative selection.

    HTTP Methods: GET
    Response Codes: 200 (OK)

    Returns:
        Response: JSON list of club objects.
    """
    clubs = db.session.query(Club).all()
    return jsonify([
        {"id": c.id, "name": c.name, "city": c.city}
        for c in clubs
    ]), 200

@admin_bp.route("/teams", methods=["GET"])
@token_required
@admin_required
def list_all_teams():
    """
    Fetches all teams with their member count. Used for administrative selection.

    HTTP Methods: GET
    Response Codes: 200 (OK)

    Returns:
        Response: JSON list of team objects with member_count.
    """
    teams = db.session.query(
        Team.id,
        Team.name,
        db.func.count(TeamMember.id).label("member_count")
    ).outerjoin(TeamMember, TeamMember.team_id == Team.id).group_by(Team.id).all()

    return jsonify([
        {"id": t.id, "name": t.name, "member_count": t.member_count}
        for t in teams
    ]), 200

@admin_bp.route("/users/<int:user_id>/club", methods=["PUT"])
@token_required
@admin_required
def update_user_club(user_id):
    """
    Updates the club assignment for a user.
    Sending club_id: null removes the user from their club.

    HTTP Methods: PUT
    Response Codes: 200 (OK), 400 (Bad Request), 404 (Not Found), 500 (Internal Server Error)

    Args:
        user_id (int): The ID of the user.

    Returns:
        Response: JSON response with success message or error.
    """
    data = request.get_json()
    if data is None:
        return jsonify({"error": "No data provided"}), 400

    user = db.session.get(User, user_id)
    if not user:
        return jsonify({"error": "User not found"}), 404

    new_club_id = data.get("club_id")

    member = get_member_for_user(user_id)

    if new_club_id is None:
        if member:
            db.session.delete(member)
        try:
            db.session.commit()
            return jsonify({"message": "User removed from club successfully"}), 200
        except Exception as e:
            db.session.rollback()
            return jsonify({"error": str(e)}), 500

    # If new_club_id is provided
    club = db.session.get(Club, new_club_id)
    if not club:
        return jsonify({"error": "Club not found"}), 404

    if member:
        member.club_id = new_club_id
    else:
        from datetime import date
        member = Member(user_id=user_id, club_id=new_club_id, joined_at=date.today())
        db.session.add(member)

    try:
        db.session.commit()
        return jsonify({"message": "Club updated successfully"}), 200
    except Exception as e:
        db.session.rollback()
        return jsonify({"error": str(e)}), 500

@admin_bp.route("/users/<int:user_id>/team", methods=["PUT"])
@token_required
@admin_required
def update_user_team(user_id):
    """
    Updates the team assignment for a user.
    Sending team_id: null removes the user from their current team.
    A team can have a maximum of 2 members.

    HTTP Methods: PUT
    Response Codes: 200 (OK), 400 (Bad Request), 404 (Not Found), 500 (Internal Server Error)

    Args:
        user_id (int): The ID of the user.

    Returns:
        Response: JSON response with success message or error.
    """
    data = request.get_json()
    if data is None:
        return jsonify({"error": "No data provided"}), 400

    user = db.session.get(User, user_id)
    if not user:
        return jsonify({"error": "User not found"}), 404

    new_team_id = data.get("team_id")

    if new_team_id is not None:
        team = db.session.get(Team, new_team_id)
        if not team:
            return jsonify({"error": "Team not found"}), 404

        count = db.session.query(TeamMember).filter_by(team_id=new_team_id).count()
        if count >= 2:
            return jsonify({"error": "This team is already full (max 2 members)"}), 400

    member = get_member_for_user(user_id)
    if not member:
        if new_team_id is None:
            return jsonify({"message": "Team updated successfully"}), 200
        return jsonify({"error": "User does not have a club yet. Assign a club first."}), 400

    db.session.query(TeamMember).filter_by(member_id=member.id).delete()

    if new_team_id is not None:
        db.session.add(TeamMember(team_id=new_team_id, member_id=member.id))

    try:
        db.session.commit()
        return jsonify({"message": "Team updated successfully"}), 200
    except Exception as e:
        db.session.rollback()
        return jsonify({"error": str(e)}), 500

@admin_bp.get("/club-requests/<int:request_id>")
@token_required
@admin_required
def get_club_request_detail(request_id):
    """
    Fetches details of a specific club creation request.

    HTTP Methods: GET
    Response Codes: 200 (OK), 404 (Not Found)

    Args:
        request_id (int): The ID of the club request.

    Returns:
        Response: JSON response with request details and requester info.
    """
    import json as _json
    r = db.session.get(ClubRequest, request_id)
    if not r:
        return jsonify({"error": "not_found"}), 404
    user = db.session.get(User, r.user_id)
    try:
        attachments = _json.loads(r.attachments) if r.attachments else []
    except Exception:
        attachments = []
    return jsonify({
        "success": True,
        "id": r.id,
        "club_name": r.club_name,
        "city": r.city,
        "motivation": r.motivation,
        "status": r.status,
        "created_at": r.created_at.isoformat(),
        "requester_name": f"{user.first_name} {user.last_name}" if user else "?",
        "requester_email": user.email if user else "?",
        "attachments": attachments,
    }), 200

@admin_bp.get("/club-requests")
@token_required
@admin_required
def get_club_requests():
    """
    Lists all club creation requests, ordered by creation date.

    HTTP Methods: GET
    Response Codes: 200 (OK)

    Returns:
        Response: JSON response with a list of club requests.
    """
    import json as _json
    requests_q = db.session.query(ClubRequest).order_by(ClubRequest.created_at.desc()).all()
    result = []
    for r in requests_q:
        user = db.session.get(User, r.user_id)
        try:
            att_count = len(_json.loads(r.attachments)) if r.attachments else 0
        except Exception:
            att_count = 0
        result.append({
            "id": r.id,
            "club_name": r.club_name,
            "city": r.city,
            "motivation": r.motivation,
            "status": r.status,
            "created_at": r.created_at.isoformat(),
            "requester_name": f"{user.first_name} {user.last_name}" if user else "?",
            "requester_email": user.email if user else "?",
            "attachments_count": att_count,
        })
    return jsonify({"success": True, "requests": result}), 200

@admin_bp.post("/club-requests/<int:request_id>/review")
@token_required
@admin_required
def review_club_request(request_id):
    """
    Approves or rejects a club creation request.

    HTTP Methods: POST
    Response Codes: 200 (OK), 400 (Bad Request)

    Args:
        request_id (int): The ID of the club request.

    Returns:
        Response: JSON response with success status or error.
    """
    from clubs import review_club_request as do_review
    data = request.get_json()
    action = data.get("action")
    if action not in ("approve", "reject"):
        return jsonify({"error": "action must be 'approve' or 'reject'"}), 400
    result = do_review(request_id, action, mail)
    if result["success"]:
        return jsonify(result), 200
    return jsonify({"error": result.get("error")}), 400

@admin_bp.delete("/clubs/<int:club_id>")
@token_required
@admin_required
def admin_delete_club(club_id):
    """
    Deletes a club as a site administrator.

    HTTP Methods: DELETE
    Response Codes: 200 (OK), 404 (Not Found), 500 (Internal Server Error)

    Args:
        club_id (int): The ID of the club to delete.

    Returns:
        Response: JSON response with success status or error.
    """
    user_id = int(g.current_user['sub'])
    result = delete_club(club_id, user_id, is_site_admin=True)
    if result["success"]:
        return jsonify(result), 200
    if result.get("error") == "club_not_found":
        return jsonify(result), 404
    return jsonify(result), 500

@admin_bp.get("/users/<int:user_id>/ladder-memberships")
@token_required
@admin_required
def get_user_ladder_memberships(user_id):
    """
    Fetches all ladder memberships (teams) for a specific user.

    HTTP Methods: GET
    Response Codes: 200 (OK)

    Args:
        user_id (int): The ID of the user.

    Returns:
        Response: JSON response with a list of ladder memberships.
    """
    member = get_member_for_user(user_id)
    if not member:
        return jsonify({"success": True, "memberships": []}), 200

    team_members = db.session.query(TeamMember).filter_by(member_id=member.id).all()
    result = []
    for tm in team_members:
        team = db.session.get(Team, tm.team_id)
        if not team: continue
        ladder = db.session.get(Ladder, team.ladder_id)
        if not ladder: continue
        sport = db.session.get(Sport, ladder.sport_id)
        team_size = sport.team_size if sport else 1

        member_rows = get_team_member_rows(team.id)
        member_names, _ = summarize_team_members(member_rows)

        result.append({
            "team_id": team.id,
            "team_name": team.name,
            "ladder_id": ladder.id,
            "ladder_name": ladder.name,
            "team_size": team_size,
            "is_solo": team_size == 1,
            "member_count": len(member_rows),
            "members": member_names,
        })

    return jsonify({"success": True, "memberships": result}), 200

@admin_bp.delete("/users/<int:user_id>/teams/<int:team_id>")
@token_required
@admin_required
def kick_user_from_team(user_id, team_id):
    """
    Removes a user from a team. If the team becomes empty, it is deleted.

    HTTP Methods: DELETE
    Response Codes: 200 (OK), 404 (Not Found)

    Args:
        user_id (int): The ID of the user.
        team_id (int): The ID of the team.

    Returns:
        Response: JSON response with success status.
    """
    member = get_member_for_user(user_id)
    if not member:
        return jsonify({"error": "Member not found"}), 404

    tm = db.session.query(TeamMember).filter_by(member_id=member.id, team_id=team_id).first()
    if not tm:
        return jsonify({"error": "User not in this team"}), 404

    db.session.delete(tm)
    db.session.flush()

    remaining = db.session.query(TeamMember).filter_by(team_id=team_id).count()
    if remaining == 0:
        team = db.session.get(Team, team_id)
        if team:
            db.session.delete(team)

    db.session.commit()
    return jsonify({"success": True}), 200
