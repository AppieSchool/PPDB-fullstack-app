import type { ProfileData } from "../../hooks/useProfile";

const GENDER_OPTIONS = [
  { value: "prefer_not_to_say", label: "Prefer not to say" },
  { value: "male", label: "Male" },
  { value: "female", label: "Female" },
  { value: "non_binary", label: "Non-binary" },
  { value: "other", label: "Other" },
];

interface ProfileEditFormProps {
  editData: ProfileData;
  setEditData: (data: ProfileData) => void;
  onSave: () => void;
  onCancel: () => void;
  saving: boolean;
  error: string;
  password?: string;
  setPassword: (p: string) => void;
  originalProfile: ProfileData;
}

/**
 * Props for the ProfileEditForm component.
 * 
 * @typedef {Object} ProfileEditFormProps
 * @property {ProfileData} editData - The current form data.
 * @property {(data: ProfileData) => void} setEditData - Callback to update form data.
 * @property {() => void} onSave - Callback to save changes.
 * @property {() => void} onCancel - Callback to cancel editing.
 * @property {boolean} saving - Whether a save operation is in progress.
 * @property {string} error - Error message to display.
 * @property {string} [password] - Current password (for sensitive changes).
 * @property {(p: string) => void} setPassword - Callback to update password field.
 * @property {ProfileData} originalProfile - The user's original profile data for change detection.
 */

/**
 * A form component for editing user profile information and notification settings.
 * 
 * @param {ProfileEditFormProps} props - The component props.
 * @returns {JSX.Element} The rendered ProfileEditForm component.
 */
export default function ProfileEditForm({
  editData,
  setEditData,
  onSave,
  onCancel,
  saving,
  error,
  password,
  setPassword,
  originalProfile,
}: ProfileEditFormProps) {
  const hasSensitiveChanges =
    editData.first_name !== originalProfile.first_name ||
    editData.last_name !== originalProfile.last_name ||
    editData.email !== originalProfile.email ||
    editData.date_of_birth !== originalProfile.date_of_birth;

  return (
    <div
      className="profile-edit-form"
      style={{ display: "flex", flexDirection: "column", gap: "1rem" }}
    >
      <h2
        style={{
          textAlign: "center",
          marginBottom: "1rem",
          color: "#f4f9f5",
        }}
      >
        Edit Profile
      </h2>

      <div style={{ display: "flex", gap: "1rem" }}>
        <div style={{ flex: 1 }}>
          <label className="profile-section-title">First Name</label>
          <input
            type="text"
            value={editData.first_name}
            onChange={(e) =>
              setEditData({ ...editData, first_name: e.target.value })
            }
            className="profile-url-input"
          />
        </div>
        <div style={{ flex: 1 }}>
          <label className="profile-section-title">Last Name</label>
          <input
            type="text"
            value={editData.last_name}
            onChange={(e) =>
              setEditData({ ...editData, last_name: e.target.value })
            }
            className="profile-url-input"
          />
        </div>
      </div>

      <div>
        <label className="profile-section-title">Email</label>
        <input
          type="email"
          value={editData.email}
          onChange={(e) => setEditData({ ...editData, email: e.target.value })}
          className="profile-url-input"
        />
      </div>

      <div>
        <label className="profile-section-title">Date of Birth</label>
        <input
          type="date"
          value={editData.date_of_birth}
          onChange={(e) =>
            setEditData({ ...editData, date_of_birth: e.target.value })
          }
          className="profile-url-input"
        />
      </div>

      <div style={{ display: "flex", gap: "1rem" }}>
        <div style={{ flex: 1 }}>
          <label className="profile-section-title">Gender</label>
          <select
            value={editData.gender}
            onChange={(e) =>
              setEditData({ ...editData, gender: e.target.value })
            }
            className="profile-url-input"
          >
            {GENDER_OPTIONS.map((option) => (
              <option key={option.value} value={option.value}>
                {option.label}
              </option>
            ))}
          </select>
        </div>
        <div style={{ flex: 1 }}>
          <label className="profile-section-title">Phone Number</label>
          <input
            type="tel"
            value={editData.phone_number}
            onChange={(e) =>
              setEditData({ ...editData, phone_number: e.target.value })
            }
            className="profile-url-input"
            maxLength={20}
          />
        </div>
      </div>

      <div>
        <label className="profile-section-title">Photo URL</label>
        <input
          type="text"
          value={editData.photo_url}
          onChange={(e) =>
            setEditData({ ...editData, photo_url: e.target.value })
          }
          className="profile-url-input"
          placeholder="https://example.com/photo.jpg"
        />
      </div>

      <div>
        <label className="profile-section-title">Bio</label>
        <textarea
          className="profile-bio-input"
          rows={4}
          value={editData.bio}
          onChange={(e) => setEditData({ ...editData, bio: e.target.value })}
          placeholder="Tell us about yourself…"
        />
      </div>

      <div>
        <label className="profile-section-title">Match reminders</label>
        <div style={{ display: "flex", flexDirection: "column", gap: "0.75rem" }}>
          <label style={{ display: "flex", alignItems: "center", gap: "0.5rem" }}>
            <input
              type="checkbox"
              checked={editData.reminder_settings.enabled}
              onChange={(e) =>
                setEditData({
                  ...editData,
                  reminder_settings: {
                    ...editData.reminder_settings,
                    enabled: e.target.checked,
                  },
                })
              }
            />
            Enable match reminders
          </label>

          <div style={{ display: "flex", gap: "1rem", flexWrap: "wrap" }}>
            <div style={{ flex: 1, minWidth: 160 }}>
              <label className="profile-section-title">Days before</label>
              <select
                value={editData.reminder_settings.days_before}
                onChange={(e) =>
                  setEditData({
                    ...editData,
                    reminder_settings: {
                      ...editData.reminder_settings,
                      days_before: Number(e.target.value),
                    },
                  })
                }
                className="profile-url-input"
                disabled={!editData.reminder_settings.enabled}
              >
                {[1, 2, 3].map((days) => (
                  <option key={days} value={days}>
                    {days} day{days === 1 ? "" : "s"} before
                  </option>
                ))}
              </select>
            </div>

            <div style={{ flex: 1, minWidth: 160 }}>
              <label className="profile-section-title">Reminder time</label>
              <select
                value={editData.reminder_settings.remind_hour}
                onChange={(e) =>
                  setEditData({
                    ...editData,
                    reminder_settings: {
                      ...editData.reminder_settings,
                      remind_hour: Number(e.target.value),
                    },
                  })
                }
                className="profile-url-input"
                disabled={!editData.reminder_settings.enabled}
              >
                {[7, 8, 9].map((hour) => (
                  <option key={hour} value={hour}>
                    {String(hour).padStart(2, "0")}:00
                  </option>
                ))}
              </select>
            </div>

            <div style={{ flex: 1, minWidth: 160 }}>
              <label className="profile-section-title">Channel</label>
              <select
                value={editData.reminder_settings.channel}
                onChange={(e) =>
                  setEditData({
                    ...editData,
                    reminder_settings: {
                      ...editData.reminder_settings,
                      channel: e.target.value as "email" | "site" | "both",
                    },
                  })
                }
                className="profile-url-input"
                disabled={!editData.reminder_settings.enabled}
              >
                <option value="site">Site</option>
                <option value="email">Email</option>
                <option value="both">Email &amp; Site</option>
              </select>
            </div>
          </div>
        </div>
      </div>

      {hasSensitiveChanges && (
        <div className="profile-warning">
          <label id="password-required">Current password required</label>
          <p id="sensitive-change">
            You are changing your name, email, or date of birth. Please enter
            your current password to confirm.
          </p>
          <input
            type="password"
            value={password}
            onChange={(e) => setPassword(e.target.value)}
            className="profile-url-input"
            placeholder="••••••••"
            style={{ borderColor: "#e53e3e" }}
          />
        </div>
      )}

      {error && (
        <p className="profile-error" style={{ textAlign: "center" }}>
          {error}
        </p>
      )}

      <div className="profile-actions" style={{ marginTop: "1rem" }}>
        <button className="btn-submit" onClick={onSave} disabled={saving}>
          {saving ? "Saving…" : "Save Changes"}
        </button>
        <button className="btn-secondary" onClick={onCancel}>
          Cancel
        </button>
      </div>
    </div>
  );
}
