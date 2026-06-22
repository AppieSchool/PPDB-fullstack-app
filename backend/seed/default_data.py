from datetime import date, timedelta
from pathlib import Path
import sys

sys.path.append(str(Path(__file__).resolve().parents[1]))

from app import create_app
from db import Club, Ladder, Sport, db


DEFAULT_SPORTS = [
    {"name": "Tennis", "team_size": 1},
    {"name": "Padel", "team_size": 2},
]

PLAYWRIGHT_CLUB_NAME = "Playwright Tennis Club"
PLAYWRIGHT_LADDER_NAME = "Playwright Tennis Ladder"


def seed_default_data():
    app = create_app()

    with app.app_context():
        created_sports = 0

        for sport_data in DEFAULT_SPORTS:
            sport = Sport.query.filter_by(
                name=sport_data["name"],
                team_size=sport_data["team_size"],
            ).first()

            if sport:
                continue

            db.session.add(Sport(**sport_data))
            created_sports += 1

        db.session.flush()

        tennis = Sport.query.filter_by(name="Tennis", team_size=1).first()
        club = Club.query.filter_by(name=PLAYWRIGHT_CLUB_NAME).first()
        created_club = 0
        created_ladder = 0

        if not club:
            club = Club(name=PLAYWRIGHT_CLUB_NAME, city="Antwerp", created_at=date.today())
            db.session.add(club)
            db.session.flush()
            created_club = 1

        if tennis and not Ladder.query.filter_by(
            club_id=club.id,
            name=PLAYWRIGHT_LADDER_NAME,
        ).first():
            db.session.add(
                Ladder(
                    sport_id=tennis.id,
                    club_id=club.id,
                    name=PLAYWRIGHT_LADDER_NAME,
                    start_date=date.today(),
                    end_date=date.today() + timedelta(days=365),
                    rules="Default ladder for Playwright tests",
                    challenge_limit=5,
                )
            )
            created_ladder = 1

        db.session.commit()
        print(
            "Seeded "
            f"{created_sports} default sports, "
            f"{created_club} default clubs, "
            f"{created_ladder} default ladders."
        )


if __name__ == "__main__":
    seed_default_data()
