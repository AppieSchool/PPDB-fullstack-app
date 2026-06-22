"""
notifications_test.py — Tests for the notification endpoints.

  GET  /api/notifications
  PATCH /api/notifications/read
  DELETE /api/notifications/<type>/<id>

"""

from datetime import date, datetime
import pytest
from tests.utils import (
    auth_header,
    make_club,
    make_club_with_admin,
    make_member,
    make_team_event,
    make_user,
    register_and_login,
)
from db import (
    db, User, Club, ClubRequest, Member, Sport, Ladder, Team, JoinRequest, TeamEvent,
    TeamMember, Match, FriendlyMatch, FriendlyMatchPlayer, FriendlyMatchSet,
)

pytestmark = pytest.mark.usefixtures("clean_db")


# Fixture

@pytest.fixture()
def clean_db(app):
    _wipe(app)
    yield
    _wipe(app)


def _wipe(app):
    with app.app_context():
        for model in (
            TeamEvent, JoinRequest, Match, TeamMember, Team, Ladder, Member,
            FriendlyMatchSet, FriendlyMatchPlayer, FriendlyMatch, Sport,
            ClubRequest, Club, User,
        ):
            db.session.query(model).delete()
        db.session.commit()


def make_friendly_invite(app, target_id, creator_email="friendly.creator@gmail.com"):
    with app.app_context():
        creator = make_user(creator_email, first_name="Friendly", last_name="Creator")
        sport = Sport(name=f"Tennis {creator.id}", team_size=1)
        db.session.add(sport)
        db.session.flush()

        match = FriendlyMatch(
            sport_id=sport.id,
            created_by=creator.id,
            played_at=datetime(2026, 6, 1, 18, 0, 0),
            duration_minutes=90,
            status="pending",
        )
        db.session.add(match)
        db.session.flush()
        db.session.add_all([
            FriendlyMatchPlayer(
                friendly_match_id=match.id,
                user_id=creator.id,
                side="A",
                response_status="accepted",
                responded_at=datetime(2026, 5, 22, 12, 0, 0),
            ),
            FriendlyMatchPlayer(
                friendly_match_id=match.id,
                user_id=target_id,
                side="B",
                response_status="pending",
            ),
        ])
        db.session.commit()
        return match.id


# GET /api/notifications

def test_get_notifications_requires_auth(client):
    assert client.get("/api/notifications").status_code == 401


def test_get_notifications_empty_for_plain_user(client):
    headers = register_and_login(client, "plain.user@gmail.com")
    res = client.get("/api/notifications", headers=headers)
    assert res.status_code == 200
    assert res.get_json() == []


def test_club_admin_sees_pending_join_request(client, app):
    headers = register_and_login(client, "admin@gmail.com", first="Admin", last="A")

    with app.app_context():
        admin = User.query.filter_by(email="admin@gmail.com").first()
        club = make_club_with_admin(admin)
        requester = make_user("bob@gmail.com", first_name="Bob", last_name="Smith")
        db.session.add(JoinRequest(
            user_id=requester.id, club_id=club.id,
            motivation="", status="pending", created_at=date.today(),
        ))
        db.session.commit()

    data = client.get("/api/notifications", headers=headers).get_json()
    assert len(data) == 1
    assert data[0]["id"] is not None
    assert data[0]["type"] == "join_request"
    assert "Bob Smith" in data[0]["message"]


def test_resubmitted_join_request_is_visible_again(client, app):
    with app.app_context():
        admin = make_user("resub.admin@gmail.com", first_name="Admin", last_name="Again")
        requester = make_user("resub.requester@gmail.com", first_name="Retry", last_name="Person")
        club = make_club("Retry Club", "Brussels")
        make_member(admin.id, club.id, is_admin=True)
        old_request = JoinRequest(
            user_id=requester.id,
            club_id=club.id,
            motivation="old",
            status="rejected",
            created_at=date.today(),
            seen=True,
        )
        db.session.add(old_request)
        db.session.commit()
        club_id = club.id
        admin_headers = auth_header({
            "id": admin.id,
            "email": admin.email,
            "first_name": admin.first_name,
            "is_admin": admin.is_admin,
        })
        requester_headers = auth_header({
            "id": requester.id,
            "email": requester.email,
            "first_name": requester.first_name,
            "is_admin": requester.is_admin,
        })

    resubmit = client.post(
        f"/api/clubs/{club_id}/join-request",
        json={"motivation": "trying again"},
        headers=requester_headers,
    )
    assert resubmit.status_code == 201

    data = client.get("/api/notifications", headers=admin_headers).get_json()
    assert any(n["type"] == "join_request" and "Retry Person" in n["message"] for n in data)


def test_site_admin_sees_pending_club_request(client, app):
    with app.app_context():
        site_admin = make_user("site.admin@gmail.com", first_name="Site", last_name="Admin", is_admin=True)
        requester = make_user("club.requester@gmail.com", first_name="Club", last_name="Maker")
        db.session.add(ClubRequest(
            user_id=requester.id,
            club_name="Padel House",
            city="Gent",
            motivation="Need courts",
            status="pending",
            created_at=date.today(),
        ))
        db.session.commit()
        headers = auth_header({
            "id": site_admin.id,
            "email": site_admin.email,
            "first_name": site_admin.first_name,
            "is_admin": True,
        })

    data = client.get("/api/notifications", headers=headers).get_json()
    assert len(data) == 1
    assert data[0]["type"] == "club_request"
    assert "Club Maker" in data[0]["message"]
    assert "Padel House" in data[0]["message"]


def test_non_pending_join_requests_not_shown(client, app):
    """Approved and rejected join requests must not appear."""
    headers = register_and_login(client, "admin2@gmail.com", first="Admin", last="B")

    with app.app_context():
        admin = User.query.filter_by(email="admin2@gmail.com").first()
        club = make_club_with_admin(admin)
        for status in ("approved", "rejected"):
            u = make_user(f"{status}.user@gmail.com")
            db.session.add(JoinRequest(
                user_id=u.id, club_id=club.id,
                motivation="", status=status, created_at=date.today(),
            ))
        db.session.commit()

    assert client.get("/api/notifications", headers=headers).get_json() == []


def test_unread_team_event_shown(client, app):
    headers = register_and_login(client, "target@gmail.com", first="Target", last="T")

    with app.app_context():
        target_id = User.query.filter_by(email="target@gmail.com").first().id

    make_team_event(app, target_id, "actor@gmail.com")

    data = client.get("/api/notifications", headers=headers).get_json()
    assert len(data) == 1
    assert data[0]["type"] == "team_event"


def test_already_read_team_event_not_shown(client, app):
    headers = register_and_login(client, "target2@gmail.com", first="Target", last="U")

    with app.app_context():
        target_id = User.query.filter_by(email="target2@gmail.com").first().id

    make_team_event(app, target_id, "actor2@gmail.com", read=True)

    assert client.get("/api/notifications", headers=headers).get_json() == []


def test_pending_team_invite_shown_even_if_read(client, app):
    headers = register_and_login(client, "pending.invite@gmail.com", first="Pending", last="Invite")

    with app.app_context():
        target_id = User.query.filter_by(email="pending.invite@gmail.com").first().id

    make_team_event(app, target_id, "actor.read.invite@gmail.com", read=True)

    with app.app_context():
        event = TeamEvent.query.filter_by(target_id=target_id).first()
        event.action = "invite"
        event.status = "pending"
        db.session.commit()

    data = client.get("/api/notifications", headers=headers).get_json()
    assert len(data) == 1
    assert data[0]["type"] == "team_invite"


def test_pending_friendly_match_invite_shown(client, app):
    headers = register_and_login(client, "friendly.target@gmail.com", first="Friendly", last="Target")

    with app.app_context():
        target_id = User.query.filter_by(email="friendly.target@gmail.com").first().id

    make_friendly_invite(app, target_id)

    data = client.get("/api/notifications", headers=headers).get_json()
    assert len(data) == 1
    assert data[0]["id"] is not None
    assert data[0]["type"] == "friendly_match_invite"
    assert "Friendly Creator" in data[0]["message"]
    assert "friendly Tennis" in data[0]["message"]


# PATCH /api/notifications/read

def test_mark_read_requires_auth(client):
    assert client.patch("/api/notifications/read").status_code == 401


def test_mark_read_returns_ok(client):
    headers = register_and_login(client, "reader@gmail.com")
    res = client.patch("/api/notifications/read", headers=headers)
    assert res.status_code == 200
    assert res.get_json().get("ok") is True


def test_mark_read_clears_team_events(client, app):
    headers = register_and_login(client, "clearer@gmail.com", first="Clear", last="C")

    with app.app_context():
        target_id = User.query.filter_by(email="clearer@gmail.com").first().id

    make_team_event(app, target_id, "actor3@gmail.com")

    assert len(client.get("/api/notifications", headers=headers).get_json()) == 1
    client.patch("/api/notifications/read", headers=headers)
    assert client.get("/api/notifications", headers=headers).get_json() == []


def test_mark_read_does_not_clear_join_request_notifications(client, app):
    """PATCH only marks TeamEvents as read; join-request notifications are live queries."""
    headers = register_and_login(client, "admin3@gmail.com", first="Admin", last="C")

    with app.app_context():
        admin = User.query.filter_by(email="admin3@gmail.com").first()
        club = make_club_with_admin(admin)
        requester = make_user("req@gmail.com")
        db.session.add(JoinRequest(
            user_id=requester.id, club_id=club.id,
            motivation="", status="pending", created_at=date.today(),
        ))
        db.session.commit()

    client.patch("/api/notifications/read", headers=headers)

    data = client.get("/api/notifications", headers=headers).get_json()
    assert any(n["type"] == "join_request" for n in data)


# DELETE /api/notifications/<type>/<id>

def test_delete_notification_requires_auth(client):
    assert client.delete("/api/notifications/team_event/1").status_code == 401


def test_delete_team_event_notification_hides_it(client, app):
    headers = register_and_login(client, "delete.event@gmail.com", first="Delete", last="E")

    with app.app_context():
        target_id = User.query.filter_by(email="delete.event@gmail.com").first().id

    make_team_event(app, target_id, "actor4@gmail.com")

    with app.app_context():
        event = TeamEvent.query.filter_by(target_id=target_id).first()
        event_id = event.id

    res = client.delete(f"/api/notifications/team_event/{event_id}", headers=headers)
    assert res.status_code == 200
    assert res.get_json().get("ok") is True
    assert client.get("/api/notifications", headers=headers).get_json() == []

    with app.app_context():
        assert db.session.get(TeamEvent, event_id).read is True


def test_delete_pending_invite_notification_hides_it(client, app):
    headers = register_and_login(client, "delete.invite@gmail.com", first="Delete", last="I")

    with app.app_context():
        target_id = User.query.filter_by(email="delete.invite@gmail.com").first().id

    make_team_event(app, target_id, "actor5@gmail.com")

    with app.app_context():
        event = TeamEvent.query.filter_by(target_id=target_id).first()
        event.action = "invite"
        event.status = "pending"
        event_id = event.id
        db.session.commit()

    data = client.get("/api/notifications", headers=headers).get_json()
    assert any(n["type"] == "team_invite" for n in data)

    res = client.delete(f"/api/notifications/team_invite/{event_id}", headers=headers)
    assert res.status_code == 200
    assert client.get("/api/notifications", headers=headers).get_json() == []


def test_delete_join_request_notification_hides_alert_only(client, app):
    headers = register_and_login(client, "delete.admin@gmail.com", first="Admin", last="D")

    with app.app_context():
        admin = User.query.filter_by(email="delete.admin@gmail.com").first()
        club = make_club_with_admin(admin)
        requester = make_user("delete.req@gmail.com")
        join_request = JoinRequest(
            user_id=requester.id,
            club_id=club.id,
            motivation="",
            status="pending",
            created_at=date.today(),
        )
        db.session.add(join_request)
        db.session.commit()
        request_id = join_request.id

    assert len(client.get("/api/notifications", headers=headers).get_json()) == 1

    res = client.delete(f"/api/notifications/join_request/{request_id}", headers=headers)
    assert res.status_code == 200
    assert client.get("/api/notifications", headers=headers).get_json() == []

    with app.app_context():
        join_request = db.session.get(JoinRequest, request_id)
        assert join_request.status == "pending"
        assert join_request.seen is True


def test_delete_club_request_notification_hides_alert_only(client, app):
    with app.app_context():
        site_admin = make_user("delete.site.admin@gmail.com", first_name="Site", last_name="Admin", is_admin=True)
        requester = make_user("delete.club.req@gmail.com", first_name="Delete", last_name="Club")
        club_request = ClubRequest(
            user_id=requester.id,
            club_name="Hidden Club",
            city="Antwerp",
            motivation="",
            status="pending",
            created_at=date.today(),
        )
        db.session.add(club_request)
        db.session.commit()
        request_id = club_request.id
        headers = auth_header({
            "id": site_admin.id,
            "email": site_admin.email,
            "first_name": site_admin.first_name,
            "is_admin": True,
        })

    assert len(client.get("/api/notifications", headers=headers).get_json()) == 1

    res = client.delete(f"/api/notifications/club_request/{request_id}", headers=headers)
    assert res.status_code == 200
    assert client.get("/api/notifications", headers=headers).get_json() == []

    with app.app_context():
        club_request = db.session.get(ClubRequest, request_id)
        assert club_request.status == "pending"
        assert club_request.seen is True


def test_delete_friendly_match_invite_notification_hides_alert_only(client, app):
    headers = register_and_login(client, "delete.friendly@gmail.com", first="Friendly", last="Delete")

    with app.app_context():
        target_id = User.query.filter_by(email="delete.friendly@gmail.com").first().id

    make_friendly_invite(app, target_id, "friendly.delete.creator@gmail.com")

    data = client.get("/api/notifications", headers=headers).get_json()
    invite_notification = next(n for n in data if n["type"] == "friendly_match_invite")
    invite_id = invite_notification["id"]

    res = client.delete(f"/api/notifications/friendly_match_invite/{invite_id}", headers=headers)
    assert res.status_code == 200
    assert client.get("/api/notifications", headers=headers).get_json() == []

    with app.app_context():
        invite = db.session.get(FriendlyMatchPlayer, invite_id)
        assert invite.response_status == "pending"
        assert invite.notification_dismissed is True
