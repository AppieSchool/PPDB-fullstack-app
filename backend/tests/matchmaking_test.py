from tests.utils import register_and_login, _seed_ladder_with_teams
from db import Match, db
from matchmaking import run_auto_matchmaking_for_user


def test_auto_matchmaking_runner_creates_pairs_for_participant_user(app):
    ctx = _seed_ladder_with_teams(app)

    with app.app_context():
        created_count = run_auto_matchmaking_for_user(ctx["a1_user_id"])
        assert created_count >= 1

        open_matches = (
            db.session.query(Match)
            .filter(Match.status == "pending", Match.cancelled.is_(False))
            .all()
        )
        assert len(open_matches) >= 1


def test_matchmake_allows_non_admin_club_member(client, app):
    ctx = _seed_ladder_with_teams(app)
    headers = register_and_login(client, ctx["normal_email"])

    res = client.post(
        "/api/matches/matchmake",
        json={"ladder_id": ctx["ladder_id"], "max_matches": 1},
        headers=headers,
    )
    assert res.status_code == 201


def test_matchmake_preview_allows_non_admin_club_member(client, app):
    ctx = _seed_ladder_with_teams(app)
    headers = register_and_login(client, ctx["normal_email"])

    res = client.post(
        "/api/matches/matchmake/preview",
        json={"ladder_id": ctx["ladder_id"], "max_matches": 1},
        headers=headers,
    )
    assert res.status_code == 200


def test_matchmake_preview_returns_pairs_without_persisting(client, app):
    ctx = _seed_ladder_with_teams(app)
    headers = register_and_login(client, ctx["admin_email"])

    with app.app_context():
        count_before = db.session.query(Match).count()

    res = client.post(
        "/api/matches/matchmake/preview",
        json={"ladder_id": ctx["ladder_id"], "max_matches": 2},
        headers=headers,
    )

    assert res.status_code == 200
    payload = res.get_json()
    assert payload["generated_count"] >= 1

    with app.app_context():
        count_after = db.session.query(Match).count()
        assert count_after == count_before


def test_matchmake_creates_pending_match_with_team_intersection(client, app):
    ctx = _seed_ladder_with_teams(app)
    headers = register_and_login(client, ctx["admin_email"])

    res = client.post(
        "/api/matches/matchmake",
        json={"ladder_id": ctx["ladder_id"], "days_ahead": 30, "max_matches": 1},
        headers=headers,
    )

    assert res.status_code == 201, res.get_json()
    payload = res.get_json()
    assert payload["generated_count"] == 1

    generated = payload["matches"][0]
    assert generated["date"] == ctx["date_d1"].isoformat()
    assert generated["status"] == "pending"

    with app.app_context():
        created_match = db.session.get(Match, generated["match_id"])
        assert created_match is not None
        assert created_match.status == "pending"


def test_matchmake_prefers_closest_elo_pair(client, app):
    ctx = _seed_ladder_with_teams(app)
    headers = register_and_login(client, ctx["admin_email"])

    res = client.post(
        "/api/matches/matchmake",
        json={"ladder_id": ctx["ladder_id"], "max_matches": 1},
        headers=headers,
    )
    assert res.status_code == 201

    generated = res.get_json()["matches"][0]
    pair = {generated["home_team_id"], generated["away_team_id"]}
    assert pair == {ctx["team_a_id"], ctx["team_b_id"]}


def test_matchmake_respects_elo_gap_threshold(client, app):
    ctx = _seed_ladder_with_teams(app)
    headers = register_and_login(client, ctx["admin_email"])

    with app.app_context():
        db.session.add(
            Match(
                date=ctx["date_d1"],
                home_team_id=ctx["team_a_id"],
                away_team_id=ctx["team_b_id"],
                status="pending",
                home_confirmed=False,
                away_confirmed=False,
                cancelled=False,
            )
        )
        db.session.commit()

    res = client.post(
        "/api/matches/matchmake",
        json={"ladder_id": ctx["ladder_id"], "max_elo_gap": 50},
        headers=headers,
    )

    assert res.status_code == 201
    assert res.get_json()["generated_count"] == 0
