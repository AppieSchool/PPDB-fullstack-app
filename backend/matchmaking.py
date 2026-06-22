from datetime import date, timedelta
from typing import Optional

from db import Availability, Ladder, Match, Member, Sport, Team, TeamMember, db


def _team_members(team_id: int):
    """
    Gets all members for a given team.

    Args:
        team_id (int): The ID of the team.

    Returns:
        list[Member]: A list of Member objects.
    """
    return (
        db.session.query(Member)
        .join(TeamMember, TeamMember.member_id == Member.id)
        .filter(TeamMember.team_id == team_id)
        .all()
    )


def _team_dates(team_id: int, start_date: date, end_date: date):
    """
    Finds dates where all members of a team are available within a date range.

    Args:
        team_id (int): The ID of the team.
        start_date (date): The start of the date range.
        end_date (date): The end of the date range.

    Returns:
        tuple: (shared_dates set, members list)
    """
    members = _team_members(team_id)
    if not members:
        return set(), members

    per_member_dates = []
    for member in members:
        rows = (
            db.session.query(Availability.date)
            .filter(
                Availability.user_id == member.user_id,
                Availability.is_available.is_(True),
                Availability.date >= start_date,
                Availability.date <= end_date,
            )
            .all()
        )
        per_member_dates.append({row[0] for row in rows})

    # Team availability is the intersection of all member availabilities.
    shared_dates = set.intersection(*per_member_dates) if per_member_dates else set()
    return shared_dates, members


def _average_elo(members):
    """
    Calculates the average ELO rating for a list of members.

    Args:
        members (list[Member]): A list of Member objects.

    Returns:
        float: The average ELO rating.
    """
    if not members:
        return 0.0
    return sum((member.elo or 0) for member in members) / len(members)


def _has_open_match(team_a: int, team_b: int):
    """
    Checks if there is already a pending or confirmed match between two teams.

    Args:
        team_a (int): ID of the first team.
        team_b (int): ID of the second team.

    Returns:
        bool: True if an open match exists, False otherwise.
    """
    existing = (
        db.session.query(Match.id)
        .filter(
            Match.cancelled.is_(False),
            Match.status.in_(("pending", "confirmed")),
            ((Match.home_team_id == team_a) & (Match.away_team_id == team_b))
            | ((Match.home_team_id == team_b) & (Match.away_team_id == team_a)),
        )
        .first()
    )
    return existing is not None


def build_matchmaking_pairs(
    ladder_id: int,
    start_date: Optional[date] = None,
    days_ahead: int = 14,
    max_matches: int = 10,
    max_elo_gap: Optional[int] = None,
):
    """
    Builds matchmaking proposals for a ladder based on team availability and ELO.

    Args:
        ladder_id (int): The ID of the ladder.
        start_date (date, optional): The start date for matching. Defaults to today.
        days_ahead (int): How many days into the future to look for availability.
        max_matches (int): Maximum number of matches to propose.
        max_elo_gap (int, optional): Maximum allowed ELO gap between teams.

    Returns:
        tuple: (ladder, sport, pairs_or_error)
    """
    ladder = db.session.get(Ladder, ladder_id)
    if not ladder:
        return None, None, "ladder_not_found"

    sport = db.session.get(Sport, ladder.sport_id)
    if not sport:
        return None, None, "sport_not_found"

    start_date = start_date or date.today()
    end_date = start_date + timedelta(days=max(days_ahead, 0))

    teams = db.session.query(Team).filter(Team.ladder_id == ladder_id).order_by(Team.id.asc()).all()

    team_data = []
    for team in teams:
        shared_dates, members = _team_dates(team.id, start_date, end_date)

        # Only include full teams for the ladder sport.
        if len(members) != sport.team_size:
            continue

        if not shared_dates:
            continue

        team_data.append(
            {
                "team_id": team.id,
                "shared_dates": shared_dates,
                "elo": _average_elo(members),
            }
        )

    candidates = []
    for i, team_a in enumerate(team_data):
        for team_b in team_data[i + 1 :]:
            if _has_open_match(team_a["team_id"], team_b["team_id"]):
                continue

            overlap = team_a["shared_dates"] & team_b["shared_dates"]
            if not overlap:
                continue

            elo_gap = abs(team_a["elo"] - team_b["elo"])
            if max_elo_gap is not None and elo_gap > max_elo_gap:
                continue

            best_date = min(overlap)
            home_team_id, away_team_id = sorted([team_a["team_id"], team_b["team_id"]])
            candidates.append((elo_gap, best_date, home_team_id, away_team_id))

    candidates.sort(key=lambda item: (item[0], item[1], item[2], item[3]))

    used_teams = set()
    selected = []
    for elo_gap, best_date, home_team_id, away_team_id in candidates:
        if home_team_id in used_teams or away_team_id in used_teams:
            continue

        selected.append(
            {
                "date": best_date,
                "home_team_id": home_team_id,
                "away_team_id": away_team_id,
                "elo_gap": round(elo_gap, 2),
            }
        )
        used_teams.add(home_team_id)
        used_teams.add(away_team_id)

        if len(selected) >= max_matches:
            break

    return ladder, sport, selected


def persist_pending_matches(pairs):
    """
    Saves the generated matchmaking proposals to the database.

    Args:
        pairs (list[dict]): A list of match proposals to persist.

    Returns:
        list[dict]: A list of created match information.
    """
    created = []
    for proposal in pairs:
        match = Match(
            date=proposal["date"],
            home_team_id=proposal["home_team_id"],
            away_team_id=proposal["away_team_id"],
            status="pending",
            home_confirmed=False,
            away_confirmed=False,
            cancelled=False,
        )
        db.session.add(match)
        db.session.flush()
        created.append(
            {
                "match_id": match.id,
                "date": proposal["date"].isoformat(),
                "home_team_id": proposal["home_team_id"],
                "away_team_id": proposal["away_team_id"],
                "elo_gap": proposal["elo_gap"],
                "status": "pending",
            }
        )
    return created


def run_auto_matchmaking_for_user(user_id: int, days_ahead: int = 14, max_matches_per_ladder: int = 10):
    """
    Runs matchmaking for all ladders a user is involved in.

    Args:
        user_id (int): The ID of the user.
        days_ahead (int): How many days into the future to look for availability.
        max_matches_per_ladder (int): Maximum number of matches to propose per ladder.

    Returns:
        int: The total number of matches created.
    """
    ladder_rows = (
        db.session.query(Team.ladder_id)
        .join(TeamMember, TeamMember.team_id == Team.id)
        .join(Member, Member.id == TeamMember.member_id)
        .filter(Member.user_id == user_id)
        .distinct()
        .all()
    )
    ladder_ids = [row[0] for row in ladder_rows]

    total_created = 0
    for ladder_id in ladder_ids:
        _, _, pairs_or_error = build_matchmaking_pairs(
            ladder_id=ladder_id,
            days_ahead=days_ahead,
            max_matches=max_matches_per_ladder,
        )

        if isinstance(pairs_or_error, str):
            continue

        created = persist_pending_matches(pairs_or_error)
        total_created += len(created)

    if total_created > 0:
        db.session.commit()

    return total_created


