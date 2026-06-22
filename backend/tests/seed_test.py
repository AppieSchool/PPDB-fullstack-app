from db import Availability, Match, Member, Team, TeamMember, db
from matchmaking import run_auto_matchmaking_for_user
from seed import seed_fake_matchmaking_data


def test_seed_generates_50_teams_with_availability(app, clean_users_db):
    with app.app_context():
        result = seed_fake_matchmaking_data(team_count=50, team_size=2, days_ahead=21, reset=False)

        assert result["teams"] == 50
        assert db.session.query(Team).filter_by(ladder_id=result["ladder_id"]).count() == 50
        assert db.session.query(TeamMember).count() == 100
        assert db.session.query(Availability).count() >= 400



def test_seeded_data_can_trigger_auto_matchmaking(app, clean_users_db):
    with app.app_context():
        result = seed_fake_matchmaking_data(team_count=50, team_size=2, days_ahead=21, reset=False)

        first_team = (
            db.session.query(Team)
            .filter_by(ladder_id=result["ladder_id"])
            .order_by(Team.id.asc())
            .first()
        )
        first_member = (
            db.session.query(TeamMember)
            .filter_by(team_id=first_team.id)
            .order_by(TeamMember.id.asc())
            .first()
        )

        member = db.session.get(Member, first_member.member_id)
        created_count = run_auto_matchmaking_for_user(member.user_id)

        assert created_count >= 1


def test_seed_can_create_pending_matches_immediately(app, clean_users_db):
    with app.app_context():
        result = seed_fake_matchmaking_data(
            team_count=50,
            team_size=2,
            days_ahead=21,
            reset=False,
            create_matches=True,
            max_matches=25,
        )

        assert result["matches_created"] >= 1
        assert db.session.query(Match).filter_by(status="pending", cancelled=False).count() == result["matches_created"]


def test_demo_admin_can_view_all_seeded_matches(client, app, clean_users_db):
    with app.app_context():
        result = seed_fake_matchmaking_data(
            team_count=50,
            team_size=2,
            days_ahead=21,
            reset=False,
            create_matches=True,
            max_matches=25,
        )

    login = client.post(
        "/api/auth/login",
        json={
            "email": result["demo_admin_email"],
            "password": result["demo_admin_password"],
        },
    )
    assert login.status_code == 200
    token = login.get_json()["token"]

    matches = client.get("/api/matches", headers={"Authorization": f"Bearer {token}"})
    assert matches.status_code == 200
    assert len(matches.get_json()["matches"]) == result["matches_created"]


