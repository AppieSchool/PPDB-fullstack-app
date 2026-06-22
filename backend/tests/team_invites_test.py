import pytest
from flask import g
from db import db, TeamMember, TeamEvent
from teams import invite_player, respond_to_invite
from tests.utils import make_user, make_club, make_sport, make_ladder, make_member, make_team, auth_header

@pytest.fixture
def setup_data(app, clean_users_db):
    with app.app_context():
        u1 = make_user("u1@gmail.com", first_name="User", last_name="One")
        u2 = make_user("u2@gmail.com", first_name="User", last_name="Two")
        u3 = make_user("u3@gmail.com", first_name="User", last_name="Three")

        club = make_club()
        sport = make_sport(team_size=2)
        ladder = make_ladder(sport.id, club.id)

        m1 = make_member(u1.id, club.id)
        m2 = make_member(u2.id, club.id)
        m3 = make_member(u3.id, club.id)

        team = make_team(ladder.id, "Team Alpha")
        TeamMember.query.filter_by(team_id=team.id).delete()

        tm1 = TeamMember(team_id=team.id, member_id=m1.id)
        db.session.add(tm1)
        db.session.commit()

        return {
            "u1_id": u1.id, "u2_id": u2.id, "u3_id": u3.id,
            "u1_email": u1.email, "u2_email": u2.email,
            "m1_id": m1.id, "m2_id": m2.id, "m3_id": m3.id,
            "team_id": team.id, "ladder_id": ladder.id
        }

def test_invite_and_accept(app, setup_data):
    with app.app_context():
        g.current_user = {"sub": str(setup_data["u1_id"])}

        res = invite_player(setup_data["team_id"], setup_data["u2_id"])
        assert res["success"] is True

        event = TeamEvent.query.filter_by(action="invite", status="pending").first()
        assert event is not None

        g.current_user = {"sub": str(setup_data["u2_id"])}
        res_accept = respond_to_invite(event.id, "accept")
        assert res_accept["success"] is True
        assert event.status == "accepted"

        tm = TeamMember.query.filter_by(team_id=setup_data["team_id"], member_id=setup_data["m2_id"]).first()
        assert tm is not None

def test_invite_reject(app, setup_data):
    with app.app_context():
        g.current_user = {"sub": str(setup_data["u1_id"])}

        invite_player(setup_data["team_id"], setup_data["u2_id"])
        event = TeamEvent.query.filter_by(action="invite").first()

        g.current_user = {"sub": str(setup_data["u2_id"])}
        res_reject = respond_to_invite(event.id, "reject")
        assert res_reject["success"] is True
        assert event.status == "rejected"

        tm = TeamMember.query.filter_by(team_id=setup_data["team_id"], member_id=setup_data["m2_id"]).first()
        assert tm is None

def test_api_invite_flow(client, app, setup_data):
    h1 = auth_header(client, email=setup_data["u1_email"], password="password123")
    h2 = auth_header(client, email=setup_data["u2_email"], password="password123")

    res = client.post(f"/api/teams/{setup_data['team_id']}/invite", json={"user_id": setup_data["u2_id"]}, headers=h1)
    assert res.status_code == 200

    res_notif = client.get("/api/notifications", headers=h2)
    notifs = res_notif.get_json()
    assert any(n["type"] == "team_invite" for n in notifs)

    event_id = next(n["id"] for n in notifs if n["type"] == "team_invite")

    res_resp = client.post(f"/api/teams/invites/{event_id}/respond", json={"action": "accept"}, headers=h2)
    assert res_resp.status_code == 200

    with app.app_context():
        count = TeamMember.query.filter_by(team_id=setup_data["team_id"]).count()
        assert count == 2

def test_invite_validation(app, setup_data):
    with app.app_context():
        g.current_user = {"sub": str(setup_data["u1_id"])}

        res = invite_player(setup_data["team_id"], setup_data["u1_id"])
        assert res["success"] is False
        assert res["error"] == "player_already_in_ladder"

        invite_player(setup_data["team_id"], setup_data["u2_id"])
        res_dup = invite_player(setup_data["team_id"], setup_data["u2_id"])
        assert res_dup["success"] is False
        assert res_dup["error"] == "player_already_invited"
