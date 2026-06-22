import type { Match, Score } from "./matchConstants";

interface MatchCardProps {
  match: Match;
  myTeamIds: Set<number>;
  myUserId: number | null;
  isAdmin: boolean;
  busyMatchId: number | null;
  onOpenScheduling: (match: Match) => void;
  onPostAction: (matchId: number, path: "confirm" | "decline") => void;
  onNavigateSubmitResults: (matchId: number, sport: string | null) => void;
  onOpenConfirmResults: (matchId: number, scores: Score[]) => void;
  onDeclineResults: (matchId: number) => void;
}

/**
 * Props for the MatchCard component.
 * 
 * @typedef {Object} MatchCardProps
 * @property {Match} match - The match data to display.
 * @property {Set<number>} myTeamIds - A set of team IDs the current user belongs to.
 * @property {number | null} myUserId - The ID of the current user.
 * @property {boolean} isAdmin - Whether the current user is an administrator.
 * @property {number | null} busyMatchId - The ID of the match currently being processed.
 * @property {(match: Match) => void} onOpenScheduling - Callback to open the scheduling modal.
 * @property {(matchId: number, path: "confirm" | "decline") => void} onPostAction - Callback for accepting or declining a match.
 * @property {(matchId: number, sport: string | null) => void} onNavigateSubmitResults - Callback to navigate to result submission.
 * @property {(matchId: number, scores: Score[]) => void} onOpenConfirmResults - Callback to open result confirmation modal.
 * @property {(matchId: number) => void} onDeclineResults - Callback to decline match results.
 */

/**
 * A card component that displays match details and provides action buttons based on status and permissions.
 * 
 * @param {MatchCardProps} props - The component props.
 * @returns {JSX.Element} The rendered MatchCard component.
 */
export default function MatchCard({
  match,
  myTeamIds,
  myUserId,
  isAdmin,
  busyMatchId,
  onOpenScheduling,
  onPostAction,
  onNavigateSubmitResults,
  onOpenConfirmResults,
  onDeclineResults,
}: MatchCardProps) {
  const disableActions = busyMatchId === match.id;
  const isHomeTeam = myTeamIds.has(match.home_team_id);
  const isAwayTeam = myTeamIds.has(match.away_team_id);
  const isParticipant = isHomeTeam || isAwayTeam;

  const hasScores = match.scores.length > 0;
  const resultsSubmitted = match.reported_by !== null;
  const bothTeamsConfirmed = match.home_confirmed && match.away_confirmed;
  const myTeamSubmitted =
    match.reporter_is_my_team ||
    (match.reported_by_team_id !== null &&
      myTeamIds.has(match.reported_by_team_id));
  const myTeamConfirmed =
    (isHomeTeam && match.home_confirmed) ||
    (isAwayTeam && match.away_confirmed);

  const isScheduler = myUserId !== null && match.scheduled_by === myUserId;
  const isScheduled = !!match.match_time;

  const canSchedule =
    match.status === "pending" &&
    !match.cancelled &&
    !isScheduled &&
    (isAdmin || isParticipant) &&
    (match.scheduled_by === null || isScheduler);
  const scheduledByOther =
    match.status === "pending" &&
    !isScheduled &&
    match.scheduled_by !== null &&
    !isScheduler;

  const showProposalButtons =
    match.status === "pending" &&
    isScheduled &&
    !resultsSubmitted &&
    !myTeamConfirmed &&
    !bothTeamsConfirmed &&
    (isAdmin || isParticipant);
  const waitingForSchedule =
    match.status === "pending" &&
    !isScheduled &&
    !match.cancelled &&
    (isAdmin || isParticipant);
  const canSubmitResult =
    match.status === "confirmed" &&
    !resultsSubmitted &&
    (isAdmin || isParticipant);
  const canConfirmResult =
    match.status === "confirmed" &&
    resultsSubmitted &&
    !myTeamSubmitted &&
    (isAdmin || isParticipant);
  const canDeclineResult = canConfirmResult;
  const resultsAwaitingOpponent =
    match.status === "confirmed" && resultsSubmitted && myTeamSubmitted;
  const statusKey = match.cancelled ? "cancelled" : match.status;

  return (
    <div className={`mx-card status-${statusKey}`}>
      <div className="mx-card-header">
        <div className="mx-card-header-left">
          <div className="mx-match-id">Match #{match.id}</div>
          <div className="mx-teams">
            Team {match.home_team_id}
            <span className="vs">vs</span>
            Team {match.away_team_id}
          </div>
          <div className="mx-datetime">
            {match.date}
            {match.match_time && (
              <span className="time-accent"> · {match.match_time}</span>
            )}
          </div>
        </div>

        <div className="mx-card-header-right">
          <div className="mx-status-wrapper">
            <span className={`mx-status-pill pill-${statusKey}`}>
              <span className={`mx-dot dot-${statusKey}`} />
              {match.cancelled ? "Cancelled" : match.status}
            </span>
          </div>

          {match.status === "pending" && !match.cancelled && (
            <div className="mx-confirm-tags">
              <span
                className={`mx-confirm-tag ${match.home_confirmed ? "ctag-yes" : "ctag-no"}`}
              >
                {match.home_confirmed ? "✓" : "·"} Home
              </span>
              <span
                className={`mx-confirm-tag ${match.away_confirmed ? "ctag-yes" : "ctag-no"}`}
              >
                {match.away_confirmed ? "✓" : "·"} Away
              </span>
            </div>
          )}
        </div>
      </div>

      {scheduledByOther && (
        <div className="mx-banner banner-indigo">
          <span>📅</span>
          <span>A teammate is currently scheduling this match.</span>
        </div>
      )}

      {waitingForSchedule && !canSchedule && !scheduledByOther && (
        <div className="mx-banner banner-yellow">
          <span>⏳</span>
          <span>
            Match must be scheduled before you can accept or decline.
          </span>
        </div>
      )}

      {hasScores && (
        <div className="mx-section mx-section-tight">
          <div className="mx-score-bar">
            <span className="mx-score-label">
              Submitted result (unconfirmed)
            </span>
            <span className="mx-score-value">
              {match.scores
                .map((s) => `${s.home_score} – ${s.away_score}`)
                .join("  ·  ")}
            </span>
          </div>
        </div>
      )}

      {resultsAwaitingOpponent && (
        <div className="mx-banner banner-yellow">
          <span>⏳</span>
          <span>Waiting on confirmation from the other team.</span>
        </div>
      )}

      {(canSchedule ||
        showProposalButtons ||
        canSubmitResult ||
        canConfirmResult ||
        canDeclineResult) && (
        <div className="mx-actions">
          {canSchedule && (
            <button
              className="mx-btn mx-btn-indigo"
              disabled={disableActions}
              onClick={() => onOpenScheduling(match)}
            >
              📅 {isScheduler ? "Continue scheduling" : "Schedule match"}
            </button>
          )}

          {showProposalButtons && (
            <>
              <button
                className="mx-btn mx-btn-solid-green"
                disabled={disableActions}
                onClick={() => onPostAction(match.id, "confirm")}
              >
                ✓ Accept
              </button>
              <button
                className="mx-btn mx-btn-red"
                disabled={disableActions}
                onClick={() => onPostAction(match.id, "decline")}
              >
                Decline
              </button>
            </>
          )}

          {canSubmitResult && (
            <button
              className="mx-btn mx-btn-solid-green"
              onClick={() => onNavigateSubmitResults(match.id, match.sport)}
            >
              Submit results
            </button>
          )}

          {resultsAwaitingOpponent && (
            <span className="mx-btn-ghost-yellow">⏳ Waiting…</span>
          )}

          {canConfirmResult && (
            <button
              className="mx-btn mx-btn-solid-sky"
              disabled={disableActions}
              onClick={() => onOpenConfirmResults(match.id, match.scores)}
            >
              ✓ Confirm Results
            </button>
          )}

          {canDeclineResult && (
            <button
              className="mx-btn mx-btn-red"
              disabled={disableActions}
              onClick={() => onDeclineResults(match.id)}
            >
              Decline Results
            </button>
          )}
        </div>
      )}
    </div>
  );
}
