import { useState } from "react";
import type { MyTeam } from "./teamConstants";
import { authHeader } from "./teamConstants";

interface InvitePlayerModalProps {
  team: MyTeam;
  onClose: () => void;
  onDone: () => void;
  showMessage: (msg: string, type: "success" | "error") => void;
}

type SearchUser = {
  id: number;
  first_name: string;
  last_name: string;
  email: string;
};

/**
 * Props for the InvitePlayerModal component.
 * 
 * @typedef {Object} InvitePlayerModalProps
 * @property {MyTeam} team - The team to which a player is being invited.
 * @property {() => void} onClose - Callback to close the modal.
 * @property {() => void} onDone - Callback after a successful invitation.
 * @property {(msg: string, type: "success" | "error") => void} showMessage - Callback to display feedback messages.
 */

/**
 * A modal dialog for searching and inviting players to join a specific team.
 * 
 * @param {InvitePlayerModalProps} props - The component props.
 * @returns {JSX.Element} The rendered InvitePlayerModal component.
 */
export default function InvitePlayerModal({
  team,
  onClose,
  onDone,
  showMessage,
}: InvitePlayerModalProps) {
  const [query, setQuery] = useState("");
  const [results, setResults] = useState<SearchUser[]>([]);
  const [searching, setSearching] = useState(false);
  const [busy, setBusy] = useState(false);

  const search = async () => {
    if (query.length < 2) return;
    setSearching(true);
    try {
      const res = await fetch(
        `/api/teams/search-players?q=${encodeURIComponent(query)}&team_id=${team.team_id}`,
        { headers: authHeader() },
      );
      const data = await res.json();
      setResults(data.users || []);
    } catch {
      showMessage("Search failed", "error");
    } finally {
      setSearching(false);
    }
  };

  const invite = async (userId: number) => {
    setBusy(true);
    try {
      const res = await fetch(`/api/teams/${team.team_id}/invite`, {
        method: "POST",
        headers: { ...authHeader(), "Content-Type": "application/json" },
        body: JSON.stringify({ user_id: userId }),
      });
      const data = await res.json();
      if (data.success) {
        showMessage("Invitation sent!", "success");
        onDone();
      } else {
        showMessage(data.error || "Invite failed", "error");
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
        <div className="tm-modal-header">
          <h3 className="tm-modal-title">Invite Player</h3>
          <p className="tm-modal-subtitle">Add someone to {team.team_name}</p>
        </div>

        <div className="tm-modal-body">
          <div className="tm-create-form">
            <input
              type="text"
              className="tm-input"
              placeholder="Search name or email…"
              value={query}
              onChange={(e) => setQuery(e.target.value)}
              onKeyDown={(e) => e.key === "Enter" && search()}
            />
            <button
              className="tm-create-btn"
              disabled={searching || query.length < 2}
              onClick={search}
            >
              {searching ? "…" : "Find"}
            </button>
          </div>

          <div className="tm-modal-section">
            <span className="tm-section-eyebrow">Search Results</span>
            <div className="tm-team-list">
              {results.length === 0 ? (
                <p className="tm-empty-text">
                  {query.length < 2
                    ? "Type 2+ chars to search."
                    : searching
                      ? "Searching…"
                      : "No players found."}
                </p>
              ) : (
                results.map((u) => (
                  <button
                    key={u.id}
                    className="tm-join-btn"
                    disabled={busy}
                    onClick={() => invite(u.id)}
                  >
                    <div className="tm-join-info">
                      <strong>
                        {u.first_name} {u.last_name}
                      </strong>
                      <span>{u.email}</span>
                    </div>
                    <span className="tm-join-arrow">+ Invite</span>
                  </button>
                ))
              )}
            </div>
          </div>
        </div>

        <button className="tm-close-btn" onClick={onClose}>
          ✕ Cancel
        </button>
      </div>
    </div>
  );
}
