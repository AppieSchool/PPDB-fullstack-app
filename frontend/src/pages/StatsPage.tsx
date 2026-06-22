import { useEffect, useState, useRef } from "react";
import { useNavigate } from "react-router-dom";
import { Chart, registerables } from "chart.js";
import "../styles/StatsPage.css";

Chart.register(...registerables);

// ─── Types ────────────────────────────────────────────────────────────────────

interface RecentMatch {
  match_id: number;
  date: string;
  won: boolean;
  my_points: number;
  opp_points: number;
  my_sets: number;
  total_sets: number;
  opponent: string;
  score_str: string;
  elo_before: number;
  elo_after: number;
}

interface Stats {
  current_elo: number;
  wins: number;
  losses: number;
  win_rate: number;
  points_per_game: number;
  points_per_set: number;
  total_matches: number;
  recent_matches: RecentMatch[];
  elo_history: number[];
}

type FilterOption = "15" | "30" | "50";

// ─── ELO Chart (Chart.js) ─────────────────────────────────────────────────────

/**
 * A line chart component showing ELO progression over time.
 * 
 * @param {Object} props - Component props.
 * @param {number[]} props.history - List of ELO values.
 * @param {RecentMatch[]} props.matches - List of corresponding match data.
 * @returns {JSX.Element} The rendered EloChart component.
 */
function EloChart({ history, matches }: { history: number[]; matches: RecentMatch[] }) {
  const canvasRef = useRef<HTMLCanvasElement>(null);
  const chartRef  = useRef<Chart | null>(null);

  useEffect(() => {
    if (!canvasRef.current) return;

    // Destroy previous instance
    if (chartRef.current) {
      chartRef.current.destroy();
      chartRef.current = null;
    }

    if (history.length < 2) return;

    const ctx = canvasRef.current.getContext("2d");
    if (!ctx) return;

    // Build gradient fill
    const gradient = ctx.createLinearGradient(0, 0, 0, 260);
    gradient.addColorStop(0,   "rgba(64,145,108,0.35)");
    gradient.addColorStop(1,   "rgba(64,145,108,0.02)");

    // Point colors: green for win, orange for loss
    // history[0] is the starting ELO (before match 1), so dot i corresponds to matches[i-1]
    const pointColors = history.map((_, i) => {
      if (i === 0) return "rgba(64,145,108,0.0)"; // invisible starting point
      return matches[i - 1]?.won ? "#40916c" : "#c9773b";
    });
    const pointBorderColors = pointColors.map(c =>
      c === "rgba(64,145,108,0.0)" ? "transparent" : "#0d1b12"
    );
    const pointRadii = history.map((_, i) => (i === 0 ? 0 : 5));
    const pointHoverRadii = history.map((_, i) => (i === 0 ? 0 : 8));

    // X labels: empty string for starting point, match index for the rest
    const labels = history.map((_, i) => (i === 0 ? "" : `#${i}`));

    chartRef.current = new Chart(ctx, {
      type: "line",
      data: {
        labels,
        datasets: [{
          data: history,
          borderColor: "#40916c",
          borderWidth: 2.5,
          backgroundColor: gradient,
          fill: true,
          tension: 0.35,
          pointBackgroundColor: pointColors,
          pointBorderColor: pointBorderColors,
          pointBorderWidth: 1.5,
          pointRadius: pointRadii,
          pointHoverRadius: pointHoverRadii,
          pointHoverBackgroundColor: pointColors,
          pointHoverBorderColor: "#f4f9f5",
          pointHoverBorderWidth: 2,
        }],
      },
      options: {
        responsive: true,
        maintainAspectRatio: true,
        animation: { duration: 400 },
        interaction: { mode: "index", intersect: false },
        plugins: {
          legend: { display: false },
          tooltip: {
            backgroundColor: "#1b3a27",
            borderColor: "rgba(64,145,108,0.4)",
            borderWidth: 1,
            titleColor: "#f4f9f5",
            bodyColor: "rgba(143,181,154,0.85)",
            titleFont: { family: "DM Sans, sans-serif", size: 12, weight: "bold" },
            bodyFont: { family: "DM Sans, sans-serif", size: 11 },
            padding: 10,
            callbacks: {
              title(items) {
                const i = items[0].dataIndex;
                if (i === 0) return "";
                const m = matches[i - 1];
                return m ? `${m.won ? "✓ Win" : "✗ Loss"}  ·  ELO ${history[i]}` : "";
              },
              label(item) {
                const i = item.dataIndex;
                if (i === 0) return "";
                const m = matches[i - 1];
                if (!m) return "";
                const delta = m.elo_after - m.elo_before;
                const d = delta >= 0 ? `+${delta}` : `${delta}`;
                const opp = m.opponent.length > 16 ? m.opponent.slice(0, 15) + "…" : m.opponent;
                return `${d}  ·  vs ${opp}`;
              },
            },
          },
        },
        scales: {
          x: {
            grid: { color: "rgba(255,255,255,0.06)" },
            ticks: {
              color: "rgba(143,181,154,0.5)",
              font: { family: "DM Sans, sans-serif", size: 10 },
              maxRotation: 0,
              // Only show a tick every N labels to avoid crowding
              callback(_val, index) {
                if (index === 0) return "";
                const step = Math.max(1, Math.floor(history.length / 10));
                return index % step === 0 ? `#${index}` : "";
              },
            },
            border: { color: "rgba(255,255,255,0.1)" },
          },
          y: {
            grid: { color: "rgba(255,255,255,0.06)" },
            ticks: {
              color: "rgba(143,181,154,0.6)",
              font: { family: "DM Sans, sans-serif", size: 11 },
            },
            title: {
              display: true,
              text: "ELO",
              color: "rgba(143,181,154,0.45)",
              font: { family: "DM Sans, sans-serif", size: 10 },
            },
            border: { color: "rgba(255,255,255,0.1)" },
          },
        },
      },
    });

    return () => {
      chartRef.current?.destroy();
      chartRef.current = null;
    };
  }, [history, matches]);

  if (history.length < 2) {
    return (
      <div style={{ display: "flex", alignItems: "center", justifyContent: "center",
        height: 140, color: "var(--text-muted)", fontSize: "0.9rem" }}>
        Play more matches to see your ELO progression
      </div>
    );
  }

  return (
    <div>
      <canvas ref={canvasRef} style={{ width: "100%", maxHeight: 260 }} />
      {/* Legend */}
      <div style={{ display: "flex", gap: "1rem", justifyContent: "flex-end",
        marginTop: "0.75rem", fontSize: "0.78rem", color: "var(--text-muted)" }}>
        {[["#40916c", "Won"], ["#c9773b", "Lost"]].map(([color, label]) => (
          <span key={label} style={{ display: "flex", alignItems: "center", gap: 5 }}>
            <span style={{ width: 9, height: 9, borderRadius: "50%",
              background: color, display: "inline-block" }} />
            {label}
          </span>
        ))}
      </div>
    </div>
  );
}

// ─── Stat Card ────────────────────────────────────────────────────────────────

/**
 * A small card component for individual statistics.
 * 
 * @param {Object} props - Component props.
 * @param {string} props.label - The label of the stat.
 * @param {string | number} props.value - The value of the stat.
 * @param {string} [props.sub] - Optional sub-text.
 * @param {string} props.icon - Emoji icon for the stat.
 * @param {boolean} [props.accent=false] - If true, use an accented background.
 * @returns {JSX.Element} The rendered StatCard component.
 */
function StatCard({ label, value, sub, icon, accent = false }:
  { label: string; value: string | number; sub?: string; icon: string; accent?: boolean }) {
  return (
    <div
      style={{
        background: accent
          ? "linear-gradient(135deg, rgba(45,106,79,0.22), rgba(64,145,108,0.10))"
          : "rgba(255,255,255,0.04)",
        border: `1px solid ${accent ? "rgba(64,145,108,0.30)" : "rgba(255,255,255,0.10)"}`,
        borderRadius: 14, padding: "1.4rem 1.5rem",
        display: "flex", flexDirection: "column" as const, gap: 6,
        transition: "transform 0.2s, border-color 0.2s",
      }}
      onMouseEnter={e => {
        (e.currentTarget as HTMLDivElement).style.transform = "translateY(-2px)";
        (e.currentTarget as HTMLDivElement).style.borderColor = accent
          ? "rgba(64,145,108,0.55)" : "rgba(255,255,255,0.22)";
      }}
      onMouseLeave={e => {
        (e.currentTarget as HTMLDivElement).style.transform = "translateY(0)";
        (e.currentTarget as HTMLDivElement).style.borderColor = accent
          ? "rgba(64,145,108,0.30)" : "rgba(255,255,255,0.10)";
      }}
    >
      <div style={{ fontSize: "1.4rem" }}>{icon}</div>
      <div style={{ fontSize: "0.7rem", fontWeight: 700, letterSpacing: "2px",
        textTransform: "uppercase" as const, color: "var(--text-muted)" }}>{label}</div>
      <div style={{ fontFamily: "'Bebas Neue', sans-serif", fontSize: "2.4rem",
        color: accent ? "var(--green-light)" : "var(--text)", lineHeight: 1, letterSpacing: "1px" }}>
        {value}
      </div>
      {sub && <div style={{ fontSize: "0.78rem", color: "var(--text-muted)" }}>{sub}</div>}
    </div>
  );
}

// ─── Match Row ────────────────────────────────────────────────────────────────

/**
 * A row component for a single match in the history list.
 * 
 * @param {Object} props - Component props.
 * @param {RecentMatch} props.m - The match data.
 * @param {number} props.idx - Index for animation delay.
 * @returns {JSX.Element} The rendered MatchRow component.
 */
function MatchRow({ m, idx }: { m: RecentMatch; idx: number }) {
  const delta   = m.elo_after - m.elo_before;
  const dateStr = new Date(m.date).toLocaleDateString("nl-BE", {
    day: "numeric", month: "short", year: "numeric" });

  return (
    <div
      style={{
        display: "grid", gridTemplateColumns: "44px 1fr 88px 64px 110px 64px",
        gap: 8, alignItems: "center", padding: "0.85rem 1rem", borderRadius: 10,
        borderLeft: `3px solid ${m.won ? "#40916c" : "#c9773b"}`,
        background: "rgba(255,255,255,0.03)", fontSize: "0.88rem",
        animationDelay: `${idx * 30}ms`, animation: "slideIn 0.3s ease both",
        transition: "background 0.2s",
      }}
      onMouseEnter={e => { (e.currentTarget as HTMLDivElement).style.background = "rgba(255,255,255,0.06)"; }}
      onMouseLeave={e => { (e.currentTarget as HTMLDivElement).style.background = "rgba(255,255,255,0.03)"; }}
    >
      <div style={{ width: 28, height: 28, borderRadius: 7, display: "flex",
        alignItems: "center", justifyContent: "center", fontSize: "0.78rem", fontWeight: 800,
        background: m.won ? "rgba(64,145,108,0.2)" : "rgba(201,119,59,0.2)",
        color: m.won ? "#40916c" : "#c9773b" }}>
        {m.won ? "W" : "L"}
      </div>
      <div style={{ color: "var(--text)", fontWeight: 500, overflow: "hidden",
        textOverflow: "ellipsis", whiteSpace: "nowrap" as const }}>
        vs {m.opponent}
      </div>
      <div style={{ fontFamily: "'Bebas Neue', sans-serif", fontSize: "1rem",
        letterSpacing: "1px", color: "var(--text)" }}>{m.score_str}</div>
      <div style={{ color: "var(--text-muted)", fontSize: "0.82rem" }}>
        {m.my_sets}/{m.total_sets}
      </div>
      <div style={{ color: "var(--text-muted)", fontSize: "0.82rem" }}>{dateStr}</div>
      <div style={{ fontWeight: 700, fontSize: "0.88rem", textAlign: "right" as const,
        color: delta >= 0 ? "#40916c" : "#c9773b" }}>
        {delta >= 0 ? "+" : ""}{delta}
      </div>
    </div>
  );
}

// ─── Filter Button ────────────────────────────────────────────────────────────

/**
 * A toggle button for filtering the number of matches shown in the chart.
 * 
 * @param {Object} props - Component props.
 * @param {string} props.label - Button label.
 * @param {boolean} props.active - If true, the filter is active.
 * @param {() => void} props.onClick - Callback when the filter is clicked.
 * @returns {JSX.Element} The rendered FilterBtn component.
 */
function FilterBtn({ label, active, onClick }:
  { label: string; active: boolean; onClick: () => void }) {
  return (
    <button onClick={onClick} style={{
      padding: "6px 18px", borderRadius: 20, border: "1px solid",
      fontSize: "0.85rem", cursor: "pointer", fontFamily: "DM Sans, sans-serif",
      fontWeight: active ? 600 : 400,
      borderColor: active ? "var(--green-light)" : "var(--border)",
      background: active ? "rgba(64,145,108,0.15)" : "transparent",
      color: active ? "var(--green-light)" : "var(--text-muted)",
      transition: "all 0.15s",
    }}>
      {label}
    </button>
  );
}

// ─── Main Page ────────────────────────────────────────────────────────────────

/**
 * The StatsPage component.
 * Displays an in-depth analysis of the user's performance, including ELO progression and match history.
 * 
 * @returns {JSX.Element | null} The rendered StatsPage component.
 */
export default function StatsPage() {
  const [stats, setStats]     = useState<Stats | null>(null);
  const [loading, setLoading] = useState(true);
  const [error, setError]     = useState("");
  const [filter, setFilter]   = useState<FilterOption>("30");
  const navigate = useNavigate();

  useEffect(() => {
    const token = localStorage.getItem("token");
    if (!token) { navigate("/"); return; }
    fetch("/api/profile/stats", { headers: { Authorization: `Bearer ${token}` } })
      .then(r => r.json())
      .then(data => { setStats(data); setLoading(false); })
      .catch(() => { setError("Could not load statistics."); setLoading(false); });
  }, [navigate]);

  if (loading) return (
    <div style={{ display: "flex", flexDirection: "column" as const, alignItems: "center",
      justifyContent: "center", minHeight: "60vh", gap: "1rem", color: "var(--text-muted)" }}>
      <div style={{ width: 36, height: 36, border: "3px solid var(--border)",
        borderTopColor: "var(--green-light)", borderRadius: "50%",
        animation: "spin 0.8s linear infinite" }} />
      <span>Loading…</span>
    </div>
  );

  if (error) return (
    <div style={{ display: "flex", flexDirection: "column" as const, alignItems: "center",
      justifyContent: "center", minHeight: "60vh", gap: "1rem", color: "var(--text-muted)" }}>
      <span>{error}</span>
      <button onClick={() => navigate(-1)} style={{ background: "var(--card-bg)",
        border: "1px solid var(--border)", color: "var(--text-muted)",
        padding: "8px 18px", borderRadius: 8, cursor: "pointer", fontFamily: "DM Sans, sans-serif" }}>
        ← Back
      </button>
    </div>
  );

  if (!stats) return null;

  // ── Apply filter ──────────────────────────────────────────────────────────
  const sliceCount     = parseInt(filter);
  const visibleMatches = stats.recent_matches.slice(-sliceCount);
  // elo_history has length = recent_matches.length + 1
  const visibleHistory = stats.elo_history.slice(-(visibleMatches.length + 1));

  const noMatches = stats.total_matches === 0;

  return (
    <div style={{ position: "relative", minHeight: "100vh", padding: "0 2rem 5rem",
      maxWidth: 920, margin: "0 auto", overflowX: "hidden" }}>

      {/* Ambient orbs */}
      <div style={{ position: "fixed", top: -100, right: -150, width: 500, height: 500,
        borderRadius: "50%", filter: "blur(80px)", pointerEvents: "none", zIndex: 0,
        background: "radial-gradient(circle, rgba(45,106,79,0.16) 0%, transparent 70%)" }} />
      <div style={{ position: "fixed", bottom: 100, left: -100, width: 400, height: 400,
        borderRadius: "50%", filter: "blur(80px)", pointerEvents: "none", zIndex: 0,
        background: "radial-gradient(circle, rgba(201,119,59,0.10) 0%, transparent 70%)" }} />

      {/* ── Header ── */}
      <div style={{ position: "relative", zIndex: 1, display: "flex", alignItems: "center",
        gap: "1.5rem", padding: "2rem 0 2.5rem", borderBottom: "1px solid var(--border)",
        marginBottom: "2.5rem", animation: "fadeUp 0.5s ease both" }}>
        <button onClick={() => navigate(-1)} style={{ background: "var(--card-bg)",
          border: "1px solid var(--border)", color: "var(--text-muted)",
          fontFamily: "DM Sans, sans-serif", fontSize: "0.85rem", fontWeight: 500,
          padding: "8px 16px", borderRadius: 8, cursor: "pointer", whiteSpace: "nowrap" as const,
          transition: "all 0.2s" }}
          onMouseEnter={e => { (e.currentTarget as HTMLButtonElement).style.color = "var(--text)";
            (e.currentTarget as HTMLButtonElement).style.borderColor = "var(--green-light)"; }}
          onMouseLeave={e => { (e.currentTarget as HTMLButtonElement).style.color = "var(--text-muted)";
            (e.currentTarget as HTMLButtonElement).style.borderColor = "var(--border)"; }}>
          ← Back
        </button>
        <div style={{ flex: 1 }}>
          <div style={{ fontSize: "0.7rem", fontWeight: 700, letterSpacing: "3px",
            textTransform: "uppercase" as const, color: "var(--clay)", marginBottom: 4 }}>
            Performance Overview
          </div>
          <h1 style={{ fontFamily: "'Bebas Neue', sans-serif", fontSize: "2.8rem",
            letterSpacing: "2px", color: "var(--text)", lineHeight: 1 }}>
            Your Stats
          </h1>
        </div>
        <div style={{ display: "flex", flexDirection: "column" as const, alignItems: "center",
          background: "linear-gradient(135deg, var(--mid), rgba(45,106,79,0.3))",
          border: "1px solid rgba(64,145,108,0.3)", borderRadius: 14,
          padding: "14px 22px", minWidth: 90, boxShadow: "0 0 24px rgba(45,106,79,0.15)" }}>
          <span style={{ fontFamily: "'Bebas Neue', sans-serif", fontSize: "2rem",
            color: "var(--green-light)", lineHeight: 1 }}>{stats.current_elo}</span>
          <span style={{ fontSize: "0.65rem", fontWeight: 700, letterSpacing: "2px",
            color: "var(--text-muted)", textTransform: "uppercase" as const, marginTop: 2 }}>
            ELO
          </span>
        </div>
      </div>

      {noMatches ? (
        <div style={{ position: "relative", zIndex: 1, display: "flex",
          flexDirection: "column" as const, alignItems: "center", justifyContent: "center",
          padding: "6rem 2rem", textAlign: "center", color: "var(--text-muted)",
          animation: "fadeUp 0.5s ease both" }}>
          <div style={{ fontSize: "3.5rem", marginBottom: "1rem" }}>🎾</div>
          <h2 style={{ fontFamily: "'Bebas Neue', sans-serif", fontSize: "2rem",
            color: "var(--text)", marginBottom: "0.5rem" }}>No matches yet</h2>
          <p>Play your first match to build your statistics.</p>
        </div>
      ) : (
        <>
          {/* ── Stat cards ── */}
          <section style={{ position: "relative", zIndex: 1,
            display: "grid", gridTemplateColumns: "repeat(auto-fit, minmax(180px, 1fr))",
            gap: "1rem", marginBottom: "2rem", animation: "fadeUp 0.5s 0.1s ease both" }}>
            <StatCard label="Win Rate" value={`${stats.win_rate}%`}
              sub={`${stats.wins} won — ${stats.losses} lost`} icon="🏆" accent />
            <StatCard label="Points / Match" value={stats.points_per_game}
              sub="average per match" icon="📊" />
            <StatCard label="Points / Set" value={stats.points_per_set}
              sub="average per set" icon="🎯" />
            <StatCard label="Total Matches" value={stats.total_matches}
              sub="matches played" icon="📅" />
          </section>

          {/* ── ELO Chart ── */}
          <section style={{ position: "relative", zIndex: 1,
            background: "rgba(255,255,255,0.03)", border: "1px solid var(--border)",
            borderRadius: 14, padding: "1.6rem 1.5rem 1.2rem", marginBottom: "2rem",
            animation: "fadeUp 0.5s 0.2s ease both" }}>

            <div style={{ display: "flex", alignItems: "center",
              justifyContent: "space-between", flexWrap: "wrap" as const,
              gap: "0.75rem", marginBottom: "1.2rem" }}>
              <div style={{ display: "flex", alignItems: "center", gap: 8,
                fontSize: "0.7rem", fontWeight: 700, letterSpacing: "2px",
                textTransform: "uppercase" as const, color: "var(--text-muted)" }}>
                <span style={{ width: 6, height: 6, borderRadius: "50%",
                  background: "var(--green-light)", boxShadow: "0 0 6px var(--green-light)",
                  display: "inline-block" }} />
                ELO progression — last {visibleMatches.length} matches
              </div>
              <div style={{ display: "flex", gap: "0.4rem" }}>
                <FilterBtn label="15"  active={filter === "15"}  onClick={() => setFilter("15")} />
                <FilterBtn label="30"  active={filter === "30"}  onClick={() => setFilter("30")} />
                <FilterBtn label="50"  active={filter === "50"}  onClick={() => setFilter("50")} />
              </div>
            </div>

            <EloChart history={visibleHistory} matches={visibleMatches} />
          </section>

          {/* ── Match history ── */}
          <section style={{ position: "relative", zIndex: 1,
            animation: "fadeUp 0.5s 0.3s ease both" }}>
            <div style={{ display: "flex", alignItems: "center", gap: 8,
              fontSize: "0.7rem", fontWeight: 700, letterSpacing: "2px",
              textTransform: "uppercase" as const, color: "var(--text-muted)",
              marginBottom: "1rem" }}>
              <span style={{ width: 6, height: 6, borderRadius: "50%",
                background: "var(--clay)", boxShadow: "0 0 6px var(--clay)",
                display: "inline-block" }} />
              Recent Matches
            </div>

            <div style={{ display: "grid", gridTemplateColumns: "44px 1fr 88px 64px 110px 64px",
              gap: 8, padding: "0 1rem 0.6rem", fontSize: "0.65rem", fontWeight: 700,
              letterSpacing: "2px", textTransform: "uppercase" as const, color: "var(--text-muted)",
              borderBottom: "1px solid var(--border)", marginBottom: "0.5rem" }}>
              <span>Res.</span><span>Opponent</span><span>Score</span>
              <span>Sets</span><span>Date</span>
              <span style={{ textAlign: "right" as const }}>ELO Δ</span>
            </div>

            <div style={{ display: "flex", flexDirection: "column" as const, gap: 6 }}>
              {[...visibleMatches].reverse().map((m, i) => (
                <MatchRow key={m.match_id} m={m} idx={i} />
              ))}
            </div>
          </section>
        </>
      )}

      <style>{`
        @keyframes fadeUp  { from { opacity:0; transform:translateY(18px); } to { opacity:1; transform:translateY(0); } }
        @keyframes slideIn { from { opacity:0; transform:translateX(-10px); } to { opacity:1; transform:translateX(0); } }
        @keyframes spin    { to { transform:rotate(360deg); } }
      `}</style>
    </div>
  );
}
