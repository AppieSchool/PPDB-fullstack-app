import { useCallback, useEffect, useState } from "react";
import { useNavigate } from "react-router-dom";
import { useAuth } from "../context/AuthContext";
import MessageBanner from "../components/MessageBanner";
import { useMessage } from "../hooks/useMessage";
import "../styles/Matches.css";

import type {
  Match,
  ConfirmPopup,
  SchedulingModal,
  TabKey,
} from "../components/matches/matchConstants";
import MatchCard from "../components/matches/MatchCard";
import ConfirmResultModal from "../components/matches/ConfirmResultModal";
import ScheduleMatchModal from "../components/matches/ScheduleMatchModal";

// ─────────────────────────────────────────────────────────────────────────────
// Main component
// ─────────────────────────────────────────────────────────────────────────────

/**
 * The Matches page component.
 * A comprehensive view for managing match proposals, scheduling, and results.
 * Supports filtering matches by their status (Pending, Confirmed, Cancelled).
 * 
 * @returns {JSX.Element} The rendered Matches component.
 */
export default function Matches() {
  const { logout, isAdmin } = useAuth();
  const { message, clearMessage, showMessage } = useMessage();
  const navigate = useNavigate();

  const [matches, setMatches] = useState<Match[]>([]);
  const [myTeamIds, setMyTeamIds] = useState<Set<number>>(new Set());
  const [myUserId, setMyUserId] = useState<number | null>(null);
  const [loading, setLoading] = useState(true);
  const [busyMatchId, setBusyMatchId] = useState<number | null>(null);
  const [activeTab, setActiveTab] = useState<TabKey>("all");

  const [confirmPopup, setConfirmPopup] = useState<ConfirmPopup | null>(null);
  const [confirmBusy, setConfirmBusy] = useState(false);
  const [schedulingModal, setSchedulingModal] =
    useState<SchedulingModal | null>(null);

  useEffect(() => {
    const handler = () =>
      setConfirmPopup((p) => (p ? { ...p, step: "warning" } : null));
    document.addEventListener("cr-next-step", handler);
    return () => document.removeEventListener("cr-next-step", handler);
  }, []);

  const getToken = () => localStorage.getItem("token");

  useEffect(() => {
    const token = getToken();
    if (!token) return;
    try {
      const payload = JSON.parse(atob(token.split(".")[1]));
      setMyUserId(parseInt(payload.sub, 10));
    } catch {
      /* ignore */
    }
  }, []);

  const loadMatches = useCallback(async () => {
    const token = getToken();
    if (!token) {
      showMessage("Log in to view your matches", "error");
      setLoading(false);
      return;
    }
    setLoading(true);
    try {
      const res = await fetch("/api/matches", {
        headers: { Authorization: `Bearer ${token}` },
      });
      if (res.status === 401) {
        logout();
        showMessage("Session expired", "error");
        setMatches([]);
        return;
      }
      const data = await res.json();
      if (!res.ok || !data.success) {
        showMessage(data.error || "Failed to load matches", "error");
        return;
      }
      setMatches(data.matches);
    } catch { showMessage("Could not connect to the server", "error"); }
    finally { setLoading(false); }
  }, [logout, showMessage]);

  const loadMyTeams = useCallback(async () => {
    const token = getToken();
    if (!token) return;
    try {
      const res = await fetch("/api/teams/my-teams", {
        headers: { Authorization: `Bearer ${token}` },
      });
      if (res.status === 401) {
        logout();
        return;
      }
      const data = await res.json();
      setMyTeamIds(
        new Set<number>(
          (data.teams || []).map((t: { team_id: number }) => t.team_id),
        ),
      );
    } catch {
      setMyTeamIds(new Set());
    }
  }, [logout]);

  useEffect(() => {
    void loadMyTeams();
    void loadMatches();
  }, [loadMatches, loadMyTeams]);

  // ── Actions ──

  const postMatchAction = async (
    matchId: number,
    path: "confirm" | "decline",
  ) => {
    const token = getToken();
    if (!token) return;
    setBusyMatchId(matchId);
    try {
      const res = await fetch(`/api/matches/${matchId}/${path}`, {
        method: "POST",
        headers: { Authorization: `Bearer ${token}`, "Content-Type": "application/json" },
      });
      if (res.status === 401) {
        logout();
        showMessage("Session expired", "error");
        return;
      }
      const data = await res.json();
      if (!res.ok) {
        showMessage(data.error || "Action failed", "error");
        return;
      }
      if (path === "confirm") {
        showMessage(
          data.status === "confirmed"
            ? "Match confirmed by both teams!"
            : "Confirmation saved — waiting on other team.",
          "success",
        );
      } else {
        showMessage("Match declined and cancelled.", "success");
      }
      await loadMatches();
    } catch { showMessage("Could not connect to the server", "error"); }
    finally { setBusyMatchId(null); }
  };

  const handleConfirmResult = async (matchId: number) => {
    const token = getToken();
    if (!token) return;
    setConfirmBusy(true);
    try {
      const res = await fetch(`/api/matches/${matchId}/confirm-results`, {
        method: "POST",
        headers: { Authorization: `Bearer ${token}`, "Content-Type": "application/json" },
      });
      const data = await res.json();
      if (!res.ok) {
        const msg: Record<string, string> = {
          match_not_found: "Match not found.",
          match_not_confirmable: "Match cannot be confirmed.",
          match_already_completed: "Match is already completed.",
          forbidden: "Access denied.",
          reporter_cannot_confirm_own_result:
            "You cannot confirm your own result.",
        };
        showMessage(
          msg[data.error] ?? data.error ?? "Confirmation failed",
          "error",
        );
        return;
      }
      showMessage("Results confirmed! ELO points updated.", "success");
      setConfirmPopup(null);
      await loadMatches();
    } catch { showMessage("Could not connect to the server", "error"); }
    finally { setConfirmBusy(false); }
  };

  const handleDeclineResult = async (matchId: number) => {
    const token = getToken();
    if (!token) return;
    setBusyMatchId(matchId);
    try {
      const res = await fetch(`/api/matches/${matchId}/decline-result`, {
        method: "POST",
        headers: { Authorization: `Bearer ${token}`, "Content-Type": "application/json" },
      });
      const data = await res.json();
      if (!res.ok) {
        const msg: Record<string, string> = {
          match_not_found: "Match not found.",
          no_result_to_decline: "No results to decline.",
          reporter_cannot_decline_own_result:
            "You cannot decline your own result.",
          forbidden: "Access denied.",
          match_not_in_valid_state: "Invalid match status.",
        };
        showMessage(
          msg[data.error] ?? data.error ?? "Decline failed",
          "error",
        );
        return;
      }
      showMessage(
        "Results declined. Both teams can now submit results again.",
        "success",
      );
      await loadMatches();
    } catch { showMessage("Could not connect to the server", "error"); }
    finally { setBusyMatchId(null); }
  };

  // ── Scheduling ──

  const handleOpenScheduling = async (match: Match) => {
    const token = getToken();
    if (!token) return;

    setSchedulingModal({
      matchId: match.id,
      step: "loading",
      overlappingDates: [],
      otherPlayers: [],
      chosenDate: "",
      chosenTime: "",
      conflictNames: [],
      saving: false,
    });

    const claimRes = await fetch(`/api/matches/${match.id}/claim-scheduling`, {
      method: "POST",
      headers: { Authorization: `Bearer ${token}` },
    });
    const claimData = await claimRes.json();

    if (!claimRes.ok) {
      showMessage(claimData.error || "Scheduling failed", "error");
      setSchedulingModal(null);
      return;
    }
    if (claimData.already_claimed && !claimData.is_mine) {
      showMessage(
        `${claimData.claimer_name} is already scheduling.`,
        "error",
      );
      setSchedulingModal(null);
      await loadMatches();
      return;
    }

    const infoRes = await fetch(`/api/matches/${match.id}/scheduling-info`, {
      headers: { Authorization: `Bearer ${token}` },
    });
    const infoData = await infoRes.json();

    if (!infoRes.ok) {
      showMessage(
        infoData.error || "Failed to fetch availabilities",
        "error",
      );
      setSchedulingModal(null);
      return;
    }

    setSchedulingModal((p) =>
      p
        ? {
            ...p,
            step: "pick-date",
            overlappingDates: infoData.overlapping_dates ?? [],
            otherPlayers: infoData.other_players ?? [],
          }
        : null,
    );
    await loadMatches();
  };

  const handlePickDate = (date: string) => {
    if (!date) {
      setSchedulingModal((p) =>
        p ? { ...p, step: "pick-date", chosenDate: "" } : null,
      );
      return;
    }
    setSchedulingModal((p) =>
      p ? { ...p, chosenDate: date, step: "pick-time" } : null,
    );
  };

  const handlePickTime = (time: string) => {
    if (!time) {
      setSchedulingModal((p) =>
        p ? { ...p, step: "pick-time", chosenTime: "" } : null,
      );
      return;
    }
    setSchedulingModal((p) =>
      p ? { ...p, chosenTime: time, step: "confirm" } : null,
    );
  };

  const handleConfirmSchedule = async () => {
    if (!schedulingModal) return;
    const token = getToken();
    if (!token) return;
    setSchedulingModal((p) => (p ? { ...p, saving: true } : null));
    try {
      const res = await fetch(
        `/api/matches/${schedulingModal.matchId}/schedule`,
        {
          method: "POST",
          headers: {
            Authorization: `Bearer ${token}`,
            "Content-Type": "application/json",
          },
          body: JSON.stringify({
            date: schedulingModal.chosenDate,
            time: schedulingModal.chosenTime,
          }),
        },
      );
      const data = await res.json();
      if (res.status === 409 && data.error === "availability_conflict") {
        setSchedulingModal((p) =>
          p
            ? {
                ...p,
                step: "conflict",
                conflictNames: data.unavailable_players ?? [],
                saving: false,
              }
            : null,
        );
        return;
      }
      if (!res.ok) {
        showMessage(data.error || "Scheduling failed", "error");
        setSchedulingModal((p) => (p ? { ...p, saving: false } : null));
        return;
      }
      showMessage(
        `Match scheduled on ${schedulingModal.chosenDate} at ${schedulingModal.chosenTime}! 🎉`,
        "success",
      );
      setSchedulingModal(null);
      await loadMatches();
    } catch {
      showMessage("Could not connect to the server", "error");
      setSchedulingModal((p) => (p ? { ...p, saving: false } : null));
    }
  };

  const handleRetrySchedule = () => {
    setSchedulingModal((p) =>
      p
        ? {
            ...p,
            step: "pick-date",
            chosenDate: "",
            chosenTime: "",
            conflictNames: [],
          }
        : null,
    );
  };

  // ── Tab filtering ──

  const tabCounts: Record<TabKey, number> = {
    all: matches.filter((m) => m.status !== "completed").length,
    pending: matches.filter((m) => m.status === "pending" && !m.cancelled)
      .length,
    confirmed: matches.filter((m) => m.status === "confirmed").length,
    cancelled: matches.filter((m) => m.cancelled || m.status === "cancelled")
      .length,
  };

  const filteredMatches =
    activeTab === "all"
      ? matches.filter((m) => m.status !== "completed")
      : activeTab === "cancelled"
        ? matches.filter((m) => m.cancelled || m.status === "cancelled")
        : matches.filter((m) => m.status === activeTab && !m.cancelled);

  const TAB_CONFIG: { key: TabKey; label: string }[] = [
    { key: "all", label: "All" },
    { key: "pending", label: "Pending" },
    { key: "confirmed", label: "Confirmed" },
    { key: "cancelled", label: "Cancelled" },
  ];

  // ─────────────────────────────────────────────────────────────────────────
  // Render
  // ─────────────────────────────────────────────────────────────────────────

  return (
    <div className="mx-root">
      <MessageBanner message={message} onClose={clearMessage} />

      {confirmPopup && (
        <ConfirmResultModal
          popup={confirmPopup}
          onClose={() => setConfirmPopup(null)}
          onConfirm={handleConfirmResult}
          onBack={() =>
            setConfirmPopup((p) => (p ? { ...p, step: "preview" } : null))
          }
          busy={confirmBusy}
        />
      )}

      {schedulingModal && (
        <ScheduleMatchModal
          modal={schedulingModal}
          onClose={() => setSchedulingModal(null)}
          onPickDate={handlePickDate}
          onPickTime={handlePickTime}
          onConfirm={handleConfirmSchedule}
          onRetry={handleRetrySchedule}
        />
      )}

      <div className="mx-page">
        {/* Top bar */}
        <div className="mx-topbar">
          <div>
            <h2 className="mx-topbar-title">Matches</h2>
            <p className="mx-topbar-sub">
              Plan, accept, and track your matches.
            </p>
          </div>
          <button
            className="mx-refresh-btn"
            onClick={() => {
              void loadMatches();
            }}
            disabled={loading}
          >
            ↻ Refresh
          </button>
        </div>

        {/* Content */}
        <div className="mx-content">
          {/* Tab strip */}
          <div className="mx-tabs" role="tablist">
            {TAB_CONFIG.map(({ key, label }) => (
              <button
                key={key}
                role="tab"
                aria-selected={activeTab === key}
                className={`mx-tab ${activeTab === key ? `active tab-${key}` : ""}`}
                onClick={() => setActiveTab(key)}
              >
                {label}
                {tabCounts[key] > 0 && (
                  <span className="mx-badge">{tabCounts[key]}</span>
                )}
              </button>
            ))}
          </div>

          {loading ? (
            <div className="mx-empty">
              <div className="mx-empty-icon">⏳</div>
              <p className="mx-empty-text">Loading matches…</p>
            </div>
          ) : filteredMatches.length === 0 ? (
            <div className="mx-empty">
              <div className="mx-empty-icon">🎾</div>
              <p className="mx-empty-text">
                {activeTab === "all"
                  ? "No matches found."
                  : `No ${activeTab} matches.`}
              </p>
            </div>
          ) : (
            <div className="mx-matches-list">
              {filteredMatches.map((m) => (
                <MatchCard
                  key={m.id}
                  match={m}
                  myTeamIds={myTeamIds}
                  myUserId={myUserId}
                  isAdmin={isAdmin}
                  busyMatchId={busyMatchId}
                  onOpenScheduling={handleOpenScheduling}
                  onPostAction={postMatchAction}
                  onNavigateSubmitResults={(id, sport) =>
                    navigate(`/matches/${id}/submit-results`, {
                      state: { sport },
                    })
                  }
                  onOpenConfirmResults={(id, scores) =>
                    setConfirmPopup({ matchId: id, scores, step: "preview" })
                  }
                  onDeclineResults={handleDeclineResult}
                />
              ))}
            </div>
          )}
        </div>
      </div>
    </div>
  );
}
