import { useNavigate, useLocation } from "react-router-dom";
import { useEffect, useState, useRef } from "react";
import { useAuth } from "../context/AuthContext";
import { useMessage } from "../hooks/useMessage";
import MessageBanner from "../components/MessageBanner";
import courtsBg from "../assets/court.jpeg";
import Weather from "../components/Weather";
import "../styles/Home.css";

interface Team {
  id: number;
  name: string;
  elo: number;
  members: string[];
}
interface LadderData {
  id: number;
  name: string;
  team_size: number;
  teams: Team[];
}
interface MyTeam {
  team_id: number;
  team_name: string;
  ladder_name: string;
}
interface MyLadderEntry {
  ladder: LadderData;
  top3: Team[];
  myTeamName: string;
}

/**
 * A widget that displays the current user's ladders and top rankings.
 * 
 * @param {Object} props - Component props.
 * @param {(path: string) => void} props.navigate - Navigation function.
 * @returns {JSX.Element} The rendered LadderWidget component.
 */
function LadderWidget({ navigate }: { navigate: (path: string) => void }) {
  const [myLadders, setMyLadders] = useState<MyLadderEntry[]>([]);
  const [selectedIndex, setSelectedIndex] = useState(0);
  const [loading, setLoading] = useState(true);
  const [dropdownOpen, setDropdownOpen] = useState(false);
  const dropdownRef = useRef<HTMLDivElement>(null);

  useEffect(() => {
    /**
     * Fetches the user's teams and all ladders to build a summary for the widget.
     */
    const fetch_ = async () => {
      try {
        const token = localStorage.getItem("token");
        const [teamsRes, laddersRes] = await Promise.all([
          fetch("/api/teams/my-teams", {
            headers: { Authorization: `Bearer ${token}` },
          }),
          fetch("/api/ladders", {
            headers: { Authorization: `Bearer ${token}` },
          }),
        ]);
        if (!teamsRes.ok || !laddersRes.ok) return;
        const teamsData = await teamsRes.json();
        const laddersData: LadderData[] = await laddersRes.json();
        if (!teamsData.success) return;
        const result: MyLadderEntry[] = (teamsData.teams as MyTeam[])
          .map((myTeam) => {
            const ladder = laddersData.find(
              (l) => l.name === myTeam.ladder_name,
            );
            if (!ladder) return null;
            return {
              ladder,
              top3: ladder.teams.slice(0, 3),
              myTeamName: myTeam.team_name,
            };
          })
          .filter(Boolean) as MyLadderEntry[];
        setMyLadders(result);
      } catch {
        /* silent */
      } finally {
        setLoading(false);
      }
    };
    fetch_();
  }, []);

  useEffect(() => {
    /**
     * Closes the ladder selection dropdown when clicking outside.
     */
    const handler = (e: MouseEvent) => {
      if (
        dropdownRef.current &&
        !dropdownRef.current.contains(e.target as Node)
      )
        setDropdownOpen(false);
    };
    document.addEventListener("mousedown", handler);
    return () => document.removeEventListener("mousedown", handler);
  }, []);

  const selected = myLadders[selectedIndex] ?? null;
  const medals = ["🥇", "🥈", "🥉"];
  const medalColors = ["#f6c90e", "#b8c0cc", "#cd7f32"];

  return (
    <div className="home-widget">
      <div className="widget-stripe widget-stripe--clay" />
      <div className="widget-inner">
        <div className="widget-head">
          <div className="widget-title-row">
            <span className="widget-icon">🏆</span>
            <span className="widget-title">MY LADDERS</span>
          </div>
          <button
            className="widget-link-btn"
            onClick={() => navigate("/ladders")}
          >
            View all →
          </button>
        </div>

        {loading ? (
          <p className="widget-muted">Loading…</p>
        ) : myLadders.length === 0 ? (
          <div style={{ textAlign: "center", padding: "1.5rem 0" }}>
            <p className="widget-muted" style={{ marginBottom: "1.2rem" }}>
              Not in any ladder yet.
            </p>
            <button className="widget-cta" onClick={() => navigate("/ladders")}>
              Browse Ladders
            </button>
          </div>
        ) : (
          <>
            <div
              ref={dropdownRef}
              style={{ position: "relative", marginBottom: "1.5rem" }}
            >
              <button
                className="widget-dropdown-btn"
                onClick={() => setDropdownOpen((o) => !o)}
              >
                <span>{myLadders[selectedIndex]?.ladder.name}</span>
                <span className="widget-chevron">
                  {dropdownOpen ? "▲" : "▼"}
                </span>
              </button>

              {dropdownOpen && (
                <div className="widget-dropdown-menu">
                  <div
                    className="dropdown-scroll-container"
                    onWheel={(e) => e.stopPropagation()}
                  >
                    {myLadders.map((entry, i) => (
                      <button
                        key={entry.ladder.id}
                        className={`widget-dropdown-item${selectedIndex === i ? " active" : ""}`}
                        onClick={() => {
                          setSelectedIndex(i);
                          setDropdownOpen(false);
                        }}
                      >
                        {entry.ladder.name}
                      </button>
                    ))}
                  </div>
                </div>
              )}
            </div>

            {selected && (
              <div
                style={{
                  display: "flex",
                  flexDirection: "column",
                  gap: "10px",
                }}
              >
                {selected.top3.length === 0 ? (
                  <p
                    className="widget-muted"
                    style={{ textAlign: "center", padding: "1rem" }}
                  >
                    No rankings yet.
                  </p>
                ) : (
                  selected.top3.map((team, i) => {
                    const isMe = team.name === selected.myTeamName;
                    return (
                      <div
                        key={team.id}
                        className={`ladder-row${isMe ? " ladder-row--me" : ""}`}
                      >
                        <span style={{ fontSize: "1.2rem", width: "28px" }}>
                          {medals[i]}
                        </span>
                        <span className="ladder-row-name">
                          {selected.ladder.team_size === 1
                            ? team.members[0] || team.name
                            : team.name}
                          {isMe && (
                            <span className="ladder-row-you">● YOU</span>
                          )}
                        </span>
                        <span
                          className="ladder-row-elo"
                          style={{ color: medalColors[i] }}
                        >
                          {team.elo}
                        </span>
                      </div>
                    );
                  })
                )}
              </div>
            )}
          </>
        )}
      </div>
    </div>
  );
}

/**
 * The Home page component. 
 * Displays a hero section for guest users and a dashboard for logged-in users.
 * 
 * @returns {JSX.Element} The rendered Home component.
 */
export default function Home() {
  const navigate = useNavigate();
  const location = useLocation();
  const { loggedInUser } = useAuth();
  const { message, clearMessage, showMessage } = useMessage();
  const routeMessage = location.state?.message as string | undefined;
  const routeMessageType =
    (location.state?.type as "error" | "success" | undefined) ?? "success";

  useEffect(() => {
    /**
     * Handles messages passed via navigation state (e.g. after logout or registration).
     */
    if (routeMessage) {
      showMessage(routeMessage, routeMessageType);
      navigate(location.pathname, { replace: true });
    }
  }, [
    routeMessage,
    routeMessageType,
    showMessage,
    navigate,
    location.pathname,
  ]);

  return (
    <>
      <MessageBanner message={message} onClose={clearMessage} />
      <main
        className="hero"
        style={{
          display: "flex",
          flexDirection: "column",
          alignItems: "center",
        }}
      >
        <div
          className="hero-bg"
          style={{ backgroundImage: `url(${courtsBg})` }}
        />
        <div className="court-lines" />

        {loggedInUser ? (
          <>
            <div className="home-hero-text anim-text">
              <p
                style={{
                  color: "var(--clay)",
                  fontWeight: 700,
                  letterSpacing: "3px",
                  fontSize: "0.82rem",
                  textTransform: "uppercase",
                }}
              >
                Your Club. Your Game.
              </p>
              <div className="home-divider" />
              <h2 className="home-title">
                Manage your tennis &amp; padel experience
              </h2>
              <p className="home-subtitle">
                Track your schedule, follow your progress and connect with
                fellow players — everything your club needs, all in one place.
              </p>
            </div>

            <div className="home-dashboard">
              <div className="anim-w1">
                <LadderWidget navigate={navigate} />
              </div>

              <div className="anim-w2 home-widget">
                <div className="widget-stripe widget-stripe--green" />
                <div className="widget-inner">
                  <div className="widget-head">
                    <div className="widget-title-row">
                      <span className="widget-icon">🌤️</span>
                      <span className="widget-title">WEATHER FORECAST</span>
                    </div>
                  </div>
                  <Weather />
                </div>
              </div>
            </div>
          </>
        ) : (
          <div className="hero-content">
            <p className="hero-eyebrow">Your Club. Your Game.</p>
            <h1 className="hero-title">
              Manage your tennis &<br />
              padel experience
            </h1>
            <p className="hero-subtitle">
              Manage and view your schedule, track your progress, connect with
              fellow players — all in one place for your club.
            </p>
            <div className="hero-actions">
              <button
                className="btn-primary"
                onClick={() => navigate("/register")}
              >
                Get Started
              </button>
              <button
                className="btn-secondary"
                onClick={() => navigate("/login")}
              >
                Sign In
              </button>
            </div>
            <Weather />
          </div>
        )}
      </main>
    </>
  );
}
