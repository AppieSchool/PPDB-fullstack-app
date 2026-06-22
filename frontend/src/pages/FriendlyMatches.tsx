import { useEffect, useState } from "react";
import { useSearchParams } from "react-router-dom";
import MessageBanner from "../components/MessageBanner";
import FriendlyMatchesCreator from "../components/FriendlyMatchesCreator";
import FriendlyMatchesInvites from "../components/FriendlyMatchesInvites";
import type { ProfileResponse } from "../components/friendlyMatchesShared";
import { useAuth } from "../context/AuthContext";
import { useMessage } from "../hooks/useMessage";
import "../styles/FriendlyMatches.css";

type FriendlyMatchesView = "create" | "matches";

/**
 * The FriendlyMatches page component.
 * Allows users to create casual matches or view and respond to invitations.
 * 
 * @returns {JSX.Element} The rendered FriendlyMatches component.
 */
export default function FriendlyMatches() {
  const { loggedInUser } = useAuth();
  const { message, clearMessage, showMessage } = useMessage();
  const [searchParams, setSearchParams] = useSearchParams();
  const [me, setMe] = useState<ProfileResponse | null>(null);
  const token = localStorage.getItem("token");
  const viewParam = searchParams.get("view");
  const view: FriendlyMatchesView =
    viewParam === "matches" || viewParam === "invites" ? "matches" : "create";

  const changeView = (nextView: FriendlyMatchesView) => {
    setSearchParams(nextView === "matches" ? { view: "matches" } : {});
  };

  useEffect(() => {
    if (!token) return;
    (async () => {
      try {
        const res = await fetch("/api/profile", {
          headers: { Authorization: `Bearer ${token}` },
        });
        if (!res.ok) {
          showMessage("Could not load your profile.", "error");
          return;
        }
        setMe((await res.json()) as ProfileResponse);
      } catch {
        showMessage("Could not load your profile.", "error");
      }
    })();
  }, [token, showMessage]);

  return (
    <div className="fm-wrap">
      <MessageBanner message={message} onClose={clearMessage} />

      <div className="fm-view-switch" role="tablist" aria-label="Friendly match weergaven">
        <button
          className={`fm-view-tab ${view === "create" ? "active" : ""}`}
          onClick={() => changeView("create")}
          role="tab"
          aria-selected={view === "create"}
        >
          Create Match
        </button>
        <button
          className={`fm-view-tab ${view === "matches" ? "active" : ""}`}
          onClick={() => changeView("matches")}
          role="tab"
          aria-selected={view === "matches"}
        >
          My Matches
        </button>
      </div>

      {view === "create" ? (
        <FriendlyMatchesCreator
          me={me}
          loggedInUser={loggedInUser}
          token={token}
          showMessage={showMessage}
          clearMessage={clearMessage}
        />
      ) : (
        <FriendlyMatchesInvites me={me} token={token} showMessage={showMessage} />
      )}
    </div>
  );
}
