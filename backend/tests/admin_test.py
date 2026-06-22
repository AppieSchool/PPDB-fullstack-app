"""
admin_test.py — Tests for admin endpoints:
- ladder memberships
- kicking users from teams
- admin club/team management
"""

import pytest
from tests.utils import admin_login, make_club, make_ladder, make_member, make_sport, make_team, make_team_member, make_user, register_and_login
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
# GET /admin/users/<id>/ladder-memberships
# ---------------------------------------------------------------------------

class TestLadderMemberships:

    def test_requires_admin(self, client):
        headers = register_and_login(client, "no.admin@gmail.com")
        res = client.get("/api/admin/users/1/ladder-memberships", headers=headers)
        assert res.status_code == 403

    def test_user_with_no_member_returns_empty(self, client, app):
        headers = admin_login(client, app)

        with app.app_context():
            user = make_user("nomember@gmail.com")
            user_id = user.id
            db.session.commit()

        res = client.get(f"/api/admin/users/{user_id}/ladder-memberships", headers=headers)
        assert res.status_code == 200
        assert res.get_json()["memberships"] == []

    def test_returns_memberships(self, client, app):
        headers = admin_login(client, app)

        with app.app_context():
            user = make_user("member@gmail.com")
            user_id = user.id
            club = make_club()
            sport = make_sport()
            ladder = make_ladder(sport.id, club.id)
            member = make_member(user_id, club.id)
            team = make_team(ladder.id)
            team_id = team.id
            make_team_member(team_id, member.id)
            db.session.commit()

        res = client.get(f"/api/admin/users/{user_id}/ladder-memberships", headers=headers)
        data = res.get_json()

        assert res.status_code == 200
        assert data["success"] is True
        assert len(data["memberships"]) == 1
        assert data["memberships"][0]["team_name"] == "Team X"


# ---------------------------------------------------------------------------
# DELETE /admin/users/<id>/teams/<team_id> (kick user)
# ---------------------------------------------------------------------------

class TestKickUserFromTeam:

    def test_requires_admin(self, client):
        headers = register_and_login(client, "no.admin2@gmail.com")
        res = client.delete("/api/admin/users/1/teams/1", headers=headers)
        assert res.status_code == 403

    def test_user_not_in_team(self, client, app):
        headers = admin_login(client, app)

        with app.app_context():
            user = make_user("kickno@gmail.com")
            user_id = user.id
            club = make_club()
            sport = make_sport()
            ladder = make_ladder(sport.id, club.id)
            make_member(user_id, club.id)
            team = make_team(ladder.id)
            team_id = team.id
            db.session.commit()

        res = client.delete(f"/api/admin/users/{user_id}/teams/{team_id}", headers=headers)

        assert res.status_code == 404
        assert res.get_json()["error"] == "User not in this team"

    def test_successful_kick(self, client, app):
        headers = admin_login(client, app)

        with app.app_context():
            user = make_user("kickok@gmail.com")
            user_id = user.id
            club = make_club()
            sport = make_sport()
            ladder = make_ladder(sport.id, club.id)
            member = make_member(user_id, club.id)
            team = make_team(ladder.id)
            team_id = team.id
            make_team_member(team_id, member.id)
            db.session.commit()

        res = client.delete(f"/api/admin/users/{user_id}/teams/{team_id}", headers=headers)

        assert res.status_code == 200
        assert res.get_json()["success"] is True

    def test_team_deleted_when_empty(self, client, app):
        headers = admin_login(client, app)

        with app.app_context():
            user = make_user("kickdelete@gmail.com")
            user_id = user.id
            club = make_club()
            sport = make_sport()
            ladder = make_ladder(sport.id, club.id)
            member = make_member(user_id, club.id)
            team = make_team(ladder.id)
            team_id = team.id
            make_team_member(team_id, member.id)
            db.session.commit()

        client.delete(f"/api/admin/users/{user_id}/teams/{team_id}", headers=headers)

        with app.app_context():
            assert db.session.get(Team, team_id) is None
