import type { MyTeam } from "./teamConstants";

interface MyTeamCardProps {
  team: MyTeam;
  busy: boolean;
  onInvite: (team: MyTeam) => void;
  onLeave: (teamId: number) => void;
}

/**
 * Props for the MyTeamCard component.
 * 
 * @typedef {Object} MyTeamCardProps
 * @property {MyTeam} team - The team data to display.
 * @property {boolean} busy - Whether a team action is currently in progress.
 * @property {(team: MyTeam) => void} onInvite - Callback to invite a new player to the team.
 * @property {(teamId: number) => void} onLeave - Callback to leave the team.
 */

/**
 * A compact card component displaying information about a team the user belongs to.
 * 
 * @param {MyTeamCardProps} props - The component props.
 * @returns {JSX.Element} The rendered MyTeamCard component.
 */
export default function MyTeamCard({
  team,
  busy,
  onInvite,
  onLeave,
}: MyTeamCardProps) {
  return (
    <div className="team-card-mini">
      <div className="team-info-mini">
        <span className="team-name-mini">{team.team_name}</span>
        <span className="team-meta-mini">
          {team.ladder_name} • {team.elo} ELO
        </span>
      </div>
      <div className="team-actions-mini">
        {!team.is_solo && team.member_count < team.team_size && (
          <button
            className="tm-mini-btn tm-mini-btn-green"
            onClick={() => onInvite(team)}
            title="Invite member"
          >
            +
          </button>
        )}
        <button
          className="tm-mini-btn tm-mini-btn-red"
          disabled={busy}
          onClick={() => onLeave(team.team_id)}
          title="Leave team"
        >
          ✕
        </button>
      </div>
    </div>
  );
}
