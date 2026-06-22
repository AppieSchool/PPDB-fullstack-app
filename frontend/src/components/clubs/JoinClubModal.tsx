import type { Club } from "./clubConstants";

interface JoinClubModalProps {
  club: Club;
  motivation: string;
  onMotivationChange: (value: string) => void;
  onClose: () => void;
  onSubmit: () => void;
  loading: boolean;
}

/**
 * Props for the JoinClubModal component.
 * 
 * @typedef {Object} JoinClubModalProps
 * @property {Club} club - The club the user wants to join.
 * @property {string} motivation - The current motivation text in the form.
 * @property {(value: string) => void} onMotivationChange - Callback to update the motivation text.
 * @property {() => void} onClose - Callback to close the modal.
 * @property {() => void} onSubmit - Callback to submit the join request.
 * @property {boolean} loading - Whether a submission is in progress.
 */

/**
 * A modal dialog for submitting a join request to a specific club, including an optional motivation.
 * 
 * @param {JoinClubModalProps} props - The component props.
 * @returns {JSX.Element} The rendered JoinClubModal component.
 */
export default function JoinClubModal({
  club,
  motivation,
  onMotivationChange,
  onClose,
  onSubmit,
  loading,
}: JoinClubModalProps) {
  return (
    <div className="modal-overlay" onClick={onClose}>
      <div
        className="modal-content narrow"
        onClick={(e) => e.stopPropagation()}
      >
        <div className="modal-header">
          <div>
            <div className="modal-header-title">
              <span style={{ fontSize: "1.3rem" }}>🏟️</span>
              <h3>Join {club.name}</h3>
            </div>
            <p className="modal-subtitle">📍 {club.city}</p>
          </div>
          <button className="modal-close-btn" onClick={onClose}>
            ✕
          </button>
        </div>

        <div className="modal-body">
          <p className="modal-description">
            Your request will be forwarded to the club admin. You will receive
            an email once your request has been reviewed.
          </p>

          <div className="form-group">
            <label>
              Motivation{" "}
              <span className="label-optional">(optional)</span>
            </label>
            <textarea
              rows={3}
              placeholder="Why do you want to join this club?"
              value={motivation}
              onChange={(e) => onMotivationChange(e.target.value)}
              className="form-textarea"
            />
          </div>

          <div className="modal-footer">
            <button
              className="btn-secondary modal-footer-btn"
              disabled={loading}
              onClick={onClose}
            >
              Cancel
            </button>
            <button
              className="btn-submit modal-footer-btn-submit"
              disabled={loading}
              onClick={onSubmit}
            >
              {loading ? "Processing…" : "✓ Send request"}
            </button>
          </div>
        </div>
      </div>
    </div>
  );
}
