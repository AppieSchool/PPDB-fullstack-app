from datetime import date, timedelta
from app import create_app
from db import db, User, Club, Member, Sport, Ladder, Team, TeamMember, Match, Availability
from werkzeug.security import generate_password_hash


def clean_old_test_data():
    """Deletes all old test data in the correct order using flush() calls."""
    print("🧹 Cleaning up old test data...")
    emails = ["home.player.test@gmail.com", "away.player.test@gmail.com"]

    # 1. First, find the club and delete its contents from the bottom up
    old_club = Club.query.filter_by(name="Scheduling Lab").first()
    if old_club:
        ladders = Ladder.query.filter_by(club_id=old_club.id).all()
        for lad in ladders:
            teams = Team.query.filter_by(ladder_id=lad.id).all()
            for t in teams:
                # Delete Matches attached to the team
                Match.query.filter((Match.home_team_id == t.id) | (Match.away_team_id == t.id)).delete()
                # Delete TeamMembers attached to the team
                TeamMember.query.filter_by(team_id=t.id).delete()
                db.session.flush()  # Force SQL execution
                # Now safe to delete the team
                db.session.delete(t)

            db.session.flush()  # Force SQL execution
            # Now safe to delete the ladder
            db.session.delete(lad)

        # Delete the club members
        Member.query.filter_by(club_id=old_club.id).delete()
        db.session.flush()
        # Now safe to delete the club
        db.session.delete(old_club)

    # 2. Next, delete the users and their direct associations
    for email in emails:
        u = User.query.filter_by(email=email).first()
        if u:
            Availability.query.filter_by(user_id=u.id).delete()
            Match.query.filter_by(scheduled_by=u.id).delete()
            Match.query.filter_by(reported_by=u.id).delete()
            db.session.flush()
            db.session.delete(u)

    # 3. Finally, delete the sport
    old_sport = Sport.query.filter_by(name="Singles Tennis").first()
    if old_sport:
        # Check if the sport is still linked to any other ladders (just in case)
        if Ladder.query.filter_by(sport_id=old_sport.id).count() == 0:
            db.session.delete(old_sport)

    db.session.commit()
    print("✨ Cleanup complete!")


def seed_interactive_final():
    app = create_app()
    with app.app_context():
        # Eerst alles schoonmaken
        clean_old_test_data()

        print("🌱 Seeding interactive scheduling test (with a clean slate)...")

        # 1. Create two users with @gmail.com
        users_data = [
            {"email": "home.player.test@gmail.com", "first": "Home", "last": "Player"},
            {"email": "away.player.test@gmail.com", "first": "Away", "last": "Player"}
        ]

        users = []
        for u in users_data:
            user = User(
                first_name=u["first"],
                last_name=u["last"],
                email=u["email"],
                password=generate_password_hash("password123"),
                date_of_birth=date(1990, 1, 1)
            )
            db.session.add(user)
            users.append(user)
        db.session.flush()

        # 2. Setup Club/Ladder/Teams
        club = Club(name="Scheduling Lab", city="Antwerp")
        sport = Sport(name="Singles Tennis", team_size=1)
        db.session.add_all([club, sport])
        db.session.flush()

        ladder = Ladder(
            sport_id=sport.id, club_id=club.id, name="Interactive Ladder",
            start_date=date.today(), end_date=date.today() + timedelta(days=90)
        )
        db.session.add(ladder)
        db.session.flush()

        # 3. Create memberships and teams
        teams = []
        for user in users:
            member = Member(user_id=user.id, club_id=club.id, elo=1000)
            db.session.add(member)
            db.session.flush()

            team = Team(ladder_id=ladder.id, name=f"Team {user.first_name}")
            db.session.add(team)
            db.session.flush()
            db.session.add(TeamMember(team_id=team.id, member_id=member.id))
            teams.append(team)

        # 4. Set MATCHING availability
        test_date = date.today() + timedelta(days=10)
        print(f"📅 Availability set on: {test_date}")
        for user in users:
            db.session.add(Availability(user_id=user.id, date=test_date, is_available=True))

        # 5. Create a PENDING match
        match = Match(
            date=date.today(),
            home_team_id=teams[0].id,
            away_team_id=teams[1].id,
            status="pending",
            scheduled_by=None,
            match_time=None
        )
        db.session.add(match)

        db.session.commit()
        print("\n✅ Seed complete! Database is fresh again.")
        print("-" * 50)
        print(f"1. Login: home.player.test@gmail.com / password123")
        print(f"2. Check your frontend to implement and test the buttons.")
        print("-" * 50)


if __name__ == "__main__":
    seed_interactive_final()