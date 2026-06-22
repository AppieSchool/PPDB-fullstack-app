interface RestrictionModalProps {
  ladderName: string;
  message: string;
  onClose: () => void;
}

/**
 * Props for the RestrictionModal component.
 * 
 * @typedef {Object} RestrictionModalProps
 * @property {string} ladderName - The name of the restricted ladder.
 * @property {string} message - The reason why the user is restricted.
 * @property {() => void} onClose - Callback to close the modal.
 */

/**
 * A modal dialog that informs the user they cannot join a team or ladder due to specific restrictions.
 * 
 * @param {RestrictionModalProps} props - The component props.
 * @returns {JSX.Element} The rendered RestrictionModal component.
 */
export default function RestrictionModal({
  ladderName,
  message,
  onClose,
}: RestrictionModalProps) {
  return (
    <div className="tm-overlay" onClick={onClose}>
      <div className="tm-card" onClick={(e) => e.stopPropagation()}>
        <div className="tm-modal-body tm-modal-center">
          <div className="tm-modal-icon">🚫</div>
          <h3 className="tm-modal-title tm-modal-title-mb">Access Denied</h3>
          <p className="tm-modal-subtitle tm-modal-text-large">
            You cannot join <strong>{ladderName}</strong>:
            <br />
            <span className="tm-text-rose">{message}</span>
          </p>
          <button className="tm-create-btn tm-btn-full" onClick={onClose}>
            I understand
          </button>
        </div>
      </div>
    </div>
  );
}
