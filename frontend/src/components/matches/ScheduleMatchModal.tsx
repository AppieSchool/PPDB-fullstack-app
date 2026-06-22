import type { SchedulingModal } from "./matchConstants";
import { SUGGESTED_TIMES, formatDate } from "./matchConstants";

interface ScheduleMatchModalProps {
  modal: SchedulingModal;
  onClose: () => void;
  onPickDate: (date: string) => void;
  onPickTime: (time: string) => void;
  onConfirm: () => void;
  onRetry: () => void;
}

/**
 * Props for the ScheduleMatchModal component.
 * 
 * @typedef {Object} ScheduleMatchModalProps
 * @property {SchedulingModal} modal - The current state of the scheduling modal.
 * @property {() => void} onClose - Callback to close the modal.
 * @property {(date: string) => void} onPickDate - Callback when a date is selected.
 * @property {(time: string) => void} onPickTime - Callback when a time is selected.
 * @property {() => void} onConfirm - Callback to confirm and save the match schedule.
 * @property {() => void} onRetry - Callback to retry scheduling after a conflict.
 */

/**
 * A modal dialog for scheduling a match, including date and time selection with availability checking.
 * 
 * @param {ScheduleMatchModalProps} props - The component props.
 * @returns {JSX.Element} The rendered ScheduleMatchModal component.
 */
export default function ScheduleMatchModal({
  modal,
  onClose,
  onPickDate,
  onPickTime,
  onConfirm,
  onRetry,
}: ScheduleMatchModalProps) {
  return (
    <div className="sm-overlay" onClick={onClose}>
      <div className="sm-card" onClick={(e) => e.stopPropagation()}>
        {modal.step === "loading" && (
          <div className="sm-loading-state">
            <div className="sm-loading-spinner" />
            <p>Fetching availability…</p>
          </div>
        )}

        {modal.step === "pick-date" && (
          <>
            <div className="sm-modal-header">
              <span className="sm-step-pill">Step 1 of 2</span>
              <h3 className="sm-modal-title">Pick a date</h3>
              <p className="sm-modal-subtitle">
                Overlapping availability for both teams:
              </p>
            </div>

            <div className="sm-date-list">
              {modal.overlappingDates.length === 0 ? (
                <div className="sm-no-dates">
                  <p>No overlapping availability found.</p>
                </div>
              ) : (
                modal.overlappingDates.map((d) => (
                  <button
                    key={d}
                    className="sm-date-btn"
                    onClick={() => onPickDate(d)}
                  >
                    {formatDate(d)}
                  </button>
                ))
              )}
            </div>

            <div className="sm-manual-date">
              <span className="mx-section-label">Other date</span>
              <input
                type="date"
                className="mx-input"
                onChange={(e) => {
                  if (e.target.value) onPickDate(e.target.value);
                }}
              />
            </div>

            <div className="sm-modal-actions">
              <button className="mx-btn sm-btn-full" onClick={onClose}>
                Cancel
              </button>
            </div>
          </>
        )}

        {modal.step === "pick-time" && (
          <>
            <div className="sm-modal-header">
              <span className="sm-step-pill">Step 2 of 2</span>
              <h3 className="sm-modal-title">Pick a time</h3>
              <p className="sm-modal-subtitle">
                Selected date:{" "}
                <strong className="sm-highlight">
                  {formatDate(modal.chosenDate)}
                </strong>
              </p>
            </div>

            <div className="sm-time-grid">
              {SUGGESTED_TIMES.map((t) => (
                <button
                  key={t}
                  className="sm-time-btn"
                  onClick={() => onPickTime(t)}
                >
                  {t}
                </button>
              ))}
            </div>

            <div className="sm-manual-time">
              <span className="mx-section-label">Other time</span>
              <input
                type="time"
                className="mx-input"
                onChange={(e) => {
                  if (e.target.value) onPickTime(e.target.value);
                }}
              />
            </div>

            <div className="sm-modal-actions">
              <button className="mx-btn sm-btn-flex" onClick={() => onPickDate("")}>
                ← Back
              </button>
              <button className="mx-btn sm-btn-flex" onClick={onClose}>
                Cancel
              </button>
            </div>
          </>
        )}

        {modal.step === "confirm" && (
          <>
            <div className="sm-modal-header">
              <h3 className="sm-modal-title">Confirm schedule</h3>
              <p className="sm-modal-subtitle">
                We're double-checking availability now.
              </p>
            </div>

            <div className="sm-confirm-summary">
              <div className="sm-summary-row">
                <span className="sm-summary-label">Date</span>
                <strong className="sm-summary-value sm-highlight">
                  {formatDate(modal.chosenDate)}
                </strong>
              </div>
              <div className="sm-summary-row sm-summary-row-mt">
                <span className="sm-summary-label">Time</span>
                <strong className="sm-summary-value sm-time-value">
                  {modal.chosenTime}
                </strong>
              </div>
            </div>

            <div className="sm-modal-actions">
              <button
                className="mx-btn sm-btn-flex"
                onClick={() => onPickTime("")}
                disabled={modal.saving}
              >
                ← Back
              </button>
              <button
                className="mx-btn mx-btn-solid-indigo sm-btn-flex-double"
                onClick={onConfirm}
                disabled={modal.saving}
              >
                {modal.saving ? "Saving…" : "📅 Confirm schedule"}
              </button>
            </div>
          </>
        )}

        {modal.step === "conflict" && (
          <>
            <div className="sm-conflict-header">
              <div className="sm-conflict-icon">⚠️</div>
              <h3 className="sm-modal-title">Availability conflict</h3>
              <p className="sm-modal-subtitle">
                Availability changed while you were scheduling.
              </p>
            </div>

            <div className="sm-conflict-details">
              <p className="sm-conflict-label">
                Not available on {modal.chosenDate}:
              </p>
              {modal.conflictNames.map((n, i) => (
                <div key={i} className="sm-conflict-name">
                  • {n}
                </div>
              ))}
            </div>

            <div className="sm-modal-actions">
              <button className="mx-btn sm-btn-flex" onClick={onClose}>
                Close
              </button>
              <button
                className="mx-btn mx-btn-solid-indigo sm-btn-flex-double"
                onClick={onRetry}
              >
                Choose again
              </button>
            </div>
          </>
        )}
      </div>
    </div>
  );
}
