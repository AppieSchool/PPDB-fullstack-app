from datetime import date, timedelta
from typing import Optional

from werkzeug.security import generate_password_hash

from db import (
    Availability,
    Club,
    ClubRequest,
    JoinRequest,
    Ladder,
    Match,
    Member,
    PasswordResetToken,
    Request,
    Score,
    Sport,
    Team,
    TeamEvent,
    TeamMember,
    User,
    db,
)
from matchmaking import build_matchmaking_pairs, persist_pending_matches


DEMO_ADMIN_EMAIL = "seed.admin@gmail.com"
DEMO_ADMIN_PASSWORD = "SeedPass123!"


def _ensure_demo_admin_user(club_id: int, today: date):
    """Create or refresh a predictable demo admin account for broad match visibility."""
    admin_user = User.query.filter_by(email=DEMO_ADMIN_EMAIL).first()
    if not admin_user:
        admin_user = User(
            first_name="Seed",
            last_name="Admin",
            email=DEMO_ADMIN_EMAIL,
            password=generate_password_hash(DEMO_ADMIN_PASSWORD),
            date_of_birth=date(1990, 1, 1),
            created_at=today,
            is_admin=True,
            is_verified=True,
        )
        db.session.add(admin_user)
        db.session.flush()
    elif not admin_user.is_admin:
        admin_user.is_admin = True

    member = Member.query.filter_by(user_id=admin_user.id, club_id=club_id).first()
    if not member:
        db.session.add(
            Member(
                user_id=admin_user.id,
                club_id=club_id,
                joined_at=today,
                is_admin=True,
                elo=1200,
            )
        )


def _clear_database():
    """Delete rows in dependency order so seeding can start from a clean state."""
    Score.query.delete()
    Match.query.delete()
    TeamMember.query.delete()
    Team.query.delete()
    Ladder.query.delete()
    Sport.query.delete()
    Availability.query.delete()
    TeamEvent.query.delete()
    PasswordResetToken.query.delete()
    Request.query.delete()
    JoinRequest.query.delete()
    ClubRequest.query.delete()
    Member.query.delete()
    Club.query.delete()
    User.query.delete()
    db.session.commit()


def _team_shared_offsets(team_index: int, days_ahead: int):
    horizon = max(days_ahead, 7)
    offsets = {
        (team_index * 2) % horizon,
        (team_index * 2 + 2) % horizon,
        (team_index * 2 + 4) % horizon,
        (team_index * 2 + 6) % horizon,
    }
    return sorted(offsets)


def seed_fake_matchmaking_data(
    team_count: int = 50,
    team_size: int = 2,
    days_ahead: int = 21,
    reset: bool = False,
    club_name: str = "Seed Club",
    ladder_name: str = "Seed Ladder",
    create_matches: bool = False,
    max_matches: int = 25,
    max_elo_gap: Optional[int] = None,
):
    """Create realistic fake teams and availabilities for matchmaking demos/tests."""
    if team_count <= 0:
        raise ValueError("team_count must be > 0")
    if team_size <= 0:
        raise ValueError("team_size must be > 0")

    if reset:
        _clear_database()

    today = date.today()
    sport = Sport(name=f"Padel {team_size}v{team_size}", team_size=team_size)
    club = Club(name=club_name, city="Antwerp", created_at=today)
    db.session.add_all([sport, club])
    db.session.flush()

    ladder = Ladder(
        sport_id=sport.id,
        club_id=club.id,
        name=ladder_name,
        start_date=today - timedelta(days=30),
        end_date=today + timedelta(days=max(days_ahead, 21)),
        rules="Automatically seeded for matchmaking testing",
        challenge_limit=5,
    )
    db.session.add(ladder)
    db.session.flush()

    _ensure_demo_admin_user(club.id, today)

    created_users = 0
    created_availability_rows = 0
    created_matches = []

    for team_index in range(1, team_count + 1):
        team = Team(ladder_id=ladder.id, name=f"Seed Team {team_index:02d}", created_at=today)
        db.session.add(team)
        db.session.flush()

        shared_offsets = _team_shared_offsets(team_index, days_ahead)
        shared_dates = [today + timedelta(days=offset) for offset in shared_offsets]

        for member_index in range(1, team_size + 1):
            # Use a common domain so login email validation accepts seeded accounts.
            email = f"seed.t{team_index:02d}.p{member_index}@gmail.com"
            user = User(
                first_name=f"T{team_index:02d}",
                last_name=f"Player{member_index}",
                email=email,
                password=generate_password_hash("SeedPass123!"),
                date_of_birth=date(1990, ((team_index + member_index) % 12) + 1, ((team_index * 3 + member_index) % 28) + 1),
                created_at=today,
                is_admin=False,
                is_verified=True,
            )
            db.session.add(user)
            db.session.flush()
            created_users += 1

            member = Member(
                user_id=user.id,
                club_id=club.id,
                joined_at=today,
                is_admin=False,
                elo=900 + ((team_index * 37 + member_index * 23) % 500),
            )
            db.session.add(member)
            db.session.flush()

            db.session.add(TeamMember(team_id=team.id, member_id=member.id))
            db.session.flush()

            extra_offsets = {
                (team_index * 5 + member_index) % max(days_ahead, 7),
                (team_index * 5 + member_index + 3) % max(days_ahead, 7),
            }
            all_dates = set(shared_dates)
            all_dates.update(today + timedelta(days=offset) for offset in extra_offsets)

            for availability_date in sorted(all_dates):
                db.session.add(
                    Availability(
                        user_id=user.id,
                        date=availability_date,
                        is_available=True,
                    )
                )
                created_availability_rows += 1

    if create_matches:
        _, _, pairs_or_error = build_matchmaking_pairs(
            ladder_id=ladder.id,
            days_ahead=days_ahead,
            max_matches=max_matches,
            max_elo_gap=max_elo_gap,
        )
        if not isinstance(pairs_or_error, str):
            created_matches = persist_pending_matches(pairs_or_error)

    db.session.commit()

    return {
        "club_id": club.id,
        "ladder_id": ladder.id,
        "sport_id": sport.id,
        "teams": team_count,
        "users": created_users,
        "availability_rows": created_availability_rows,
        "matches_created": len(created_matches),
        "demo_admin_email": DEMO_ADMIN_EMAIL,
        "demo_admin_password": DEMO_ADMIN_PASSWORD,
    }

