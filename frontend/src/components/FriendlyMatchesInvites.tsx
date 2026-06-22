import { useEffect, useMemo, useState } from "react";
import {
  formatFriendlyMatchDateRange,
  formatPersonName,
} from "./friendlyMatchesShared";
import type {
  FriendlyMatch,
  FriendlyMatchPlayer,
  ProfileResponse,
} from "./friendlyMatchesShared";

type FriendlyMatchesInvitesProps = {
  me: ProfileResponse | null;
  token: string | null;
  showMessage: (message: string, type: "success" | "error") => void;
};

type FriendlyHistoryResponse = {
  success: boolean;
  user_id: number;
  matches: FriendlyMatch[];
};

const getSidePlayers = (players: FriendlyMatchPlayer[], side: "A" | "B") =>
  players.filter((player) => player.side === side);

const formatFriendlyStatus = (status: FriendlyMatch["status"]) =>
  status.charAt(0).toUpperCase() + status.slice(1);

export default function FriendlyMatchesInvites({
  me,
  token,
  showMessage,
}: FriendlyMatchesInvitesProps) {
  const [matches, setMatches] = useState<FriendlyMatch[]>([]);
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState("");
  const [respondingMatchId, setRespondingMatchId] = useState<number | null>(
    null,
  );

  useEffect(() => {
    if (!token || !me) {
      setMatches([]);
      return;
    }

    (async () => {
      setLoading(true);
      setError("");
      try {
        const res = await fetch(`/api/users/${me.id}/friendly-history`, {
          headers: { Authorization: `Bearer ${token}` },
        });
        if (!res.ok) {
          setError("Could not load invites.");
          return;
        }
        const data = (await res.json()) as FriendlyHistoryResponse;
        setMatches(data.matches || []);
      } catch {
        setError("Could not load invites.");
      } finally {
        setLoading(false);
      }
    })();
  }, [me, token]);

  const pendingInvites = useMemo(
    () =>
      matches.filter(
        (match) =>
          match.status === "pending" && match.my_response?.status === "pending",
      ),
    [matches],
  );
  const historyMatches = useMemo(
    () =>
      matches.filter(
        (match) => !(match.status === "pending" && match.my_response?.status === "pending")
      ),
    [matches]
  );

  const updateMatch = (updatedMatch: FriendlyMatch) => {
    setMatches((prev) =>
      prev.map((match) =>
        match.id === updatedMatch.id ? updatedMatch : match,
      ),
    );
  };

  const respondToInvite = async (
    matchId: number,
    action: "accept" | "reject",
  ) => {
    if (!token) return;
    setRespondingMatchId(matchId);
    try {
      const res = await fetch(`/api/friendly-matches/${matchId}/${action}`, {
        method: "POST",
        headers: { Authorization: `Bearer ${token}` },
      });
      const data = await res.json();
      if (!res.ok) {
        showMessage(data.message || data.error || "Action failed.", "error");
        return;
      }
      updateMatch(data.friendly_match as FriendlyMatch);
      showMessage(
        action === "accept" ? "Invite accepted." : "Invite rejected.",
        "success",
      );
    } catch {
      showMessage("Server unavailable.", "error");
    } finally {
      setRespondingMatchId(null);
    }
  };

   const renderFriendlyMatchCard = (match: FriendlyMatch, showActions: boolean) => {
     const sideA = getSidePlayers(match.players, "A");
     const sideB = getSidePlayers(match.players, "B");
     const acceptedCount = match.responses.filter(
       (response) => response.status === "accepted",
     ).length;
     const pendingCount = match.responses.filter(
       (response) => response.status === "pending",
     ).length;

     return (
       <article key={match.id} className="fm-invite-card">
         <div className="fm-invite-top">
           <div>
             <h2>{match.sport?.name || "Friendly Match"}</h2>
             <p>{formatFriendlyMatchDateRange(match.played_at, match.duration_minutes)}</p>
           </div>
           <span className={`fm-status-badge ${match.status}`}>
             {formatFriendlyStatus(match.status)}
           </span>
         </div>

         <div className="fm-invite-meta">
           <span>{acceptedCount} accepted</span>
           <span>{pendingCount} pending</span>
         </div>

         <div className="fm-invite-sides">
           <div className="fm-invite-side">
             <div className="fm-invite-side-title">Side A</div>
             {sideA.map((player) => (
               <div key={player.id} className="fm-invite-player">
                 {formatPersonName(player.user)}
               </div>
             ))}
           </div>
           <div className="fm-invite-side">
             <div className="fm-invite-side-title">Side B</div>
             {sideB.map((player) => (
               <div key={player.id} className="fm-invite-player">
                 {formatPersonName(player.user)}
               </div>
             ))}
           </div>
         </div>

         {match.notes ? (
           <p className="fm-invite-note">
             <strong>Notes:</strong> {match.notes}
           </p>
         ) : null}
         {match.rules_text ? (
           <p className="fm-invite-note">
             <strong>Rules:</strong> {match.rules_text}
           </p>
         ) : null}

         {showActions ? (
           <div className="fm-invite-actions">
             <button
               className="btn-secondary"
               onClick={() => respondToInvite(match.id, "reject")}
               disabled={respondingMatchId === match.id}
             >
               Reject
             </button>
             <button
               className="btn-primary"
               onClick={() => respondToInvite(match.id, "accept")}
               disabled={respondingMatchId === match.id}
             >
               {respondingMatchId === match.id ? "Saving..." : "Accept"}
             </button>
           </div>
         ) : null}
       </article>
     );
   };

  return (
    <div className="fm-panel-stack">
      <div className="fm-heading">
        <h1>My Friendly Matches</h1>
        <span>{pendingInvites.length} open</span>
      </div>

      <div className="fm-card">
        <div className="fm-card-title">Respond to your friendly matches</div>
        <div className="fm-card-sub">Accept if you are joining, reject if you cannot make it.</div>

        {loading ? <p className="fm-loading">Loading invites...</p> : null}
        {!loading && error ? <p className="fm-error">{error}</p> : null}

        {!loading && !error && pendingInvites.length === 0 ? (
          <div className="fm-empty-state">
            <strong>No open invites.</strong>
            <span>New invites will appear here when someone invites you.</span>
          </div>
        ) : null}

        {!loading && !error && pendingInvites.length > 0 ? (
          <div className="fm-invite-list">
            {pendingInvites.map((match) => renderFriendlyMatchCard(match, true))}
          </div>
        ) : null}
      </div>

      {!loading && !error ? (
        <div className="fm-card">
          <div className="fm-card-title">Friendly match history</div>
          <div className="fm-card-sub">All friendly matches you are part of.</div>

          {historyMatches.length === 0 ? (
            <div className="fm-empty-state">
              <strong>No friendly match history yet.</strong>
              <span>Accepted, completed, and cancelled friendly matches will appear here.</span>
            </div>
          ) : (
            <div className="fm-invite-list">
              {historyMatches.map((match) => renderFriendlyMatchCard(match, false))}
            </div>
          )}
        </div>
      ) : null}
    </div>
  );
}
