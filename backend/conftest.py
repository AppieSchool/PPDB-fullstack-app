import pytest
from app import create_app
from db import (
    db as _db,
    User,
    Member,
    PasswordResetToken,
    Request,
    Availability,
    AvailabilitySlot,
    Score,
    Match,
    TeamMember,
    Team,
    TeamEvent,
    Ladder,
    Sport,
    Club,
)

TEST_DB_CONNSTR = "postgresql+psycopg://app:@localhost:5432/matchup_test"


@pytest.fixture(scope="session")
def app():
    """Create a single Flask app for the entire test session."""
    application = create_app({
        "TESTING": True,
        "SQLALCHEMY_DATABASE_URI": TEST_DB_CONNSTR,
        "DB_CONNSTR": TEST_DB_CONNSTR,
        "MAIL_SUPPRESS_SEND": True,
    })

    with application.app_context():
        _db.drop_all()
        _db.create_all()

    yield application

    with application.app_context():
        _db.session.remove()
        _db.drop_all()


@pytest.fixture()
def client(app):
    return app.test_client()


@pytest.fixture()
def runner(app):
    return app.test_cli_runner()


@pytest.fixture()
def clean_users_db(app):
    """
    Empty all tables via SQLAlchemy (works within the same connection as the app).
    Executed before each test that uses it.
    """
    with app.app_context():
        TeamEvent.query.delete()
        Score.query.delete()
        Match.query.delete()
        TeamMember.query.delete()
        Team.query.delete()
        Ladder.query.delete()
        Sport.query.delete()
        AvailabilitySlot.query.delete()
        Availability.query.delete()
        Club.query.delete()
        PasswordResetToken.query.delete()
        Request.query.delete()
        Member.query.delete()
        User.query.delete()
        _db.session.commit()
    yield
    # Optionally clean up after the test as well
    with app.app_context():
        TeamEvent.query.delete()
        Score.query.delete()
        Match.query.delete()
        TeamMember.query.delete()
        Team.query.delete()
        Ladder.query.delete()
        Sport.query.delete()
        AvailabilitySlot.query.delete()
        Availability.query.delete()
        Club.query.delete()
        PasswordResetToken.query.delete()
        Request.query.delete()
        Member.query.delete()
        User.query.delete()
        _db.session.commit()
