"""
teams_test.py — Tests for team endpoints and underlying team functions.
"""

import pytest
from tests.utils import make_club, make_ladder, make_member, make_sport, make_team, make_team_member, make_user, register_and_login
from db import db, User, Club, Member, Sport, Ladder, Team, TeamMember, Score, Match, TeamEvent
from flask import g
from teams import show_teams, create_team, join_team


# ---------------------------------------------------------------------------
# Fixture
# ---------------------------------------------------------------------------

@pytest.fixture(autouse=True)
def clean_db(app):
    with app.app_context():
        Score.query.delete()
        Match.query.delete()
        TeamEvent.query.delete()  # Added to prevent FK errors with notifications!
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
        Score.query.delete()
        Match.query.delete()
        TeamEvent.query.delete()
        TeamMember.query.delete()
        Team.query.delete()
        Ladder.query.delete()
        Sport.query.delete()
        Member.query.delete()
        Club.query.delete()
        User.query.delete()
        db.session.commit()


# ===========================================================================
# show_teams
# ===========================================================================

class TestShowTeams:
    def test_show_teams_empty(self, app):
        with app.app_context():
            result = show_teams()
        assert result["success"] is True
        assert result["teams"] == []

    def test_show_teams_single_team_no_members(self, app):
        with app.app_context():
            sport = make_sport()
            ladder = make_ladder(sport.id)
            make_team(ladder.id, "Solo Team")
            db.session.commit()
            result = show_teams()

        assert len(result["teams"]) == 1
        assert result["teams"][0]["team_name"] == "Solo Team"
        assert result["teams"][0]["member_count"] == 0

    def test_show_teams_member_count_accurate(self, app):
        with app.app_context():
            u1 = make_user("tc1@gmail.com")
            u2 = make_user("tc2@gmail.com")
            club = make_club()
            sport = make_sport()
            ladder = make_ladder(sport.id, club.id)
            team = make_team(ladder.id, "Full Team")
            m1 = make_member(u1.id, club.id)
            m2 = make_member(u2.id, club.id)
            make_team_member(team.id, m1.id)
            make_team_member(team.id, m2.id)
            db.session.commit()
            result = show_teams()

        entry = next(t for t in result["teams"] if t["team_name"] == "Full Team")
        assert entry["member_count"] == 2
        assert len(entry["members"]) == 2

    def test_show_teams_multiple_teams(self, app):
        with app.app_context():
            sport = make_sport()
            ladder = make_ladder(sport.id)
            make_team(ladder.id, "Team A")
            make_team(ladder.id, "Team B")
            make_team(ladder.id, "Team C")
            db.session.commit()
            result = show_teams()

        assert len(result["teams"]) == 3

    def test_show_teams_partial_members(self, app):
        with app.app_context():
            u = make_user("partial@gmail.com")
            club = make_club()
            sport = make_sport()
            ladder = make_ladder(sport.id, club.id)
            team = make_team(ladder.id)
            m = make_member(u.id, club.id)
            make_team_member(team.id, m.id)
            db.session.commit()
            result = show_teams()

        assert result["teams"][0]["member_count"] == 1


# ===========================================================================
# create_team (function-level)
# ===========================================================================

class TestCreateTeam:
    def test_create_team_success(self, app):
        with app.app_context():
            u = make_user("ct.ok@gmail.com")
            u_id = u.id
            club = make_club()
            sport = make_sport()
            ladder = make_ladder(sport.id, club.id)
            ladder_id = ladder.id
            make_member(u_id, club.id)
            db.session.commit()

            with app.test_request_context():
                g.current_user = {"sub": str(u_id)}
                result = create_team("MyTeam", u_id, ladder_id)

        assert result["success"] is True
        assert "team_id" in result

    def test_create_team_creates_team_member_record(self, app):
        with app.app_context():
            u = make_user("ct.member@gmail.com")
            u_id = u.id
            club = make_club()
            sport = make_sport()
            ladder = make_ladder(sport.id, club.id)
            ladder_id = ladder.id
            make_member(u_id, club.id)
            db.session.commit()

            with app.test_request_context():
                g.current_user = {"sub": str(u_id)}
                result = create_team("AutoJoin", u_id, ladder_id)

            team_id = result["team_id"]
            member = db.session.query(Member).filter_by(user_id=u_id).first()
            assert db.session.query(TeamMember).filter_by(
                team_id=team_id, member_id=member.id
            ).first() is not None

    def test_create_team_already_in_team(self, app):
        with app.app_context():
            u = make_user("ct.already@gmail.com")
            u_id = u.id
            club = make_club()
            sport = make_sport()
            ladder = make_ladder(sport.id, club.id)
            ladder_id = ladder.id
            make_member(u_id, club.id)
            db.session.commit()

            with app.test_request_context():
                g.current_user = {"sub": str(u_id)}
                create_team("First", u_id, ladder_id)
                result = create_team("Second", u_id, ladder_id)

        assert result["success"] is False
        assert result["error"] == "already_in_team_in_this_ladder"

    def test_create_team_no_ladder_exists(self, app):
        with app.app_context():
            u = make_user("ct.noladder@gmail.com")
            u_id = u.id
            club = make_club()
            make_member(u_id, club.id)
            db.session.commit()

            with app.test_request_context():
                g.current_user = {"sub": str(u_id)}
                result = create_team("Orphan", u_id, 99999)

        assert result["success"] is False
        assert result["error"] in ("no_ladders_exist", "ladder_not_found")

    def test_create_team_no_club_exists(self, app):
        with app.app_context():
            u = make_user("ct.noclub@gmail.com")
            u_id = u.id
            db.session.commit()

            with app.test_request_context():
                g.current_user = {"sub": str(u_id)}
                result = create_team("NoClub", u_id, 1)

        assert result["success"] is False
        assert result["error"] == "not_in_club"

    def test_create_team_uses_provided_ladder_id(self, app):
        with app.app_context():
            u = make_user("ct.latest@gmail.com")
            u_id = u.id
            club = make_club()
            sport = make_sport()
            make_ladder(sport.id, club.id, "Old Ladder")
            l2 = make_ladder(sport.id, club.id, "New Ladder")
            l2_id = l2.id
            make_member(u_id, club.id)
            db.session.commit()

            with app.test_request_context():
                g.current_user = {"sub": str(u_id)}
                result = create_team("SpecificLadder", u_id, l2_id)

            team = db.session.get(Team, result["team_id"])
            assert team.ladder_id == l2_id

    def test_create_team_user_without_existing_member_record(self, app):
        with app.app_context():
            u = make_user("ct.nomember@gmail.com")
            u_id = u.id
            make_club()
            sport = make_sport()
            ladder = make_ladder(sport.id)
            ladder_id = ladder.id
            db.session.commit()

            assert db.session.query(Member).filter_by(user_id=u_id).first() is None

            with app.test_request_context():
                g.current_user = {"sub": str(u_id)}
                result = create_team("AutoMember", u_id, ladder_id)

            assert result["success"] is False
            assert result["error"] == "not_in_club"


# ===========================================================================
# join_team (function-level)
# ===========================================================================

class TestJoinTeam:
    def test_join_team_success(self, app):
        with app.app_context():
            u = make_user("jt.ok@gmail.com")
            u_id = u.id
            club = make_club()
            sport = make_sport()
            ladder = make_ladder(sport.id, club.id)
            team = make_team(ladder.id)
            team_id = team.id
            make_member(u_id, club.id)
            db.session.commit()

            with app.test_request_context():
                g.current_user = {"sub": str(u_id)}
                result = join_team(team_id)

        assert result["success"] is True
        assert result["message"] == "joined_team"

    def test_join_team_already_in_team(self, app):
        with app.app_context():
            u = make_user("jt.already@gmail.com")
            u_id = u.id
            club = make_club()
            sport = make_sport()
            ladder = make_ladder(sport.id, club.id)
            t1 = make_team(ladder.id, "T1")
            t2 = make_team(ladder.id, "T2")
            t2_id = t2.id
            m = make_member(u_id, club.id)
            make_team_member(t1.id, m.id)
            db.session.commit()

            with app.test_request_context():
                g.current_user = {"sub": str(u_id)}
                result = join_team(t2_id)

        assert result["success"] is False
        assert result["error"] == "already_in_team_in_this_ladder"

    def test_join_team_full(self, app):
        with app.app_context():
            u1 = make_user("jt.full1@gmail.com")
            u2 = make_user("jt.full2@gmail.com")
            u3 = make_user("jt.full3@gmail.com")
            u3_id = u3.id
            club = make_club()
            sport = make_sport()
            ladder = make_ladder(sport.id, club.id)
            team = make_team(ladder.id)
            team_id = team.id
            m1 = make_member(u1.id, club.id)
            m2 = make_member(u2.id, club.id)
            make_member(u3_id, club.id)
            make_team_member(team_id, m1.id)
            make_team_member(team_id, m2.id)
            db.session.commit()

            with app.test_request_context():
                g.current_user = {"sub": str(u3_id)}
                result = join_team(team_id)

        assert result["success"] is False
        assert result["error"] == "team_full"

    def test_join_team_not_found(self, app):
        with app.app_context():
            u = make_user("jt.notfound@gmail.com")
            u_id = u.id
            club = make_club()
            make_member(u_id, club.id)
            db.session.commit()

            with app.test_request_context():
                g.current_user = {"sub": str(u_id)}
                result = join_team(99999)

        assert result["success"] is False
        assert result["error"] == "team_not_found"

    def test_join_team_exactly_one_slot_remaining_and_creates_event(self, app):
        with app.app_context():
            u1 = make_user("jt.1slot1@gmail.com")
            u2 = make_user("jt.1slot2@gmail.com")
            u1_id = u1.id
            u2_id = u2.id
            club = make_club()
            sport = make_sport()
            ladder = make_ladder(sport.id, club.id)
            team = make_team(ladder.id)
            team_id = team.id
            m1 = make_member(u1_id, club.id)
            make_member(u2_id, club.id)
            make_team_member(team_id, m1.id)
            db.session.commit()

            with app.test_request_context():
                g.current_user = {"sub": str(u2_id)}
                result = join_team(team_id)

            assert result["success"] is True

            # Verify the notification was created for the existing teammate
            event = db.session.query(TeamEvent).filter_by(team_id=team_id, actor_id=u2_id).first()
            assert event is not None
            assert event.target_id == u1_id
            assert event.action == 'joined'

    def test_join_team_correct_team_member_row_created(self, app):
        with app.app_context():
            u = make_user("jt.row@gmail.com")
            u_id = u.id
            club = make_club()
            sport = make_sport()
            ladder = make_ladder(sport.id, club.id)
            team = make_team(ladder.id)
            team_id = team.id
            make_member(u_id, club.id)
            db.session.commit()

            with app.test_request_context():
                g.current_user = {"sub": str(u_id)}
                join_team(team_id)

            member = db.session.query(Member).filter_by(user_id=u_id).first()
            assert db.session.query(TeamMember).filter_by(
                team_id=team_id, member_id=member.id
            ).first() is not None


# ===========================================================================
# API-level team tests
# ===========================================================================

class TestTeamsAPI:
    def test_get_teams_requires_auth(self, client):
        res = client.get("/api/teams")
        assert res.status_code == 401

    def test_post_teams_requires_auth(self, client):
        res = client.post("/api/teams", json={"team_name": "X"})
        assert res.status_code == 401

    def test_post_teams_missing_team_name_or_ladder_id(self, client, app):
        with app.app_context():
            make_club()
            sport = make_sport()
            make_ladder(sport.id)
            db.session.commit()
        headers = register_and_login(client)

        # Missing both
        res1 = client.post("/api/teams", json={}, headers=headers)
        assert res1.status_code == 400

        # Missing ladder_id
        res2 = client.post("/api/teams", json={"team_name": "Testing"}, headers=headers)
        assert res2.status_code == 400

    def test_post_teams_creates_and_shows_in_list(self, client, app):
        with app.app_context():
            club = make_club()
            sport = make_sport()
            ladder = make_ladder(sport.id, club.id)
            db.session.commit()
            ladder_id = ladder.id
            club_id = club.id

        email = "smashers.user@gmail.com"
        headers = register_and_login(client, email)

        with app.app_context():
            user = db.session.query(User).filter_by(email=email).first()
            member = Member(user_id=user.id, club_id=club_id)
            db.session.add(member)
            db.session.commit()

        res = client.post("/api/teams", json={"team_name": "Team1", "ladder_id": ladder_id}, headers=headers)
        assert res.get_json()["success"] is True

        teams = client.get("/api/teams", headers=headers).get_json()["teams"]
        assert len(teams) == 1
        assert teams[0]["team_name"] == "Team1"

    def test_join_team_api_nonexistent_team(self, client, app):
        """A club must exist so join_team reaches the team_not_found check."""
        with app.app_context():
            club = make_club()
            db.session.commit()
            club_id = club.id

        email = "join.none@gmail.com"
        headers = register_and_login(client, email)

        with app.app_context():
            user = db.session.query(User).filter_by(email=email).first()
            member = Member(user_id=user.id, club_id=club_id)
            db.session.add(member)
            db.session.commit()

        res = client.post("/api/teams/99999/join", headers=headers)
        assert res.status_code == 404 or res.get_json()["success"] is False
        assert res.get_json()["error"] == "team_not_found"

    def test_create_then_join_different_team_blocked(self, client, app):
        with app.app_context():
            club = make_club()
            sport = make_sport()
            ladder = make_ladder(sport.id, club.id)
            db.session.commit()
            ladder_id = ladder.id
            club_id = club.id

        creator_email = "creator.user@gmail.com"
        joiner_email = "joiner.user@gmail.com"

        h1 = register_and_login(client, creator_email)
        headers_joiner = register_and_login(client, joiner_email)

        with app.app_context():
            creator = db.session.query(User).filter_by(email=creator_email).first()
            creator_member = Member(user_id=creator.id, club_id=club_id)
            db.session.add(creator_member)

            joiner = db.session.query(User).filter_by(email=joiner_email).first()
            joiner_member = Member(user_id=joiner.id, club_id=club_id)
            db.session.add(joiner_member)
            db.session.commit()

        client.post("/api/teams", json={"team_name": "Team1", "ladder_id": ladder_id}, headers=h1)
        client.post("/api/teams", json={"team_name": "Team2", "ladder_id": ladder_id}, headers=headers_joiner)

        teams = client.get("/api/teams", headers=h1).get_json()["teams"]
        team_id = teams[0]["team_id"]

        res = client.post(f"/api/teams/{team_id}/join", headers=headers_joiner)

        assert res.get_json()["success"] is False
        assert res.get_json()["error"] == "already_in_team_in_this_ladder"

    def test_join_team_api_requires_auth(self, client):
        res = client.post("/api/teams/1/join")
        assert res.status_code == 401

    def test_get_my_teams_api_success(self, client, app):
        with app.app_context():
            club = make_club()
            sport = make_sport()
            ladder = make_ladder(sport.id, club.id)
            db.session.commit()
            club_id = club.id
            ladder_id = ladder.id
            ladder_name = ladder.name

        email = "myteams@gmail.com"
        headers = register_and_login(client, email)

        with app.app_context():
            user = db.session.query(User).filter_by(email=email).first()
            member = Member(user_id=user.id, club_id=club_id, elo=1100)
            db.session.add(member)
            db.session.commit()

        # Create the team
        client.post("/api/teams", json={"team_name": "My Epic Team", "ladder_id": ladder_id}, headers=headers)

        # Hit the new /api/teams/my-teams route
        res = client.get("/api/teams/my-teams", headers=headers)
        assert res.status_code == 200

        data = res.get_json()
        assert data["success"] is True
        assert len(data["teams"]) == 1

        team_data = data["teams"][0]
        assert team_data["team_name"] == "My Epic Team"
        assert team_data["ladder_name"] == ladder_name
        assert team_data["is_solo"] is False  # Because the default sport helper sets team_size=2
        assert team_data["member_count"] == 1
        assert team_data["elo"] == 1100
        assert len(team_data["members"]) == 1
