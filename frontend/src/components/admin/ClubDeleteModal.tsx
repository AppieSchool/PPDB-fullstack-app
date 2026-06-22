import type { Club } from "./adminConstants";

interface ClubDeleteModalProps {
  club: Club;
  loading: boolean;
  onClose: () => void;
  onConfirm: () => void;
}

/**
 * Props for the ClubDeleteModal component.
 * 
 * @typedef {Object} ClubDeleteModalProps
 * @property {Club} club - The club object to be deleted.
 * @property {boolean} loading - Whether the deletion process is in progress.
 * @property {() => void} onClose - Callback to close the modal.
 * @property {() => void} onConfirm - Callback to confirm and execute the deletion.
 */

/**
 * A confirmation modal dialog for deleting a club.
 * 
 * @param {ClubDeleteModalProps} props - The component props.
 * @returns {JSX.Element} The rendered ClubDeleteModal component.
 */
export default function ClubDeleteModal({
  club,
  loading,
  onClose,
  onConfirm,
}: ClubDeleteModalProps) {
  return (
    <div className="cd-overlay" onClick={onClose}>
      <div className="cd-card" onClick={(e) => e.stopPropagation()}>
        <div className="cd-header">
          <div className="cd-icon">⚠️</div>
          <h3 className="cd-title">Delete club?</h3>
          <p className="cd-text">
            You are about to permanently delete{" "}
            <strong className="cd-highlight">{club.name}</strong> ({club.city}).
            All members and related data will be lost.
          </p>
        </div>
        <div className="cd-footer">
          <button
            className="ad-cancel-btn"
            style={{ flex: 1 }}
            disabled={loading}
            onClick={onClose}
          >
            Cancel
          </button>
          <button
            className="cd-delete-btn"
            disabled={loading}
            onClick={onConfirm}
          >
            {loading ? "Processing…" : "✕ Yes, delete"}
          </button>
        </div>
      </div>
    </div>
  );
}
