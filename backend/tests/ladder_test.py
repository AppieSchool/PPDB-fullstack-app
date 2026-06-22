"""
ladder_test.py — Tests for ladder endpoints and join_ladder logic.
"""

import pytest
from datetime import date
from flask import g
from tests.utils import make_club, make_ladder, make_member, make_sport, register_and_login
from db import db, User, Club, Member, Sport, Ladder, Team, TeamMember

# ---------------------------------------------------------------------------
# Fixture
# ---------------------------------------------------------------------------

@pytest.fixture(autouse=True)
def clean_db(app):
    with app.app_context():
        TeamMember.query.delete()
        Team.query.delete()
        Ladder.query.delete()
        Sport.query.delete()
        Member.query.delete()
        Club.query.delete()
        User.query.delete()
        db.session.commit()
    yield
    with app.app_context():
        TeamMember.query.delete()
        Team.query.delete()
        Ladder.query.delete()
        Sport.query.delete()
        Member.query.delete()
        Club.query.delete()
        User.query.delete()
        db.session.commit()


# ---------------------------------------------------------------------------
# GET /api/ladders
# ---------------------------------------------------------------------------

class TestGetLadders:

    def test_requires_auth(self, client):
        res = client.get("/api/ladders")
        assert res.status_code == 401

    def test_returns_empty_list(self, client, app):
        headers = register_and_login(client)
        res = client.get("/api/ladders", headers=headers)
        assert res.status_code == 200
        assert res.get_json() == []

    def test_returns_ladder_with_teams(self, client, app):
        headers = register_and_login(client)

        with app.app_context():
            club = make_club()
            sport = make_sport(team_size=2)
            ladder = make_ladder(sport.id, club.id)
            user = db.session.query(User).filter_by(email="user.one@gmail.com").first()
            make_member(user.id, club.id)
            db.session.commit()

        res = client.get("/api/ladders", headers=headers)
        data = res.get_json()

        assert len(data) == 1
        assert data[0]["name"] == "Ladder"
        assert "teams" in data[0]


# ---------------------------------------------------------------------------
# POST /api/ladders/<id>/join
# ---------------------------------------------------------------------------

class TestJoinLadder:

    def test_requires_auth(self, client):
        res = client.post("/api/ladders/1/join")
        assert res.status_code == 401

    def test_not_in_club(self, client, app):
        headers = register_and_login(client)

        with app.app_context():
            sport = make_sport()
            ladder = make_ladder(sport.id)
            ladder_id = ladder.id
            db.session.commit()

        res = client.post(f"/api/ladders/{ladder_id}/join", headers=headers)
        assert res.get_json()["error"] == "not_in_club"

    def test_ladder_not_found(self, client, app):
        headers = register_and_login(client)

        with app.app_context():
            club = make_club()
            user = db.session.query(User).filter_by(email="user.one@gmail.com").first()
            make_member(user.id, club.id)
            db.session.commit()

        res = client.post("/api/ladders/99999/join", headers=headers)
        assert res.status_code == 404
        assert res.get_json()["error"] == "ladder_not_found"

    @pytest.mark.skip(reason="PostgreSQL rejects invalid foreign keys, this database state is impossible.")
    def test_sport_not_found(self, client, app):
        headers = register_and_login(client)

        with app.app_context():
            club = make_club()
            user = db.session.query(User).filter_by(email="user.one@gmail.com").first()
            make_member(user.id, club.id)

            ladder = Ladder(
                sport_id=99999,
                club_id=club.id,
                name="Broken Ladder",
                start_date=date.today(),
                end_date=date.today(),
            )
            ladder_id = ladder.id
            db.session.add(ladder)
            db.session.commit()

        res = client.post(f"/api/ladders/{ladder_id}/join", headers=headers)
        assert res.status_code == 404
        assert res.get_json()["error"] == "sport_not_found"

    def test_team_required_for_doubles(self, client, app):
        headers = register_and_login(client)

        with app.app_context():
            club = make_club()
            sport = make_sport(team_size=2)
            ladder = make_ladder(sport.id, club.id)
            ladder_id = ladder.id

            user = db.session.query(User).filter_by(email="user.one@gmail.com").first()
            make_member(user.id, club.id)
            db.session.commit()

        res = client.post(f"/api/ladders/{ladder_id}/join", headers=headers)
        assert res.status_code == 400
        assert res.get_json()["error"] == "team_required"

    def test_success_join_creates_team(self, client, app):
        headers = register_and_login(client)

        with app.app_context():
            club = make_club()
            sport = make_sport(team_size=1)
            ladder = make_ladder(sport.id, club.id)
            ladder_id = ladder.id

            user = db.session.query(User).filter_by(email="user.one@gmail.com").first()
            make_member(user.id, club.id)
            db.session.commit()

        res = client.post(f"/api/ladders/{ladder_id}/join", headers=headers)
        data = res.get_json()

        assert res.status_code == 200
        assert data["success"] is True
        assert data["message"] == "joined_ladder"

    def test_prevents_double_join(self, client, app):
        headers = register_and_login(client)

        with app.app_context():
            club = make_club()
            sport = make_sport(team_size=1)
            ladder = make_ladder(sport.id, club.id)
            ladder_id = ladder.id

            user = db.session.query(User).filter_by(email="user.one@gmail.com").first()
            member = make_member(user.id, club.id)

            team = Team(name="Solo Team", ladder_id=ladder_id, created_at=date.today())
            db.session.add(team)
            db.session.flush()

            db.session.add(TeamMember(team_id=team.id, member_id=member.id))
            db.session.commit()

        res = client.post(f"/api/ladders/{ladder_id}/join", headers=headers)

        assert res.status_code == 400
        assert res.get_json()["error"] == "already_in_ladder"
