"""
ELO Rating calculation module with advanced features:
- Competitive gaming team formula
- Score margin-based K-factor adjustment
- Expected score calculation
"""

def calculate_team_elo(p1_elo: float, p2_elo: float) -> float:
    """
    Calculates team ELO using a weighted average formula favoring the better player.
    Formula: 0.7 * better + 0.3 * worse

    Args:
        p1_elo (float): ELO of the first player.
        p2_elo (float): ELO of the second player.

    Returns:
        float: The calculated team ELO.
    """
    better = max(p1_elo, p2_elo)
    worse = min(p1_elo, p2_elo)
    return 0.7 * better + 0.3 * worse


def calculate_expected_score(player_elo: float, opponent_elo: float) -> float:
    """
    Calculates the expected score (win probability) for a player against an opponent.

    Args:
        player_elo (float): The player's ELO.
        opponent_elo (float): The opponent's ELO.

    Returns:
        float: Win probability (0.0 to 1.0).
    """
    elo_diff = opponent_elo - player_elo
    return 1.0 / (1.0 + 10 ** (elo_diff / 400.0))


def calculate_margin_multiplier(winner_score: int, loser_score: int) -> float:
    """
    Calculates a score margin multiplier to adjust the K-factor.

    Args:
        winner_score (int): Total points/games won by the winner.
        loser_score (int): Total points/games won by the loser.

    Returns:
        float: Multiplier between 0.0 and 1.0.
    """
    if winner_score <= 0:
        return 0.0

    margin = (winner_score - loser_score) / winner_score
    return min(1.0, max(0.0, margin))


def calculate_elo_change(
    owner_elo: float,
    opponent_elo: float,
    won: bool,
    margin_multiplier: float,
    k_factor: float = 32.0
) -> float:
    """
    Calculates the ELO change for a player after a match.

    Args:
        owner_elo (float): Player's current ELO.
        opponent_elo (float): Opponent's ELO.
        won (bool): Whether the player won.
        margin_multiplier (float): Multiplier based on the score margin.
        k_factor (float): Base K-factor (default 32.0).

    Returns:
        float: The amount to add (or subtract) from the player's ELO.
    """
    expected = calculate_expected_score(owner_elo, opponent_elo)
    actual = 1.0 if won else 0.0

    # Adjusted K-factor: base * (1 + margin_multiplier)
    adjusted_k = k_factor * (1.0 + margin_multiplier)

    return adjusted_k * (actual - expected)


def calculate_elo_simple(rating_winner: int, rating_loser: int) -> tuple[int, int]:
    """
    Legacy simple ELO calculation (+/- 25 points).

    Args:
        rating_winner (int): Winner's ELO.
        rating_loser (int): Loser's ELO.

    Returns:
        tuple[int, int]: New ELOs for winner and loser.
    """
    return rating_winner + 25, rating_loser - 25


