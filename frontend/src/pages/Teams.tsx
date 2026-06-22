import { useState, useEffect, useCallback, useMemo } from "react";
import { useMessage } from "../hooks/useMessage";
import MessageBanner from "../components/MessageBanner";
import "../styles/Teams.css";

import type { Ladder, MyTeam } from "../components/teams/teamConstants";
import { authHeader } from "../components/teams/teamConstants";
import JoinTeamModal from "../components/teams/JoinTeamModal";
import InvitePlayerModal from "../components/teams/InvitePlayerModal";
import RestrictionModal from "../components/teams/RestrictionModal";
import LadderCard from "../components/teams/LadderCard";

// ─────────────────────────────────────────────────────────────────────────────
// Main component
// ─────────────────────────────────────────────────────────────────────────────

/**
 * The Teams page component.
 *
 * Single-column accordion view of every ladder available to the user. Ladders
 * where the user is already enrolled auto-expand on load so the user can see
 * their team rank and use the inline invite / leave actions directly.
 *
 * @returns {JSX.Element} The rendered Teams component.
 */
export default function Teams() {
  const { message, clearMessage, showMessage } = useMessage();

  const [ladders, setLadders] = useState<Ladder[]>([]);
  const [myTeams, setMyTeams] = useState<MyTeam[]>([]);
  const [loading, setLoading] = useState(true);
  const [busy, setBusy] = useState(false);
  const [expanded, setExpanded] = useState<Set<number>>(new Set());

  // Popups
  const [joinTarget, setJoinTarget] = useState<Ladder | null>(null);
  const [inviteTarget, setInviteTarget] = useState<MyTeam | null>(null);
  const [restrictionData, setRestrictionData] = useState<{
    name: string;
    msg: string;
  } | null>(null);

  const fetchAll = useCallback(async () => {
    setLoading(true);
    try {
      const [lRes, mRes] = await Promise.all([
        fetch("/api/ladders", { headers: authHeader() }),
        fetch("/api/teams/my-teams", { headers: authHeader() }),
      ]);

      if (lRes.ok) {
        const lData = await lRes.json();
        setLadders(lData);
      }

      if (mRes.ok) {
        const mData = await mRes.json();
        if (mData.success) setMyTeams(mData.teams);
      }
    } catch {
      showMessage("Could not connect to server", "error");
    } finally {
      setLoading(false);
    }
  }, [showMessage]);

  useEffect(() => {
    fetchAll();
  }, [fetchAll]);

  // ── Derived lookups ─────────────────────────────────────────────────────────

  // Map ladder_id → MyTeam for that ladder (so LadderCard knows which team is
  // the user's, and can show inline invite / leave actions).
  const myTeamByLadderId = useMemo(() => {
    const map = new Map<number, MyTeam>();
    for (const t of myTeams) {
      const ladder = ladders.find((l) => l.name === t.ladder_name);
      if (ladder) map.set(ladder.id, t);
    }
    return map;
  }, [myTeams, ladders]);

  const myTeamIdsSet = useMemo(
    () => new Set(myTeams.map((t) => t.team_id)),
    [myTeams],
  );

  // Auto-expand any ladder the user is already enrolled in, so their team is
  // visible immediately. Runs whenever the enrolled ladder set changes.
  useEffect(() => {
    if (myTeamByLadderId.size === 0) return;
    setExpanded((prev) => {
      const next = new Set(prev);
      for (const ladderId of myTeamByLadderId.keys()) next.add(ladderId);
      return next;
    });
  }, [myTeamByLadderId]);

  // ── Handlers ────────────────────────────────────────────────────────────────

  const toggleExpanded = (id: number) =>
    setExpanded((prev) => {
      const next = new Set(prev);
      if (next.has(id)) next.delete(id);
      else next.add(id);
      return next;
    });

  const handleLeaveTeam = async (teamId: number) => {
    setBusy(true);
    try {
      const res = await fetch(`/api/teams/${teamId}/leave`, {
        method: "POST",
        headers: authHeader(),
      });
      const data = await res.json();
      if (data.success) {
        showMessage("You left the team.", "success");
        fetchAll();
      } else {
        showMessage(data.error || "Leave failed", "error");
      }
    } catch {
      showMessage("Network error", "error");
    } finally {
      setBusy(false);
    }
  };

  // ── Render ──────────────────────────────────────────────────────────────────

  return (
    <div className="teams-page">
      <MessageBanner message={message} onClose={clearMessage} />

      {/* Top bar */}
      <div className="teams-topbar">
        <h1 className="teams-topbar-title">Teams &amp; Ladders</h1>
        <p className="teams-topbar-sub">
          Your club&apos;s ladders — expand one to see its teams, join, or
          manage your own.
        </p>
      </div>

      {/* Body */}
      <div className="teams-body">
        {loading && ladders.length === 0 ? (
          <div className="teams-loading">
            <div className="teams-spinner" />
            Loading ladders…
          </div>
        ) : ladders.length === 0 ? (
          <div className="teams-empty-state">
            <div className="teams-empty-icon">🏆</div>
            <div className="teams-empty-title">No ladders yet</div>
            <p>
              Your club hasn&apos;t created any ladders. Check back later or
              contact your club admin.
            </p>
          </div>
        ) : (
          ladders.map((ladder) => (
            <LadderCard
              key={ladder.id}
              ladder={ladder}
              myTeamInThisLadder={myTeamByLadderId.get(ladder.id) ?? null}
              isOpen={expanded.has(ladder.id)}
              onToggle={() => toggleExpanded(ladder.id)}
              onJoin={setJoinTarget}
              onInvite={setInviteTarget}
              onLeave={handleLeaveTeam}
              busy={busy}
            />
          ))
        )}
      </div>

      {/* ── Modals ──────────────────────────────────────────────────────────── */}

      {joinTarget && (
        <JoinTeamModal
          ladder={joinTarget}
          myTeamIdsSet={myTeamIdsSet}
          onClose={() => setJoinTarget(null)}
          onDone={() => {
            setJoinTarget(null);
            fetchAll();
          }}
          showMessage={showMessage}
          onRestrictionDenied={(name, msg) => {
            setJoinTarget(null);
            setRestrictionData({ name, msg });
          }}
        />
      )}

      {inviteTarget && (
        <InvitePlayerModal
          team={inviteTarget}
          onClose={() => setInviteTarget(null)}
          onDone={() => {
            setInviteTarget(null);
            fetchAll();
          }}
          showMessage={showMessage}
        />
      )}

      {restrictionData && (
        <RestrictionModal
          ladderName={restrictionData.name}
          message={restrictionData.msg}
          onClose={() => setRestrictionData(null)}
        />
      )}
    </div>
  );
}