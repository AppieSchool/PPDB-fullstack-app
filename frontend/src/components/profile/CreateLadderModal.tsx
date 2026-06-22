import type { Dispatch, SetStateAction } from "react";
import { GENDER_OPTIONS, TODAY } from "./myClubConstants";

type CreateLadderForm = {
  name: string;
  team_size: string;
  rules: string;
  start_date: string;
  end_date: string;
  gender_restriction: string;
  min_age: string;
  max_age: string;
};

interface CreateLadderModalProps {
  form: CreateLadderForm;
  setForm: Dispatch<SetStateAction<CreateLadderForm>>;
  loading: boolean;
  onClose: () => void;
  onSubmit: () => void;
}

/**
 * Props for the CreateLadderModal component.
 * 
 * @typedef {Object} CreateLadderModalProps
 * @property {Object} form - The current form state for the new ladder.
 * @property {Dispatch<SetStateAction<CreateLadderForm>>} setForm - Callback to update the form state.
 * @property {boolean} loading - Whether a ladder creation request is in progress.
 * @property {() => void} onClose - Callback to close the modal.
 * @property {() => void} onSubmit - Callback to submit the form and create the ladder.
 */

/**
 * A modal dialog for club administrators to create a new ladder with specific rules and restrictions.
 * 
 * @param {CreateLadderModalProps} props - The component props.
 * @returns {JSX.Element} The rendered CreateLadderModal component.
 */
export default function CreateLadderModal({
  form,
  setForm,
  loading,
  onClose,
  onSubmit,
}: CreateLadderModalProps) {
  return (
    <div className="mc-overlay" onClick={onClose}>
      <div
        className="mc-modal"
        onClick={(e) => e.stopPropagation()}
        style={{ maxWidth: "600px" }}
      >
        <div className="mc-modal-header">
          <h3 className="mc-modal-title">New Ladder</h3>
          <p className="mc-modal-text">Set the rules and restrictions.</p>
        </div>

        <div className="mc-modal-body">
          <div className="mc-form-group">
            <label className="mc-label">Name</label>
            <input
              type="text"
              className="mc-input"
              placeholder="e.g. Summer Ladder 2026"
              value={form.name}
              onChange={(e) => setForm({ ...form, name: e.target.value })}
            />
          </div>

          <div className="mc-form-grid">
            <div className="mc-form-group">
              <label className="mc-label">Team Size</label>
              <select
                className="mc-select"
                value={form.team_size}
                onChange={(e) => setForm({ ...form, team_size: e.target.value })}
              >
                <option value="1">Solo (1 pers)</option>
                <option value="2">Duo (2 pers)</option>
                <option value="3">Trio (3 pers)</option>
                <option value="4">Quartet (4 pers)</option>
              </select>
            </div>
            <div className="mc-form-group">
              <label className="mc-label">Gender restriction</label>
              <select
                className="mc-select"
                value={form.gender_restriction}
                onChange={(e) =>
                  setForm({ ...form, gender_restriction: e.target.value })
                }
              >
                {GENDER_OPTIONS.map((opt) => (
                  <option key={opt.value} value={opt.value}>
                    {opt.label}
                  </option>
                ))}
              </select>
            </div>
          </div>

          <div className="mc-form-grid">
            <div className="mc-form-group">
              <label className="mc-label">Minimum Age</label>
              <input
                type="number"
                className="mc-input"
                placeholder="e.g. 18"
                value={form.min_age}
                onChange={(e) => setForm({ ...form, min_age: e.target.value })}
              />
            </div>
            <div className="mc-form-group">
              <label className="mc-label">Maximum Age</label>
              <input
                type="number"
                className="mc-input"
                placeholder="e.g. 99"
                value={form.max_age}
                onChange={(e) => setForm({ ...form, max_age: e.target.value })}
              />
            </div>
          </div>

          <div className="mc-form-grid">
            <div className="mc-form-group">
              <label className="mc-label">Start Date</label>
              <input
                type="date"
                className="mc-input"
                min={TODAY}
                value={form.start_date}
                onChange={(e) => setForm({ ...form, start_date: e.target.value })}
              />
            </div>
            <div className="mc-form-group">
              <label className="mc-label">End Date</label>
              <input
                type="date"
                className="mc-input"
                min={form.start_date || TODAY}
                value={form.end_date}
                onChange={(e) => setForm({ ...form, end_date: e.target.value })}
              />
            </div>
          </div>

          <div className="mc-form-group">
            <label className="mc-label">Rules / Description</label>
            <textarea
              className="mc-textarea"
              rows={3}
              placeholder="e.g. Advanced players only..."
              value={form.rules}
              onChange={(e) => setForm({ ...form, rules: e.target.value })}
            />
          </div>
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
            disabled={loading}
            onClick={onSubmit}
          >
            {loading ? "Processing…" : "✓ Create Ladder"}
          </button>
        </div>
      </div>
    </div>
  );
}
