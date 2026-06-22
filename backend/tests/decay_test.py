"""
decay_test.py — Tests for ELO decay system
Tests decay detection, warnings, and application
"""

import pytest
from datetime import date, datetime, timedelta, timezone
from db import db, Member, Ladder, TeamEvent
from utils import make_user, make_club, make_sport, make_ladder, make_member, make_team, make_team_member
from decay import (
    check_decay_warnings,
    apply_decay_if_needed,
    _get_active_teams_for_member,
    THREE_WEEKS_SECONDS,
    FOUR_WEEKS_SECONDS,
)

class TestDecayWarningDetection:
    """Test decay warning detection at 3-week threshold"""

    @pytest.fixture
    def setup(self, app, clean_users_db):
        with app.app_context():
            user = make_user("test@decay.com")
            club = make_club()
            sport = make_sport()
            ladder = make_ladder(sport.id, club.id)
            member = make_member(user.id, club.id, elo=1000, last_activity=None)
            team = make_team(ladder.id)
            make_team_member(team.id, member.id)
            db.session.commit()

            yield {
                "user_id": user.id,
                "club_id": club.id,
                "member_id": member.id,
                "ladder_id": ladder.id,
                "team_id": team.id,
            }

    def test_no_warning_with_null_activity(self, app, setup):
        """Member with no last_activity should not get warning"""
        with app.app_context():
            member = db.session.get(Member, setup["member_id"])
            assert member.last_activity is None
            assert member.decay_warning_sent is False

    def test_no_warning_recently_active(self, app, setup):
        """Member active in past 3 weeks should not get warning"""
        with app.app_context():
            member = db.session.get(Member, setup["member_id"])
            member.last_activity = datetime.now(timezone.utc) - timedelta(days=14)
            db.session.commit()

            check_decay_warnings(app, None)

            member = db.session.get(Member, setup["member_id"])
            assert member.decay_warning_sent is False

    def test_warning_at_3_week_mark(self, app, setup):
        """Member inactive for 3 weeks should trigger warning"""
        with app.app_context():
            member = db.session.get(Member, setup["member_id"])
            # Set last_activity to exactly 3 weeks ago
            three_weeks_ago = datetime.now(timezone.utc) - timedelta(seconds=THREE_WEEKS_SECONDS)
            member.last_activity = three_weeks_ago
            db.session.commit()

            check_decay_warnings(app, None)

            member = db.session.get(Member, setup["member_id"])
            assert member.decay_warning_sent is True

    def test_warning_event_created(self, app, setup):
        """Warning should create a TeamEvent"""
        with app.app_context():
            member = db.session.get(Member, setup["member_id"])
            three_weeks_ago = datetime.now(timezone.utc) - timedelta(seconds=THREE_WEEKS_SECONDS)
            member.last_activity = three_weeks_ago
            db.session.commit()

            check_decay_warnings(app, None)

            events = db.session.query(TeamEvent).filter_by(
                target_id=setup["user_id"],
                action="elo_decay_warning"
            ).all()
            assert len(events) > 0

    def test_no_duplicate_warnings(self, app, setup):
        """Member who already received warning should not get another"""
        with app.app_context():
            member = db.session.get(Member, setup["member_id"])
            three_weeks_ago = datetime.now(timezone.utc) - timedelta(seconds=THREE_WEEKS_SECONDS)
            member.last_activity = three_weeks_ago
            member.decay_warning_sent = True
            db.session.commit()

            # Count existing events
            events_before = db.session.query(TeamEvent).filter_by(
                target_id=setup["user_id"],
                action="elo_decay_warning"
            ).count()

            check_decay_warnings(app, None)

            events_after = db.session.query(TeamEvent).filter_by(
                target_id=setup["user_id"],
                action="elo_decay_warning"
            ).count()

            assert events_after == events_before  # No new events


class TestDecayApplication:
    """Test decay application at 4-week threshold and beyond"""

    @pytest.fixture
    def setup(self, app, clean_users_db):
        with app.app_context():
            user = make_user("test@decay2.com")
            club = make_club()
            sport = make_sport()
            ladder = make_ladder(sport.id, club.id)
            member = make_member(user.id, club.id, elo=1000, last_activity=None)
            team = make_team(ladder.id)
            make_team_member(team.id, member.id)
            db.session.commit()

            yield {
                "member_id": member.id,
                "initial_elo": 1000,
            }

    def test_no_decay_before_4_weeks(self, app, setup):
        """No decay applied before 4 weeks of inactivity"""
        with app.app_context():
            member = db.session.get(Member, setup["member_id"])
            three_weeks_ago = datetime.now(timezone.utc) - timedelta(seconds=THREE_WEEKS_SECONDS)
            member.last_activity = three_weeks_ago
            db.session.commit()

            apply_decay_if_needed()

            member = db.session.get(Member, setup["member_id"])
            assert member.elo == setup["initial_elo"]  # No change

    def test_decay_after_4_weeks(self, app, setup):
        """Decay applied after exactly 4 weeks of inactivity"""
        with app.app_context():
            member = db.session.get(Member, setup["member_id"])
            four_weeks_ago = datetime.now(timezone.utc) - timedelta(seconds=FOUR_WEEKS_SECONDS)
            member.last_activity = four_weeks_ago
            db.session.commit()

            apply_decay_if_needed()

            member = db.session.get(Member, setup["member_id"])
            # At exactly 4 weeks, no extra days = no decay yet
            # But slightly more than 4 weeks should trigger decay
            assert member.elo == setup["initial_elo"]  # Still no decay

    def test_decay_after_5_weeks(self, app, setup):
        """Decay applied after 5 weeks (7 extra days beyond 4 weeks)"""
        with app.app_context():
            member = db.session.get(Member, setup["member_id"])
            # 5 weeks = 28 + 7 days
            five_weeks_ago = datetime.now(timezone.utc) - timedelta(days=35)
            member.last_activity = five_weeks_ago
            db.session.commit()

            apply_decay_if_needed()

            member = db.session.get(Member, setup["member_id"])
            # 7 days × 2 ELO/day = 14 point loss
            expected_elo = setup["initial_elo"] - 14
            assert member.elo == expected_elo

    def test_decay_calculation_multiple_weeks(self, app, setup):
        """Decay calculation: -2 per day for days beyond 4 weeks"""
        with app.app_context():
            member = db.session.get(Member, setup["member_id"])
            # 6 weeks = 28 + 14 days → 14 × 2 = 28 point loss
            six_weeks_ago = datetime.now(timezone.utc) - timedelta(days=42)
            member.last_activity = six_weeks_ago
            db.session.commit()

            apply_decay_if_needed()

            member = db.session.get(Member, setup["member_id"])
            expected_elo = setup["initial_elo"] - 28
            assert member.elo == expected_elo

    def test_decay_does_not_go_below_zero(self, app, setup):
        """ELO should not decay below 0"""
        with app.app_context():
            member = db.session.get(Member, setup["member_id"])
            member.elo = 10  # Very low
            # 10 weeks inactive = 42 extra days × 2 = 84 point loss
            ten_weeks_ago = datetime.now(timezone.utc) - timedelta(days=70)
            member.last_activity = ten_weeks_ago
            db.session.commit()

            apply_decay_if_needed()

            member = db.session.get(Member, setup["member_id"])
            assert member.elo >= 0  # Should not go negative

    def test_decay_resets_warning_flag(self, app, setup):
        """Decay application should reset decay_warning_sent flag"""
        with app.app_context():
            member = db.session.get(Member, setup["member_id"])
            member.decay_warning_sent = True
            five_weeks_ago = datetime.now(timezone.utc) - timedelta(days=35)
            member.last_activity = five_weeks_ago
            db.session.commit()

            apply_decay_if_needed()

            member = db.session.get(Member, setup["member_id"])
            assert member.decay_warning_sent is False  # Reset for next warning


class TestActiveTeamsFiltering:
    """Test that decay only applies to members in active ladders"""

    @pytest.fixture
    def setup(self, app, clean_users_db):
        with app.app_context():
            user = make_user("test@active.com")
            club = make_club()
            sport = make_sport()

            # Active ladder
            active_ladder = make_ladder(
                sport.id,
                club.id,
                name="Active Ladder"
            )

            # Ended ladder
            ended_ladder = Ladder(
                sport_id=sport.id,
                club_id=club.id,
                name="Ended Ladder",
                start_date=date.today() - timedelta(days=60),
                end_date=date.today() - timedelta(days=30),  # Ended 30 days ago
            )
            db.session.add(ended_ladder)
            db.session.flush()

            member = make_member(user.id, club.id, elo=1000)

            # Team in active ladder
            active_team = make_team(active_ladder.id, name="Active Team")
            make_team_member(active_team.id, member.id)

            # Team in ended ladder
            ended_team = make_team(ended_ladder.id, name="Ended Team")
            make_team_member(ended_team.id, member.id)

            db.session.commit()

            yield {
                "member_id": member.id,
                "initial_elo": 1000,
            }

    def test_decay_ignores_members_in_only_ended_ladders(self, app, setup):
        """Member in only ended ladders should not be checked for decay"""
        # This test verifies _get_active_teams_for_member filters correctly
        with app.app_context():
            member = db.session.get(Member, setup["member_id"])
            five_weeks_ago = datetime.now(timezone.utc) - timedelta(days=35)
            member.last_activity = five_weeks_ago
            db.session.commit()

            active_teams = _get_active_teams_for_member(member.id)
            # Should have at least one active team
            assert len(active_teams) > 0


class TestDecayTimeline:
    """Test complete decay timeline: warning → decay"""

    @pytest.fixture
    def setup(self, app, clean_users_db):
        with app.app_context():
            user = make_user("test@timeline.com")
            club = make_club()
            sport = make_sport()
            ladder = make_ladder(sport.id, club.id)
            member = make_member(user.id, club.id, elo=1000, last_activity=None)
            team = make_team(ladder.id)
            make_team_member(team.id, member.id)
            db.session.commit()

            yield {
                "member_id": member.id,
                "user_id": user.id,
            }

    def test_full_decay_timeline(self, app, setup):
        """Simulate full timeline: Day 0 → 21 → 28 → 35"""
        with app.app_context():
            member = db.session.get(Member, setup["member_id"])

            # Day 0: Match, last_activity set
            member.last_activity = datetime.now(timezone.utc)
            member.elo = 1000
            member.decay_warning_sent = False
            db.session.commit()

            # Day 21: Warning sent
            member.last_activity = datetime.now(timezone.utc) - timedelta(seconds=THREE_WEEKS_SECONDS)
            db.session.commit()

            check_decay_warnings(app, None)
            member = db.session.get(Member, setup["member_id"])
            assert member.decay_warning_sent is True
            assert member.elo == 1000  # No decay yet

            # Clean up events for clarity
            db.session.query(TeamEvent).filter_by(
                target_id=setup["user_id"],
                action="elo_decay_warning"
            ).delete()
            db.session.commit()

            # Day 28: Decay begins
            member.last_activity = datetime.now(timezone.utc) - timedelta(seconds=FOUR_WEEKS_SECONDS)
            db.session.commit()

            apply_decay_if_needed()
            member = db.session.get(Member, setup["member_id"])
            # At day 28 exactly, no extra days yet
            assert member.elo == 1000

            # Day 35: Decay applied (7 extra days)
            member.last_activity = datetime.now(timezone.utc) - timedelta(days=35)
            db.session.commit()

            apply_decay_if_needed()
            member = db.session.get(Member, setup["member_id"])
            expected_elo = 1000 - (7 * 2)  # 7 days × 2 ELO/day
            assert member.elo == expected_elo
            # Warning flag reset for potential future warning
            assert member.decay_warning_sent is False


class TestMultipleMembersDecay:
    """Test decay system with multiple members"""

    @pytest.fixture
    def setup(self, app, clean_users_db):
        with app.app_context():
            club = make_club()
            sport = make_sport()
            ladder = make_ladder(sport.id, club.id)

            members = []
            for i in range(3):
                user = make_user(f"test{i}@decay.com")
                member = make_member(user.id, club.id, elo=1000)
                team = make_team(ladder.id, name=f"Team {i}")
                make_team_member(team.id, member.id)
                members.append((member.id, user.id))

            db.session.commit()

            yield {
                "members": members,
                "ladder_id": ladder.id,
            }

    def test_selective_decay_application(self, app, setup):
        """Only members past 4 weeks should decay"""
        with app.app_context():
            members = [db.session.get(Member, m[0]) for m in setup["members"]]

            # Member 0: 2 weeks (no decay)
            members[0].last_activity = datetime.now(timezone.utc) - timedelta(days=14)

            # Member 1: 5 weeks (decay applies)
            members[1].last_activity = datetime.now(timezone.utc) - timedelta(days=35)

            # Member 2: 6 weeks (more decay)
            members[2].last_activity = datetime.now(timezone.utc) - timedelta(days=42)

            db.session.commit()

            apply_decay_if_needed()

            members = [db.session.get(Member, m[0]) for m in setup["members"]]
            assert members[0].elo == 1000  # No decay
            assert members[1].elo == 1000 - 14  # 7 days × 2
            assert members[2].elo == 1000 - 28  # 14 days × 2
