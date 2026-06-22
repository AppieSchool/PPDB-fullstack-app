from datetime import date, datetime, timedelta, timezone

from flask import Blueprint, g, jsonify, request

from auth import token_required
from db import Availability, Ladder, Match, Member, Score, Sport, Team, TeamMember, User, apply_match_result, db, TeamEvent
from matchmaking import build_matchmaking_pairs, persist_pending_matches
from utils import get_team_member_rows, summarize_team_members


match_bp = Blueprint("matches", __name__)


def _parse_iso_date(value):
    try:
        return date.fromisoformat(value)
    except (TypeError, ValueError):
        return None


def _user_team_ids(user_id: int):
    rows = (
        db.session.query(TeamMember.team_id)
        .join(Member, Member.id == TeamMember.member_id)
        .filter(Member.user_id == user_id)
        .all()
    )
    return {row[0] for row in rows}


def _team_user_ids(team_id: int):
    rows = (
        db.session.query(Member.user_id)
        .join(TeamMember, TeamMember.member_id == Member.id)
        .filter(TeamMember.team_id == team_id)
        .all()
    )
    return [r[0] for r in rows]


def _can_manage_match(user_id: int, match: Match):
    if g.current_user.get("is_admin"):
        return True

    team_ids = _user_team_ids(user_id)
    return match.home_team_id in team_ids or match.away_team_id in team_ids


def _can_access_ladder_matchmaking(user_id: int, ladder: Ladder):
    if g.current_user.get("is_admin"):
        return True

    membership = (
        db.session.query(Member)
        .filter(
            Member.user_id == user_id,
            Member.club_id == ladder.club_id,
        )
        .first()
    )
    return membership is not None


def _parse_matchmake_payload(data):
    ladder_id = data.get("ladder_id")
    if not isinstance(ladder_id, int):
        return None, None, None, None, (jsonify({"error": "ladder_id is required"}), 400)

    days_ahead = data.get("days_ahead", 14)
    max_matches = data.get("max_matches", 10)
    max_elo_gap = data.get("max_elo_gap")

    if not isinstance(days_ahead, int) or days_ahead < 0:
        return None, None, None, None, (jsonify({"error": "days_ahead must be a non-negative integer"}), 400)
    if not isinstance(max_matches, int) or max_matches < 1:
        return None, None, None, None, (jsonify({"error": "max_matches must be a positive integer"}), 400)
    if max_elo_gap is not None and (not isinstance(max_elo_gap, int) or max_elo_gap < 0):
        return None, None, None, None, (jsonify({"error": "max_elo_gap must be a non-negative integer"}), 400)

    return ladder_id, days_ahead, max_matches, max_elo_gap, None


def _build_matchmake_response(user_id: int, data):
    ladder_id, days_ahead, max_matches, max_elo_gap, payload_error = _parse_matchmake_payload(data)
    if payload_error:
        return None, None, None, None, payload_error

    ladder, _, pairs_or_error = build_matchmaking_pairs(
        ladder_id=ladder_id,
        days_ahead=days_ahead,
        max_matches=max_matches,
        max_elo_gap=max_elo_gap,
    )

    if pairs_or_error == "ladder_not_found":
        return None, None, None, None, (jsonify({"error": "ladder_not_found"}), 404)
    if pairs_or_error == "sport_not_found":
        return None, None, None, None, (jsonify({"error": "sport_not_found"}), 404)

    if not _can_access_ladder_matchmaking(user_id, ladder):
        return None, None, None, None, (jsonify({"error": "forbidden"}), 403)

    preview = [
        {
            "date": proposal["date"].isoformat(),
            "home_team_id": proposal["home_team_id"],
            "away_team_id": proposal["away_team_id"],
            "elo_gap": proposal["elo_gap"],
            "status": "pending",
        }
        for proposal in pairs_or_error
    ]

    return ladder_id, preview, pairs_or_error, {
        "days_ahead": days_ahead,
        "max_matches": max_matches,
        "max_elo_gap": max_elo_gap,
    }, None


def _get_sport_for_team(team_id: int) -> str | None:
    """Return the sport name for a team by walking team → ladder → sport."""
    team = db.session.get(Team, team_id)
    if not team:
        return None
    ladder = db.session.get(Ladder, team.ladder_id)
    if not ladder:
        return None
    sport = db.session.get(Sport, ladder.sport_id)
    if not sport:
        return None
    return sport.name


@match_bp.post("")
@token_required
def create_match():
    """
    Creates a new match proposal.
    Requires date, home_team_id, and away_team_id in the JSON body.
    Only participants (or admins) may create a match proposal.

    HTTP Methods: POST
    Response Codes: 201 (Created), 400 (Bad Request), 403 (Forbidden), 404 (Not Found)

    Returns:
        Response: JSON response with success status and match_id.
    """
    user_id = int(g.current_user["sub"])
    data = request.get_json() or {}

    match_date = _parse_iso_date(data.get("date"))
    home_team_id = data.get("home_team_id")
    away_team_id = data.get("away_team_id")

    if not match_date or home_team_id is None or away_team_id is None:
        return jsonify({"error": "date, home_team_id and away_team_id are required"}), 400

    if home_team_id == away_team_id:
        return jsonify({"error": "home_team_id and away_team_id must be different"}), 400

    home_team = db.session.get(Team, home_team_id)
    away_team = db.session.get(Team, away_team_id)
    if not home_team or not away_team:
        return jsonify({"error": "team_not_found"}), 404

    if home_team.ladder_id != away_team.ladder_id:
        return jsonify({"error": "teams_must_share_ladder"}), 400

    # First version: only participants (or global admin) may create a match proposal.
    user_teams = _user_team_ids(user_id)
    if not g.current_user.get("is_admin") and home_team_id not in user_teams and away_team_id not in user_teams:
        return jsonify({"error": "forbidden"}), 403

    match = Match(
        date=match_date,
        home_team_id=home_team_id,
        away_team_id=away_team_id,
        status="pending",
        home_confirmed=False,
        away_confirmed=False,
        cancelled=False,
    )
    db.session.add(match)
    db.session.commit()

    return jsonify({"success": True, "match_id": match.id, "status": match.status}), 201


@match_bp.get("")
@token_required
def list_matches():
    """
    Lists matches for the current user or based on filters.
    Admins can see all matches. Players see matches involving their teams.
    Filters: team_id, ladder_id, status (via query parameters).

    HTTP Methods: GET
    Response Codes: 200 (OK)

    Returns:
        Response: JSON response with a list of matches.
    """
    user_id = int(g.current_user["sub"])
    current_user_team_ids = _user_team_ids(user_id)

    team_id = request.args.get("team_id", type=int)
    ladder_id = request.args.get("ladder_id", type=int)
    status = request.args.get("status")

    query = db.session.query(Match)

    if not g.current_user.get("is_admin"):
        if not current_user_team_ids:
            return jsonify({"success": True, "matches": []}), 200
        query = query.filter(
            (Match.home_team_id.in_(current_user_team_ids)) |
            (Match.away_team_id.in_(current_user_team_ids))
        )

    if team_id is not None:
        query = query.filter((Match.home_team_id == team_id) | (Match.away_team_id == team_id))

    if ladder_id is not None:
        query = query.join(Team, Team.id == Match.home_team_id).filter(Team.ladder_id == ladder_id)

    if status:
        query = query.filter(Match.status == status)

    matches = query.order_by(Match.date.asc(), Match.id.asc()).all()
    result = []
    for m in matches:
        scores = (
            db.session.query(Score)
            .filter(Score.match_id == m.id)
            .order_by(Score.set.asc())
            .all()
        )

        if m.reported_by is not None:
            reporter_team = (
                db.session.query(TeamMember.team_id)
                .join(Member, Member.id == TeamMember.member_id)
                .filter(
                    Member.user_id == m.reported_by,
                    TeamMember.team_id.in_([m.home_team_id, m.away_team_id])
                )
                .first()
            )
            reported_by_team_id = reporter_team[0] if reporter_team else None
        else:
            reported_by_team_id = None

        reporter_is_my_team = (
            reported_by_team_id is not None and
            reported_by_team_id in current_user_team_ids
        )

        # Resolve the sport through: home team → ladder → sport
        sport_name = _get_sport_for_team(m.home_team_id)

        result.append(
            {
                "id": m.id,
                "date": m.date.isoformat(),
                "match_time": m.match_time,
                "home_team_id": m.home_team_id,
                "away_team_id": m.away_team_id,
                "sport": sport_name,
                "status": m.status,
                "cancelled": m.cancelled,
                "home_confirmed": m.home_confirmed,
                "away_confirmed": m.away_confirmed,
                "reported_by": m.reported_by,
                "reported_by_team_id": reported_by_team_id,
                "reporter_is_my_team": reporter_is_my_team,
                "scheduled_by": m.scheduled_by,
                "scores": [
                    {
                        "set": s.set,
                        "home_score": s.home_score,
                        "away_score": s.away_score,
                    }
                    for s in scores
                ],
            }
        )

    return jsonify({"success": True, "matches": result}), 200


@match_bp.post("/<int:match_id>/confirm")
@token_required
def confirm_match(match_id):
    user_id = int(g.current_user["sub"])
    match = db.session.get(Match, match_id)
    if not match:
        return jsonify({"error": "match_not_found"}), 404

    if match.status in ("completed", "cancelled"):
        return jsonify({"error": "match_not_confirmable"}), 400

    user_teams = _user_team_ids(user_id)
    if match.home_team_id in user_teams:
        match.home_confirmed = True
    elif match.away_team_id in user_teams:
        match.away_confirmed = True
    elif g.current_user.get("is_admin"):
        # Admins may manage matches globally; treat confirm as full confirmation.
        match.home_confirmed = True
        match.away_confirmed = True
    else:
        return jsonify({"error": "forbidden"}), 403

    if match.home_confirmed and match.away_confirmed:
        match.status = "confirmed"

        def get_user_ids_for_team(team_id):
            rows = (
                db.session.query(Member.user_id)
                .join(TeamMember, TeamMember.member_id == Member.id)
                .filter(TeamMember.team_id == team_id)
                .all()
            )
            return [r[0] for r in rows]

        home_users = get_user_ids_for_team(match.home_team_id)
        away_users = get_user_ids_for_team(match.away_team_id)
        all_users = set(home_users + away_users)

        for target_uid in all_users:
            db.session.add(TeamEvent(
                team_id=match.home_team_id,
                actor_id=user_id,
                target_id=target_uid,
                action="match_confirmed",
            ))

    db.session.commit()
    return jsonify({"success": True, "status": match.status}), 200


@match_bp.post("/<int:match_id>/decline")
@token_required
def decline_match(match_id):
    user_id = int(g.current_user["sub"])
    match = db.session.get(Match, match_id)
    if not match:
        return jsonify({"error": "match_not_found"}), 404

    if not _can_manage_match(user_id, match):
        return jsonify({"error": "forbidden"}), 403

    if match.status == "completed":
        return jsonify({"error": "completed_match_cannot_be_declined"}), 400

    if match.reported_by is not None:
        return jsonify({"error": "use_decline_result_to_reject_submitted_scores"}), 400

    match.status = "cancelled"
    match.cancelled = True
    db.session.commit()
    return jsonify({"success": True, "status": match.status}), 200


@match_bp.post("/<int:match_id>/decline-result")
@token_required
def decline_result(match_id):
    user_id = int(g.current_user["sub"])
    match = db.session.get(Match, match_id)
    if not match:
        return jsonify({"error": "match_not_found"}), 404

    if match.status != "confirmed":
        return jsonify({"error": "match_not_in_valid_state"}), 400

    if match.reported_by is None:
        return jsonify({"error": "no_result_to_decline"}), 400

    user_teams = _user_team_ids(user_id)

    reporter_team = (
        db.session.query(TeamMember.team_id)
        .join(Member, Member.id == TeamMember.member_id)
        .filter(
            Member.user_id == match.reported_by,
            TeamMember.team_id.in_([match.home_team_id, match.away_team_id])
        )
        .first()
    )
    reporter_team_id = reporter_team[0] if reporter_team else None

    if reporter_team_id and reporter_team_id in user_teams:
        return jsonify({"error": "reporter_cannot_decline_own_result"}), 403

    if not g.current_user.get("is_admin"):
        if not _can_manage_match(user_id, match):
            return jsonify({"error": "forbidden"}), 403

    db.session.query(Score).filter(Score.match_id == match.id).delete()

    match.reported_by = None
    match.home_confirmed = True
    match.away_confirmed = True

    db.session.commit()
    return jsonify({"success": True, "status": match.status}), 200


@match_bp.post("/<int:match_id>/result")
@token_required
def report_match_result(match_id):
    """
    Reports the results (sets/scores) for a match.
    Requires 'sets' or 'score_home'/'score_away' in the JSON body.
    The match must be in 'confirmed' status.

    HTTP Methods: POST
    Response Codes: 200 (OK), 400 (Bad Request), 403 (Forbidden), 404 (Not Found)

    Args:
        match_id (int): The ID of the match.

    Returns:
        Response: JSON response with success status and the new match status.
    """
    user_id = int(g.current_user["sub"])
    data = request.get_json() or {}

    match = db.session.get(Match, match_id)
    if not match:
        return jsonify({"error": "match_not_found"}), 404

    if not _can_manage_match(user_id, match):
        return jsonify({"error": "forbidden"}), 403

    if match.status == "cancelled":
        return jsonify({"error": "cancelled_match"}), 400

    if match.status == "completed":
        return jsonify({"error": "result_already_reported"}), 400

    if match.status != "confirmed":
        return jsonify({"error": "match_not_confirmed"}), 400

    if match.reported_by is not None:
        return jsonify({"error": "result_already_reported"}), 400

    sets_payload = data.get("sets")
    if not sets_payload:
        if data.get("score_home") is None or data.get("score_away") is None:
            return jsonify({"error": "sets or score_home/score_away are required"}), 400
        sets_payload = [
            {
                "set": 1,
                "home_score": data.get("score_home"),
                "away_score": data.get("score_away"),
            }
        ]

    parsed_sets = []
    for idx, s in enumerate(sets_payload, start=1):
        set_number = s.get("set", idx)
        home_score = s.get("home_score")
        away_score = s.get("away_score")

        if not isinstance(set_number, int) or set_number < 1:
            return jsonify({"error": "invalid_set_number"}), 400
        if not isinstance(home_score, int) or not isinstance(away_score, int):
            return jsonify({"error": "scores_must_be_integers"}), 400
        if home_score < 0 or away_score < 0:
            return jsonify({"error": "scores_must_be_non_negative"}), 400

        parsed_sets.append((set_number, home_score, away_score))

    parsed_sets.sort(key=lambda x: x[0])

    for set_number, home_score, away_score in parsed_sets:
        db.session.add(
            Score(
                match_id=match.id,
                set=set_number,
                home_score=home_score,
                away_score=away_score,
            )
        )

    match.reported_by = user_id

    user_teams = _user_team_ids(user_id)
    if match.home_team_id in user_teams:
        match.home_confirmed = True
        match.away_confirmed = False
    elif match.away_team_id in user_teams:
        match.away_confirmed = True
        match.home_confirmed = False
    else:
        match.home_confirmed = True
        match.away_confirmed = False

    db.session.commit()

    return jsonify({"success": True, "status": match.status}), 200


@match_bp.post("/<int:match_id>/confirm-results")
@token_required
def confirm_results(match_id):
    """
    Confirms the reported results of a match.
    Once both teams confirm the results, the match status becomes 'completed'
    and ELO changes are applied.

    HTTP Methods: POST
    Response Codes: 200 (OK), 400 (Bad Request), 403 (Forbidden), 404 (Not Found)

    Args:
        match_id (int): The ID of the match.

    Returns:
        Response: JSON response with success status and the new match status.
    """
    user_id = int(g.current_user["sub"])
    match = db.session.get(Match, match_id)

    if not match:
        return jsonify({"error": "match_not_found"}), 404

    if match.status == "completed":
        return jsonify({"error": "match_already_completed"}), 400

    if match.status != "confirmed":
        return jsonify({"error": "match_not_confirmable"}), 400

    if match.reported_by is None:
        return jsonify({"error": "match_not_confirmable"}), 400

    if not _can_manage_match(user_id, match):
        return jsonify({"error": "forbidden"}), 403

    user_teams = _user_team_ids(user_id)

    reporter_team = (
        db.session.query(TeamMember.team_id)
        .join(Member, Member.id == TeamMember.member_id)
        .filter(
            Member.user_id == match.reported_by,
            TeamMember.team_id.in_([match.home_team_id, match.away_team_id])
        )
        .first()
    )
    reporter_team_id = reporter_team[0] if reporter_team else None

    if reporter_team_id and reporter_team_id in user_teams:
        return jsonify({"error": "reporter_cannot_confirm_own_result"}), 403

    if not g.current_user.get("is_admin"):
        if match.home_team_id in user_teams:
            match.home_confirmed = True
        elif match.away_team_id in user_teams:
            match.away_confirmed = True
        else:
            return jsonify({"error": "forbidden"}), 403
    else:
        match.home_confirmed = True
        match.away_confirmed = True

    if match.home_confirmed and match.away_confirmed:
        match.status = "completed"
        match.completed_at = datetime.now(timezone.utc)

        involved_team_ids = [match.home_team_id, match.away_team_id]
        involved_members = (
            db.session.query(Member)
            .join(TeamMember, TeamMember.member_id == Member.id)
            .filter(TeamMember.team_id.in_(involved_team_ids))
            .all()
        )
        for member in involved_members:
            if member.elo is None:
                member.elo = 0

        db.session.commit()
        apply_match_result(match.id)
    else:
        db.session.commit()

    return jsonify({"success": True, "status": match.status}), 200


# ─────────────────────────────────────────────────────────────────────────────
# SCHEDULING ENDPOINTS
# ─────────────────────────────────────────────────────────────────────────────

@match_bp.post("/<int:match_id>/claim-scheduling")
@token_required
def claim_scheduling(match_id: int):
    """
    The first player from either team to call this endpoint becomes the scheduler.
    If someone already claimed it, return that info so the frontend can react.
    """
    user_id = int(g.current_user["sub"])
    match = db.session.get(Match, match_id)

    if not match:
        return jsonify({"error": "match_not_found"}), 404

    if not _can_manage_match(user_id, match):
        return jsonify({"error": "forbidden"}), 403

    if match.status not in ("pending",):
        return jsonify({"error": "match_not_schedulable"}), 400

    # Already claimed by this user
    if match.scheduled_by == user_id:
        return jsonify({"success": True, "scheduled_by": user_id, "is_mine": True}), 200

    # Already claimed by someone else
    if match.scheduled_by is not None:
        claimer = db.session.get(User, match.scheduled_by)
        claimer_name = f"{claimer.first_name} {claimer.last_name}" if claimer else "another player"
        return jsonify({
            "already_claimed": True,
            "scheduled_by": match.scheduled_by,
            "claimer_name": claimer_name,
            "is_mine": False,
        }), 200

    match.scheduled_by = user_id
    db.session.commit()
    return jsonify({"success": True, "scheduled_by": user_id, "is_mine": True}), 200


@match_bp.get("/<int:match_id>/scheduling-info")
@token_required
def get_scheduling_info(match_id: int):
    """
    Returns overlapping availability dates for all players in both teams
    and the phone numbers of all other players so they can be contacted.
    """
    user_id = int(g.current_user["sub"])
    match = db.session.get(Match, match_id)

    if not match:
        return jsonify({"error": "match_not_found"}), 404

    if not _can_manage_match(user_id, match):
        return jsonify({"error": "forbidden"}), 403

    if match.scheduled_by != user_id and not g.current_user.get("is_admin"):
        return jsonify({"error": "not_scheduler"}), 403

    home_user_ids = _team_user_ids(match.home_team_id)
    away_user_ids = _team_user_ids(match.away_team_id)
    all_user_ids = list(set(home_user_ids + away_user_ids))
    other_user_ids = [uid for uid in all_user_ids if uid != user_id]

    # Find overlapping dates across all players in both teams (next 60 days)
    start = date.today()
    end = start + timedelta(days=60)

    per_user_dates = []
    for uid in all_user_ids:
        rows = (
            db.session.query(Availability.date)
            .filter(
                Availability.user_id == uid,
                Availability.is_available.is_(True),
                Availability.date >= start,
                Availability.date <= end,
            )
            .all()
        )
        per_user_dates.append({r[0] for r in rows})

    overlapping = set.intersection(*per_user_dates) if per_user_dates else set()

    # Collect other players' contact info
    other_players = []
    for uid in other_user_ids:
        u = db.session.get(User, uid)
        if u:
            # Determine which side they're on
            side = "Home" if uid in home_user_ids else "Away"
            other_players.append({
                "name": f"{u.first_name} {u.last_name}",
                "phone_number": u.phone_number or "",
                "side": side,
            })

    return jsonify({
        "success": True,
        "overlapping_dates": sorted([d.isoformat() for d in overlapping]),
        "other_players": other_players,
    }), 200


@match_bp.post("/<int:match_id>/schedule")
@token_required
def schedule_match(match_id: int):
    """
    Scheduler picks a date + time. Before committing, re-check that all players
    are still available on that date (another user might have updated availability).
    """
    user_id = int(g.current_user["sub"])
    match = db.session.get(Match, match_id)

    if not match:
        return jsonify({"error": "match_not_found"}), 404

    if not _can_manage_match(user_id, match):
        return jsonify({"error": "forbidden"}), 403

    if match.scheduled_by != user_id and not g.current_user.get("is_admin"):
        return jsonify({"error": "not_scheduler"}), 403

    if match.status != "pending":
        return jsonify({"error": "match_not_schedulable"}), 400

    data = request.get_json() or {}
    chosen_date = _parse_iso_date(data.get("date"))
    chosen_time = data.get("time", "").strip()

    if not chosen_date:
        return jsonify({"error": "date_required"}), 400
    if not chosen_time:
        return jsonify({"error": "time_required"}), 400

    home_user_ids = _team_user_ids(match.home_team_id)
    away_user_ids = _team_user_ids(match.away_team_id)
    all_user_ids = list(set(home_user_ids + away_user_ids))

    # Re-check availability for every player at the moment of confirmation
    unavailable_players = []
    for uid in all_user_ids:
        avail = (
            db.session.query(Availability)
            .filter_by(user_id=uid, date=chosen_date, is_available=True)
            .first()
        )
        if not avail:
            u = db.session.get(User, uid)
            name = f"{u.first_name} {u.last_name}" if u else f"Player {uid}"
            unavailable_players.append(name)

    if unavailable_players:
        return jsonify({
            "error": "availability_conflict",
            "unavailable_players": unavailable_players,
        }), 409

    match.date = chosen_date
    match.match_time = chosen_time
    db.session.commit()

    return jsonify({
        "success": True,
        "date": chosen_date.isoformat(),
        "time": chosen_time,
    }), 200


@match_bp.post("/matchmake")
@token_required
def matchmake_ladder():
    """
    Triggers automatic matchmaking for a ladder and persists the matches.

    HTTP Methods: POST
    Response Codes: 201 (Created), 400 (Bad Request), 403 (Forbidden), 404 (Not Found)

    Returns:
        Response: JSON response with matchmaking results and settings used.
    """
    user_id = int(g.current_user["sub"])
    data = request.get_json() or {}

    ladder_id, preview, raw_pairs, settings, error = _build_matchmake_response(user_id, data)
    if error:
        return error

    created = persist_pending_matches(raw_pairs)

    db.session.commit()

    return (
        jsonify(
            {
                "success": True,
                "ladder_id": ladder_id,
                "settings": settings,
                "generated_count": len(created),
                "matches": created,
            }
        ),
        201,
    )


@match_bp.post("/matchmake/preview")
@token_required
def preview_matchmake_ladder():
    """
    Generates a preview of matchmaking results without persisting them.

    HTTP Methods: POST
    Response Codes: 200 (OK), 400 (Bad Request), 403 (Forbidden), 404 (Not Found)

    Returns:
        Response: JSON response with match proposals.
    """
    user_id = int(g.current_user["sub"])
    data = request.get_json() or {}

    ladder_id, preview, _, settings, error = _build_matchmake_response(user_id, data)
    if error:
        return error

    return (
        jsonify(
            {
                "success": True,
                "ladder_id": ladder_id,
                "settings": settings,
                "generated_count": len(preview),
                "matches": preview,
            }
        ),
        200,
    )


@match_bp.get("/standings/<int:ladder_id>")
@token_required
def get_ladder_standings(ladder_id):
    """
    Gets the current standings for a ladder, including ELO and ranking.

    HTTP Methods: GET
    Response Codes: 200 (OK), 403 (Forbidden), 404 (Not Found)

    Args:
        ladder_id (int): The ID of the ladder.

    Returns:
        Response: JSON response with a list of teams and their rankings.
    """
    user_id = int(g.current_user["sub"])

    # Verify user can access this ladder
    ladder = db.session.get(Ladder, ladder_id)
    if not ladder:
        return jsonify({"error": "ladder_not_found"}), 404

    if not _can_access_ladder_matchmaking(user_id, ladder):
        return jsonify({"error": "forbidden"}), 403

    # Get all teams in ladder
    teams = db.session.query(Team).filter_by(ladder_id=ladder_id).all()

    teams_data = []
    for team in teams:
        members = get_team_member_rows(team.id)
        member_names, avg_elo = summarize_team_members(members)

        teams_data.append({
            "team_id": team.id,
            "team_name": team.name,
            "elo": avg_elo,
            "members": member_names,
            "member_count": len(members),
        })

    # Sort by ELO descending
    teams_data.sort(key=lambda x: x["elo"], reverse=True)

    # Assign ranks with tie-breaking (equal elo = equal rank)
    standings = []
    current_rank = 1
    for i, team in enumerate(teams_data):
        if i > 0 and team["elo"] < teams_data[i-1]["elo"]:
            current_rank = i + 1

        standings.append({
            "rank": current_rank,
            "team_id": team["team_id"],
            "team_name": team["team_name"],
            "elo": team["elo"],
            "members": team["members"],
            "member_count": team["member_count"],
        })

    return jsonify({
        "success": True,
        "ladder_id": ladder_id,
        "ladder_name": ladder.name,
        "standings": standings,
    }), 200
