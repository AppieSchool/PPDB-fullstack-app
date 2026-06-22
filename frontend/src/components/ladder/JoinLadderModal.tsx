import type { LadderData } from "./ladderConstants";

interface JoinLadderModalProps {
  popup: LadderData;
  teamName: string;
  setTeamName: (name: string) => void;
  actionLoading: boolean;
  onClose: () => void;
  onCreateTeam: () => void;
  onJoinExisting: (teamId: number) => void;
}

/**
 * Props for the JoinLadderModal component.
 * 
 * @typedef {Object} JoinLadderModalProps
 * @property {LadderData} popup - The ladder the user wants to join.
 * @property {string} teamName - The name of the new team to be created.
 * @property {(name: string) => void} setTeamName - Callback to update the team name.
 * @property {boolean} actionLoading - Whether a join action is in progress.
 * @property {() => void} onClose - Callback to close the modal.
 * @property {() => void} onCreateTeam - Callback to create a new team and join the ladder.
 * @property {(teamId: number) => void} onJoinExisting - Callback to join an existing team in the ladder.
 */

/**
 * A modal dialog for joining a team ladder, allowing users to either create a new team or join an existing one.
 * 
 * @param {JoinLadderModalProps} props - The component props.
 * @returns {JSX.Element} The rendered JoinLadderModal component.
 */
export default function JoinLadderModal({
  popup,
  teamName,
  setTeamName,
  actionLoading,
  onClose,
  onCreateTeam,
  onJoinExisting,
}: JoinLadderModalProps) {
  const openTeams = popup.teams.filter((t) => t.members.length < popup.team_size);

  return (
    <div className="popup-overlay" onClick={onClose}>
      <div className="popup-card" onClick={(e) => e.stopPropagation()}>
        <div className="popup-header">
          <h3 className="popup-title">Join {popup.name}</h3>
          <p className="popup-sub">
            This ladder requires a team of {popup.team_size} players.
          </p>
        </div>

        <div className="popup-body">
          <div>
            <p className="popup-section-label">Create a new team</p>
            <input
              className="popup-input"
              type="text"
              placeholder="Team name…"
              value={teamName}
              onChange={(e) => setTeamName(e.target.value)}
              onKeyDown={(e) => {
                if (e.key === "Enter") onCreateTeam();
              }}
            />
            <button
              className="popup-btn-primary"
              onClick={onCreateTeam}
              disabled={actionLoading || !teamName.trim()}
            >
              {actionLoading ? "Creating…" : "Create & Join"}
            </button>
          </div>

          {openTeams.length > 0 && (
            <div>
              <p className="popup-section-label">Or join an existing team</p>
              <div className="popup-existing-list">
                {openTeams.map((team) => (
                  <div key={team.id} className="popup-existing-team">
                    <div className="popup-existing-info">
                      <div className="popup-existing-name">{team.name}</div>
                      <div className="popup-existing-members">
                        {team.members.length > 0
                          ? team.members.join(" & ")
                          : "No members yet"}
                        {" · "}
                        {team.members.length}/{popup.team_size}
                      </div>
                    </div>
                    <button
                      className="popup-btn-small"
                      onClick={() => onJoinExisting(team.id)}
                      disabled={actionLoading}
                    >
                      Join
                    </button>
                  </div>
                ))}
              </div>
            </div>
          )}

          <button className="popup-close" onClick={onClose}>
            ✕ Close
          </button>
        </div>
      </div>
    </div>
  );
}
