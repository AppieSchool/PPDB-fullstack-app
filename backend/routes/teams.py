from flask import Blueprint, jsonify, request, g
from db import db, TeamMember, Team, Ladder, Sport
from auth import token_required
from teams import show_teams, create_team, join_team, leave_team, search_players, invite_player, respond_to_invite
from utils import get_member_for_user, get_team_member_rows, summarize_team_members

teams_bp = Blueprint('teams', __name__)

@teams_bp.get("")
@token_required
def get_teams():
    """
    Lists all teams in the system.

    HTTP Methods: GET
    Response Codes: 200 (OK)

    Returns:
        Response: JSON response with a list of all teams.
    """
    teams_data = show_teams()
    return jsonify(teams_data)

@teams_bp.get("/my-teams")
@token_required
def get_my_teams():
    """
    Lists all teams the current user belongs to.

    HTTP Methods: GET
    Response Codes: 200 (OK)

    Returns:
        Response: JSON response with a list of the user's teams.
    """
    user_id = int(g.current_user["sub"])

    member = get_member_for_user(user_id)
    if not member:
        return jsonify({"success": True, "teams": []}), 200

    team_members = db.session.query(TeamMember).filter_by(member_id=member.id).all()
    if not team_members:
        return jsonify({"success": True, "teams": []}), 200

    result = []
    for tm in team_members:
        team = db.session.get(Team, tm.team_id)
        if not team:
            continue

        ladder = db.session.get(Ladder, team.ladder_id)
        if not ladder:
            continue

        sport = db.session.get(Sport, ladder.sport_id)
        team_size = sport.team_size if sport else 1

        all_members = get_team_member_rows(team.id)
        member_names, avg_elo = summarize_team_members(all_members)

        result.append({
            "team_id": team.id,
            "team_name": team.name,
            "ladder_name": ladder.name,
            "team_size": team_size,
            "is_solo": team_size == 1,
            "member_count": len(all_members),
            "members": member_names,
            "elo": avg_elo,
        })

    return jsonify({"success": True, "teams": result}), 200

@teams_bp.post("")
@token_required
def new_team():
    """
    Creates a new team for a ladder. The creator is automatically added.

    HTTP Methods: POST
    Response Codes: 201 (Created), 400 (Bad Request)

    Returns:
        Response: JSON response with the created team details or error.
    """
    user_id = g.current_user["sub"]
    data = request.get_json()
    if not data or 'team_name' not in data or 'ladder_id' not in data:
        return jsonify({"error": "team_name and ladder_id are required"}), 400

    team_data = create_team(data['team_name'], user_id, data['ladder_id'])

    if team_data["success"]:
        return jsonify(team_data), 201
    else:
        return jsonify(team_data), 400

@teams_bp.post("/<int:team_id>/join")
@token_required
def join_team_(team_id):
    """
    Allows the current user to join an existing team.

    HTTP Methods: POST
    Response Codes: 200 (OK)

    Args:
        team_id (int): The ID of the team to join.

    Returns:
        Response: JSON response with success status or error.
    """
    result = join_team(team_id)
    return jsonify(result)

@teams_bp.post("/<int:team_id>/leave")
@token_required
def leave_team_(team_id):
    """
    Allows the current user to leave a team they belong to.

    HTTP Methods: POST
    Response Codes: 200 (OK)

    Args:
        team_id (int): The ID of the team to leave.

    Returns:
        Response: JSON response with success status or error.
    """
    result = leave_team(team_id)
    return jsonify(result)

@teams_bp.get("/search-players")
@token_required
def search_players_():
    """
    Searches for players to invite to a team.

    HTTP Methods: GET
    Response Codes: 200 (OK), 400 (Bad Request)

    Returns:
        Response: JSON response with a list of players.
    """
    query = request.args.get("q", "").strip()
    team_id = request.args.get("team_id", type=int)
    if not team_id:
        return jsonify({"error": "team_id is required"}), 400
    
    result = search_players(query, team_id)
    return jsonify(result)

@teams_bp.post("/<int:team_id>/invite")
@token_required
def invite_player_(team_id):
    """
    Adds a player to a team.

    HTTP Methods: POST
    Response Codes: 200 (OK), 400 (Bad Request)

    Args:
        team_id (int): The ID of the team.

    Returns:
        Response: JSON response with success status or error.
    """
    data = request.get_json()
    # Frontend sends "user_id"
    player_user_id = data.get("user_id")
    if not player_user_id:
        return jsonify({"error": "user_id is required"}), 400
    
    result = invite_player(team_id, player_user_id)
    return jsonify(result)

@teams_bp.post("/invites/<int:event_id>/respond")
@token_required
def respond_to_invite_(event_id):
    """
    Responds to a team invitation.

    HTTP Methods: POST
    Response Codes: 200 (OK), 400 (Bad Request)

    Args:
        event_id (int): The ID of the TeamEvent (invitation).

    Returns:
        Response: JSON response with success status or error.
    """
    data = request.get_json()
    action = data.get("action")
    if action not in ["accept", "reject"]:
        return jsonify({"error": "invalid action"}), 400
    
    result = respond_to_invite(event_id, action)
    return jsonify(result)
