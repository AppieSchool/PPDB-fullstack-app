from datetime import datetime, timezone

from flask import Blueprint, jsonify, request, g

from auth import token_required
from db import db, FriendlyMatch, FriendlyMatchPlayer, FriendlyMatchSet, Sport, User

friendly_matches_bp = Blueprint("friendly_matches", __name__)


def _json_error(message: str, status_code: int = 400):
    return jsonify({"error": message}), status_code


def _parse_played_at(value):
    """
    Parses a string or datetime into a datetime object for when the match was played.

    Args:
        value (str or datetime): The value to parse.

    Returns:
        datetime or None: The parsed datetime object.
    """
    if isinstance(value, datetime):
        return value
    if not isinstance(value, str) or not value.strip():
        return None

    value = value.strip().replace("Z", "+00:00")
    try:
        return datetime.fromisoformat(value)
    except ValueError:
        return None


def _parse_duration_minutes(value):
    """
    Validates and parses the duration of a match in minutes.
    Must be between 30 and 300 minutes, in 15-minute increments.

    Args:
        value (any): The value to parse.

    Returns:
        int or None: The validated duration in minutes.
    """
    if value is None:
        return 90
    if isinstance(value, bool):
        return None
    try:
        duration = int(value)
    except (TypeError, ValueError):
        return None
    if duration < 30 or duration > 300 or duration % 15 != 0:
        return None
    return duration


def _serialize_player(player: FriendlyMatchPlayer):
    """
    Serializes a FriendlyMatchPlayer object.

    Args:
        player (FriendlyMatchPlayer): The player object.

    Returns:
        dict: A dictionary representation of the player.
    """
    user = db.session.get(User, player.user_id)
    return {
        "id": player.id,
        "user_id": player.user_id,
        "side": player.side,
        "response_status": player.response_status,
        "responded_at": player.responded_at.isoformat() if player.responded_at else None,
        "user": {
            "id": user.id,
            "first_name": user.first_name,
            "last_name": user.last_name,
            "email": user.email,
        } if user else None,
    }


def _serialize_set(match_set: FriendlyMatchSet):
    """
    Serializes a FriendlyMatchSet object.

    Args:
        match_set (FriendlyMatchSet): The set object.

    Returns:
        dict: A dictionary representation of the set.
    """
    return {
        "set": match_set.set,
        "side_a_score": match_set.side_a_score,
        "side_b_score": match_set.side_b_score,
    }


def _serialize_response(player: FriendlyMatchPlayer):
    """
    Serializes a player's response status.

    Args:
        player (FriendlyMatchPlayer): The player object.

    Returns:
        dict: A dictionary representation of the response.
    """
    user = db.session.get(User, player.user_id)
    return {
        "id": player.id,
        "user_id": player.user_id,
        "status": player.response_status,
        "responded_at": player.responded_at.isoformat() if player.responded_at else None,
        "user": {
            "id": user.id,
            "first_name": user.first_name,
            "last_name": user.last_name,
            "email": user.email,
        } if user else None,
    }


def _get_match_player(match_id: int, user_id: int):
    """
    Gets a specific player entry for a friendly match.

    Args:
        match_id (int): The ID of the match.
        user_id (int): The ID of the user.

    Returns:
        FriendlyMatchPlayer: The player object or None.
    """
    return (
        db.session.query(FriendlyMatchPlayer)
        .filter_by(friendly_match_id=match_id, user_id=user_id)
        .first()
    )


def _refresh_match_status_from_responses(match: FriendlyMatch):
    """
    Updates the overall status of a friendly match based on individual player responses.

    Args:
        match (FriendlyMatch): The match object.
    """
    players = (
        db.session.query(FriendlyMatchPlayer)
        .filter_by(friendly_match_id=match.id)
        .all()
    )

    if players and any(player.response_status == "rejected" for player in players):
        match.status = "cancelled"
    elif players and all(player.response_status == "accepted" for player in players):
        match.status = "accepted"
    else:
        match.status = "pending"


def serialize_friendly_match(match: FriendlyMatch):
    """
    Serializes a full FriendlyMatch object with players, sets, and status.

    Args:
        match (FriendlyMatch): The match object.

    Returns:
        dict: A dictionary representation of the friendly match.
    """
    sport = db.session.get(Sport, match.sport_id)

    players = (
        db.session.query(FriendlyMatchPlayer)
        .filter_by(friendly_match_id=match.id)
        .order_by(FriendlyMatchPlayer.side.asc(), FriendlyMatchPlayer.user_id.asc())
        .all()
    )

    sets = (
        db.session.query(FriendlyMatchSet)
        .filter_by(friendly_match_id=match.id)
        .order_by(FriendlyMatchSet.set.asc())
        .all()
    )

    current_user_id = None
    if hasattr(g, "current_user") and g.current_user:
        current_user_id = int(g.current_user["sub"])

    my_response = None
    if current_user_id is not None:
        my_response = next((player for player in players if player.user_id == current_user_id), None)

    return {
        "id": match.id,
        "sport": {
            "id": sport.id,
            "name": sport.name,
            "team_size": sport.team_size,
        } if sport else None,
        "sport_id": match.sport_id,
        "created_by": match.created_by,
        "played_at": match.played_at.isoformat() if match.played_at else None,
        "duration_minutes": match.duration_minutes,
        "status": match.status,
        "rules_text": match.rules_text,
        "notes": match.notes,
        "reported_by": match.reported_by,
        "confirmed_by": match.confirmed_by,
        "created_at": match.created_at.isoformat() if match.created_at else None,
        "players": [_serialize_player(player) for player in players],
        "responses": [_serialize_response(player) for player in players],
        "my_response": _serialize_response(my_response) if my_response else None,
        "sets": [_serialize_set(match_set) for match_set in sets],
    }


def validate_friendly_players(players, sport: Sport):
    """
    Validates the players list for a friendly match creation request.

    Args:
        players (list): The list of players from the request body.
        sport (Sport): The sport object.

    Returns:
        dict: A dictionary with success status and either normalized players or error details.
    """
    if not isinstance(players, list) or not players:
        return {
            "success": False,
            "error": "players_required",
            "message": "players must be a non-empty list",
        }

    counts = {"A": 0, "B": 0}
    seen_user_ids = set()
    normalized_players = []

    for index, player in enumerate(players):
        if not isinstance(player, dict):
            return {
                "success": False,
                "error": "invalid_player_payload",
                "message": f"players[{index}] must be an object",
            }

        user_id = player.get("user_id")
        side = player.get("side")

        if isinstance(user_id, bool) or not isinstance(user_id, int):
            return {
                "success": False,
                "error": "invalid_user_id",
                "message": f"players[{index}].user_id must be an integer",
            }

        side = side.upper().strip() if isinstance(side, str) else None
        if side not in ("A", "B"):
            return {
                "success": False,
                "error": "invalid_side",
                "message": f"players[{index}].side must be A or B",
            }

        if user_id in seen_user_ids:
            return {
                "success": False,
                "error": "duplicate_user",
                "message": "the same user cannot appear twice in the same friendly match",
            }

        user = db.session.get(User, user_id)
        if not user:
            return {
                "success": False,
                "error": "user_not_found",
                "message": f"user_id {user_id} does not exist",
            }

        seen_user_ids.add(user_id)
        counts[side] += 1
        normalized_players.append({
            "user_id": user_id,
            "side": side,
        })

    if counts["A"] < 1:
        return {
            "success": False,
            "error": "side_a_required",
            "message": "At least one player is required on side A.",
        }

    if counts["B"] < 1:
        return {
            "success": False,
            "error": "opponent_required",
            "message": "At least one opponent is required on side B.",
        }

    if counts["A"] > 2:
        return {
            "success": False,
            "error": "side_a_too_large",
            "message": "Side A can have at most 2 players.",
        }

    if counts["B"] > 2:
        return {
            "success": False,
            "error": "side_b_too_large",
            "message": "Side B can have at most 2 players.",
        }

    return {
        "success": True,
        "players": normalized_players,
    }


def _validate_sets_payload(sets_payload):
    """
    Validates the sets/scores payload for a friendly match.

    Args:
        sets_payload (list): The list of sets from the request body.

    Returns:
        dict: A dictionary with success status and either normalized sets or error details.
    """
    if not isinstance(sets_payload, list) or not sets_payload:
        return {
            "success": False,
            "error": "sets_required",
            "message": "sets must be a non-empty list",
        }

    seen_sets = set()
    normalized_sets = []

    for index, set_payload in enumerate(sets_payload):
        if not isinstance(set_payload, dict):
            return {
                "success": False,
                "error": "invalid_set_payload",
                "message": f"sets[{index}] must be an object",
            }

        set_number = set_payload.get("set")
        side_a_score = set_payload.get("side_a_score")
        side_b_score = set_payload.get("side_b_score")

        if isinstance(set_number, bool) or not isinstance(set_number, int) or set_number < 1:
            return {
                "success": False,
                "error": "invalid_set_number",
                "message": f"sets[{index}].set must be a positive integer",
            }

        if set_number in seen_sets:
            return {
                "success": False,
                "error": "duplicate_set_number",
                "message": "Each set number may only appear once",
            }

        if isinstance(side_a_score, bool) or not isinstance(side_a_score, int) or side_a_score < 0:
            return {
                "success": False,
                "error": "invalid_side_a_score",
                "message": f"sets[{index}].side_a_score must be a non-negative integer",
            }

        if isinstance(side_b_score, bool) or not isinstance(side_b_score, int) or side_b_score < 0:
            return {
                "success": False,
                "error": "invalid_side_b_score",
                "message": f"sets[{index}].side_b_score must be a non-negative integer",
            }

        seen_sets.add(set_number)
        normalized_sets.append({
            "set": set_number,
            "side_a_score": side_a_score,
            "side_b_score": side_b_score,
        })

    return {
        "success": True,
        "sets": normalized_sets,
    }


def _user_can_access_match(match: FriendlyMatch, user_id: int) -> bool:
    """
    Checks if a user has permission to view or interact with a friendly match.

    Args:
        match (FriendlyMatch): The match object.
        user_id (int): The user ID.

    Returns:
        bool: True if access is allowed.
    """
    if bool(g.current_user.get("is_admin", False)):
        return True

    player = (
        db.session.query(FriendlyMatchPlayer)
        .filter_by(friendly_match_id=match.id, user_id=user_id)
        .first()
    )
    return player is not None


@friendly_matches_bp.get("/friendly-matches/sports")
@token_required
def get_friendly_match_sports():
    """
    Returns the list of sports available for friendly matches (team size 1 or 2).

    HTTP Methods: GET
    Response Codes: 200 (OK)

    Returns:
        Response: JSON response with a list of sports.
    """
    sports = (
        db.session.query(Sport)
        .order_by(Sport.team_size.asc(), Sport.name.asc(), Sport.id.asc())
        .all()
    )

    return jsonify({
        "success": True,
        "sports": [
            {
                "id": sport.id,
                "name": sport.name,
                "team_size": sport.team_size,
            }
            for sport in sports
            if sport.team_size in (1, 2)
        ],
    }), 200


@friendly_matches_bp.get("/friendly-matches/candidates")
@token_required
def get_friendly_match_candidates():
    """
    Returns all potential invitees for a friendly match (all users except the current user).

    HTTP Methods: GET
    Response Codes: 200 (OK)

    Returns:
        Response: JSON response with a list of candidates.
    """
    current_user_id = int(g.current_user["sub"])

    users = (
        db.session.query(User)
        .filter(User.id != current_user_id)
        .order_by(User.first_name.asc(), User.last_name.asc(), User.email.asc())
        .all()
    )

    return jsonify({
        "success": True,
        "candidates": [
            {
                "id": user.id,
                "first_name": user.first_name,
                "last_name": user.last_name,
                "email": user.email,
            }
            for user in users
        ],
    }), 200


@friendly_matches_bp.post("/friendly-matches")
@token_required
def create_friendly_match():
    """
    Creates a new friendly match and sends invites to the specified players.

    HTTP Methods: POST
    Response Codes: 201 (Created), 400 (Bad Request), 404 (Not Found), 500 (Internal Server Error)

    Returns:
        Response: JSON response with the created match details.
    """
    data = request.get_json(silent=True) or {}
    current_user_id = int(g.current_user["sub"])

    sport_id = data.get("sport_id")
    played_at_raw = data.get("played_at")
    duration_minutes = _parse_duration_minutes(data.get("duration_minutes"))
    players = data.get("players")
    rules_text = (data.get("rules_text") or "").strip() or None
    notes = (data.get("notes") or "").strip() or None

    if isinstance(sport_id, bool) or not isinstance(sport_id, int):
        return _json_error("sport_id is required and must be an integer", 400)

    sport = db.session.get(Sport, sport_id)
    if not sport:
        return _json_error("sport_not_found", 404)

    played_at = _parse_played_at(played_at_raw)
    if not played_at:
        return _json_error("played_at is required and must be a valid ISO datetime", 400)

    if duration_minutes is None:
        return jsonify({
            "error": "invalid_duration_minutes",
            "message": "duration_minutes must be between 30 and 300 minutes in 15-minute steps",
        }), 400

    current_time = datetime.now(played_at.tzinfo) if played_at.tzinfo else datetime.now()
    if played_at <= current_time:
        return jsonify({
            "error": "played_at_must_be_future",
            "message": "played_at must be in the future",
        }), 400

    validation = validate_friendly_players(players, sport)
    if not validation["success"]:
        return jsonify(validation), 400

    if current_user_id not in {player["user_id"] for player in validation["players"]}:
        return jsonify({
            "error": "creator_must_be_player",
            "message": "The creator must be included in the players list",
        }), 400

    try:
        match = FriendlyMatch(
            sport_id=sport.id,
            created_by=current_user_id,
            played_at=played_at,
            duration_minutes=duration_minutes,
            status="pending",
            rules_text=rules_text,
            notes=notes,
        )
        db.session.add(match)
        db.session.flush()

        for player in validation["players"]:
            db.session.add(FriendlyMatchPlayer(
                friendly_match_id=match.id,
                user_id=player["user_id"],
                side=player["side"],
                response_status="accepted" if player["user_id"] == current_user_id else "pending",
                responded_at=datetime.now(timezone.utc) if player["user_id"] == current_user_id else None,
            ))

        db.session.commit()

        return jsonify({
            "success": True,
            "message": "friendly_match_created",
            "friendly_match": serialize_friendly_match(match),
        }), 201

    except Exception as exc:
        db.session.rollback()
        return jsonify({
            "error": "friendly_match_create_failed",
            "message": str(exc),
        }), 500


@friendly_matches_bp.get("/friendly-matches/<int:match_id>")
@token_required
def get_friendly_match(match_id):
    """
    Fetches details of a specific friendly match.

    HTTP Methods: GET
    Response Codes: 200 (OK), 403 (Forbidden), 404 (Not Found)

    Args:
        match_id (int): The ID of the friendly match.

    Returns:
        Response: JSON response with the friendly match details.
    """
    match = db.session.get(FriendlyMatch, match_id)
    if not match:
        return _json_error("friendly_match_not_found", 404)

    user_id = int(g.current_user["sub"])
    if not _user_can_access_match(match, user_id):
        return _json_error("forbidden", 403)

    return jsonify({
        "success": True,
        "friendly_match": serialize_friendly_match(match),
    }), 200


@friendly_matches_bp.post("/friendly-matches/<int:match_id>/accept")
@token_required
def accept_friendly_match(match_id):
    """
    Accepts an invitation to a friendly match.

    HTTP Methods: POST
    Response Codes: 200 (OK), 403 (Forbidden), 404 (Not Found), 409 (Conflict), 500 (Internal Server Error)

    Args:
        match_id (int): The ID of the friendly match.

    Returns:
        Response: JSON response with success status and updated match details.
    """
    match = db.session.get(FriendlyMatch, match_id)
    if not match:
        return _json_error("friendly_match_not_found", 404)

    user_id = int(g.current_user["sub"])
    if not _user_can_access_match(match, user_id):
        return _json_error("forbidden", 403)

    if match.status != "pending":
        return _json_error("friendly_match_not_pending", 409)

    player = _get_match_player(match.id, user_id)
    if not player:
        return _json_error("friendly_match_response_not_found", 404)

    try:
        if player.response_status == "rejected":
            return _json_error("friendly_match_already_rejected", 409)

        player.response_status = "accepted"
        player.responded_at = datetime.now(timezone.utc)
        _refresh_match_status_from_responses(match)
        db.session.commit()

        return jsonify({
            "success": True,
            "message": "friendly_match_accepted",
            "friendly_match": serialize_friendly_match(match),
        }), 200

    except Exception as exc:
        db.session.rollback()
        return jsonify({
            "error": "friendly_match_accept_failed",
            "message": str(exc),
        }), 500


@friendly_matches_bp.post("/friendly-matches/<int:match_id>/reject")
@token_required
def reject_friendly_match(match_id):
    """
    Rejects an invitation to a friendly match.

    HTTP Methods: POST
    Response Codes: 200 (OK), 403 (Forbidden), 404 (Not Found), 409 (Conflict), 500 (Internal Server Error)

    Args:
        match_id (int): The ID of the friendly match.

    Returns:
        Response: JSON response with success status and updated match details.
    """
    match = db.session.get(FriendlyMatch, match_id)
    if not match:
        return _json_error("friendly_match_not_found", 404)

    user_id = int(g.current_user["sub"])
    if not _user_can_access_match(match, user_id):
        return _json_error("forbidden", 403)

    if match.status != "pending":
        return _json_error("friendly_match_not_pending", 409)

    player = _get_match_player(match.id, user_id)
    if not player:
        return _json_error("friendly_match_response_not_found", 404)

    try:
        player.response_status = "rejected"
        player.responded_at = datetime.now(timezone.utc)
        match.status = "cancelled"
        db.session.commit()

        return jsonify({
            "success": True,
            "message": "friendly_match_rejected",
            "friendly_match": serialize_friendly_match(match),
        }), 200

    except Exception as exc:
        db.session.rollback()
        return jsonify({
            "error": "friendly_match_reject_failed",
            "message": str(exc),
        }), 500


@friendly_matches_bp.post("/friendly-matches/<int:match_id>/score")
@token_required
def score_friendly_match(match_id):
    """
    Reports the score/results for a friendly match.

    HTTP Methods: POST
    Response Codes: 200 (OK), 400 (Bad Request), 403 (Forbidden), 404 (Not Found), 409 (Conflict), 500 (Internal Server Error)

    Args:
        match_id (int): The ID of the friendly match.

    Returns:
        Response: JSON response with updated match details.
    """
    match = db.session.get(FriendlyMatch, match_id)
    if not match:
        return _json_error("friendly_match_not_found", 404)

    user_id = int(g.current_user["sub"])
    if not _user_can_access_match(match, user_id):
        return _json_error("forbidden", 403)

    if match.status != "accepted":
        return _json_error("friendly_match_must_be_accepted_before_scoring", 409)

    data = request.get_json(silent=True) or {}
    sets_payload = data.get("sets")

    validation = _validate_sets_payload(sets_payload)
    if not validation["success"]:
        return jsonify(validation), 400

    try:
        db.session.query(FriendlyMatchSet).filter_by(
            friendly_match_id=match.id
        ).delete(synchronize_session=False)

        for set_payload in validation["sets"]:
            db.session.add(FriendlyMatchSet(
                friendly_match_id=match.id,
                set=set_payload["set"],
                side_a_score=set_payload["side_a_score"],
                side_b_score=set_payload["side_b_score"],
            ))

        match.reported_by = user_id
        db.session.commit()

        return jsonify({
            "success": True,
            "message": "friendly_match_scored",
            "friendly_match": serialize_friendly_match(match),
        }), 200

    except Exception as exc:
        db.session.rollback()
        return jsonify({
            "error": "friendly_match_score_failed",
            "message": str(exc),
        }), 500


@friendly_matches_bp.post("/friendly-matches/<int:match_id>/confirm-score")
@token_required
def confirm_friendly_score(match_id):
    """
    Confirms the reported results of a friendly match.
    Once confirmed, the match status becomes 'completed'.

    HTTP Methods: POST
    Response Codes: 200 (OK), 403 (Forbidden), 404 (Not Found), 409 (Conflict), 500 (Internal Server Error)

    Args:
        match_id (int): The ID of the friendly match.

    Returns:
        Response: JSON response with updated match details.
    """
    match = db.session.get(FriendlyMatch, match_id)
    if not match:
        return _json_error("friendly_match_not_found", 404)

    user_id = int(g.current_user["sub"])
    is_admin = bool(g.current_user.get("is_admin", False))

    if not _user_can_access_match(match, user_id):
        return _json_error("forbidden", 403)

    if match.status != "accepted" or match.reported_by is None:
        return _json_error("friendly_match_not_confirmable", 409)

    # Determine reporter side
    reporter_player = _get_match_player(match.id, match.reported_by)
    reporter_side = reporter_player.side if reporter_player else None

    # Determine current user side
    user_player = _get_match_player(match.id, user_id)
    user_side = user_player.side if user_player else None

    if not is_admin:
        if not user_player:
            return _json_error("forbidden", 403)
        if reporter_side and user_side == reporter_side:
            return _json_error("reporter_cannot_confirm_own_side_result", 403)
    else:
        # Admins can confirm unless they are on the SAME side as reporter
        if user_side and reporter_side and user_side == reporter_side:
            return _json_error("reporter_cannot_confirm_own_side_result", 403)

    try:
        match.confirmed_by = user_id
        match.status = "completed"
        db.session.commit()

        return jsonify({
            "success": True,
            "message": "friendly_match_confirmed",
            "friendly_match": serialize_friendly_match(match),
        }), 200

    except Exception as exc:
        db.session.rollback()
        return jsonify({
            "error": "friendly_match_confirm_failed",
            "message": str(exc),
        }), 500


@friendly_matches_bp.get("/users/<int:user_id>/friendly-history")
@token_required
def get_friendly_history(user_id):
    """
    Fetches the history of friendly matches for a specific user.

    HTTP Methods: GET
    Response Codes: 200 (OK), 403 (Forbidden)

    Args:
        user_id (int): The ID of the user.

    Returns:
        Response: JSON response with a list of friendly matches.
    """
    current_user_id = int(g.current_user["sub"])
    is_admin = bool(g.current_user.get("is_admin", False))

    if current_user_id != user_id and not is_admin:
        return _json_error("forbidden", 403)

    matches = (
        db.session.query(FriendlyMatch)
        .join(FriendlyMatchPlayer, FriendlyMatchPlayer.friendly_match_id == FriendlyMatch.id)
        .filter(FriendlyMatchPlayer.user_id == user_id)
        .order_by(FriendlyMatch.played_at.desc(), FriendlyMatch.created_at.desc())
        .all()
    )

    seen_match_ids = set()
    result = []

    for match in matches:
        if match.id in seen_match_ids:
            continue
        seen_match_ids.add(match.id)
        result.append(serialize_friendly_match(match))

    return jsonify({
        "success": True,
        "user_id": user_id,
        "matches": result,
    }), 200
