from datetime import date
from db import Member, Sport, TeamMember, User, db


def get_member_for_user(user_id: int):
    """
    Returns the first club membership row for a user.

    Args:
        user_id (int): The ID of the user.

    Returns:
        Member or None: The membership record if found.
    """
    return db.session.query(Member).filter_by(user_id=int(user_id)).first()


def get_team_member_rows(team_id: int):
    """
    Returns (Member, User) rows for all members in a team.

    Args:
        team_id (int): The ID of the team.

    Returns:
        list[tuple[Member, User]]: A list of tuples containing member and user data.
    """
    return (
        db.session.query(Member, User)
        .join(TeamMember, TeamMember.member_id == Member.id)
        .join(User, User.id == Member.user_id)
        .filter(TeamMember.team_id == team_id)
        .all()
    )


def summarize_team_members(member_rows):
    """
    Summarizes team members into a list of names and calculates the average ELO.

    Args:
        member_rows (list[tuple[Member, User]]): Rows as returned by get_team_member_rows.

    Returns:
        tuple[list[str], int]: A tuple containing a list of full names and the average ELO.
    """
    member_names = [f"{user.first_name} {user.last_name}" for member, user in member_rows]
    avg_elo = round(sum((member.elo or 0) for member, _ in member_rows) / len(member_rows)) if member_rows else 0
    return member_names, avg_elo


# ── Ladder restriction checking ─────────────────────────────────────────────

# Friendly names for the gender enum values. Used in error messages so the
# frontend can show something readable without needing its own mapping.
_GENDER_LABELS = {
    "male": "male",
    "female": "female",
    "non_binary": "non-binary",
    "other": "other",
    "prefer_not_to_say": "prefer not to say",
}


def _calculate_age(dob: date, today: date | None = None) -> int:
    """
    Calculates age in full years.

    Args:
        dob (date): Date of birth.
        today (date, optional): Reference date. Defaults to today.

    Returns:
        int: Age in years.
    """
    today = today or date.today()
    years = today.year - dob.year
    # Subtract one if the birthday hasn't occurred yet this year.
    if (today.month, today.day) < (dob.month, dob.day):
        years -= 1
    return years


def check_ladder_restrictions(user: User, ladder) -> dict | None:
    """
    Verifies that a user is allowed to join a ladder based on gender and age restrictions.
    This helper is the single source of truth for ladder eligibility.

    Args:
        user (User): The user object.
        ladder (Ladder): The ladder object.

    Returns:
        dict or None: A dictionary with an error code and message on failure, or None on success.
    """
    if user is None or ladder is None:
        return {"error": "invalid_request", "message": "Missing user or ladder."}

    # ── Gender ────────────────────────────────────────────────────────────
    required_gender = getattr(ladder, "gender_restriction", None)
    if required_gender:
        user_gender = user.gender.value if user.gender else None
        if user_gender != required_gender:
            label = _GENDER_LABELS.get(required_gender, required_gender)
            return {
                "error": "gender_not_allowed",
                "message": f"This ladder is restricted to players whose gender is {label}.",
            }

    # ── Age ───────────────────────────────────────────────────────────────
    min_age = getattr(ladder, "min_age", None)
    max_age = getattr(ladder, "max_age", None)

    if (min_age is not None or max_age is not None):
        if not user.date_of_birth:
            return {
                "error": "age_unknown",
                "message": "This ladder has an age restriction but your date of birth is not set.",
            }
        age = _calculate_age(user.date_of_birth)

        if min_age is not None and age < min_age:
            return {
                "error": "age_too_low",
                "message": (
                    f"This ladder is restricted to players aged {min_age} or older. "
                    f"You are {age} years old."
                ),
            }
        if max_age is not None and age > max_age:
            return {
                "error": "age_too_high",
                "message": (
                    f"This ladder is restricted to players aged {max_age} or younger. "
                    f"You are {age} years old."
                ),
            }

    return None


def ensure_default_sports():
    """
    Ensures that default sports (Tennis and Padel) are present in the database.
    This is called during application startup to prevent issues with features
    that rely on these sports being available.
    """
    default_sports = [
        {"name": "Tennis", "team_size": 1},
        {"name": "Padel", "team_size": 2},
    ]

    try:
        updated = False
        for sport_data in default_sports:
            exists = db.session.query(Sport).filter_by(
                name=sport_data["name"],
                team_size=sport_data["team_size"]
            ).first()

            if not exists:
                db.session.add(Sport(**sport_data))
                updated = True

        if updated:
            db.session.commit()
    except Exception:
        db.session.rollback()


# Backward compatibility for tests importing helper factories from `utils`.
try:
    from tests.utils import (  # type: ignore
        make_user,
        make_club,
        make_sport,
        make_ladder,
        make_member,
        make_team,
        make_team_member,
    )
except Exception:
    pass