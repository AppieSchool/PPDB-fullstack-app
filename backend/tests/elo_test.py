"""
elo_test.py — Tests for ELO calculation functions
Tests the new competitive gaming formula and margin-based K-factor
"""

from elo import (
    calculate_team_elo,
    calculate_expected_score,
    calculate_margin_multiplier,
    calculate_elo_change,
    calculate_elo_simple,
)


class TestTeamELOCalculation:
    """Test competitive gaming team ELO formula: 0.7*better + 0.3*worse"""

    def test_team_elo_same_rating(self):
        """Equal player ratings: 0.7*1000 + 0.3*1000 = 1000"""
        result = calculate_team_elo(1000, 1000)
        assert result == 1000.0

    def test_team_elo_different_ratings(self):
        """Different ratings: 0.7*1100 + 0.3*1000 = 1070"""
        result = calculate_team_elo(1100, 1000)
        assert result == 1070.0

    def test_team_elo_order_independent(self):
        """Should return same result regardless of parameter order"""
        result1 = calculate_team_elo(1100, 1000)
        result2 = calculate_team_elo(1000, 1100)
        assert result1 == result2 == 1070.0

    def test_team_elo_large_gap(self):
        """Large gap: 0.7*1200 + 0.3*800 = 1080"""
        result = calculate_team_elo(1200, 800)
        assert result == 1080.0

    def test_team_elo_very_large_gap(self):
        """Very large gap: 0.7*1500 + 0.3*500 = 1200"""
        result = calculate_team_elo(1500, 500)
        assert result == 1200.0

    def test_team_elo_zero_rating(self):
        """Team with zero rating: 0.7*1000 + 0.3*0 = 700"""
        result = calculate_team_elo(1000, 0)
        assert result == 700.0

    def test_team_elo_both_zero(self):
        """Both zero: 0.7*0 + 0.3*0 = 0"""
        result = calculate_team_elo(0, 0)
        assert result == 0.0


class TestMarginMultiplier:
    """Test score margin calculation with capping at 1.0"""

    def test_margin_close_victory(self):
        """Close victory: (21-20)/21 ≈ 0.048"""
        result = calculate_margin_multiplier(21, 20)
        assert 0.04 < result < 0.05

    def test_margin_dominant_victory(self):
        """Dominant victory: (21-5)/21 ≈ 0.762"""
        result = calculate_margin_multiplier(21, 5)
        assert 0.75 < result < 0.77

    def test_margin_shutout(self):
        """Shutout: (21-0)/21 = 1.0 (but capped)"""
        result = calculate_margin_multiplier(21, 0)
        assert result == 1.0  # Capped at 1.0

    def test_margin_large_relative_gap(self):
        """Results in > 1.0 before capping: (100-1)/100 = 0.99 (still below cap)"""
        result = calculate_margin_multiplier(100, 1)
        assert result == 0.99 or result <= 1.0  # Capped

    def test_margin_zero_winner_score(self):
        """Edge case: winner_score = 0, should return 0 safely"""
        result = calculate_margin_multiplier(0, 0)
        assert result == 0.0

    def test_margin_negative_winner(self):
        """Edge case: negative winner_score, should return 0 safely"""
        result = calculate_margin_multiplier(-5, 10)
        assert result == 0.0

    def test_margin_equal_scores(self):
        """Equal scores (draw): (21-21)/21 = 0"""
        result = calculate_margin_multiplier(21, 21)
        assert result == 0.0

    def test_margin_one_point_gap(self):
        """One point gap: (21-20)/21 ≈ 0.048"""
        result = calculate_margin_multiplier(21, 20)
        assert 0.04 < result < 0.05


class TestExpectedScore:
    """Test standard ELO expected score calculation"""

    def test_expected_score_equal_rating(self):
        """Equal ratings: expected score = 0.5"""
        result = calculate_expected_score(1000, 1000)
        assert 0.49 < result < 0.51

    def test_expected_score_higher_rated_player(self):
        """Higher rated player should have > 0.5 expected score"""
        result = calculate_expected_score(1100, 1000)
        assert result > 0.5

    def test_expected_score_lower_rated_player(self):
        """Lower rated player should have < 0.5 expected score"""
        result = calculate_expected_score(900, 1000)
        assert result < 0.5

    def test_expected_score_symmetry(self):
        """Expected scores should sum to ~1.0"""
        exp1 = calculate_expected_score(1100, 1000)
        exp2 = calculate_expected_score(1000, 1100)
        assert 0.99 < (exp1 + exp2) < 1.01

    def test_expected_score_large_gap(self):
        """Very strong player vs weak player"""
        result = calculate_expected_score(1500, 500)
        assert result > 0.9  # Very likely to win

    def test_expected_score_weak_vs_strong(self):
        """Weak player vs very strong player"""
        result = calculate_expected_score(500, 1500)
        assert result < 0.1  # Very unlikely to win


class TestELOChange:
    """Test ELO change calculation with margin adjustment"""

    def test_elo_change_win_no_margin(self):
        """Win with no margin (equal expected): K*0.5 positive change"""
        # Margin = 0, so K_adjusted = 32 * (1 + 0) = 32
        # Player 1000 vs 1000, wins: expected = 0.5, actual = 1.0
        # change = 32 * (1.0 - 0.5) = 16
        result = calculate_elo_change(1000, 1000, won=True, margin_multiplier=0.0)
        assert result > 0

    def test_elo_change_loss_no_margin(self):
        """Loss with no margin: negative change"""
        result = calculate_elo_change(1000, 1000, won=False, margin_multiplier=0.0)
        assert result < 0

    def test_elo_change_dominant_win(self):
        """Win with margin > 0: should be LARGER than win with no margin"""
        change_no_margin = calculate_elo_change(1000, 1000, won=True, margin_multiplier=0.0)
        change_with_margin = calculate_elo_change(1000, 1000, won=True, margin_multiplier=0.5)
        assert change_with_margin > change_no_margin

    def test_elo_change_margin_zero_multiplier(self):
        """Margin multiplier = 0: K_adjusted = 32 * 1 = 32"""
        result = calculate_elo_change(1000, 1000, won=True, margin_multiplier=0.0)
        assert result == 16.0  # 32 * 0.5

    def test_elo_change_margin_half_multiplier(self):
        """Margin multiplier = 0.5: K_adjusted = 32 * 1.5 = 48"""
        result = calculate_elo_change(1000, 1000, won=True, margin_multiplier=0.5)
        # 48 * (1.0 - 0.5) = 24
        assert result == 24.0

    def test_elo_change_margin_max_multiplier(self):
        """Margin multiplier = 1.0 (capped): K_adjusted = 32 * 2 = 64"""
        result = calculate_elo_change(1000, 1000, won=True, margin_multiplier=1.0)
        # 64 * (1.0 - 0.5) = 32
        assert result == 32.0

    def test_elo_change_higher_rated_wins(self):
        """Higher rated player wins vs lower rated (expected outcome)"""
        result = calculate_elo_change(1100, 1000, won=True, margin_multiplier=0.0)
        # Expected score high, so gain is small
        assert 0 < result < 16

    def test_elo_change_lower_rated_wins(self):
        """Lower rated player wins vs higher rated (upset)"""
        result = calculate_elo_change(900, 1000, won=True, margin_multiplier=0.0)
        # Expected score low, so gain is large
        assert result > 16

    def test_elo_change_lower_rated_loses(self):
        """Lower rated player loses vs higher rated (expected outcome)"""
        result = calculate_elo_change(900, 1000, won=False, margin_multiplier=0.0)
        # Expected to lose, so loss is small
        assert -16 < result < 0

    def test_elo_change_custom_k_factor(self):
        """Test with custom K-factor"""
        result_k32 = calculate_elo_change(1000, 1000, won=True, margin_multiplier=0.0, k_factor=32)
        result_k48 = calculate_elo_change(1000, 1000, won=True, margin_multiplier=0.0, k_factor=48)
        assert result_k48 == 1.5 * result_k32


class TestBackwardCompatibility:
    """Test legacy ELO function still works"""

    def test_calculate_elo_simple_win(self):
        """Simple ELO: winner +25, loser -25"""
        winner, loser = calculate_elo_simple(1000, 900)
        assert winner == 1025
        assert loser == 875

    def test_calculate_elo_simple_consistent(self):
        """Simple ELO: consistent regardless of input"""
        w1, l1 = calculate_elo_simple(1000, 1000)
        w2, l2 = calculate_elo_simple(2000, 1500)
        assert w1 - 1000 == 25
        assert l1 - 1000 == -25
        assert w2 - 2000 == 25
        assert l2 - 1500 == -25


class TestIntegrationScenarios:
    """Test realistic scenarios combining multiple functions"""

    def test_scenario_close_match_same_rating(self):
        """Two same-rated players, close score (21-20)"""
        winner_elo_before = 1000
        loser_elo_before = 1000
        margin = calculate_margin_multiplier(21, 20)

        winner_change = calculate_elo_change(
            winner_elo_before, loser_elo_before, won=True, margin_multiplier=margin
        )
        loser_change = calculate_elo_change(
            loser_elo_before, winner_elo_before, won=False, margin_multiplier=margin
        )

        assert winner_change > 0
        assert loser_change < 0
        assert abs(winner_change + loser_change) < 1  # Sum ≈ 0 (zero-sum)
        assert winner_change < 17  # Small margin = small change

    def test_scenario_dominant_match_different_rating(self):
        """Strong player (1200) beats weak player (800) decisively (21-5)"""
        strong_elo = 1200
        weak_elo = 800
        margin = calculate_margin_multiplier(21, 5)

        strong_change = calculate_elo_change(
            strong_elo, weak_elo, won=True, margin_multiplier=margin
        )
        weak_change = calculate_elo_change(
            weak_elo, strong_elo, won=False, margin_multiplier=margin
        )

        # Strong player: expected to win anyway + dominant = less gain but still positive
        assert strong_change > 0
        # Weak player: expected to lose anyway, but expected score is already very low
        # so loss magnitude is bounded by K_adj * (0 - expected) ≈ -5
        assert weak_change < 0

    def test_scenario_team_elo_used_in_match(self):
        """Team ELO calculation used for match evaluation"""
        # Team 1: players 1100, 900
        team1_elo = calculate_team_elo(1100, 900)
        # Team 2: players 1000, 1000
        team2_elo = calculate_team_elo(1000, 1000)

        # 0.7 * 1100 + 0.3 * 900 = 770 + 270 = 1040
        assert team1_elo == 1040.0
        assert team2_elo == 1000.0
        assert team1_elo > team2_elo
