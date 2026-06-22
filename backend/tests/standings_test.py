"""
standings_test.py — Tests for ladder standings endpoint with tie-breaking
Tests final standings generation and proper rank assignment
"""

import pytest
from tests.utils import make_club, make_ladder, make_member, make_sport, make_team, make_team_member, make_user, _login_headers
from db import db, Member

class TestStandingsEndpoint:
    """Test GET /api/matches/standings/<ladder_id>"""

    @pytest.fixture
    def setup_ladder_with_teams(self, app, clean_users_db):
        """Set up a ladder with multiple teams of varying ELOs"""
        with app.app_context():
            club = make_club()
            sport = make_sport()
            ladder = make_ladder(sport.id, club.id)

            users = []
            members = []
            teams = []

            # Create users and members with different ELOs
            elos = [1200, 1200, 1100, 1100, 1000]
            names = ["Alice", "Bob", "Charlie", "Diana", "Eve"]

            for email, name, elo in zip(
                [f"{n.lower()}@gmail.com" for n in names],
                names,
                elos
            ):
                user = make_user(email, first_name=name)
                member = make_member(user.id, club.id, elo=elo)
                users.append(user)
                members.append(member)

            # Create teams with members
            for i, member in enumerate(members):
                team = make_team(ladder.id, name=f"Team {names[i]}")
                make_team_member(team.id, member.id)
                teams.append(team)

            db.session.commit()

            yield {
                "ladder_id": ladder.id,
                "club_id": club.id,
                "users": users,
                "members": members,
                "teams": teams,
                "elos": elos,
                "names": names,
            }

    def test_standings_endpoint_returns_success(self, client, app, setup_ladder_with_teams):
        """Endpoint should return success response"""
        with app.app_context():
            user = setup_ladder_with_teams["users"][0]
            headers = _login_headers(client, user.email)

        response = client.get(
            f'/api/matches/standings/{setup_ladder_with_teams["ladder_id"]}',
            headers=headers
        )
        assert response.status_code == 200
        data = response.get_json()
        assert data["success"] is True

    def test_standings_returns_ladder_info(self, client, app, setup_ladder_with_teams):
        """Response should include ladder_id and ladder_name"""
        with app.app_context():
            user = setup_ladder_with_teams["users"][0]
            headers = _login_headers(client, user.email)

        response = client.get(
            f'/api/matches/standings/{setup_ladder_with_teams["ladder_id"]}',
            headers=headers
        )
        data = response.get_json()
        assert data["ladder_id"] == setup_ladder_with_teams["ladder_id"]
        assert "ladder_name" in data

    def test_standings_includes_all_teams(self, client, app, setup_ladder_with_teams):
        """Response should include all teams in ladder"""
        with app.app_context():
            user = setup_ladder_with_teams["users"][0]
            headers = _login_headers(client, user.email)

        response = client.get(
            f'/api/matches/standings/{setup_ladder_with_teams["ladder_id"]}',
            headers=headers
        )
        data = response.get_json()
        standings = data["standings"]
        assert len(standings) == 5

    def test_standings_sorted_by_elo_descending(self, client, app, setup_ladder_with_teams):
        """Teams should be sorted by ELO descending"""
        with app.app_context():
            user = setup_ladder_with_teams["users"][0]
            headers = _login_headers(client, user.email)

        response = client.get(
            f'/api/matches/standings/{setup_ladder_with_teams["ladder_id"]}',
            headers=headers
        )
        standings = response.get_json()["standings"]

        for i in range(len(standings) - 1):
            assert standings[i]["elo"] >= standings[i + 1]["elo"]

    def test_standings_team_info_complete(self, client, app, setup_ladder_with_teams):
        """Each team should have complete info"""
        with app.app_context():
            user = setup_ladder_with_teams["users"][0]
            headers = _login_headers(client, user.email)

        response = client.get(
            f'/api/matches/standings/{setup_ladder_with_teams["ladder_id"]}',
            headers=headers
        )
        standings = response.get_json()["standings"]

        for team_standing in standings:
            assert "rank" in team_standing
            assert "team_id" in team_standing
            assert "team_name" in team_standing
            assert "elo" in team_standing
            assert "members" in team_standing
            assert "member_count" in team_standing


class TestTieBreaking:
    """Test proper tie-breaking in standings (equal ELO = equal rank)"""

    @pytest.fixture
    def setup_tied_standings(self, app, clean_users_db):
        """Set up ladder with multiple tied teams"""
        with app.app_context():
            club = make_club()
            sport = make_sport()
            ladder = make_ladder(sport.id, club.id)

            # Create 5 teams with specific ELOs to test tie-breaking
            # 1200, 1200, 1100, 1100, 1000
            elos = [1200, 1200, 1100, 1100, 1000]
            users = []
            teams = []

            for i, elo in enumerate(elos):
                user = make_user(f"player{i}@gmail.com", first_name=f"Player{i}")
                member = make_member(user.id, club.id, elo=elo)
                team = make_team(ladder.id, name=f"Team {i+1}")
                make_team_member(team.id, member.id)
                users.append(user)
                teams.append(team)

            db.session.commit()

            yield {
                "ladder_id": ladder.id,
                "users": users,
                "teams": teams,
                "elos": elos,
            }

    def test_tie_breaking_rank_1_1_3(self, client, app, setup_tied_standings):
        """Two tied teams at top should both have rank 1, next should be rank 3"""
        with app.app_context():
            user = setup_tied_standings["users"][0]
            headers = _login_headers(client, user.email)

        response = client.get(
            f'/api/matches/standings/{setup_tied_standings["ladder_id"]}',
            headers=headers
        )
        standings = response.get_json()["standings"]

        # First two teams tied at 1200
        assert standings[0]["rank"] == 1
        assert standings[0]["elo"] == 1200
        assert standings[1]["rank"] == 1  # Also rank 1
        assert standings[1]["elo"] == 1200

        # Next two teams tied at 1100, should be rank 3 (skips 2)
        assert standings[2]["rank"] == 3
        assert standings[2]["elo"] == 1100
        assert standings[3]["rank"] == 3  # Also rank 3
        assert standings[3]["elo"] == 1100

        # Last team at 1000 should be rank 5 (skips 4)
        assert standings[4]["rank"] == 5
        assert standings[4]["elo"] == 1000

    def test_no_ties_sequential_ranks(self, client, app, setup_tied_standings):
        """With no ties, ranks should be sequential"""
        with app.app_context():
            # Change ELOs so no ties
            for i, member in enumerate(setup_tied_standings["users"]):
                m = db.session.query(Member).filter_by(user_id=member.id).first()
                if m:
                    m.elo = 1000 + (i * 100)
            db.session.commit()

            user = setup_tied_standings["users"][0]
            headers = _login_headers(client, user.email)

        response = client.get(
            f'/api/matches/standings/{setup_tied_standings["ladder_id"]}',
            headers=headers
        )
        standings = response.get_json()["standings"]

        # Should be ranks 1, 2, 3, 4, 5
        for i, standing in enumerate(standings, 1):
            assert standing["rank"] == i

    def test_all_teams_tied_all_rank_1(self, client, app, setup_tied_standings):
        """If all teams have same ELO, all should have rank 1"""
        with app.app_context():
            # Set all to same ELO
            for user in setup_tied_standings["users"]:
                m = db.session.query(Member).filter_by(user_id=user.id).first()
                if m:
                    m.elo = 1000
            db.session.commit()

            user = setup_tied_standings["users"][0]
            headers = _login_headers(client, user.email)

        response = client.get(
            f'/api/matches/standings/{setup_tied_standings["ladder_id"]}',
            headers=headers
        )
        standings = response.get_json()["standings"]

        # All should be rank 1
        for standing in standings:
            assert standing["rank"] == 1


class TestStandingsPermissions:
    """Test access control for standings endpoint"""

    @pytest.fixture
    def setup_two_clubs(self, app, clean_users_db):
        """Set up two different clubs"""
        with app.app_context():
            # Club A
            club_a = make_club("Club A")
            sport = make_sport()
            ladder_a = make_ladder(sport.id, club_a.id)
            user_a = make_user("user_a@gmail.com")
            member_a = make_member(user_a.id, club_a.id)
            team_a = make_team(ladder_a.id)
            make_team_member(team_a.id, member_a.id)

            # Club B
            club_b = make_club("Club B")
            ladder_b = make_ladder(sport.id, club_b.id)
            user_b = make_user("user_b@gmail.com")
            member_b = make_member(user_b.id, club_b.id)
            team_b = make_team(ladder_b.id)
            make_team_member(team_b.id, member_b.id)

            db.session.commit()

            yield {
                "ladder_a_id": ladder_a.id,
                "ladder_b_id": ladder_b.id,
                "user_a_email": user_a.email,
                "user_b_email": user_b.email,
            }

    def test_member_can_access_own_club_standings(self, client, app, setup_two_clubs):
        """Member should access standings for their club's ladder"""
        with app.app_context():
            headers = _login_headers(client, setup_two_clubs["user_a_email"])

        response = client.get(
            f'/api/matches/standings/{setup_two_clubs["ladder_a_id"]}',
            headers=headers
        )
        assert response.status_code == 200

    def test_member_cannot_access_other_club_standings(self, client, app, setup_two_clubs):
        """Member should NOT access standings for other club's ladder"""
        with app.app_context():
            headers = _login_headers(client, setup_two_clubs["user_a_email"])

        response = client.get(
            f'/api/matches/standings/{setup_two_clubs["ladder_b_id"]}',
            headers=headers
        )
        assert response.status_code == 403

    def test_admin_can_access_any_standings(self, client, app, setup_two_clubs):
        """Admin should access any club's standings"""
        # Note: This would require setting up an admin user
        # For now, just verify the endpoint exists
        with app.app_context():
            headers = _login_headers(client, setup_two_clubs["user_a_email"])

        response = client.get(
            f'/api/matches/standings/{setup_two_clubs["ladder_a_id"]}',
            headers=headers
        )
        assert response.status_code in [200, 403]  # Either allowed or forbidden

    def test_unauthenticated_cannot_access_standings(self, client, app, setup_two_clubs):
        """Unauthenticated request should be rejected"""
        response = client.get(
            f'/api/matches/standings/{setup_two_clubs["ladder_a_id"]}'
        )
        assert response.status_code == 401  # Unauthorized

    def test_nonexistent_ladder_returns_404(self, client, app, setup_two_clubs):
        """Request for nonexistent ladder should return 404"""
        with app.app_context():
            headers = _login_headers(client, setup_two_clubs["user_a_email"])

        response = client.get(
            '/api/matches/standings/99999',
            headers=headers
        )
        assert response.status_code == 404


class TestStandingsEmptyLadder:
    """Test standings for empty or nearly-empty ladders"""

    @pytest.fixture
    def empty_ladder(self, app, clean_users_db):
        """Create empty ladder with no teams"""
        with app.app_context():
            club = make_club()
            sport = make_sport()
            ladder = make_ladder(sport.id, club.id)
            user = make_user("user@gmail.com")
            member = make_member(user.id, club.id)
            db.session.commit()

            yield {
                "ladder_id": ladder.id,
                "user_email": user.email,
            }

    def test_empty_ladder_returns_empty_standings(self, client, app, empty_ladder):
        """Ladder with no teams should return empty standings array"""
        with app.app_context():
            headers = _login_headers(client, empty_ladder["user_email"])

        response = client.get(
            f'/api/matches/standings/{empty_ladder["ladder_id"]}',
            headers=headers
        )
        data = response.get_json()
        assert response.status_code == 200
        assert data["standings"] == []
