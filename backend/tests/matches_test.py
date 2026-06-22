from tests.utils import register_and_login, _seed_match_context, _create_confirmed_match, _create_user
from db import Match, Member, Score, db


def test_create_match_requires_participant(client, app):
    ctx = _seed_match_context(app)
    headers_other = register_and_login(client, ctx["u3_email"])
    headers_home = register_and_login(client, ctx["u1_email"])

    res_forbidden = client.post(
        "/api/matches",
        json={
            "date": "2026-05-15",
            "home_team_id": ctx["t1_id"],
            "away_team_id": ctx["t2_id"],
        },
        headers=headers_other,
    )
    assert res_forbidden.status_code == 403

    res_ok = client.post(
        "/api/matches",
        json={
            "date": "2026-05-15",
            "home_team_id": ctx["t1_id"],
            "away_team_id": ctx["t2_id"],
        },
        headers=headers_home,
    )
    assert res_ok.status_code == 201
    assert res_ok.get_json()["status"] == "pending"


def test_confirm_match_flow(client, app):
    ctx = _seed_match_context(app)
    headers_home = register_and_login(client, ctx["u1_email"])
    headers_away = register_and_login(client, ctx["u2_email"])

    create_res = client.post(
        "/api/matches",
        json={"date": "2026-06-01", "home_team_id": ctx["t1_id"], "away_team_id": ctx["t2_id"]},
        headers=headers_home,
    )
    match_id = create_res.get_json()["match_id"]

    first_confirm = client.post(f"/api/matches/{match_id}/confirm", headers=headers_home)
    assert first_confirm.status_code == 200
    assert first_confirm.get_json()["status"] == "pending"

    second_confirm = client.post(f"/api/matches/{match_id}/confirm", headers=headers_away)
    assert second_confirm.status_code == 200
    assert second_confirm.get_json()["status"] == "confirmed"


def test_decline_match_forbidden_for_non_participant(client, app):
    ctx = _seed_match_context(app)
    headers_home = register_and_login(client, ctx["u1_email"])
    headers_other = register_and_login(client, ctx["u3_email"])

    create_res = client.post(
        "/api/matches",
        json={"date": "2026-07-01", "home_team_id": ctx["t1_id"], "away_team_id": ctx["t2_id"]},
        headers=headers_home,
    )
    match_id = create_res.get_json()["match_id"]

    forbidden = client.post(f"/api/matches/{match_id}/decline", headers=headers_other)
    assert forbidden.status_code == 403

    accepted = client.post(f"/api/matches/{match_id}/decline", headers=headers_home)
    assert accepted.status_code == 200
    assert accepted.get_json()["status"] == "cancelled"


def test_report_result_updates_elo_once(client, app):
    ctx = _seed_match_context(app)
    headers_away = register_and_login(client, ctx["u2_email"])

    # Match must first be confirmed by both teams before a result can be submitted
    match_id, headers_home, _ = _create_confirmed_match(client, ctx, "2026-08-01")

    result_res = client.post(
        f"/api/matches/{match_id}/result",
        json={"score_home": 6, "score_away": 3},
        headers=headers_home,
    )
    assert result_res.status_code == 200

    # Away team confirms the result → ELO is updated only then
    confirm_res = client.post(f"/api/matches/{match_id}/confirm-results", headers=headers_away)
    assert confirm_res.status_code == 200
    assert confirm_res.get_json()["status"] == "completed"

    with app.app_context():
        home_member = db.session.get(Member, ctx["m1_id"])
        away_member = db.session.get(Member, ctx["m2_id"])
        home_after = home_member.elo
        away_after = away_member.elo
        assert home_after > 1000
        assert away_after < 1000

    # Second submission should be blocked (match is already completed)
    second_submit = client.post(
        f"/api/matches/{match_id}/result",
        json={"score_home": 6, "score_away": 1},
        headers=headers_home,
    )
    assert second_submit.status_code == 400

    with app.app_context():
        home_member = db.session.get(Member, ctx["m1_id"])
        away_member = db.session.get(Member, ctx["m2_id"])
        assert home_member.elo == home_after
        assert away_member.elo == away_after


def test_list_matches_supports_team_and_status_filter(client, app):
    ctx = _seed_match_context(app)
    headers_home = register_and_login(client, ctx["u1_email"])
    headers_away = register_and_login(client, ctx["u2_email"])

    create_res = client.post(
        "/api/matches",
        json={"date": "2026-09-12", "home_team_id": ctx["t1_id"], "away_team_id": ctx["t2_id"]},
        headers=headers_home,
    )
    match_id = create_res.get_json()["match_id"]

    client.post(f"/api/matches/{match_id}/confirm", headers=headers_home)
    client.post(f"/api/matches/{match_id}/confirm", headers=headers_away)

    list_res = client.get(f"/api/matches?team_id={ctx['t1_id']}&status=confirmed", headers=headers_home)
    assert list_res.status_code == 200
    payload = list_res.get_json()
    assert payload["success"] is True
    assert any(m["id"] == match_id for m in payload["matches"])


def test_list_matches_non_admin_only_sees_own_team_matches(client, app):
    ctx = _seed_match_context(app)
    headers_home = register_and_login(client, ctx["u1_email"])
    headers_away = register_and_login(client, ctx["u2_email"])
    headers_other = register_and_login(client, ctx["u3_email"])

    own_res = client.post(
        "/api/matches",
        json={"date": "2026-10-01", "home_team_id": ctx["t1_id"], "away_team_id": ctx["t2_id"]},
        headers=headers_home,
    )
    assert own_res.status_code == 201
    own_match_id = own_res.get_json()["match_id"]

    other_res = client.post(
        "/api/matches",
        json={"date": "2026-10-02", "home_team_id": ctx["t2_id"], "away_team_id": ctx["t3_id"]},
        headers=headers_away,
    )
    assert other_res.status_code == 201
    other_match_id = other_res.get_json()["match_id"]

    list_res = client.get("/api/matches", headers=headers_home)
    assert list_res.status_code == 200

    ids = {m["id"] for m in list_res.get_json()["matches"]}
    assert own_match_id in ids
    assert other_match_id not in ids


def test_admin_confirm_marks_match_confirmed_even_without_team_membership(client, app):
    ctx = _seed_match_context(app)
    headers_home = register_and_login(client, ctx["u1_email"])

    with app.app_context():
        admin = _create_user("Root", is_admin=True)
        admin_email = admin.email
        db.session.commit()

    headers_admin = register_and_login(client, admin_email)

    create_res = client.post(
        "/api/matches",
        json={"date": "2026-10-03", "home_team_id": ctx["t1_id"], "away_team_id": ctx["t2_id"]},
        headers=headers_home,
    )
    assert create_res.status_code == 201
    match_id = create_res.get_json()["match_id"]

    confirm_res = client.post(f"/api/matches/{match_id}/confirm", headers=headers_admin)
    assert confirm_res.status_code == 200
    assert confirm_res.get_json()["status"] == "confirmed"

    with app.app_context():
        match = db.session.get(Match, match_id)
        assert match.home_confirmed is True
        assert match.away_confirmed is True


def test_reporter_cannot_confirm_own_result(client, app):
    """The team that submitted the result may not confirm it themselves."""
    ctx = _seed_match_context(app)
    match_id, headers_home, _ = _create_confirmed_match(client, ctx, "2026-11-01")

    result_res = client.post(
        f"/api/matches/{match_id}/result",
        json={"score_home": 6, "score_away": 3},
        headers=headers_home,
    )
    assert result_res.status_code == 200

    # Home team tries to confirm its own result → 403
    forbidden = client.post(f"/api/matches/{match_id}/confirm-results", headers=headers_home)
    assert forbidden.status_code == 403
    assert forbidden.get_json()["error"] == "reporter_cannot_confirm_own_result"


def test_reporter_cannot_decline_own_result(client, app):
    """The team that submitted the result may not decline it themselves."""
    ctx = _seed_match_context(app)
    match_id, headers_home, _ = _create_confirmed_match(client, ctx, "2026-11-02")

    result_res = client.post(
        f"/api/matches/{match_id}/result",
        json={"score_home": 6, "score_away": 3},
        headers=headers_home,
    )
    assert result_res.status_code == 200

    forbidden = client.post(f"/api/matches/{match_id}/decline-result", headers=headers_home)
    assert forbidden.status_code == 403
    assert forbidden.get_json()["error"] == "reporter_cannot_decline_own_result"

def test_report_result_with_multi_set_payload(client, app):
    """report_match_result accepts the full `sets` array format and persists all sets."""
    ctx = _seed_match_context(app)
    match_id, headers_home, headers_away = _create_confirmed_match(client, ctx, "2026-12-01")

    result_res = client.post(
        f"/api/matches/{match_id}/result",
        json={
            "sets": [
                {"set": 1, "home_score": 6, "away_score": 3},
                {"set": 2, "home_score": 4, "away_score": 6},
                {"set": 3, "home_score": 7, "away_score": 5},
            ]
        },
        headers=headers_home,
    )
    assert result_res.status_code == 200
    assert result_res.get_json()["status"] == "confirmed"

    with app.app_context():
        scores = (
            db.session.query(Score)
            .filter_by(match_id=match_id)
            .order_by(Score.set.asc())
            .all()
        )
        assert len(scores) == 3
        assert scores[0].home_score == 6 and scores[0].away_score == 3
        assert scores[1].home_score == 4 and scores[1].away_score == 6
        assert scores[2].home_score == 7 and scores[2].away_score == 5


def test_decline_result_by_opposing_team_resets_scores(client, app):
    """The opposing team (not the reporter) can decline the result, which removes scores."""
    ctx = _seed_match_context(app)
    match_id, headers_home, headers_away = _create_confirmed_match(client, ctx, "2026-12-02")

    result_res = client.post(
        f"/api/matches/{match_id}/result",
        json={"score_home": 6, "score_away": 2},
        headers=headers_home,
    )
    assert result_res.status_code == 200

    decline_res = client.post(f"/api/matches/{match_id}/decline-result", headers=headers_away)
    assert decline_res.status_code == 200
    assert decline_res.get_json()["status"] == "confirmed"

    with app.app_context():

        scores = db.session.query(Score).filter_by(match_id=match_id).all()
        assert len(scores) == 0

        match = db.session.get(Match, match_id)
        assert match.reported_by is None
        assert match.home_confirmed is True
        assert match.away_confirmed is True


def test_confirm_results_partial_then_full(client, app):
    """
    When only one team confirms the result the match stays 'confirmed' (not completed).
    Only after the second team confirms does it become 'completed' and ELO is updated.
    """
    ctx = _seed_match_context(app)
    match_id, headers_home, headers_away = _create_confirmed_match(client, ctx, "2026-12-03")

    result_res = client.post(
        f"/api/matches/{match_id}/result",
        json={"score_home": 6, "score_away": 4},
        headers=headers_home,
    )
    assert result_res.status_code == 200

    partial_res = client.post(f"/api/matches/{match_id}/confirm-results", headers=headers_away)
    assert partial_res.status_code == 200
    assert partial_res.get_json()["status"] == "completed"

    with app.app_context():
        home_member = db.session.get(Member, ctx["m1_id"])
        away_member = db.session.get(Member, ctx["m2_id"])
        assert home_member.elo != 1000 or away_member.elo != 1000