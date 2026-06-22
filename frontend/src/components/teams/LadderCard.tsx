import type { Ladder, MyTeam } from "./teamConstants";
import { GENDER_LABEL, medalFor, medalColor } from "./teamConstants";

interface LadderCardProps {
  ladder: Ladder;
  /** The user's team in this specific ladder, if any. */
  myTeamInThisLadder: MyTeam | null;
  isOpen: boolean;
  onToggle: () => void;
  onJoin: (ladder: Ladder) => void;
  onInvite: (team: MyTeam) => void;
  onLeave: (teamId: number) => void;
  busy: boolean;
}

/**
 * A collapsible ladder card. The header shows ladder metadata (size, gender /
 * age restrictions, enrolled state) and a Join button or Enrolled badge.
 * Expanding the card reveals the team ranking; the user's own row is
 * highlighted and exposes inline Invite / Leave actions.
 *
 * @param {LadderCardProps} props - The component props.
 * @returns {JSX.Element} The rendered LadderCard component.
 */
export default function LadderCard({
  ladder,
  myTeamInThisLadder,
  isOpen,
  onToggle,
  onJoin,
  onInvite,
  onLeave,
  busy,
}: LadderCardProps) {
  const enrolled = myTeamInThisLadder !== null;
  const myTeamId = myTeamInThisLadder?.team_id ?? null;

  const ageLabel = (() => {
    if (ladder.min_age && ladder.max_age) return `${ladder.min_age}–${ladder.max_age}y`;
    if (ladder.min_age) return `${ladder.min_age}+y`;
    if (ladder.max_age) return `≤${ladder.max_age}y`;
    return null;
  })();

  return (
    <div className={`ladder-accordion${enrolled ? " enrolled" : ""}`}>
      {/* ── Header row ───────────────────────────────────────────────────── */}
      <div className="ladder-accordion-header" onClick={onToggle}>
        <div className="ladder-acc-left">
          <div className="ladder-acc-name">
            <span className="ladder-acc-title">{ladder.name}</span>

            {enrolled && (
              <span className="ladder-acc-badge badge-enrolled">✓ Enrolled</span>
            )}

            <span
              className={`ladder-acc-badge ${
                ladder.team_size === 1 ? "badge-solo" : "badge-team"
              }`}
            >
              {ladder.team_size === 1 ? "Solo" : `${ladder.team_size}v${ladder.team_size}`}
            </span>

            {ladder.gender_restriction && (
              <span className="ladder-acc-badge badge-gender">
                {GENDER_LABEL[ladder.gender_restriction] || ladder.gender_restriction}
              </span>
            )}

            {ageLabel && (
              <span className="ladder-acc-badge badge-age">{ageLabel}</span>
            )}
          </div>

          <div className="ladder-acc-meta">
            {ladder.teams.length} team{ladder.teams.length !== 1 ? "s" : ""}
            {" · "}
            {new Date(ladder.start_date).toLocaleDateString("en-GB", {
              day: "numeric",
              month: "short",
              year: "numeric",
            })}
            {" → "}
            {new Date(ladder.end_date).toLocaleDateString("en-GB", {
              day: "numeric",
              month: "short",
              year: "numeric",
            })}
          </div>
        </div>

        {enrolled ? (
          <span
            className="enrolled-badge-btn"
            onClick={(e) => e.stopPropagation()}
          >
            ✓ Enrolled
          </span>
        ) : (
          <button
            className="join-ladder-btn"
            onClick={(e) => {
              e.stopPropagation();
              onJoin(ladder);
            }}
          >
            Join
          </button>
        )}

        <span className={`chevron${isOpen ? " open" : ""}`} aria-hidden>
          ›
        </span>
      </div>

      {/* ── Expanded teams panel ─────────────────────────────────────────── */}
      {isOpen && (
        <div className="ladder-teams-panel">
          {ladder.teams.length === 0 ? (
            <div className="no-teams-msg">
              No teams yet — be the first to join!
            </div>
          ) : (
            <>
              <div className="team-table-header">
                <span className="th-rank">#</span>
                <span className="th-team">Team</span>
                <span className="th-elo">ELO</span>
              </div>

              {ladder.teams.map((team, idx) => {
                const isMyTeam = team.id === myTeamId;
                const hasOpenSlot = team.members.length < ladder.team_size;
                const medal = medalFor(idx);
                const canInvite =
                  isMyTeam &&
                  myTeamInThisLadder &&
                  !myTeamInThisLadder.is_solo &&
                  myTeamInThisLadder.member_count < myTeamInThisLadder.team_size;

                return (
                  <div
                    key={team.id}
                    className={
                      `team-row` +
                      (isMyTeam ? " mine" : "") +
                      (idx < 3 && !isMyTeam ? ` rank-${idx + 1}` : "")
                    }
                  >
                    <div className="team-rank">
                      {medal ? (
                        <span title={`Rank ${idx + 1}`}>{medal}</span>
                      ) : (
                        <span className="team-rank-num">#{idx + 1}</span>
                      )}
                    </div>

                    <div className="team-info">
                      <div className="team-name">
                        {ladder.team_size === 1
                          ? team.members[0] || team.name
                          : team.name}
                        {isMyTeam && <span className="you-tag">You</span>}
                      </div>
                      {ladder.team_size > 1 && (
                        <div className="team-members">
                          {team.members.length > 0
                            ? team.members.join(" & ")
                            : "No members yet"}
                          {" · "}
                          {team.members.length}/{ladder.team_size}
                          {hasOpenSlot && !isMyTeam && (
                            <span className="open-spot-text">open spot</span>
                          )}
                        </div>
                      )}
                    </div>

                    {/* Inline actions for the user's own team */}
                    {isMyTeam && myTeamInThisLadder && (
                      <div className="team-row-actions">
                        {canInvite && (
                          <button
                            className="row-action row-action-invite"
                            title="Invite member"
                            disabled={busy}
                            onClick={(e) => {
                              e.stopPropagation();
                              onInvite(myTeamInThisLadder);
                            }}
                          >
                            +
                          </button>
                        )}
                        <button
                          className="row-action row-action-leave"
                          title="Leave team"
                          disabled={busy}
                          onClick={(e) => {
                            e.stopPropagation();
                            onLeave(myTeamInThisLadder.team_id);
                          }}
                        >
                          ✕
                        </button>
                      </div>
                    )}

                    {/* Open-slot indicator for other teams */}
                    {hasOpenSlot && !isMyTeam && !enrolled && (
                      <div
                        className="team-open-dot"
                        title="Open spot available"
                      />
                    )}

                    <span
                      className="team-elo"
                      style={{
                        color: medal ? medalColor(idx) : "var(--green-light)",
                      }}
                    >
                      {team.elo}
                    </span>
                  </div>
                );
              })}
            </>
          )}
        </div>
      )}
    </div>
  );
}