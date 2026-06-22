import { useEffect, useState } from "react";
import { useNavigate, useParams } from "react-router-dom";

type SetScore = {
  home: string;
  away: string;
  tiebreak_home: string;
  tiebreak_away: string;
};

type MatchResponse = {
  id: number;
  sport: string | null;
};

const emptySet = (): SetScore => ({
  home: "",
  away: "",
  tiebreak_home: "",
  tiebreak_away: "",
});

/**
 * The SubmitResults page component.
 * Allows users to report the set scores for a confirmed match.
 * 
 * @returns {JSX.Element} The rendered SubmitResults component.
 */
export default function SubmitResults() {
  const { matchId } = useParams<{ matchId: string }>();
  const navigate = useNavigate();

  const [loading, setLoading] = useState(true);
  const [saving, setSaving] = useState(false);
  const [error, setError] = useState("");
  const [sport, setSport] = useState("Tennis");

  const [sets, setSets] = useState<SetScore[]>([emptySet(), emptySet()]);

  useEffect(() => {
    const fetchMatch = async () => {
      try {
        const token = localStorage.getItem("token");

        const res = await fetch("/api/matches", {
          headers: { Authorization: `Bearer ${token}` },
        });

        const data = await res.json();

        const match: MatchResponse | undefined = data.matches?.find(
          (m: MatchResponse) => String(m.id) === String(matchId)
        );

        if (match?.sport) setSport(match.sport);
      } catch {
        setError("Could not load match.");
      } finally {
        setLoading(false);
      }
    };

    fetchMatch();
  }, [matchId]);

  const updateSet = (index: number, field: keyof SetScore, value: string) => {
    const cleaned = value.replace(/[^0-9]/g, "");
    if (cleaned && Number(cleaned) > 20) return;

    setSets((prev) =>
      prev.map((s, i) => (i === index ? { ...s, [field]: cleaned } : s))
    );
  };

  const addSet = () => {
    if (sets.length >= 5) return;
    setSets((prev) => [...prev, emptySet()]);
  };

  const removeSet = (index: number) => {
    if (sets.length <= 2) return;
    setSets((prev) => prev.filter((_, i) => i !== index));
  };

  const isTiebreak = (h: string, a: string) => h === "6" && a === "6";

  const homeWins = sets.filter((s) => Number(s.home) > Number(s.away)).length;
  const awayWins = sets.filter((s) => Number(s.away) > Number(s.home)).length;

  const validate = () => {
    for (let i = 0; i < sets.length; i++) {
      const s = sets[i];

      if (!s.home || !s.away) return `Set ${i + 1} is not filled in.`;
      if (Number(s.home) > 20 || Number(s.away) > 20)
        return `Max 20 points in set ${i + 1}.`;
      if (Number(s.home) === Number(s.away))
        return `Set ${i + 1} cannot be a draw.`;

      if (isTiebreak(s.home, s.away)) {
        if (!s.tiebreak_home || !s.tiebreak_away)
          return `Tiebreak missing in set ${i + 1}.`;
      }
    }
    return null;
  };

  const submit = async () => {
    const err = validate();
    if (err) return setError(err);

    setSaving(true);
    setError("");

    try {
      const token = localStorage.getItem("token");

      const payload = {
        sets: sets.map((s, i) => ({
          set: i + 1,
          home_score: Number(s.home),
          away_score: Number(s.away),
        })),
      };

      const res = await fetch(`/api/matches/${matchId}/result`, {
        method: "POST",
        headers: {
          Authorization: `Bearer ${token}`,
          "Content-Type": "application/json",
        },
        body: JSON.stringify(payload),
      });

      const data = await res.json();

      if (!res.ok) {
        setError(data.error || "Submit failed.");
        return;
      }

      navigate("/matches");
    } catch {
      setError("Server error.");
    } finally {
      setSaving(false);
    }
  };

  if (loading) {
    return (
      <div className="sr-page">
        <div className="sr-loading">Loading match...</div>
      </div>
    );
  }

  return (
    <>
      <style>{`
        .sr-page {
          min-height: 100vh;
          display: flex;
          flex-direction: column;
          align-items: center;
        }

        .sr-header {
          width: 100%;
          max-width: 1150px;
          padding: 2.2rem 2rem 1rem;
        }

        .sr-title {
          font-family: "Bebas Neue", sans-serif;
          font-size: clamp(2.4rem, 4vw, 3.4rem);
          color: var(--text);
          margin: 0;
        }

        .sr-sport {
          margin-top: 6px;
          color: var(--text-muted);
        }

        .sr-body {
          width: 100%;
          max-width: 1150px;
          display: grid;
          grid-template-columns: 1fr 340px;
          gap: 1.8rem;
          padding: 1.8rem 2rem 3rem;
        }

        .sr-panel {
          background: rgba(255,255,255,0.03);
          border: 1px solid rgba(255,255,255,0.06);
          border-radius: 18px;
          padding: 1.6rem;
          backdrop-filter: blur(10px);
        }

        .sr-label {
          font-size: 0.7rem;
          letter-spacing: 3px;
          text-transform: uppercase;
          color: var(--text-muted);
          margin-bottom: 1rem;
        }

        .sr-set {
          background: rgba(255,255,255,0.02);
          border: 1px solid rgba(255,255,255,0.06);
          border-radius: 16px;
          padding: 1.1rem;
          margin-bottom: 0.9rem;
        }

        .sr-set-top {
          display: flex;
          justify-content: space-between;
          margin-bottom: 0.9rem;
        }

        .sr-remove {
          width: 30px;
          height: 30px;
          border-radius: 8px;
          border: none;
          background: rgba(255,255,255,0.05);
          color: var(--text-muted);
          cursor: pointer;
        }

        .sr-row {
          display: grid;
          grid-template-columns: 1fr auto 1fr;
          gap: 0.9rem;
          align-items: center;
        }

        .sr-input {
          width: 100%;
          background: rgba(255,255,255,0.05);
          border: 1px solid rgba(255,255,255,0.12);
          border-radius: 13px;
          padding: 15px;
          text-align: center;
          font-size: 1.25rem;
          font-weight: 700;
          color: var(--text);
        }

        .sr-btn {
          width: 100%;
          padding: 13px;
          border-radius: 12px;
          border: none;
          font-weight: 700;
          cursor: pointer;
          transition: all 0.2s;
        }

        /* SMALL BACK BUTTON */
        .sr-back-btn {
          width: auto;
          padding: 8px 12px;
          border-radius: 10px;
          font-size: 0.85rem;
          background: rgba(255,255,255,0.05);
          border: 1px solid rgba(255,255,255,0.12);
          color: var(--text-muted);
          cursor: pointer;
          margin-bottom: 0.8rem;
        }

        .sr-primary {
          background: linear-gradient(135deg, var(--clay), var(--clay-light));
          color: white;
          margin-top: 1rem;
          box-shadow: 0 4px 16px rgba(201,119,59,0.3);
        }

        .sr-primary:hover {
          transform: translateY(-1px);
        }

        .sr-secondary {
          background: rgba(255,255,255,0.03);
          border: 1px dashed rgba(255,255,255,0.15);
          color: var(--text-muted);
          margin-top: 0.9rem;
        }

        .sr-summary {
          font-family: "Bebas Neue", sans-serif;
          font-size: 3rem;
          margin-bottom: 1rem;
        }

        .sr-review {
          display: flex;
          justify-content: space-between;
          padding: 10px 12px;
          border-radius: 12px;
          background: rgba(255,255,255,0.03);
          margin-bottom: 0.5rem;
        }

        .sr-error {
          margin-top: 1rem;
          padding: 12px;
          border-radius: 10px;
          background: rgba(239,68,68,0.12);
          border: 1px solid rgba(239,68,68,0.25);
          color: #fca5a5;
        }

        @media (max-width: 860px) {
          .sr-body {
            grid-template-columns: 1fr;
          }
        }
      `}</style>

      <div className="sr-page">
        <div className="sr-header">

          {/* SMALL BACK BUTTON ABOVE TITLE */}
          <button
            className="sr-back-btn"
            onClick={() => navigate("/matches")}
          >
            ← Back to matches
          </button>

          <h1 className="sr-title">Submit Results</h1>
          <div className="sr-sport">{sport}</div>
        </div>

        <div className="sr-body">
          <div className="sr-panel">
            <p className="sr-label">Set Scores</p>

            {sets.map((s, i) => (
              <div key={i} className="sr-set">
                <div className="sr-set-top">
                  <strong>Set {i + 1}</strong>
                  {sets.length > 2 && (
                    <button
                      className="sr-remove"
                      onClick={() => removeSet(i)}
                    >
                      ✕
                    </button>
                  )}
                </div>

                <div className="sr-row">
                  <input
                    className="sr-input"
                    value={s.home}
                    onChange={(e) =>
                      updateSet(i, "home", e.target.value)
                    }
                  />
                  <div>—</div>
                  <input
                    className="sr-input"
                    value={s.away}
                    onChange={(e) =>
                      updateSet(i, "away", e.target.value)
                    }
                  />
                </div>
              </div>
            ))}

            {sets.length < 5 && (
              <button className="sr-btn sr-secondary" onClick={addSet}>
                + Add Set
              </button>
            )}
          </div>

          <div className="sr-panel">
            <p className="sr-label">Match Score</p>

            <div className="sr-summary">
              {homeWins} — {awayWins}
            </div>

            {sets.map((s, i) => (
              <div key={i} className="sr-review">
                <span>Set {i + 1}</span>
                <strong>
                  {s.home || 0} - {s.away || 0}
                </strong>
              </div>
            ))}

            <button
              className="sr-btn sr-primary"
              onClick={submit}
              disabled={saving}
            >
              {saving ? "Submitting..." : "Submit Results"}
            </button>

            {error && <div className="sr-error">{error}</div>}
          </div>
        </div>
      </div>
    </>
  );
}