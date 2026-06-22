import { useState } from "react";
import { useNavigate } from "react-router-dom";
import { useProfile } from "../hooks/useProfile";
import type { ProfileData } from "../hooks/useProfile";
import ProfileView from "../components/profile/ProfileView";
import ProfileEditForm from "../components/profile/ProfileEditForm";
import "../styles/Profile.css";

const GENDER_OPTIONS = [
  { value: "prefer_not_to_say", label: "Prefer not to say" },
  { value: "male", label: "Male" },
  { value: "female", label: "Female" },
  { value: "non_binary", label: "Non-binary" },
  { value: "other", label: "Other" },
];

const toGenderLabel = (gender: string) =>
  GENDER_OPTIONS.find((option) => option.value === gender)?.label ||
  "Prefer not to say";

/**
 * The Profile page component.
 * Allows users to view and edit their profile details, including notification settings and performance statistics.
 * 
 * @returns {JSX.Element} The rendered Profile component.
 */
export default function Profile() {
  const navigate = useNavigate();
  const { profile, error, setError, saving, saveProfile } = useProfile();
  const [editing, setEditing] = useState(false);
  const [password, setPassword] = useState("");
  const [editData, setEditData] = useState<ProfileData>({
    first_name: "",
    last_name: "",
    email: "",
    date_of_birth: "",
    bio: "",
    photo_url: "",
    gender: "prefer_not_to_say",
    phone_number: "",
    reminder_settings: {
      enabled: true,
      days_before: 1,
      remind_hour: 7,
      channel: "site",
    },
  });

  const startEditing = () => {
    if (profile) {
      setEditData({ ...profile });
    }
    setEditing(true);
    setError("");
    setPassword("");
  };

  const handleSave = async () => {
    const hasSensitiveChanges =
      editData.first_name !== profile?.first_name ||
      editData.last_name !== profile?.last_name ||
      editData.email !== profile?.email ||
      editData.date_of_birth !== profile?.date_of_birth;

    if (hasSensitiveChanges && !password) {
      setError(
        "Your password is required to change your name, email, or date of birth.",
      );
      return;
    }

    const success = await saveProfile(editData, password);
    if (success) {
      setEditing(false);
      setPassword("");
    }
  };

  if (!profile) {
    return (
      <div className="profile-wrapper">
        <p style={{ textAlign: "center", color: "var(--text-muted)" }}>
          {error || "Loading profile…"}
        </p>
      </div>
    );
  }

  return (
    <div className="profile-wrapper">
      <div className="profile-card">
        {!editing ? (
          <ProfileView
            profile={profile}
            onEdit={startEditing}
            onStats={() => navigate("/stats")}
            toGenderLabel={toGenderLabel}
          />
        ) : (
          <ProfileEditForm
            editData={editData}
            setEditData={setEditData}
            onSave={handleSave}
            onCancel={() => {
              setEditing(false);
              setError("");
            }}
            saving={saving}
            error={error}
            password={password}
            setPassword={setPassword}
            originalProfile={profile}
          />
        )}
      </div>
    </div>
  );
}
