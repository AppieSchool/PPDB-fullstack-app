import { useEffect, useState } from "react";
import { useMessage } from "../hooks/useMessage";
import MessageBanner from "../components/MessageBanner";
import "../styles/Ladder.css";

import type {
  LadderData,
  MyTeam,
} from "../components/ladder/ladderConstants";
import {
  RESTRICTION_FALLBACK,
  RESTRICTION_ERROR_CODES,
} from "../components/ladder/ladderConstants";
import LadderSidebar from "../components/ladder/LadderSidebar";
import LadderDetail from "../components/ladder/LadderDetail";
import JoinLadderModal from "../components/ladder/JoinLadderModal";
import RestrictionDeniedModal from "../components/ladder/RestrictionDeniedModal";

/**
 * The Ladders page component.
 * Displays all active ladders in the user's club, providing detail views and join options.
 * 
 * @returns {JSX.Element} The rendered Ladders component.
 */
export default function Ladders() {
  const { message, clearMessage, showMessage } = useMessage();
  const [ladders, setLadders] = useState<LadderData[]>([]);
  const [myLadderNames, setMyLadderNames] = useState<Set<string>>(new Set());
  const [loading, setLoading] = useState(true);
  const [selected, setSelected] = useState<LadderData | null>(null);
  const [search, setSearch] = useState("");
  const [popup, setPopup] = useState<LadderData | null>(null);
  const [teamName, setTeamName] = useState("");
  const [actionLoading, setActionLoading] = useState(false);
  const [restrictionDenied, setRestrictionDenied] = useState<{
    ladderName: string;
    message: string;
  } | null>(null);

  const fetchAll = async () => {
    setLoading(true);
    try {
      const token = localStorage.getItem("token");
      const [laddersRes, myTeamsRes] = await Promise.all([
        fetch("/api/ladders", {
          headers: { Authorization: `Bearer ${token}` },
        }),
        fetch("/api/teams/my-teams", {
          headers: { Authorization: `Bearer ${token}` },
        }),
      ]);
      if (laddersRes.ok) {
        const data: LadderData[] = await laddersRes.json();
        setLadders(data);
        if (data.length > 0 && !selected) setSelected(data[0]);
      }
      if (myTeamsRes.ok) {
        const myData = await myTeamsRes.json();
        if (myData.success) {
          setMyLadderNames(
            new Set((myData.teams as MyTeam[]).map((t) => t.ladder_name)),
          );
        }
      }
    } catch {
      showMessage("Could not load ladders", "error");
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    fetchAll();
  }, []);

  const handleJoinError = (
    ladderName: string,
    data: { error?: string; message?: string },
  ) => {
    if (data.error && RESTRICTION_ERROR_CODES.has(data.error)) {
      setRestrictionDenied({
        ladderName,
        message: data.message || RESTRICTION_FALLBACK[data.error],
      });
    } else {
      showMessage(data.message || data.error || "Error joining", "error");
    }
  };

  const handleJoin = async (ladder: LadderData) => {
    if (myLadderNames.has(ladder.name)) return;
    if (ladder.team_size > 1) {
      setPopup(ladder);
      setTeamName("");
      return;
    }
    setActionLoading(true);
    try {
      const res = await fetch(`/api/ladders/${ladder.id}/join`, {
        method: "POST",
        headers: { Authorization: `Bearer ${localStorage.getItem("token")}` },
      });
      const data = await res.json();
      if (res.ok) {
        showMessage("Joined ladder!", "success");
        await fetchAll();
      } else handleJoinError(ladder.name, data);
    } catch {
      showMessage("Could not connect", "error");
    } finally {
      setActionLoading(false);
    }
  };

  const handleCreateTeam = async () => {
    if (!popup || !teamName.trim()) return;
    setActionLoading(true);
    try {
      const res = await fetch("/api/teams", {
        method: "POST",
        headers: {
          Authorization: `Bearer ${localStorage.getItem("token")}`,
          "Content-Type": "application/json",
        },
        body: JSON.stringify({ team_name: teamName, ladder_id: popup.id }),
      });
      const data = await res.json();
      if (res.ok && data.success) {
        showMessage("Team created!", "success");
        setPopup(null);
        await fetchAll();
      } else handleJoinError(popup.name, data);
    } catch {
      showMessage("Could not connect", "error");
    } finally {
      setActionLoading(false);
    }
  };

  const handleJoinExistingTeam = async (team_id: number) => {
    if (!popup) return;
    setActionLoading(true);
    try {
      const res = await fetch(`/api/teams/${team_id}/join`, {
        method: "POST",
        headers: {
          Authorization: `Bearer ${localStorage.getItem("token")}`,
          "Content-Type": "application/json",
        },
      });
      const data = await res.json();
      if (data.success) {
        showMessage("Joined team!", "success");
        setPopup(null);
        await fetchAll();
      } else handleJoinError(popup.name, data);
    } catch {
      showMessage("Could not connect", "error");
    } finally {
      setActionLoading(false);
    }
  };

  const isInLadder = (ladder: LadderData) => myLadderNames.has(ladder.name);

  return (
    <div className="ladders-page">
      <MessageBanner message={message} onClose={clearMessage} />

      <div className="ladders-topbar">
        <h1 className="ladders-topbar-title">Ladders</h1>
      </div>

      <div className="ladders-body">
        <LadderSidebar
          search={search}
          onSearchChange={setSearch}
          ladders={ladders}
          loading={loading}
          selectedId={selected?.id}
          onSelect={setSelected}
          isInLadder={isInLadder}
        />

        <LadderDetail
          selected={selected}
          isInLadder={isInLadder}
          onJoin={handleJoin}
          actionLoading={actionLoading}
        />
      </div>

      {popup && (
        <JoinLadderModal
          popup={popup}
          teamName={teamName}
          setTeamName={setTeamName}
          actionLoading={actionLoading}
          onClose={() => setPopup(null)}
          onCreateTeam={handleCreateTeam}
          onJoinExisting={handleJoinExistingTeam}
        />
      )}

      {restrictionDenied && (
        <RestrictionDeniedModal
          ladderName={restrictionDenied.ladderName}
          message={restrictionDenied.message}
          onClose={() => setRestrictionDenied(null)}
        />
      )}
    </div>
  );
}
