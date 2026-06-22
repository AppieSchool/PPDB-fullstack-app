import secrets
from datetime import timedelta

from flask import Blueprint, Response, g, jsonify, request

from auth import token_required
from db import Availability, AvailabilitySlot, FriendlyMatch, FriendlyMatchPlayer, Match, Member, Team, TeamMember, User, db


calendar_bp = Blueprint("calendar", __name__)


def _user_team_ids(user_id: int):
    """
    Gets all team IDs for a given user.

    Args:
        user_id (int): The ID of the user.

    Returns:
        set: A set of team IDs.
    """
    rows = (
        db.session.query(TeamMember.team_id)
        .join(Member, Member.id == TeamMember.member_id)
        .filter(Member.user_id == user_id)
        .all()
    )
    return {row[0] for row in rows}


def _match_title(match: Match, team_ids: set[int]):
    """
    Generates a descriptive title for a match relative to the user's teams.

    Args:
        match (Match): The match object.
        team_ids (set): A set of team IDs the user belongs to.

    Returns:
        str: The generated match title.
    """
    home_team = db.session.get(Team, match.home_team_id)
    away_team = db.session.get(Team, match.away_team_id)
    home_name = home_team.name if home_team else f"Team {match.home_team_id}"
    away_name = away_team.name if away_team else f"Team {match.away_team_id}"

    if match.home_team_id in team_ids and match.away_team_id in team_ids:
        return f"{home_name} vs {away_name}"
    if match.home_team_id in team_ids:
        return f"Match vs {away_name}"
    if match.away_team_id in team_ids:
        return f"Match vs {home_name}"
    return f"{home_name} vs {away_name}"


def _ensure_calendar_feed_token(user: User):
    """
    Ensures that a user has a unique calendar feed token, generating one if necessary.

    Args:
        user (User): The user object.

    Returns:
        str: The calendar feed token.
    """
    if user.calendar_feed_token:
        return user.calendar_feed_token

    while True:
        token = secrets.token_urlsafe(32)
        existing = db.session.query(User.id).filter_by(calendar_feed_token=token).first()
        if not existing:
            user.calendar_feed_token = token
            db.session.commit()
            return token


def _calendar_feed_url(token: str):
    """
    Constructs the full iCal feed URL for a given token.

    Args:
        token (str): The calendar feed token.

    Returns:
        str: The full URL to the .ics feed.
    """
    return f"{request.url_root.rstrip('/')}/api/calendar/feed/{token}.ics"


def _ics_escape(value):
    """
    Escapes special characters for iCal compliance.

    Args:
        value (any): The value to escape.

    Returns:
        str: The escaped string.
    """
    return (
        str(value or "")
        .replace("\\", "\\\\")
        .replace(";", "\\;")
        .replace(",", "\\,")
        .replace("\n", "\\n")
    )


def _ics_datetime(value):
    """
    Formats a datetime object for iCal (UTC-like format).

    Args:
        value (datetime): The datetime to format.

    Returns:
        str: The formatted datetime string.
    """
    if value.tzinfo:
        value = value.astimezone().replace(tzinfo=None)
    return value.strftime("%Y%m%dT%H%M%S")


def _ics_date(value):
    """
    Formats a date object for iCal.

    Args:
        value (date): The date to format.

    Returns:
        str: The formatted date string.
    """
    return value.strftime("%Y%m%d")


def _calendar_data_for_user(user_id: int, is_admin: bool = False):
    """
    Collects match and friendly match data for a user's calendar.

    Args:
        user_id (int): The ID of the user.
        is_admin (bool): Whether to include all matches (admin view).

    Returns:
        tuple: (team_ids set, matches list, friendly_matches list)
    """
    team_ids = _user_team_ids(user_id)

    match_query = db.session.query(Match)
    if not is_admin:
        if team_ids:
            match_query = match_query.filter(
                (Match.home_team_id.in_(team_ids)) | (Match.away_team_id.in_(team_ids))
            )
        else:
            match_query = match_query.filter(False)

    matches = (
        match_query
        .filter(Match.status != "cancelled")
        .order_by(Match.date.asc(), Match.id.asc())
        .all()
    )

    friendly_matches = (
        db.session.query(FriendlyMatch)
        .join(FriendlyMatchPlayer, FriendlyMatchPlayer.friendly_match_id == FriendlyMatch.id)
        .filter(FriendlyMatchPlayer.user_id == user_id)
        .filter(FriendlyMatch.status != "cancelled")
        .order_by(FriendlyMatch.played_at.asc(), FriendlyMatch.id.asc())
        .all()
    )

    seen_friendly_ids = set()
    unique_friendly_matches = []
    for match in friendly_matches:
        if match.id in seen_friendly_ids:
            continue
        seen_friendly_ids.add(match.id)
        unique_friendly_matches.append(match)

    return team_ids, matches, unique_friendly_matches


def _build_ics_calendar(user: User, is_admin: bool = False):
    """
    Generates the full iCal (.ics) string for a user.

    Args:
        user (User): The user object.
        is_admin (bool): Whether to use an admin view of the matches.

    Returns:
        str: The generated iCal content.
    """
    team_ids, matches, friendly_matches = _calendar_data_for_user(user.id, is_admin)
    lines = [
        "BEGIN:VCALENDAR",
        "VERSION:2.0",
        "PRODID:-//MatchUp//Calendar//EN",
        "CALSCALE:GREGORIAN",
        "METHOD:PUBLISH",
        f"X-WR-CALNAME:{_ics_escape('MatchUp')}",
    ]

    for match in matches:
        start_date = match.date
        end_date = match.date + timedelta(days=1)
        lines.extend([
            "BEGIN:VEVENT",
            f"UID:match-{match.id}@matchup",
            f"SUMMARY:{_ics_escape(_match_title(match, team_ids))}",
            f"DTSTART;VALUE=DATE:{_ics_date(start_date)}",
            f"DTEND;VALUE=DATE:{_ics_date(end_date)}",
            f"STATUS:{'CONFIRMED' if match.status == 'confirmed' else 'TENTATIVE'}",
            f"DESCRIPTION:{_ics_escape(f'Ladder match status: {match.status}')}",
            "END:VEVENT",
        ])

    for match in friendly_matches:
        end_at = match.played_at + timedelta(minutes=match.duration_minutes or 90)
        lines.extend([
            "BEGIN:VEVENT",
            f"UID:friendly-{match.id}@matchup",
            "SUMMARY:Friendly match",
            f"DTSTART:{_ics_datetime(match.played_at)}",
            f"DTEND:{_ics_datetime(end_at)}",
            f"STATUS:{'CONFIRMED' if match.status in ('accepted', 'completed', 'confirmed') else 'TENTATIVE'}",
            f"DESCRIPTION:{_ics_escape(f'Friendly match status: {match.status}')}",
            "END:VEVENT",
        ])

    lines.append("END:VCALENDAR")
    return "\r\n".join(lines) + "\r\n"


def _ics_response(calendar_text: str, filename: str = "matchup-calendar.ics"):
    """
    Constructs a Flask Response object for downloading an .ics file.

    Args:
        calendar_text (str): The content of the iCal file.
        filename (str): The suggested filename for download.

    Returns:
        Response: The Flask response object.
    """
    return Response(
        calendar_text,
        mimetype="text/calendar; charset=utf-8",
        headers={"Content-Disposition": f'attachment; filename="{filename}"'},
    )


@calendar_bp.get("")
@token_required
def get_calendar_items():
    """
    Fetches calendar events (matches, friendly matches) and availability for the user.

    HTTP Methods: GET
    Response Codes: 200 (OK)

    Returns:
        Response: JSON response with a list of events and availability data.
    """
    user_id = int(g.current_user["sub"])
    is_admin = bool(g.current_user.get("is_admin", False))
    user = db.session.get(User, user_id)
    feed_url = None
    if user:
        feed_url = _calendar_feed_url(_ensure_calendar_feed_token(user))
    team_ids = _user_team_ids(user_id)

    availability_rows = (
        db.session.query(Availability)
        .filter_by(user_id=user_id)
        .order_by(Availability.date.asc())
        .all()
    )
    availability_slots = (
        db.session.query(AvailabilitySlot)
        .filter_by(user_id=user_id)
        .order_by(AvailabilitySlot.date.asc(), AvailabilitySlot.start_time.asc())
        .all()
    )

    match_query = db.session.query(Match)
    if not is_admin:
        if team_ids:
            match_query = match_query.filter(
                (Match.home_team_id.in_(team_ids)) | (Match.away_team_id.in_(team_ids))
            )
        else:
            match_query = match_query.filter(False)

    matches = match_query.order_by(Match.date.asc(), Match.id.asc()).all()

    friendly_matches = (
        db.session.query(FriendlyMatch)
        .join(FriendlyMatchPlayer, FriendlyMatchPlayer.friendly_match_id == FriendlyMatch.id)
        .filter(FriendlyMatchPlayer.user_id == user_id)
        .order_by(FriendlyMatch.played_at.asc(), FriendlyMatch.id.asc())
        .all()
    )

    seen_friendly_ids = set()
    friendly_events = []
    for match in friendly_matches:
        if match.id in seen_friendly_ids:
            continue
        seen_friendly_ids.add(match.id)
        friendly_events.append(
            {
                "id": f"friendly-{match.id}",
                "type": "friendly_match",
                "date": match.played_at.date().isoformat(),
                "datetime": match.played_at.isoformat() if match.played_at else None,
                "title": "Friendly match",
                "status": match.status,
                "duration_minutes": match.duration_minutes,
            }
        )

    match_events = [
        {
            "id": f"match-{match.id}",
            "type": "match",
            "date": match.date.isoformat(),
            "datetime": None,
            "title": _match_title(match, team_ids),
            "status": match.status,
            "duration_minutes": None,
        }
        for match in matches
    ]

    availability_dates = {
        row.date.isoformat()
        for row in availability_rows
    }
    availability_dates.update(slot.date.isoformat() for slot in availability_slots)

    return (
        jsonify(
            {
                "success": True,
                "availability_dates": sorted(availability_dates),
                "availability_slots": [
                    {
                        "id": slot.id,
                        "date": slot.date.isoformat(),
                        "start_time": slot.start_time.strftime("%H:%M"),
                        "end_time": slot.end_time.strftime("%H:%M"),
                    }
                    for slot in availability_slots
                ],
                "calendar_feed_url": feed_url,
                "events": match_events + friendly_events,
            }
        ),
        200,
    )


@calendar_bp.get(".ics")
@token_required
def download_calendar_ics():
    """
    Generates and downloads the user's personal iCal calendar.

    HTTP Methods: GET
    Response Codes: 200 (OK), 404 (Not Found)

    Returns:
        Response: The generated .ics file.
    """
    user_id = int(g.current_user["sub"])
    user = db.session.get(User, user_id)
    if not user:
        return jsonify({"error": "user_not_found"}), 404

    calendar_text = _build_ics_calendar(user, bool(g.current_user.get("is_admin", False)))
    return _ics_response(calendar_text)


@calendar_bp.get("/feed/<feed_token>.ics")
def calendar_feed(feed_token):
    """
    Provides a public URL for syncing the user's calendar with external tools.
    Requires a valid feed token.

    HTTP Methods: GET
    Response Codes: 200 (OK), 404 (Not Found)

    Args:
        feed_token (str): The unique token associated with the user's feed.

    Returns:
        Response: The generated .ics file.
    """
    user = db.session.query(User).filter_by(calendar_feed_token=feed_token).first()
    if not user:
        return jsonify({"error": "calendar_feed_not_found"}), 404

    calendar_text = _build_ics_calendar(user, False)
    return _ics_response(calendar_text)
