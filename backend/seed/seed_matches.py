from datetime import date, timedelta
from werkzeug.security import generate_password_hash
from app import create_app
from db import db, User, Club, Member, Sport, Ladder, Team, TeamMember, Match, Score, apply_match_result


def play_match(home_team_id, away_team_id, reported_by_id, match_date, sets):
    """
    Helper: creates a match, adds scores, marks it completed, and applies ELO.
    `sets` is a list of (home_score, away_score) tuples, e.g. [(6,4), (7,5)]
    """
    match = Match(
        date=match_date,
        home_team_id=home_team_id,
        away_team_id=away_team_id,
        reported_by=reported_by_id,
        cancelled=False,
    )
    db.session.add(match)
    db.session.flush()

    for i, (home_s, away_s) in enumerate(sets, start=1):
        db.session.add(Score(match_id=match.id, set=i, home_score=home_s, away_score=away_s))

    db.session.commit()
    apply_match_result(match.id)
    return match


def seed_database():
    app = create_app()
    with app.app_context():
        print("🌱 Starting database seed...")

        # 1. Users
        player1 = User.query.filter_by(email="federer@matchup.com").first()
        if not player1:
            player1 = User(
                first_name="Roger", last_name="Federer", email="federer@matchup.com",
                password=generate_password_hash("password123"), date_of_birth=date(1981, 8, 8)
            )
            player2 = User(
                first_name="Rafa", last_name="Nadal", email="nadal@matchup.com",
                password=generate_password_hash("password123"), date_of_birth=date(1986, 6, 3)
            )
            db.session.add_all([player1, player2])
            db.session.commit()
        else:
            player2 = User.query.filter_by(email="nadal@matchup.com").first()

        # 2. Club & Sport
        club = Club.query.filter_by(name="Grand Slam Club").first()
        if not club:
            club = Club(name="Grand Slam Club", city="Basel")
            sport = Sport(name="Tennis Singles", team_size=1)
            db.session.add_all([club, sport])
            db.session.commit()
        else:
            sport = Sport.query.filter_by(name="Tennis Singles").first()

        # 3. Members
        m1 = Member.query.filter_by(user_id=player1.id, club_id=club.id).first()
        if not m1:
            m1 = Member(user_id=player1.id, club_id=club.id, elo=1000)
            m2 = Member(user_id=player2.id, club_id=club.id, elo=1000)
            db.session.add_all([m1, m2])
            db.session.commit()
        else:
            m2 = Member.query.filter_by(user_id=player2.id, club_id=club.id).first()

        # 4. Ladder & Teams
        ladder = Ladder.query.filter_by(name="Summer Pro League").first()
        if not ladder:
            ladder = Ladder(
                sport_id=sport.id, club_id=club.id, name="Summer Pro League",
                start_date=date.today() - timedelta(days=120),
                end_date=date.today() + timedelta(days=60),
            )
            db.session.add(ladder)
            db.session.commit()

            team1 = Team(ladder_id=ladder.id, name="Team Fed")
            team2 = Team(ladder_id=ladder.id, name="Team Rafa")
            db.session.add_all([team1, team2])
            db.session.commit()

            db.session.add_all([
                TeamMember(team_id=team1.id, member_id=m1.id),
                TeamMember(team_id=team2.id, member_id=m2.id),
            ])
            db.session.commit()
        else:
            team1 = Team.query.filter_by(name="Team Fed").first()
            team2 = Team.query.filter_by(name="Team Rafa").first()

        # 5. Matches — skip if already seeded
        if Match.query.filter_by(home_team_id=team1.id).count() == 0:
            # (home, away, reporter, days_ago, sets)
            schedule = [
                (team1, team2, player1, 90, [(6, 4)]),
                (team2, team1, player2, 83, [(7, 5)]),
                (team1, team2, player1, 76, [(6, 3), (6, 4)]),
                (team2, team1, player2, 69, [(3, 6), (7, 5), (6, 2)]),
                (team1, team2, player1, 62, [(6, 1), (6, 2)]),
                (team2, team1, player2, 55, [(6, 4), (6, 3)]),
                (team1, team2, player1, 49, [(7, 6), (4, 6), (6, 3)]),
                (team2, team1, player2, 43, [(6, 2), (6, 1)]),
                (team1, team2, player1, 37, [(6, 4), (6, 4)]),
                (team2, team1, player2, 31, [(3, 6), (6, 4), (7, 5)]),
                (team1, team2, player1, 26, [(6, 3), (6, 2)]),
                (team1, team2, player1, 21, [(4, 6), (7, 5), (6, 4)]),
                (team2, team1, player2, 17, [(6, 3), (6, 4)]),
                (team1, team2, player1, 13, [(6, 1), (6, 3)]),
                (team2, team1, player2, 10, [(7, 5), (6, 4)]),
                (team1, team2, player1,  8, [(6, 4), (3, 6), (6, 3)]),
                (team2, team1, player2,  6, [(6, 2), (6, 3)]),
                (team1, team2, player1,  4, [(7, 5), (6, 4)]),
                (team2, team1, player2,  2, [(4, 6), (6, 3), (6, 4)]),
                (team1, team2, player1,  1, [(6, 3), (6, 1)]),
            ]

            for idx, (home, away, reporter, days_ago, sets) in enumerate(schedule, 1):
                winner = "Federer" if home == team1 else "Nadal"
                score_str = ", ".join(f"{h}-{a}" for h, a in sets)
                print(f"🎾 Match {idx:2d} — {winner} wins {score_str}")
                play_match(
                    home_team_id=home.id,
                    away_team_id=away.id,
                    reported_by_id=reporter.id,
                    match_date=date.today() - timedelta(days=days_ago),
                    sets=sets,
                )

            print(f"\n✅ Seeded {len(schedule)} completed matches with ELO updates!")
        else:
            print("⚠️  Matches already exist — skipping to avoid duplicates.")

        db.session.expire_all()
        m1 = Member.query.filter_by(user_id=player1.id, club_id=club.id).first()
        m2 = Member.query.filter_by(user_id=player2.id, club_id=club.id).first()
        print(f"\n📊 Final ELO  →  Federer: {m1.elo}  |  Nadal: {m2.elo}")
        print(f"🔑 Login with  federer@matchup.com / password123")
        print(f"🔑 Login with  nadal@matchup.com   / password123")

        future_match = Match(
            date=date.today() + timedelta(days=7),
            home_team_id=team1.id,
            away_team_id=team2.id,
            reported_by=None,
            status="pending",
            cancelled=False,
        )
        db.session.add(future_match)
        db.session.commit()
        print(f"📅 Future match created (id={future_match.id}) — use this to test reminders")


if __name__ == "__main__":
    seed_database()
