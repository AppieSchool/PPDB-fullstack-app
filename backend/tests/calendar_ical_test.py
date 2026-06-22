import pytest
from sqlalchemy import text

from tests.utils import auth_header, create_friendly_calendar_data
from db import db


@pytest.fixture(autouse=True)
def clean_db(app):
    with app.app_context():
        db.session.execute(
            text(
                """
                TRUNCATE TABLE
                    friendly_match_set,
                    friendly_match_player,
                    friendly_match,
                    sport,
                    users
                RESTART IDENTITY CASCADE
                """
            )
        )
        db.session.commit()
    yield
    with app.app_context():
        db.session.execute(
            text(
                """
                TRUNCATE TABLE
                    friendly_match_set,
                    friendly_match_player,
                    friendly_match,
                    sport,
                    users
                RESTART IDENTITY CASCADE
                """
            )
        )
        db.session.commit()


def test_calendar_response_includes_subscription_feed_url(client, app):
    user_auth, feed_token = create_friendly_calendar_data(app)

    response = client.get("/api/calendar", headers=auth_header(user_auth))

    assert response.status_code == 200
    body = response.get_json()
    assert body["calendar_feed_url"].endswith(f"/api/calendar/feed/{feed_token}.ics")


def test_authenticated_calendar_ics_download(client, app):
    user_auth, _ = create_friendly_calendar_data(app)

    response = client.get("/api/calendar.ics", headers=auth_header(user_auth))

    assert response.status_code == 200
    assert response.mimetype == "text/calendar"
    text_body = response.get_data(as_text=True)
    assert "BEGIN:VCALENDAR" in text_body
    assert "BEGIN:VEVENT" in text_body
    assert "UID:friendly-1@matchup" in text_body
    assert "DTEND:" in text_body


def test_public_calendar_feed_uses_token(client, app):
    _, feed_token = create_friendly_calendar_data(app)

    response = client.get(f"/api/calendar/feed/{feed_token}.ics")

    assert response.status_code == 200
    assert response.mimetype == "text/calendar"
    assert "Friendly match" in response.get_data(as_text=True)


def test_public_calendar_feed_rejects_unknown_token(client):
    response = client.get("/api/calendar/feed/not-real.ics")

    assert response.status_code == 404
