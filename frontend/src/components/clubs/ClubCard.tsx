import type { Club } from "./clubConstants";

interface ClubCardProps {
  club: Club;
  userClub: number | null;
  isClubAdmin: boolean;
  loading: boolean;
  onLeaveClub: (id: number) => void;
  onJoinRequest: (club: Club) => void;
}

/**
 * Props for the ClubCard component.
 * 
 * @typedef {Object} ClubCardProps
 * @property {Club} club - The club data to display.
 * @property {number | null} userClub - The ID of the club the user currently belongs to.
 * @property {boolean} isClubAdmin - Whether the user is an administrator of a club.
 * @property {boolean} loading - Whether a club action is in progress.
 * @property {(id: number) => void} onLeaveClub - Callback to leave the club.
 * @property {(club: Club) => void} onJoinRequest - Callback to request joining the club.
 */

/**
 * A card component that displays information about a club and provides actions based on user membership and status.
 * 
 * @param {ClubCardProps} props - The component props.
 * @returns {JSX.Element} The rendered ClubCard component.
 */
export default function ClubCard({
  club,
  userClub,
  isClubAdmin,
  loading,
  onLeaveClub,
  onJoinRequest,
}: ClubCardProps) {
  const isMember = club.request_status === "member";
  const isPending = club.request_status === "pending" || club.has_pending_request;
  const inOtherClub = userClub !== null && userClub !== club.id;

  return (
    <div className="club-card-item">
      <div className="club-info">
        <strong className="club-name">{club.name}</strong>
        <p className="club-details">
          📍 {club.city} — {club.sports.join(", ")}
        </p>
      </div>

      <div className="club-actions">
        {isMember ? (
          <button
            className="btn-secondary club-action-btn"
            disabled={loading}
            onClick={() => onLeaveClub(club.id)}
          >
            Leave
          </button>
        ) : isPending ? (
          <span className="status-pill status-pending-pill">
            ⏳ Request pending
          </span>
        ) : isClubAdmin ? (
          <span className="status-text">You already manage a club</span>
        ) : inOtherClub ? (
          <span className="status-text">Already member of another club</span>
        ) : (
          <button
            className="btn-primary club-action-btn"
            onClick={() => onJoinRequest(club)}
          >
            Request join
          </button>
        )}
      </div>
    </div>
  );
}
