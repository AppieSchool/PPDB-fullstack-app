import { useState, useEffect, useCallback } from "react";
import { useAuth } from "../context/AuthContext";

export interface ReminderSettings {
  enabled: boolean;
  days_before: number;
  remind_hour: number;
  channel: "email" | "site" | "both";
}

export interface ProfileData {
  first_name: string;
  last_name: string;
  email: string;
  bio: string;
  photo_url: string;
  date_of_birth: string;
  gender: string;
  phone_number: string;
  reminder_settings: ReminderSettings;
}

const defaultReminderSettings: ReminderSettings = {
  enabled: true,
  days_before: 1,
  remind_hour: 7,
  channel: "site",
};

/**
 * Hook for fetching and updating the current user's profile and notification settings.
 * Handles complex multi-part updates (name, email, birthday, reminders).
 * 
 * @returns {Object} An object containing profile data, loading/error states, and management functions.
 */
export function useProfile() {
  const { loggedInUser, isLoading: authLoading, logout } = useAuth();
  const [profile, setProfile] = useState<ProfileData | null>(null);
  const [error, setError] = useState("");
  const [saving, setSaving] = useState(false);

  const fetchProfile = useCallback(async () => {
    try {
      const res = await fetch("/api/profile", {
        headers: { Authorization: `Bearer ${localStorage.getItem("token")}` },
      });
      if (res.status === 401) {
        logout();
        return;
      }
      if (!res.ok) throw new Error("Failed to load profile");
      const data = await res.json();
      setProfile({
        ...data,
        reminder_settings: data.reminder_settings ?? defaultReminderSettings,
      });
    } catch {
      setError("Could not load profile.");
    }
  }, [logout]);

  useEffect(() => {
    if (authLoading) return;
    if (loggedInUser) {
      fetchProfile();
    }
  }, [loggedInUser, authLoading, fetchProfile]);

  const saveProfile = async (editData: ProfileData, password?: string) => {
    setSaving(true);
    setError("");
    try {
      const token = localStorage.getItem("token");
      const headers = {
        "Content-Type": "application/json",
        Authorization: `Bearer ${token}`,
      };

      // 1. Update general details
      if (
        editData.bio !== profile?.bio ||
        editData.photo_url !== profile?.photo_url ||
        editData.gender !== profile?.gender ||
        editData.phone_number !== profile?.phone_number
      ) {
        const res = await fetch("/api/profile", {
          method: "PUT",
          headers,
          body: JSON.stringify({
            bio: editData.bio,
            photo_url: editData.photo_url,
            gender: editData.gender,
            phone_number: editData.phone_number,
          }),
        });
        if (!res.ok) throw new Error("Error saving profile details.");
      }

      // 2. Update Name
      if (
        editData.first_name !== profile?.first_name ||
        editData.last_name !== profile?.last_name
      ) {
        const res = await fetch("/api/profile/change-name", {
          method: "PUT",
          headers,
          body: JSON.stringify({
            new_first_name: editData.first_name,
            new_last_name: editData.last_name,
            password,
          }),
        });
        if (!res.ok) {
          const data = await res.json();
          throw new Error(data.error || "Error changing name.");
        }
      }

      // 3. Update Email
      if (editData.email !== profile?.email) {
        const res = await fetch("/api/profile/change-email", {
          method: "PUT",
          headers,
          body: JSON.stringify({ new_email: editData.email, password }),
        });
        if (!res.ok) {
          const data = await res.json();
          throw new Error(data.error || "Error changing email.");
        }
      }

      // 4. Update Birthday
      if (editData.date_of_birth !== profile?.date_of_birth) {
        const res = await fetch("/api/profile/change-birthday", {
          method: "PUT",
          headers,
          body: JSON.stringify({
            new_birthday: editData.date_of_birth,
            password,
          }),
        });
        if (!res.ok) {
          const data = await res.json();
          throw new Error(data.error || "Error changing date of birth.");
        }
      }

      // 5. Update reminder settings
      if (
        editData.reminder_settings.enabled !==
          profile?.reminder_settings.enabled ||
        editData.reminder_settings.days_before !==
          profile?.reminder_settings.days_before ||
        editData.reminder_settings.remind_hour !==
          profile?.reminder_settings.remind_hour ||
        editData.reminder_settings.channel !==
          profile?.reminder_settings.channel
      ) {
        const res = await fetch("/api/profile/reminder-settings", {
          method: "PUT",
          headers,
          body: JSON.stringify(editData.reminder_settings),
        });
        if (!res.ok) {
          const data = await res.json();
          throw new Error(data.error || "Error updating reminder settings.");
        }
      }

      await fetchProfile();
      return true;
    } catch (err: unknown) {
      if (err instanceof Error) {
        setError(err.message);
      } else {
        setError("An error occurred while saving.");
      }
      return false;
    } finally {
      setSaving(false);
    }
  };

  return { profile, error, setError, saving, saveProfile, fetchProfile };
}
