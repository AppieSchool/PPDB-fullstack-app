import type { ProfileData } from "../../hooks/useProfile";
import ProfilePhoto from "./ProfilePhoto";

interface ProfileViewProps {
  profile: ProfileData;
  onEdit: () => void;
  onStats: () => void;
  toGenderLabel: (gender: string) => string;
}

/**
 * Props for the ProfileView component.
 * 
 * @typedef {Object} ProfileViewProps
 * @property {ProfileData} profile - The user's profile data.
 * @property {() => void} onEdit - Callback to switch to edit mode.
 * @property {() => void} onStats - Callback to view user statistics.
 * @property {(gender: string) => string} toGenderLabel - Helper to format gender values.
 */

/**
 * A component for displaying user profile details in a read-only view.
 * 
 * @param {ProfileViewProps} props - The component props.
 * @returns {JSX.Element} The rendered ProfileView component.
 */
export default function ProfileView({
  profile,
  onEdit,
  onStats,
  toGenderLabel,
}: ProfileViewProps) {
  return (
    <>
      <div className="profile-photo-section">
        <ProfilePhoto
          photoUrl={profile.photo_url}
          firstName={profile.first_name}
          lastName={profile.last_name}
        />
      </div>

      <h2 className="profile-name">
        {profile.first_name} {profile.last_name}
      </h2>
      <p className="profile-email">{profile.email}</p>
      <p className="profile-dob">
        {new Date(profile.date_of_birth).toLocaleDateString()}
      </p>
      <p className="profile-dob">Gender: {toGenderLabel(profile.gender)}</p>
      <p className="profile-dob">Phone: {profile.phone_number || "Not set"}</p>
      <p className="profile-dob">
        Match reminders: {profile.reminder_settings.enabled
          ? `${profile.reminder_settings.days_before} day${
              profile.reminder_settings.days_before === 1 ? "" : "s"
            } before at ${String(profile.reminder_settings.remind_hour).padStart(2, "0")}:00 (${profile.reminder_settings.channel})`
          : "Off"}
      </p>

      <hr className="profile-divider" />

      <div className="profile-bio-section">
        <h3 className="profile-section-title">More about yourself</h3>
        <p className="profile-bio-text">{profile.bio || "No bio yet."}</p>
      </div>

      <div className="profile-actions" style={{ marginTop: "1.5rem" }}>
        <button className="btn-primary profile-edit-btn" onClick={onEdit}>
          ✏️ Edit Profile
        </button>

        <button
          className="btn-primary profile-edit-btn"
          onClick={onStats}
          style={{ marginLeft: "1rem" }}
        >
          📊 My Stats
        </button>
      </div>
    </>
  );
}
