import { useState, useEffect, useCallback } from "react";
import { useAuth } from "../context/AuthContext";

const NOTIFICATION_POLL_INTERVAL_MS = 60_000;

export type Notification = {
  id: number;
  type:
    | "join_request"
    | "team_event"
    | "match_confirmed"
    | "elo_warning"
    | "match_reminder"
    | "team_invite"
    | "friendly_match_invite"
    | "club_request";
  message: string;
};

type NotificationState = {
  owner: string | null;
  items: Notification[];
};

/**
 * Hook for fetching and managing user notifications (e.g., join requests, match updates).
 * Fetches notifications on login and lets the user dismiss them explicitly.
 * 
 * @returns {Object} An object containing notifications plus refresh and dismiss helpers.
 */
export function useNotifications() {
  const { loggedInUser, logout } = useAuth();
  const [notificationState, setNotificationState] = useState<NotificationState>({
    owner: null,
    items: [],
  });
  const notifications =
    loggedInUser && notificationState.owner === loggedInUser
      ? notificationState.items
      : [];

  const dismissNotification = useCallback(async (notification: Notification) => {
    const token = localStorage.getItem("token");
    if (!token) return;
    try {
      const res = await fetch(
        `/api/notifications/${notification.type}/${notification.id}`,
        {
          method: "DELETE",
          headers: { Authorization: `Bearer ${token}` },
        },
      );
      if (res.status === 401) {
        logout();
        return;
      }
      if (res.ok) {
        setNotificationState((current) => ({
          ...current,
          items: current.items.filter(
            (item) => item.type !== notification.type || item.id !== notification.id,
          ),
        }));
      }
    } catch {
      /* silent */
    }
  }, [logout]);

  const fetchNotifications = useCallback(async () => {
    const token = localStorage.getItem("token");
    if (!token) return;
    try {
      const res = await fetch("/api/notifications", {
        headers: { Authorization: `Bearer ${token}` },
      });
      if (res.status === 401) {
        logout();
        return;
      }
      if (res.ok) {
        const data = await res.json();
        setNotificationState({ owner: loggedInUser, items: data });
      }
    } catch {
      /* silent */
    }
  }, [loggedInUser, logout]);

  useEffect(() => {
    if (!loggedInUser) {
      return;
    }

    // eslint-disable-next-line react-hooks/set-state-in-effect
    void fetchNotifications();
    const interval = window.setInterval(fetchNotifications, NOTIFICATION_POLL_INTERVAL_MS);
    return () => {
      window.clearInterval(interval);
    };
  }, [loggedInUser, fetchNotifications]);

  return { notifications, dismissNotification, refresh: fetchNotifications };
}
