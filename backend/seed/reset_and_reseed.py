"""
reset_and_reseed.py
Wipes all matches for the two seed teams, resets ELO to 1000, and re-seeds matches.

Change NUM_MATCHES to however many matches you want generated.
"""
import random
from datetime import date, timedelta
from app import create_app
from db import db, User, Member, Team, Match, Score, apply_match_result

# ── CONFIG ────────────────────────────────────────────────────────────────────
NUM_MATCHES = 100      # ← change this to generate more or fewer matches
RANDOM_SEED = None      # ← fixed seed so results are reproducible; set to None for random
# ─────────────────────────────────────────────────────────────────────────────


def reset_and_reseed():
    rng = random.Random(RANDOM_SEED)

    app = create_app()
    with app.app_context():

        team1 = Team.query.filter_by(name="Team Fed").first()
        team2 = Team.query.filter_by(name="Team Rafa").first()

        if not team1 or not team2:
            print("❌ Teams not found — run seed_matches.py first.")
            return

        # ── Wipe old matches + scores ─────────────────────────────────────────
        old_matches = Match.query.filter(
            db.or_(
                Match.home_team_id.in_([team1.id, team2.id]),
                Match.away_team_id.in_([team1.id, team2.id]),
            )
        ).all()

        for m in old_matches:
            Score.query.filter_by(match_id=m.id).delete()
        for m in old_matches:
            db.session.delete(m)
        db.session.commit()
        print(f"🗑️  Deleted {len(old_matches)} old match(es).")

        # ── Reset ELO ─────────────────────────────────────────────────────────
        player1 = User.query.filter_by(email="federer@matchup.com").first()
        player2 = User.query.filter_by(email="nadal@matchup.com").first()
        m1 = Member.query.filter_by(user_id=player1.id).first()
        m2 = Member.query.filter_by(user_id=player2.id).first()
        m1.elo = 1000
        m2.elo = 1000
        db.session.commit()
        print("🔄 ELO reset to 1000 for both players.")

        # ── Helper ────────────────────────────────────────────────────────────
        def play(home_id, away_id, reporter_id, days_ago, sets):
            m = Match(
                date=date.today() - timedelta(days=days_ago),
                home_team_id=home_id,
                away_team_id=away_id,
                reported_by=reporter_id,
                cancelled=False,
            )
            db.session.add(m)
            db.session.flush()
            for i, (hs, as_) in enumerate(sets, 1):
                db.session.add(Score(match_id=m.id, set=i, home_score=hs, away_score=as_))
            db.session.commit()
            apply_match_result(m.id)

        # ── Generate schedule ─────────────────────────────────────────────────
        # Spread matches evenly over the last (NUM_MATCHES * 5) days so there's
        # always breathing room between dates.
        total_days = NUM_MATCHES * 5
        # Assign unique days, sorted descending (oldest first)
        days_ago_list = sorted(
            rng.sample(range(1, total_days + 1), NUM_MATCHES),
            reverse=True,
        )

        def random_set_score(winner_first=True):
            """Return a realistic (winner_score, loser_score) tuple."""
            loser = rng.choice([1, 2, 3, 4])
            winner = rng.choice([6, 7]) if loser < 6 else 7
            return (winner, loser) if winner_first else (loser, winner)

        def random_match(home, away, home_player, away_player, days_ago):
            """Generate a random best-of-3 match where either player can win."""
            home_wins = rng.random() < 0.55   # slight home advantage
            num_sets = rng.choices([1, 2, 3], weights=[20, 50, 30])[0]

            sets = []
            home_set_wins = 0
            away_set_wins = 0

            for _ in range(num_sets):
                if home_set_wins == 2 or away_set_wins == 2:
                    break
                # decide who wins this set
                home_wins_set = (
                    home_set_wins < away_set_wins + (1 if home_wins else 0)
                    or rng.random() < (0.6 if home_wins else 0.4)
                )
                if home_wins_set:
                    s = random_set_score(winner_first=True)
                    sets.append(s)
                    home_set_wins += 1
                else:
                    s = random_set_score(winner_first=False)
                    sets.append(s)
                    away_set_wins += 1

            # ensure a winner exists
            if home_set_wins == away_set_wins:
                if home_wins:
                    s = random_set_score(winner_first=True)
                    sets.append(s)
                else:
                    s = random_set_score(winner_first=False)
                    sets.append(s)

            reporter = home_player if rng.random() < 0.5 else away_player
            return home, away, reporter, days_ago, sets

        print(f"\n🎾 Generating {NUM_MATCHES} matches...\n")
        for idx, days_ago in enumerate(days_ago_list, 1):
            # Alternate home/away so both players get home matches
            if idx % 2 == 1:
                home, away, home_p, away_p = team1, team2, player1, player2
            else:
                home, away, home_p, away_p = team2, team1, player2, player1

            home_t, away_t, reporter, d, sets = random_match(
                home, away, home_p, away_p, days_ago
            )

            home_pts = sum(s[0] for s in sets)
            away_pts = sum(s[1] for s in sets)
            winner = "Federer" if (home_t == team1 and home_pts > away_pts) or \
                                  (home_t == team2 and away_pts > home_pts) else "Nadal"
            score_str = ", ".join(f"{h}-{a}" for h, a in sets)
            print(f"  Match {idx:3d}  ({days_ago:3d}d ago)  {winner:8s} wins  {score_str}")

            play(home_t.id, away_t.id, reporter.id, d, sets)

        # ── Summary ───────────────────────────────────────────────────────────
        db.session.expire_all()
        m1 = Member.query.filter_by(user_id=player1.id).first()
        m2 = Member.query.filter_by(user_id=player2.id).first()
        print(f"\n✅ Done! {NUM_MATCHES} matches seeded.")
        print(f"📊 Final ELO  →  Federer: {m1.elo}  |  Nadal: {m2.elo}")
        print(f"🔑 Login: federer@matchup.com / password123")
        print(f"🔑 Login: nadal@matchup.com   / password123")


if __name__ == "__main__":
    reset_and_reseed()