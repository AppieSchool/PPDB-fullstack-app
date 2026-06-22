interface LeaveClubModalProps {
  clubName: string;
  loading: boolean;
  onClose: () => void;
  onConfirm: () => void;
}

/**
 * Props for the LeaveClubModal component.
 * 
 * @typedef {Object} LeaveClubModalProps
 * @property {string} clubName - The name of the club the user wants to leave.
 * @property {boolean} loading - Whether the leave request is in progress.
 * @property {() => void} onClose - Callback to close the modal.
 * @property {() => void} onConfirm - Callback to confirm and execute leaving the club.
 */

/**
 * A confirmation modal dialog for leaving a club, warning the user about loss of membership and active participations.
 * 
 * @param {LeaveClubModalProps} props - The component props.
 * @returns {JSX.Element} The rendered LeaveClubModal component.
 */
export default function LeaveClubModal({
  clubName,
  loading,
  onClose,
  onConfirm,
}: LeaveClubModalProps) {
  return (
    <div className="mc-overlay" onClick={onClose}>
      <div className="mc-modal" onClick={(e) => e.stopPropagation()}>
        <div className="mc-modal-header">
          <div className="mc-modal-icon">👋</div>
          <h3 className="mc-modal-title">Leave Club?</h3>
          <p className="mc-modal-text">
            Are you sure you want to leave <strong style={{ color: "#fff" }}>{clubName}</strong>?
            You will immediately lose your membership and all your active ladder participations in this club.
          </p>
        </div>
        <div className="mc-modal-footer">
          <button
            className="btn-secondary mc-btn-full"
            disabled={loading}
            onClick={onClose}
          >
            Cancel
          </button>
          <button
            className="btn-submit mc-btn-full"
            style={{ backgroundColor: "#f59e0b" }}
            disabled={loading}
            onClick={onConfirm}
          >
            {loading ? "Processing…" : "✓ Yes, leave club"}
          </button>
        </div>
      </div>
    </div>
  );
}
