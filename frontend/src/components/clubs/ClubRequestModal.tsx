import { useRef } from "react";
import type { AttachedFile } from "./clubConstants";

interface ClubRequestModalProps {
  form: { club_name: string; city: string; motivation: string };
  setForm: (form: { club_name: string; city: string; motivation: string }) => void;
  attachedFiles: AttachedFile[];
  onAddFiles: (files: FileList | File[]) => void;
  onRemoveFile: (idx: number) => void;
  onClose: () => void;
  onSubmit: () => void;
  loading: boolean;
  dragOver: boolean;
  setDragOver: (value: boolean) => void;
}

/**
 * Props for the ClubRequestModal component.
 * 
 * @typedef {Object} ClubRequestModalProps
 * @property {{ club_name: string; city: string; motivation: string }} form - The current form state.
 * @property {(form: { club_name: string; city: string; motivation: string }) => void} setForm - Callback to update the form state.
 * @property {AttachedFile[]} attachedFiles - A list of files attached to the request.
 * @property {(files: FileList | File[]) => void} onAddFiles - Callback to add new attachments.
 * @property {(idx: number) => void} onRemoveFile - Callback to remove an attachment.
 * @property {() => void} onClose - Callback to close the modal.
 * @property {() => void} onSubmit - Callback to submit the club request.
 * @property {boolean} loading - Whether a submission is in progress.
 * @property {boolean} dragOver - Whether a file is being dragged over the dropzone.
 * @property {(value: boolean) => void} setDragOver - Callback to update the dragOver state.
 */

/**
 * A modal dialog for users to request the creation of a new club, including support for file attachments.
 * 
 * @param {ClubRequestModalProps} props - The component props.
 * @returns {JSX.Element} The rendered ClubRequestModal component.
 */
export default function ClubRequestModal({
  form,
  setForm,
  attachedFiles,
  onAddFiles,
  onRemoveFile,
  onClose,
  onSubmit,
  loading,
  dragOver,
  setDragOver,
}: ClubRequestModalProps) {
  const fileInputRef = useRef<HTMLInputElement>(null);

  return (
    <div className="modal-overlay" onClick={onClose}>
      <div className="modal-content" onClick={(e) => e.stopPropagation()}>
        <div className="modal-header">
          <div>
            <div className="modal-header-title">
              <span style={{ fontSize: "1.5rem" }}>🏗️</span>
              <h3>Request new club</h3>
            </div>
            <p className="modal-subtitle">
              Submit your request — an admin will review it and automatically receive an email.
            </p>
          </div>
          <button className="modal-close-btn" onClick={onClose}>
            ✕
          </button>
        </div>

        <div className="modal-body">
          <div className="form-grid-2col">
            <div className="form-group">
              <label>
                Club name <span className="label-required">*</span>
              </label>
              <input
                type="text"
                placeholder="e.g. TC The Smash"
                value={form.club_name}
                onChange={(e) =>
                  setForm({ ...form, club_name: e.target.value })
                }
              />
            </div>
            <div className="form-group">
              <label>
                City <span className="label-required">*</span>
              </label>
              <input
                type="text"
                placeholder="e.g. Antwerp"
                value={form.city}
                onChange={(e) => setForm({ ...form, city: e.target.value })}
              />
            </div>
          </div>

          <div className="form-group">
            <label>Motivation (optional)</label>
            <textarea
              rows={3}
              placeholder="Tell us why you want to add this club..."
              value={form.motivation}
              onChange={(e) => setForm({ ...form, motivation: e.target.value })}
              className="form-textarea"
            />
          </div>

          <div className="form-group">
            <label>Attachments (optional)</label>
            <div
              className={`dropzone ${dragOver ? "active" : ""}`}
              onDragOver={(e) => {
                e.preventDefault();
                setDragOver(true);
              }}
              onDragLeave={() => setDragOver(false)}
              onDrop={(e) => {
                e.preventDefault();
                setDragOver(false);
                if (e.dataTransfer.files) onAddFiles(e.dataTransfer.files);
              }}
              onClick={() => fileInputRef.current?.click()}
            >
              <p className="dropzone-text">
                Drag &amp; drop files or click to upload
              </p>
              <p className="dropzone-subtext">Max 5 files, each max 5 MB</p>
              <input
                type="file"
                multiple
                hidden
                ref={fileInputRef}
                onChange={(e) => {
                  if (e.target.files) onAddFiles(e.target.files);
                }}
              />
            </div>

            {attachedFiles.length > 0 && (
              <div className="attachments-list">
                {attachedFiles.map((f, i) => (
                  <div key={i} className="attachment-item">
                    {f.preview ? (
                      <img
                        src={f.preview}
                        alt="preview"
                        className="attachment-preview"
                      />
                    ) : (
                      <div className="attachment-file-icon">📄</div>
                    )}
                    <span className="attachment-filename">{f.file.name}</span>
                    <button
                      onClick={() => onRemoveFile(i)}
                      className="attachment-remove-btn"
                    >
                      ✕
                    </button>
                  </div>
                ))}
              </div>
            )}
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
              disabled={loading || !form.club_name.trim() || !form.city.trim()}
              onClick={onSubmit}
            >
              {loading ? "Processing…" : "✓ Submit request"}
            </button>
          </div>
        </div>
      </div>
    </div>
  );
}
