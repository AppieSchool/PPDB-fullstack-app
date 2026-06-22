interface RestrictionDeniedModalProps {
  ladderName: string;
  message: string;
  onClose: () => void;
}

/**
 * Props for the RestrictionDeniedModal component.
 * 
 * @typedef {Object} RestrictionDeniedModalProps
 * @property {string} ladderName - The name of the ladder that cannot be joined.
 * @property {string} message - The reason why the join attempt was denied.
 * @property {() => void} onClose - Callback to close the modal.
 */

/**
 * A modal dialog that informs the user they cannot join a ladder due to gender or age restrictions.
 * 
 * @param {RestrictionDeniedModalProps} props - The component props.
 * @returns {JSX.Element} The rendered RestrictionDeniedModal component.
 */
export default function RestrictionDeniedModal({
  ladderName,
  message,
  onClose,
}: RestrictionDeniedModalProps) {
  return (
    <div className="popup-overlay" onClick={onClose} style={{ zIndex: 500 }}>
      <div
        className="popup-card"
        onClick={(e) => e.stopPropagation()}
        style={{ maxWidth: 440, border: "1px solid rgba(239,68,68,0.35)" }}
      >
        <div className="popup-header tm-modal-center">
          <div className="tm-modal-icon">🚫</div>
          <h3 className="popup-title">Cannot join this ladder</h3>
          <p className="popup-sub" style={{ marginTop: 6 }}>
            {ladderName}
          </p>
        </div>

        <div className="popup-body">
          <div className="restriction-msg-box">{message}</div>

          <button className="popup-close" onClick={onClose} style={{ marginTop: 4 }}>
            OK, I understand
          </button>
        </div>
      </div>
    </div>
  );
}
