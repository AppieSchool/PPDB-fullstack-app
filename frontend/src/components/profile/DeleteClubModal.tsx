interface DeleteClubModalProps {
  clubName: string;
  loading: boolean;
  onClose: () => void;
  onConfirm: () => void;
}

/**
 * Props for the DeleteClubModal component.
 * 
 * @typedef {Object} DeleteClubModalProps
 * @property {string} clubName - The name of the club to be deleted.
 * @property {boolean} loading - Whether the deletion request is in progress.
 * @property {() => void} onClose - Callback to close the modal.
 * @property {() => void} onConfirm - Callback to confirm and execute the deletion.
 */

/**
 * A confirmation modal dialog for deleting a club, warning the user about permanent data loss.
 * 
 * @param {DeleteClubModalProps} props - The component props.
 * @returns {JSX.Element} The rendered DeleteClubModal component.
 */
export default function DeleteClubModal({
  clubName,
  loading,
  onClose,
  onConfirm,
}: DeleteClubModalProps) {
  return (
    <div className="mc-overlay" onClick={onClose}>
      <div className="mc-modal" onClick={(e) => e.stopPropagation()}>
        <div className="mc-modal-header">
          <div className="mc-modal-icon">⚠️</div>
          <h3 className="mc-modal-title">Delete Club?</h3>
          <p className="mc-modal-text">
            You are about to permanently delete <strong style={{ color: "#fff" }}>{clubName}</strong>.
            All data, ladders, teams and members will be immediately erased.
            This action cannot be undone.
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
            style={{ backgroundColor: "#ef4444" }}
            disabled={loading}
            onClick={onConfirm}
          >
            {loading ? "Processing…" : "✕ Yes, delete club"}
          </button>
        </div>
      </div>
    </div>
  );
}
