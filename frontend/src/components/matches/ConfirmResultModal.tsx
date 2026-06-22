import type { ConfirmPopup } from "./matchConstants";

interface ConfirmResultModalProps {
  popup: ConfirmPopup;
  onClose: () => void;
  onConfirm: (id: number) => void;
  onBack: () => void;
  busy: boolean;
}

/**
 * Props for the ConfirmResultModal component.
 * 
 * @typedef {Object} ConfirmResultModalProps
 * @property {ConfirmPopup} popup - The popup state, including match ID and reported scores.
 * @property {() => void} onClose - Callback to close the modal.
 * @property {(id: number) => void} onConfirm - Callback to finalize and confirm the results.
 * @property {() => void} onBack - Callback to return to the score preview step.
 * @property {boolean} busy - Whether a confirmation request is in progress.
 */

/**
 * A modal dialog for verifying and confirming match results before they are finalized.
 * 
 * @param {ConfirmResultModalProps} props - The component props.
 * @returns {JSX.Element} The rendered ConfirmResultModal component.
 */
export default function ConfirmResultModal({
  popup,
  onClose,
  onConfirm,
  onBack,
  busy,
}: ConfirmResultModalProps) {
  return (
    <div className="cr-overlay" onClick={onClose}>
      <div className="cr-card" onClick={(e) => e.stopPropagation()}>
        {popup.step === "preview" ? (
          <>
            <div className="cr-modal-header">
              <h3 className="cr-modal-title">Confirm Results</h3>
              <p className="cr-modal-subtitle">
                Match #{popup.matchId} · Verify the score
              </p>
            </div>

            <div className="cr-scores-list">
              {popup.scores.map((s) => {
                const homeWins = s.home_score > s.away_score;
                const awayWins = s.away_score > s.home_score;
                return (
                  <div key={s.set} className="cr-score-row">
                    <span className="cr-set-label">Set {s.set}</span>
                    <div className="cr-score-display">
                      <span
                        className={`cr-big-score ${homeWins ? "cr-score-win" : "cr-score-loss"}`}
                      >
                        {s.home_score}
                      </span>
                      <span className="cr-score-divider">–</span>
                      <span
                        className={`cr-big-score ${awayWins ? "cr-score-win" : "cr-score-loss"}`}
                      >
                        {s.away_score}
                      </span>
                    </div>
                  </div>
                );
              })}
            </div>

            <div className="cr-modal-actions">
              <button className="mx-btn" onClick={onClose}>
                Cancel
              </button>
              <button
                className="mx-btn mx-btn-solid-sky"
                onClick={() =>
                  document.dispatchEvent(new CustomEvent("cr-next-step"))
                }
              >
                Looks Good →
              </button>
            </div>
          </>
        ) : (
          <>
            <div className="cr-warning-header">
              <div className="cr-warning-icon">⚠️</div>
              <h3 className="cr-modal-title">Are you sure?</h3>
              <p className="cr-modal-subtitle">
                Confirming these results will finalize the match and update ELO
                points. This cannot be undone.
              </p>
            </div>

            <div className="cr-modal-actions">
              <button className="mx-btn" onClick={onBack} disabled={busy}>
                Wait, back
              </button>
              <button
                className="mx-btn mx-btn-solid-green"
                onClick={() => onConfirm(popup.matchId)}
                disabled={busy}
              >
                {busy ? "Confirming…" : "Finalize & Update ELO"}
              </button>
            </div>
          </>
        )}
      </div>
    </div>
  );
}
