import pytest
from sqlalchemy.exc import IntegrityError
from datetime import date
from db import db, User, Club, Member, Sport, Ladder, Team, Match, Score

def test_unique_user_club_membership(app):
    """Test if a user can only become a member of the same club once."""
    with app.app_context():
        # 1. Setup: Create a user and a club
        user = User(first_name="Test", last_name="User", email="test1@test.com", password="pw", date_of_birth=date(2000, 1, 1))
        club = Club(name="TC De Uithof")
        db.session.add_all([user, club])
        db.session.commit()

        # 2. Add the membership (first time should succeed)
        member1 = Member(user_id=user.id, club_id=club.id)
        db.session.add(member1)
        db.session.commit()

        # 3. Try to add the exact same membership again
        member2 = Member(user_id=user.id, club_id=club.id)
        db.session.add(member2)

        # This MUST result in an IntegrityError due to our UniqueConstraint
        with pytest.raises(IntegrityError):
            db.session.commit()

        db.session.rollback() # Rollback needed to restore the session for subsequent tests


def test_match_teams_cannot_be_same(app):
    """Test if a match is blocked if the home and away teams are the same."""
    with app.app_context():
        # Setup requirements
        sport = Sport(name="Tennis", team_size=1)
        club = Club(name="TC DubbelFout")
        db.session.add_all([sport, club])
        db.session.commit()

        ladder = Ladder(sport_id=sport.id, club_id=club.id, name="Summer", start_date=date(2024, 1, 1), end_date=date(2024, 12, 31))
        db.session.add(ladder)
        db.session.commit()

        team = Team(ladder_id=ladder.id, name="Team A")
        db.session.add(team)
        db.session.commit()

        # Try to create a match with Team A against Team A
        match = Match(date=date.today(), home_team_id=team.id, away_team_id=team.id)
        db.session.add(match)

        # This MUST fail due to the CheckConstraint('home_team_id != away_team_id')
        with pytest.raises(IntegrityError):
            db.session.commit()

        db.session.rollback()


def test_ladder_dates_check(app):
    """Test if a ladder cannot end before it has started."""
    with app.app_context():
        sport = Sport(name="Padel", team_size=2)
        db.session.add(sport)
        db.session.commit()

        # End date is BEFORE start date
        ladder = Ladder(
            sport_id=sport.id,
            name="Invalid Ladder",
            start_date=date(2024, 12, 31),
            end_date=date(2024, 1, 1) # Error!
        )
        db.session.add(ladder)

        # This MUST fail due to the CheckConstraint('end_date >= start_date')
        with pytest.raises(IntegrityError):
            db.session.commit()

        db.session.rollback()


def test_score_cannot_be_negative(app):
    """Test if negative scores are impossible."""
    with app.app_context():
        # Setup: minimal match requirements (bypassing direct team creation for brevity,
        # but following foreign key constraints properly)
        sport = Sport(name="Squash", team_size=1)
        db.session.add(sport)
        db.session.commit()

        ladder = Ladder(sport_id=sport.id, name="SquashLadder", start_date=date(2024, 1, 1), end_date=date(2024, 12, 31))
        db.session.add(ladder)
        db.session.commit()

        team1 = Team(ladder_id=ladder.id, name="Team 1")
        team2 = Team(ladder_id=ladder.id, name="Team 2")
        db.session.add_all([team1, team2])
        db.session.commit()

        match = Match(date=date.today(), home_team_id=team1.id, away_team_id=team2.id)
        db.session.add(match)
        db.session.commit()

        # Insert a negative score
        score = Score(match_id=match.id, set=1, home_score=-1, away_score=5)
        db.session.add(score)

        # This MUST fail due to CheckConstraint on scores >= 0
        with pytest.raises(IntegrityError):
            db.session.commit()

        db.session.rollback()


def test_not_null_constraints(app):
    """Test if required fields (NOT NULL) are truly required."""
    with app.app_context():
        # Create a user without first_name (which is nullable=False in our db.py)
        user = User(last_name="Doe", email="no_firstname@test.com", password="pw", date_of_birth=date(2000, 1, 1))
        db.session.add(user)

        # This should fail immediately
        with pytest.raises(IntegrityError):
            db.session.commit()

        db.session.rollback()
