from datetime import datetime, timedelta
import pytest
from sqlalchemy import text

from tests.utils import auth_header, future_played_at, make_sport, make_user
from db import (
    db,
    FriendlyMatch,
    FriendlyMatchPlayer,
    FriendlyMatchSet,
)

@pytest.fixture(autouse=True)
def clean_db(app):
    """Reset all tables touched by the friendly-match tests."""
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


# ---------------------------------------------------------------------------
# GET /api/friendly-matches/sports
# ---------------------------------------------------------------------------


def test_get_friendly_match_sports_returns_tennis_and_padel(client, app):
    with app.app_context():
        user = make_user("sports@test.com")
        tennis = make_sport("Tennis", 1)
        padel = make_sport("Padel", 2)
        chess = make_sport("Chess", 4)
        user_auth = {"id": user.id, "email": user.email, "first_name": user.first_name, "is_admin": user.is_admin}
        tennis_id = tennis.id
        padel_id = padel.id
        db.session.commit()

    response = client.get(
        "/api/friendly-matches/sports",
        headers=auth_header(user_auth),
    )

    assert response.status_code == 200
    body = response.get_json()
    assert body["success"] is True
    assert body["sports"] == [
        {"id": tennis_id, "name": "Tennis", "team_size": 1},
        {"id": padel_id, "name": "Padel", "team_size": 2},
    ]


# ---------------------------------------------------------------------------
# GET /api/friendly-matches/candidates
# ---------------------------------------------------------------------------


def test_get_friendly_match_candidates_excludes_current_user(client, app):
    with app.app_context():
        current = make_user("current@test.com", first_name="Current", last_name="User")
        other_a = make_user("other-a@test.com", first_name="Anna", last_name="B")
        other_b = make_user("other-b@test.com", first_name="Bob", last_name="A")
        current_auth = {"id": current.id, "email": current.email, "first_name": current.first_name, "is_admin": current.is_admin}
        current_id = current.id
        other_a_id = other_a.id
        other_b_id = other_b.id
        db.session.commit()

    response = client.get(
        "/api/friendly-matches/candidates",
        headers=auth_header(current_auth),
    )

    assert response.status_code == 200
    body = response.get_json()
    assert body["success"] is True
    ids = [candidate["id"] for candidate in body["candidates"]]
    assert current_id not in ids
    assert set(ids) == {other_a_id, other_b_id}


# ---------------------------------------------------------------------------
# POST /api/friendly-matches
# ---------------------------------------------------------------------------


def test_create_friendly_match_tennis_success(client, app):
    with app.app_context():
        creator = make_user("creator@test.com", first_name="Cre", last_name="Ator")
        opponent = make_user("opponent@test.com", first_name="Opp", last_name="One")
        tennis = make_sport("Tennis", 1)
        creator_auth = {"id": creator.id, "email": creator.email, "first_name": creator.first_name, "is_admin": creator.is_admin}
        opponent_id = opponent.id
        creator_id = creator.id
        tennis_id = tennis.id
        db.session.commit()

    payload = {
        "sport_id": tennis_id,
        "played_at": future_played_at(),
        "duration_minutes": 120,
        "players": [
            {"user_id": creator_id, "side": "A"},
            {"user_id": opponent_id, "side": "B"},
        ],
        "rules_text": "Best of 3",
        "notes": "Friendly evening match",
    }

    response = client.post(
        "/api/friendly-matches",
        json=payload,
        headers=auth_header(creator_auth),
    )

    assert response.status_code == 201
    body = response.get_json()
    assert body["success"] is True
    assert body["friendly_match"]["status"] == "pending"
    assert body["friendly_match"]["sport"]["team_size"] == 1
    assert len(body["friendly_match"]["players"]) == 2
    assert len(body["friendly_match"]["responses"]) == 2
    assert body["friendly_match"]["my_response"]["status"] == "accepted"
    assert body["friendly_match"]["rules_text"] == "Best of 3"
    assert body["friendly_match"]["notes"] == "Friendly evening match"
    assert body["friendly_match"]["duration_minutes"] == 120

    response_statuses = {
        response["user_id"]: response["status"]
        for response in body["friendly_match"]["responses"]
    }
    assert response_statuses == {
        creator_id: "accepted",
        opponent_id: "pending",
    }


def test_create_friendly_match_rejects_invalid_duration(client, app):
    with app.app_context():
        creator = make_user("duration_creator@test.com")
        opponent = make_user("duration_opponent@test.com")
        tennis = make_sport("Tennis", 1)
        creator_auth = {"id": creator.id, "email": creator.email, "first_name": creator.first_name, "is_admin": creator.is_admin}
        creator_id = creator.id
        opponent_id = opponent.id
        tennis_id = tennis.id
        db.session.commit()

    response = client.post(
        "/api/friendly-matches",
        json={
            "sport_id": tennis_id,
            "played_at": future_played_at(),
            "duration_minutes": 17,
            "players": [
                {"user_id": creator_id, "side": "A"},
                {"user_id": opponent_id, "side": "B"},
            ],
        },
        headers=auth_header(creator_auth),
    )

    assert response.status_code == 400
    assert response.get_json()["error"] == "invalid_duration_minutes"


def test_create_friendly_match_rejects_when_creator_not_in_players(client, app):
    with app.app_context():
        creator = make_user("creator_missing@test.com")
        teammate = make_user("creator_missing_team@test.com")
        opponent = make_user("creator_missing_opp@test.com")
        tennis = make_sport("Tennis", 1)
        creator_auth = {"id": creator.id, "email": creator.email, "first_name": creator.first_name, "is_admin": creator.is_admin}
        teammate_id = teammate.id
        opponent_id = opponent.id
        tennis_id = tennis.id
        db.session.commit()

    response = client.post(
        "/api/friendly-matches",
        json={
            "sport_id": tennis_id,
            "played_at": future_played_at(),
            "players": [
                {"user_id": teammate_id, "side": "A"},
                {"user_id": opponent_id, "side": "B"},
            ],
        },
        headers=auth_header(creator_auth),
    )

    assert response.status_code == 400
    assert response.get_json()["error"] == "creator_must_be_player"


def test_create_friendly_match_padel_success(client, app):
    with app.app_context():
        creator = make_user("padel_creator@test.com")
        u2 = make_user("padel_u2@test.com")
        u3 = make_user("padel_u3@test.com")
        u4 = make_user("padel_u4@test.com")
        padel = make_sport("Padel", 2)
        creator_auth = {"id": creator.id, "email": creator.email, "first_name": creator.first_name, "is_admin": creator.is_admin}
        creator_id = creator.id
        u2_id = u2.id
        u3_id = u3.id
        u4_id = u4.id
        padel_id = padel.id
        db.session.commit()

    payload = {
        "sport_id": padel_id,
        "played_at": future_played_at(),
        "players": [
            {"user_id": creator_id, "side": "A"},
            {"user_id": u2_id, "side": "A"},
            {"user_id": u3_id, "side": "B"},
            {"user_id": u4_id, "side": "B"},
        ],
    }

    response = client.post(
        "/api/friendly-matches",
        json=payload,
        headers=auth_header(creator_auth),
    )

    assert response.status_code == 201
    body = response.get_json()
    assert body["friendly_match"]["sport"]["team_size"] == 2
    assert len(body["friendly_match"]["players"]) == 4


def test_create_friendly_match_tennis_allows_flexible_format(client, app):
    with app.app_context():
        creator = make_user("flex_creator@test.com")
        teammate = make_user("flex_teammate@test.com")
        opp1 = make_user("flex_opp1@test.com")
        opp2 = make_user("flex_opp2@test.com")
        tennis = make_sport("Tennis", 1)
        creator_auth = {"id": creator.id, "email": creator.email, "first_name": creator.first_name, "is_admin": creator.is_admin}
        creator_id = creator.id
        teammate_id = teammate.id
        opp1_id = opp1.id
        opp2_id = opp2.id
        tennis_id = tennis.id
        db.session.commit()

    response = client.post(
        "/api/friendly-matches",
        json={
            "sport_id": tennis_id,
            "played_at": future_played_at(),
            "players": [
                {"user_id": creator_id, "side": "A"},
                {"user_id": teammate_id, "side": "A"},
                {"user_id": opp1_id, "side": "B"},
                {"user_id": opp2_id, "side": "B"},
            ],
        },
        headers=auth_header(creator_auth),
    )

    assert response.status_code == 201
    body = response.get_json()
    assert len(body["friendly_match"]["players"]) == 4


def test_create_friendly_match_rejects_without_opponent(client, app):
    with app.app_context():
        creator = make_user("creator_validation@test.com")
        opponent = make_user("opponent_validation@test.com")
        tennis = make_sport("Tennis", 1)
        creator_auth = {"id": creator.id, "email": creator.email, "first_name": creator.first_name, "is_admin": creator.is_admin}
        creator_id = creator.id
        opponent_id = opponent.id
        tennis_id = tennis.id
        db.session.commit()

    response = client.post(
        "/api/friendly-matches",
        json={
            "sport_id": tennis_id,
            "played_at": future_played_at(),
            "players": [{"user_id": creator_id, "side": "A"}],
        },
        headers=auth_header(creator_auth),
    )

    assert response.status_code == 400
    assert response.get_json()["error"] == "opponent_required"


def test_create_friendly_match_rejects_duplicate_user(client, app):
    with app.app_context():
        creator = make_user("creator_duplicate@test.com")
        opponent = make_user("opponent_duplicate@test.com")
        tennis = make_sport("Tennis", 1)
        creator_auth = {"id": creator.id, "email": creator.email, "first_name": creator.first_name, "is_admin": creator.is_admin}
        creator_id = creator.id
        tennis_id = tennis.id
        db.session.commit()

    response = client.post(
        "/api/friendly-matches",
        json={
            "sport_id": tennis_id,
            "played_at": future_played_at(),
            "players": [
                {"user_id": creator_id, "side": "A"},
                {"user_id": creator_id, "side": "B"},
            ],
        },
        headers=auth_header(creator_auth),
    )

    assert response.status_code == 400
    assert response.get_json()["error"] == "duplicate_user"


def test_create_friendly_match_rejects_past_played_at(client, app):
    with app.app_context():
        creator = make_user("creator_past_time@test.com")
        opponent = make_user("opponent_past_time@test.com")
        tennis = make_sport("Tennis", 1)
        creator_auth = {"id": creator.id, "email": creator.email, "first_name": creator.first_name, "is_admin": creator.is_admin}
        creator_id = creator.id
        opponent_id = opponent.id
        tennis_id = tennis.id
        db.session.commit()

    response = client.post(
        "/api/friendly-matches",
        json={
            "sport_id": tennis_id,
            "played_at": (datetime.now() - timedelta(days=1)).isoformat(),
            "players": [
                {"user_id": creator_id, "side": "A"},
                {"user_id": opponent_id, "side": "B"},
            ],
        },
        headers=auth_header(creator_auth),
    )

    assert response.status_code == 400
    assert response.get_json()["error"] == "played_at_must_be_future"


def test_create_friendly_match_rejects_more_than_two_players_on_side_a(client, app):
    with app.app_context():
        creator = make_user("creator_side_a_limit@test.com")
        teammate1 = make_user("side_a_limit_1@test.com")
        teammate2 = make_user("side_a_limit_2@test.com")
        opponent = make_user("side_a_limit_opp@test.com")
        tennis = make_sport("Tennis", 1)
        creator_auth = {"id": creator.id, "email": creator.email, "first_name": creator.first_name, "is_admin": creator.is_admin}
        creator_id = creator.id
        teammate1_id = teammate1.id
        teammate2_id = teammate2.id
        opponent_id = opponent.id
        tennis_id = tennis.id
        db.session.commit()

    response = client.post(
        "/api/friendly-matches",
        json={
            "sport_id": tennis_id,
            "played_at": future_played_at(),
            "players": [
                {"user_id": creator_id, "side": "A"},
                {"user_id": teammate1_id, "side": "A"},
                {"user_id": teammate2_id, "side": "A"},
                {"user_id": opponent_id, "side": "B"},
            ],
        },
        headers=auth_header(creator_auth),
    )

    assert response.status_code == 400
    assert response.get_json()["error"] == "side_a_too_large"


def test_create_friendly_match_rejects_more_than_two_players_on_side_b(client, app):
    with app.app_context():
        creator = make_user("creator_side_b_limit@test.com")
        opp1 = make_user("side_b_limit_1@test.com")
        opp2 = make_user("side_b_limit_2@test.com")
        opp3 = make_user("side_b_limit_3@test.com")
        tennis = make_sport("Tennis", 1)
        creator_auth = {"id": creator.id, "email": creator.email, "first_name": creator.first_name, "is_admin": creator.is_admin}
        creator_id = creator.id
        opp1_id = opp1.id
        opp2_id = opp2.id
        opp3_id = opp3.id
        tennis_id = tennis.id
        db.session.commit()

    response = client.post(
        "/api/friendly-matches",
        json={
            "sport_id": tennis_id,
            "played_at": future_played_at(),
            "players": [
                {"user_id": creator_id, "side": "A"},
                {"user_id": opp1_id, "side": "B"},
                {"user_id": opp2_id, "side": "B"},
                {"user_id": opp3_id, "side": "B"},
            ],
        },
        headers=auth_header(creator_auth),
    )

    assert response.status_code == 400
    assert response.get_json()["error"] == "side_b_too_large"


def test_create_friendly_match_rejects_invalid_side(client, app):
    with app.app_context():
        creator = make_user("creator_side@test.com")
        opponent = make_user("opponent_side@test.com")
        tennis = make_sport("Tennis", 1)
        creator_auth = {"id": creator.id, "email": creator.email, "first_name": creator.first_name, "is_admin": creator.is_admin}
        creator_id = creator.id
        opponent_id = opponent.id
        tennis_id = tennis.id
        db.session.commit()

    response = client.post(
        "/api/friendly-matches",
        json={
            "sport_id": tennis_id,
            "played_at": future_played_at(),
            "players": [
                {"user_id": creator_id, "side": "X"},
                {"user_id": opponent_id, "side": "B"},
            ],
        },
        headers=auth_header(creator_auth),
    )

    assert response.status_code == 400
    assert response.get_json()["error"] == "invalid_side"


def test_create_friendly_match_unknown_sport_returns_404(client, app):
    with app.app_context():
        creator = make_user("creator_unknown_sport@test.com")
        creator_auth = {"id": creator.id, "email": creator.email, "first_name": creator.first_name, "is_admin": creator.is_admin}
        creator_id = creator.id
        db.session.commit()

    response = client.post(
        "/api/friendly-matches",
        json={
            "sport_id": 99999,
            "played_at": future_played_at(),
            "players": [{"user_id": creator_id, "side": "A"}],
        },
        headers=auth_header(creator_auth),
    )

    assert response.status_code == 404
    assert response.get_json()["error"] == "sport_not_found"


# ---------------------------------------------------------------------------
# GET /api/friendly-matches/<id>
# ---------------------------------------------------------------------------


def test_get_friendly_match_returns_players_and_sets(client, app):
    with app.app_context():
        creator = make_user("gm_creator@test.com")
        opponent = make_user("gm_opponent@test.com")
        tennis = make_sport("Tennis", 1)
        creator_auth = {"id": creator.id, "email": creator.email, "first_name": creator.first_name, "is_admin": creator.is_admin}
        match = FriendlyMatch(
            sport_id=tennis.id,
            created_by=creator.id,
            played_at=datetime(2026, 5, 3, 18, 0, 0),
            status="completed",
            rules_text="Tie-break on",
            notes="Great match",
        )
        db.session.add(match)
        db.session.flush()
        db.session.add_all([
            FriendlyMatchPlayer(friendly_match_id=match.id, user_id=creator.id, side="A"),
            FriendlyMatchPlayer(friendly_match_id=match.id, user_id=opponent.id, side="B"),
            FriendlyMatchSet(friendly_match_id=match.id, set=1, side_a_score=6, side_b_score=4),
            FriendlyMatchSet(friendly_match_id=match.id, set=2, side_a_score=3, side_b_score=6),
        ])
        match_id = match.id
        db.session.commit()

    response = client.get(
        f"/api/friendly-matches/{match_id}",
        headers=auth_header(creator_auth),
    )

    assert response.status_code == 200
    body = response.get_json()
    assert body["friendly_match"]["id"] == match_id
    assert len(body["friendly_match"]["players"]) == 2
    assert len(body["friendly_match"]["sets"]) == 2
    assert body["friendly_match"]["status"] == "completed"


# ---------------------------------------------------------------------------
# POST /api/friendly-matches/<id>/accept
# ---------------------------------------------------------------------------


def test_accept_friendly_match_keeps_match_pending_until_everyone_accepts(client, app):
    with app.app_context():
        creator = make_user("accept_creator@test.com")
        teammate = make_user("accept_teammate@test.com")
        opponent = make_user("accept_opponent@test.com")
        tennis = make_sport("Tennis", 1)
        opponent_auth = {"id": opponent.id, "email": opponent.email, "first_name": opponent.first_name, "is_admin": opponent.is_admin}
        match = FriendlyMatch(
            sport_id=tennis.id,
            created_by=creator.id,
            played_at=datetime(2026, 5, 4, 18, 0, 0),
            status="pending",
        )
        db.session.add(match)
        db.session.flush()
        db.session.add_all([
            FriendlyMatchPlayer(friendly_match_id=match.id, user_id=creator.id, side="A", response_status="accepted", responded_at=datetime(2026, 4, 1, 12, 0, 0)),
            FriendlyMatchPlayer(friendly_match_id=match.id, user_id=teammate.id, side="A", response_status="pending"),
            FriendlyMatchPlayer(friendly_match_id=match.id, user_id=opponent.id, side="B", response_status="pending"),
        ])
        match_id = match.id
        db.session.commit()

    response = client.post(
        f"/api/friendly-matches/{match_id}/accept",
        headers=auth_header(opponent_auth),
    )

    assert response.status_code == 200
    body = response.get_json()
    assert body["friendly_match"]["status"] == "pending"
    assert body["friendly_match"]["my_response"]["status"] == "accepted"


def test_accept_friendly_match_sets_status_to_accepted_when_last_player_accepts(client, app):
    with app.app_context():
        creator = make_user("last_accept_creator@test.com")
        opponent = make_user("last_accept_opponent@test.com")
        tennis = make_sport("Tennis", 1)
        opponent_auth = {"id": opponent.id, "email": opponent.email, "first_name": opponent.first_name, "is_admin": opponent.is_admin}
        match = FriendlyMatch(
            sport_id=tennis.id,
            created_by=creator.id,
            played_at=datetime(2026, 5, 4, 18, 0, 0),
            status="pending",
        )
        db.session.add(match)
        db.session.flush()
        db.session.add_all([
            FriendlyMatchPlayer(friendly_match_id=match.id, user_id=creator.id, side="A", response_status="accepted", responded_at=datetime(2026, 4, 1, 12, 0, 0)),
            FriendlyMatchPlayer(friendly_match_id=match.id, user_id=opponent.id, side="B", response_status="pending"),
        ])
        match_id = match.id
        db.session.commit()

    response = client.post(
        f"/api/friendly-matches/{match_id}/accept",
        headers=auth_header(opponent_auth),
    )

    assert response.status_code == 200
    assert response.get_json()["friendly_match"]["status"] == "accepted"


def test_reject_friendly_match_cancels_match(client, app):
    with app.app_context():
        creator = make_user("reject_creator@test.com")
        opponent = make_user("reject_opponent@test.com")
        tennis = make_sport("Tennis", 1)
        opponent_auth = {"id": opponent.id, "email": opponent.email, "first_name": opponent.first_name, "is_admin": opponent.is_admin}
        match = FriendlyMatch(
            sport_id=tennis.id,
            created_by=creator.id,
            played_at=datetime(2026, 5, 4, 18, 0, 0),
            status="pending",
        )
        db.session.add(match)
        db.session.flush()
        db.session.add_all([
            FriendlyMatchPlayer(friendly_match_id=match.id, user_id=creator.id, side="A", response_status="accepted", responded_at=datetime(2026, 4, 1, 12, 0, 0)),
            FriendlyMatchPlayer(friendly_match_id=match.id, user_id=opponent.id, side="B", response_status="pending"),
        ])
        match_id = match.id
        db.session.commit()

    response = client.post(
        f"/api/friendly-matches/{match_id}/reject",
        headers=auth_header(opponent_auth),
    )

    assert response.status_code == 200
    body = response.get_json()
    assert body["friendly_match"]["status"] == "cancelled"
    assert body["friendly_match"]["my_response"]["status"] == "rejected"


# ---------------------------------------------------------------------------
# POST /api/friendly-matches/<id>/score
# ---------------------------------------------------------------------------


def test_score_friendly_match_only_after_acceptance(client, app):
    with app.app_context():
        creator = make_user("score_creator@test.com")
        opponent = make_user("score_opponent@test.com")
        tennis = make_sport("Tennis", 1)
        creator_auth = {"id": creator.id, "email": creator.email, "first_name": creator.first_name, "is_admin": creator.is_admin}
        match = FriendlyMatch(
            sport_id=tennis.id,
            created_by=creator.id,
            played_at=datetime(2026, 5, 5, 18, 0, 0),
            status="accepted",
        )
        db.session.add(match)
        db.session.flush()
        db.session.add_all([
            FriendlyMatchPlayer(friendly_match_id=match.id, user_id=creator.id, side="A"),
            FriendlyMatchPlayer(friendly_match_id=match.id, user_id=opponent.id, side="B"),
        ])
        creator_id = creator.id
        match_id = match.id
        opponent_auth_data = {"id": opponent.id, "email": opponent.email, "first_name": opponent.first_name, "is_admin": opponent.is_admin}
        db.session.commit()

        response = client.post(
        f"/api/friendly-matches/{match_id}/score",
        json={
            "sets": [
                {"set": 1, "side_a_score": 6, "side_b_score": 4},
                {"set": 2, "side_a_score": 6, "side_b_score": 2},
            ]
        },
        headers=auth_header(creator_auth),
        )

        assert response.status_code == 200
        body = response.get_json()
        assert body["friendly_match"]["status"] == "accepted"
        assert body["friendly_match"]["reported_by"] == creator_id

        # reporter tries to confirm
        resp_fail = client.post(
        f"/api/friendly-matches/{match_id}/confirm-score",
        headers=auth_header(creator_auth),
        )
        assert resp_fail.status_code == 403

        # opponent confirms
        resp_ok = client.post(
        f"/api/friendly-matches/{match_id}/confirm-score",
        headers=auth_header(opponent_auth_data),
        )

    assert resp_ok.status_code == 200
    assert resp_ok.get_json()["friendly_match"]["status"] == "completed"
    assert len(body["friendly_match"]["sets"]) == 2

    with app.app_context():
        assert db.session.query(FriendlyMatchSet).filter_by(friendly_match_id=match_id).count() == 2


def test_score_friendly_match_rejects_when_not_accepted(client, app):
    with app.app_context():
        creator = make_user("score_pending_creator@test.com")
        opponent = make_user("score_pending_opponent@test.com")
        tennis = make_sport("Tennis", 1)
        creator_auth = {"id": creator.id, "email": creator.email, "first_name": creator.first_name, "is_admin": creator.is_admin}
        match = FriendlyMatch(
            sport_id=tennis.id,
            created_by=creator.id,
            played_at=datetime(2026, 5, 6, 18, 0, 0),
            status="pending",
        )
        db.session.add(match)
        db.session.flush()
        db.session.add_all([
            FriendlyMatchPlayer(friendly_match_id=match.id, user_id=creator.id, side="A"),
            FriendlyMatchPlayer(friendly_match_id=match.id, user_id=opponent.id, side="B"),
        ])
        creator_id = creator.id
        match_id = match.id
        db.session.commit()

    response = client.post(
        f"/api/friendly-matches/{match_id}/score",
        json={"sets": [{"set": 1, "side_a_score": 6, "side_b_score": 4}]},
        headers=auth_header(creator_auth),
    )

    assert response.status_code == 409
    assert response.get_json()["error"] == "friendly_match_must_be_accepted_before_scoring"


# ---------------------------------------------------------------------------
# GET /api/users/<user_id>/friendly-history
# ---------------------------------------------------------------------------


def test_get_friendly_history_returns_all_user_matches(client, app):
    with app.app_context():
        user = make_user("history_user@test.com")
        opponent_a = make_user("history_opponent_a@test.com")
        opponent_b = make_user("history_opponent_b@test.com")
        tennis = make_sport("Tennis", 1)
        user_auth = {"id": user.id, "email": user.email, "first_name": user.first_name, "is_admin": user.is_admin}

        match_one = FriendlyMatch(
            sport_id=tennis.id,
            created_by=user.id,
            played_at=datetime(2026, 5, 7, 18, 0, 0),
            status="accepted",
        )
        match_two = FriendlyMatch(
            sport_id=tennis.id,
            created_by=user.id,
            played_at=datetime(2026, 5, 8, 18, 0, 0),
            status="completed",
        )
        db.session.add_all([match_one, match_two])
        db.session.flush()
        db.session.add_all([
            FriendlyMatchPlayer(friendly_match_id=match_one.id, user_id=user.id, side="A"),
            FriendlyMatchPlayer(friendly_match_id=match_one.id, user_id=opponent_a.id, side="B"),
            FriendlyMatchPlayer(friendly_match_id=match_two.id, user_id=user.id, side="A"),
            FriendlyMatchPlayer(friendly_match_id=match_two.id, user_id=opponent_b.id, side="B"),
        ])
        user_id = user.id
        db.session.commit()

    response = client.get(
        f"/api/users/{user_id}/friendly-history",
        headers=auth_header(user_auth),
    )

    assert response.status_code == 200
    body = response.get_json()
    assert body["user_id"] == user_id
    assert len(body["matches"]) == 2
    assert body["matches"][0]["played_at"] > body["matches"][1]["played_at"]


def test_get_friendly_history_forbidden_for_other_user(client, app):
    with app.app_context():
        user = make_user("history_owner@test.com")
        other = make_user("history_other@test.com")
        tennis = make_sport("Tennis", 1)
        other_auth = {"id": other.id, "email": other.email, "first_name": other.first_name, "is_admin": other.is_admin}
        match = FriendlyMatch(
            sport_id=tennis.id,
            created_by=user.id,
            played_at=datetime(2026, 5, 9, 18, 0, 0),
            status="pending",
        )
        db.session.add(match)
        db.session.flush()
        db.session.add_all([
            FriendlyMatchPlayer(friendly_match_id=match.id, user_id=user.id, side="A"),
            FriendlyMatchPlayer(friendly_match_id=match.id, user_id=other.id, side="B"),
        ])
        user_id = user.id
        db.session.commit()

    response = client.get(
        f"/api/users/{user_id}/friendly-history",
        headers=auth_header(other_auth),
    )

    assert response.status_code == 403
    assert response.get_json()["error"] == "forbidden"
