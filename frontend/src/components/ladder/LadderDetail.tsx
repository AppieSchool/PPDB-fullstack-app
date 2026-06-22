import type { LadderData } from "./ladderConstants";
import { GENDER_LABEL, medalEmoji, medalColor } from "./ladderConstants";

interface LadderDetailProps {
  selected: LadderData | null;
  isInLadder: (ladder: LadderData) => boolean;
  onJoin: (ladder: LadderData) => void;
  actionLoading: boolean;
}

/**
 * Props for the LadderDetail component.
 * 
 * @typedef {Object} LadderDetailProps
 * @property {LadderData | null} selected - The currently selected ladder to display.
 * @property {(ladder: LadderData) => boolean} isInLadder - Function to check if the user is enrolled in the ladder.
 * @property {(ladder: LadderData) => void} onJoin - Callback to initiate joining the ladder.
 * @property {boolean} actionLoading - Whether a join action is in progress.
 */

/**
 * A detail view component that shows rankings and information for a selected ladder.
 * 
 * @param {LadderDetailProps} props - The component props.
 * @returns {JSX.Element} The rendered LadderDetail component.
 */
export default function LadderDetail({
  selected,
  isInLadder,
  onJoin,
  actionLoading,
}: LadderDetailProps) {
  if (!selected) {
    return (
      <div className="ladders-detail">
        <div className="empty-state">
          <div className="empty-state-icon">🏆</div>
          <p className="empty-state-text">Select a ladder to view details.</p>
        </div>
      </div>
    );
  }

  const enrolled = isInLadder(selected);

  return (
    <div className="ladders-detail">
      <div className="detail-header">
        <div>
          <h2 className="detail-title">{selected.name}</h2>
          <div className="detail-meta">
            <span
              className={`detail-chip ${selected.team_size === 1 ? "solo" : "team"}`}
            >
              {selected.team_size === 1 ? "Solo" : `Team of ${selected.team_size}`}
            </span>
            <span className="detail-chip">
              {new Date(selected.start_date).toLocaleDateString("en-GB", {
                day: "numeric",
                month: "short",
                year: "numeric",
              })}
              {" → "}
              {new Date(selected.end_date).toLocaleDateString("en-GB", {
                day: "numeric",
                month: "short",
                year: "numeric",
              })}
            </span>
            <span className="detail-chip">
              {selected.teams.length} team
              {selected.teams.length !== 1 ? "s" : ""}
            </span>
            {selected.gender_restriction && (
              <span className="detail-chip tag-gender-alt">
                🚻{" "}
                {GENDER_LABEL[selected.gender_restriction] ??
                  selected.gender_restriction}
              </span>
            )}
            {(selected.min_age !== null || selected.max_age !== null) && (
              <span className="detail-chip tag-age-alt">
                🎂{" "}
                {selected.min_age !== null && selected.max_age !== null
                  ? `${selected.min_age}–${selected.max_age} years`
                  : selected.min_age !== null
                    ? `${selected.min_age}+ years`
                    : `max ${selected.max_age} years`}
              </span>
            )}
          </div>
        </div>

        {enrolled ? (
          <button className="join-btn enrolled">✓ Enrolled</button>
        ) : (
          <button
            className="join-btn"
            onClick={() => onJoin(selected)}
            disabled={actionLoading}
          >
            {actionLoading ? "Joining…" : "Join Ladder"}
          </button>
        )}
      </div>

      <div className="detail-divider" />

      {selected.teams.length === 0 ? (
        <div className="empty-state rankings-empty">
          <div className="empty-state-icon">🎾</div>
          <p className="empty-state-text">
            No participants yet — be the first to join!
          </p>
        </div>
      ) : (
        <>
          <p className="rankings-label">
            Rankings · {selected.teams.length} participants
          </p>
          {selected.teams.map((team, index) => (
            <div
              key={team.id}
              className={`ranking-row${index < 3 ? ` rank-${index + 1}` : ""}`}
            >
              {index < 3 ? (
                <span className="ranking-medal">{medalEmoji(index)}</span>
              ) : (
                <span className="ranking-num">#{index + 1}</span>
              )}
              <div className="ranking-name-wrap">
                <div className="ranking-name">
                  {selected.team_size === 1
                    ? team.members[0] || team.name
                    : team.name}
                </div>
                {selected.team_size > 1 && team.members.length > 0 && (
                  <div className="ranking-members">{team.members.join(" & ")}</div>
                )}
              </div>
              <span
                className="ranking-elo"
                style={{ color: medalColor(index) }}
              >
                {team.elo}
              </span>
            </div>
          ))}
        </>
      )}
    </div>
  );
}
