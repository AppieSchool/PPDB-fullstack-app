import { useState } from "react";
import type { Ladder } from "./teamConstants";
import {
  authHeader,
  RESTRICTION_FALLBACK,
  RESTRICTION_ERROR_CODES,
} from "./teamConstants";

interface JoinTeamModalProps {
  ladder: Ladder;
  myTeamIdsSet: Set<number>;
  onClose: () => void;
  onDone: () => void;
  showMessage: (msg: string, type: "success" | "error") => void;
  onRestrictionDenied: (ladderName: string, message: string) => void;
}

/**
 * Props for the JoinTeamModal component.
 * 
 * @typedef {Object} JoinTeamModalProps
 * @property {Ladder} ladder - The ladder the user wants to join.
 * @property {Set<number>} myTeamIdsSet - A set of team IDs the user is already a member of.
 * @property {() => void} onClose - Callback to close the modal.
 * @property {() => void} onDone - Callback after successfully joining or creating a team.
 * @property {(msg: string, type: "success" | "error") => void} showMessage - Callback to display feedback messages.
 * @property {(ladderName: string, message: string) => void} onRestrictionDenied - Callback when join restriction is hit.
 */

/**
 * A modal dialog for joining an existing team or creating a new team for a specific ladder.
 * 
 * @param {JoinTeamModalProps} props - The component props.
 * @returns {JSX.Element} The rendered JoinTeamModal component.
 */
export default function JoinTeamModal({
  ladder,
  myTeamIdsSet,
  onClose,
  onDone,
  showMessage,
  onRestrictionDenied,
}: JoinTeamModalProps) {
  const [teamName, setTeamName] = useState("");
  const [busy, setBusy] = useState(false);

  const openSlots = ladder.teams.filter(
    (t) => t.members.length < ladder.team_size && !myTeamIdsSet.has(t.id),
  );

  const handleErrorResponse = (
    data: { error?: string; message?: string },
    fallback: string,
  ) => {
    if (data.error && RESTRICTION_ERROR_CODES.has(data.error)) {
      onRestrictionDenied(
        ladder.name,
        data.message || RESTRICTION_FALLBACK[data.error],
      );
      return;
    }
    const map: Record<string, string> = {
      team_full: "That team is already full.",
      already_in_team_in_this_ladder:
        "You are already in a team for this ladder.",
      not_in_club: "You must be a club member first.",
    };
    showMessage(
      map[data.error ?? ""] ?? data.message ?? data.error ?? fallback,
      "error",
    );
  };

  const createTeam = async () => {
    if (!teamName.trim()) return;
    setBusy(true);
    try {
      const res = await fetch("/api/teams", {
        method: "POST",
        headers: { ...authHeader(), "Content-Type": "application/json" },
        body: JSON.stringify({
          team_name: teamName.trim(),
          ladder_id: ladder.id,
        }),
      });
      const data = await res.json();
      if (data.success) {
        showMessage("Team created!", "success");
        onDone();
      } else {
        handleErrorResponse(data, "Could not create team");
      }
    } catch {
      showMessage("Network error", "error");
    } finally {
      setBusy(false);
    }
  };

  const joinTeam = async (teamId: number) => {
    setBusy(true);
    try {
      const res = await fetch(`/api/teams/${teamId}/join`, {
        method: "POST",
        headers: authHeader(),
      });
      const data = await res.json();
      if (data.success) {
        showMessage("Joined team!", "success");
        onDone();
      } else {
        handleErrorResponse(data, "Could not join team");
      }
    } catch {
      showMessage("Network error", "error");
    } finally {
      setBusy(false);
    }
  };

  return (
    <div className="tm-overlay" onClick={onClose}>
      <div className="tm-card" onClick={(e) => e.stopPropagation()}>
        {/* Header */}
        <div className="tm-modal-header">
          <h3 className="tm-modal-title">Join {ladder.name}</h3>
          <p className="tm-modal-subtitle">
            {ladder.team_size === 1
              ? "Solo ladder — you'll get your own entry."
              : `Requires a team of ${ladder.team_size}.`}
          </p>
        </div>

        <div className="tm-modal-body">
          {/* Join existing */}
          {ladder.team_size > 1 && (
            <div className="tm-modal-section">
              <span className="tm-section-eyebrow">Join existing team</span>
              {openSlots.length === 0 ? (
                <p className="tm-empty-text">No teams with open slots.</p>
              ) : (
                <div className="tm-team-list">
                  {openSlots.map((t) => (
                    <button
                      key={t.id}
                      className="tm-join-btn"
                      disabled={busy}
                      onClick={() => joinTeam(t.id)}
                    >
                      <div className="tm-join-info">
                        <strong>{t.name}</strong>
                        <span>
                          {t.members.length}/{ladder.team_size} members
                        </span>
                      </div>
                      <span className="tm-join-arrow">→</span>
                    </button>
                  ))}
                </div>
              )}
            </div>
          )}

          {/* Create new */}
          <div className="tm-modal-section">
            <span className="tm-section-eyebrow">
              {ladder.team_size === 1 ? "Enter ladder" : "Start new team"}
            </span>
            <div className="tm-create-form">
              <input
                type="text"
                className="tm-input"
                placeholder={
                  ladder.team_size === 1 ? "Your display name" : "Team name"
                }
                value={teamName}
                onChange={(e) => setTeamName(e.target.value)}
              />
              <button
                className="tm-create-btn"
                disabled={busy || !teamName.trim()}
                onClick={createTeam}
              >
                {busy ? "…" : "Start"}
              </button>
            </div>
          </div>
        </div>

        <button className="tm-close-btn" onClick={onClose}>
          ✕ Close
        </button>
      </div>
    </div>
  );
}
