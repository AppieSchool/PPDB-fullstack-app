from flask import Blueprint, jsonify, g, request
from db import db, Ladder, Team, Sport, TeamMember, User
from auth import token_required
from utils import get_member_for_user, get_team_member_rows, summarize_team_members, check_ladder_restrictions
from datetime import date

ladders_bp = Blueprint('ladders', __name__)

@ladders_bp.get("")
@token_required
def get_ladders():
    """
    Lists all ladders for the current user's club, including team rankings.

    HTTP Methods: GET
    Response Codes: 200 (OK)

    Returns:
        Response: JSON response with a list of ladders and their teams.
    """
    user_id = int(g.current_user['sub'])
    result = []

    member = get_member_for_user(user_id)
    if not member or not member.club_id:
        return jsonify(result), 200

    ladders = db.session.query(Ladder).filter_by(club_id=member.club_id).order_by(Ladder.start_date.desc()).all()

    for ladder in ladders:
        teams = db.session.query(Team).filter_by(ladder_id=ladder.id).all()
        sport = db.session.get(Sport, ladder.sport_id)
        teams_data = []

        for team in teams:
            members = get_team_member_rows(team.id)
            member_names, avg_elo = summarize_team_members(members)

            teams_data.append({
                "id": team.id,
                "name": team.name,
                "elo": avg_elo,
                "members": member_names,
            })

        teams_data.sort(key=lambda x: x["elo"], reverse=True)

        result.append({
            "id": ladder.id,
            "name": ladder.name,
            "start_date": ladder.start_date.isoformat(),
            "end_date": ladder.end_date.isoformat(),
            "team_size": sport.team_size if sport else 1,
            "gender_restriction": ladder.gender_restriction,
            "min_age": ladder.min_age,
            "max_age": ladder.max_age,
            "teams": teams_data,
        })

    return jsonify(result), 200

@ladders_bp.post("/<int:ladder_id>/join")
@token_required
def join_ladder(ladder_id):
    """
    Allows a user to join a solo ladder.
    For team ladders, use the teams API instead.

    HTTP Methods: POST
    Response Codes: 200 (OK), 400 (Bad Request), 403 (Forbidden), 404 (Not Found)

    Args:
        ladder_id (int): The ID of the ladder to join.

    Returns:
        Response: JSON response with success status.
    """
    user_id = int(g.current_user['sub'])

    member = get_member_for_user(user_id)
    if not member or not member.club_id:
        return {"success": False, "error": "not_in_club"}, 400

    ladder = db.session.get(Ladder, ladder_id)
    if not ladder:
        return jsonify({"error": "ladder_not_found"}), 404

    if ladder.club_id != member.club_id:
        return jsonify({"error": "not_in_correct_club"}), 403

    sport = db.session.get(Sport, ladder.sport_id)
    if not sport:
        return jsonify({"error": "sport_not_found"}), 404

    if sport.team_size > 1:
        return jsonify({"error": "team_required", "message": "This ladder requires a team"}), 400

    already = (
        db.session.query(TeamMember)
        .join(Team, Team.id == TeamMember.team_id)
        .filter(TeamMember.member_id == member.id, Team.ladder_id == ladder_id)
        .first()
    )
    if already:
        return jsonify({"error": "already_in_ladder"}), 400

    user = db.session.get(User, user_id)

    # Single source of truth for ladder eligibility – gender + age checks.
    restriction_error = check_ladder_restrictions(user, ladder)
    if restriction_error:
        return jsonify(restriction_error), 403

    solo_team = Team(
        name=f"{user.first_name} {user.last_name}",
        ladder_id=ladder_id,
        created_at=date.today()
    )
    db.session.add(solo_team)
    db.session.flush()

    db.session.add(TeamMember(team_id=solo_team.id, member_id=member.id))
    db.session.commit()

    return jsonify({"success": True, "message": "joined_ladder"}), 200