import { useState, useEffect } from "react";
import { useMessage } from "../hooks/useMessage";
import MessageBanner from "../components/MessageBanner";
import "../styles/Clubs.css";
import { useAuth } from "../context/AuthContext";

import type { Club, AttachedFile } from "../components/clubs/clubConstants";
import { MAX_FILES, MAX_SIZE_MB } from "../components/clubs/clubConstants";
import ClubCard from "../components/clubs/ClubCard";
import ClubRequestModal from "../components/clubs/ClubRequestModal";
import JoinClubModal from "../components/clubs/JoinClubModal";

/**
 * The Clubs page component.
 * Displays a list of clubs, allows users to request joining a club, and provides a way to request new club creation.
 * 
 * @returns {JSX.Element} The rendered Clubs component.
 */
export default function Clubs() {
  const { message, clearMessage, showMessage } = useMessage();
  const { isClubAdmin } = useAuth();
  const [clubs, setClubs] = useState<Club[]>([]);
  const [clubsLoading, setClubsLoading] = useState(false);
  const [loading, setLoading] = useState(false);
  const [userClub, setUserClub] = useState<number | null>(null);

  // New club request modal
  const [showModal, setShowModal] = useState(false);
  const [requestLoading, setRequestLoading] = useState(false);
  const [form, setForm] = useState({ club_name: "", city: "", motivation: "" });
  const [attachedFiles, setAttachedFiles] = useState<AttachedFile[]>([]);
  const [dragOver, setDragOver] = useState(false);

  // Join request modal
  const [joinTarget, setJoinTarget] = useState<Club | null>(null);
  const [joinMotivation, setJoinMotivation] = useState("");
  const [joinLoading, setJoinLoading] = useState(false);

  const addFiles = (incoming: FileList | File[]) => {
    const arr = Array.from(incoming);
    const valid: AttachedFile[] = [];
    for (const f of arr) {
      if (attachedFiles.length + valid.length >= MAX_FILES) {
        showMessage(`Maximum ${MAX_FILES} files allowed`, "error");
        break;
      }
      if (f.size > MAX_SIZE_MB * 1024 * 1024) {
        showMessage(`"${f.name}" is too large (max ${MAX_SIZE_MB} MB)`, "error");
        continue;
      }
      const preview = f.type.startsWith("image/")
        ? URL.createObjectURL(f)
        : undefined;
      valid.push({ file: f, preview });
    }
    setAttachedFiles((prev) => [...prev, ...valid]);
  };

  const removeFile = (idx: number) => {
    setAttachedFiles((prev) => {
      const copy = [...prev];
      if (copy[idx].preview) URL.revokeObjectURL(copy[idx].preview!);
      copy.splice(idx, 1);
      return copy;
    });
  };

  const closeModal = () => {
    setShowModal(false);
    setForm({ club_name: "", city: "", motivation: "" });
    attachedFiles.forEach((f) => {
      if (f.preview) URL.revokeObjectURL(f.preview);
    });
    setAttachedFiles([]);
  };

  const handleRequestClub = async () => {
    if (!form.club_name.trim() || !form.city.trim()) {
      showMessage("Club name and city are required", "error");
      return;
    }
    setRequestLoading(true);
    clearMessage();
    try {
      const fd = new FormData();
      fd.append("club_name", form.club_name.trim());
      fd.append("city", form.city.trim());
      fd.append("motivation", form.motivation.trim());
      attachedFiles.forEach(({ file }) => fd.append("attachments", file));

      const res = await fetch("/api/clubs/request", {
        method: "POST",
        headers: { Authorization: `Bearer ${localStorage.getItem("token")}` },
        body: fd,
      });
      const data = await res.json();
      if (data.success) {
        showMessage(
          "Request submitted! An admin will be notified via email.",
          "success",
        );
        closeModal();
      } else {
        const errMap: Record<string, string> = {
          pending_request_exists:
            "You already have a pending club request. Please wait for it to be reviewed.",
        };
        showMessage(
          errMap[data.error] || data.error || "Request failed",
          "error",
        );
      }
    } catch {
      showMessage("Could not connect to the server", "error");
    } finally {
      setRequestLoading(false);
    }
  };

  useEffect(() => {
    const fetchClubs = async () => {
      setClubsLoading(true);
      try {
        const res = await fetch("/api/clubs", {
          headers: { Authorization: `Bearer ${localStorage.getItem("token")}` },
        });
        const data = await res.json();
        if (data.success) {
          setClubs(data.clubs);
          setUserClub(data.user_club ?? null);
        }
      } catch (err) {
        console.error("Error fetching clubs:", err);
        showMessage("Could not load clubs", "error");
      } finally {
        setClubsLoading(false);
      }
    };
    fetchClubs();
  }, []);

  const handleSubmitJoinRequest = async () => {
    if (!joinTarget) return;
    setJoinLoading(true);
    clearMessage();
    try {
      const res = await fetch(`/api/clubs/${joinTarget.id}/join-request`, {
        method: "POST",
        headers: {
          "Content-Type": "application/json",
          Authorization: `Bearer ${localStorage.getItem("token")}`,
        },
        body: JSON.stringify({ motivation: joinMotivation }),
      });
      const data = await res.json();
      if (data.success) {
        showMessage(
          `Request sent to the club admin of ${joinTarget.name}!`,
          "success",
        );
        setClubs((prev) =>
          prev.map((c) =>
            c.id === joinTarget.id
              ? { ...c, has_pending_request: true, request_status: "pending" }
              : c,
          ),
        );
        setJoinTarget(null);
        setJoinMotivation("");
      } else {
        const errMap: Record<string, string> = {
          already_member: "You are already a member of this club.",
          request_already_pending:
            "You already have a pending request for this club.",
          club_not_found: "Club not found.",
        };
        showMessage(
          errMap[data.error] || data.error || "Request failed",
          "error",
        );
      }
    } catch {
      showMessage("Could not connect to the server", "error");
    } finally {
      setJoinLoading(false);
    }
  };

  const handleLeaveClub = async (club_id: number) => {
    setLoading(true);
    clearMessage();
    try {
      const res = await fetch(`/api/clubs/${club_id}/leave`, {
        method: "POST",
        headers: { Authorization: `Bearer ${localStorage.getItem("token")}` },
      });
      const data = await res.json();
      if (data.success) {
        showMessage("You have left the club", "success");
        setClubs((prev) =>
          prev.map((c) =>
            c.id === club_id
              ? { ...c, request_status: "none", has_pending_request: false }
              : c,
          ),
        );
        setUserClub(null);
      } else {
        showMessage(data.error || "Leave failed", "error");
      }
    } catch {
      showMessage("Could not connect to the server", "error");
    } finally {
      setLoading(false);
    }
  };

  return (
    <div className="clubs-root">
      <MessageBanner message={message} onClose={clearMessage} />

      <div className="clubs-header">
        <div>
          <h2 className="clubs-title">Clubs</h2>
          <p className="clubs-subtitle">
            Join a club to participate in competitions and ladders.
          </p>
        </div>
        <button className="btn-primary" onClick={() => setShowModal(true)}>
          + Request new club
        </button>
      </div>

      <div className="clubs-content">
        {clubsLoading ? (
          <div className="clubs-empty">
            <div className="clubs-empty-icon">⏳</div>
            <p>Loading clubs…</p>
          </div>
        ) : clubs.length === 0 ? (
          <div className="clubs-empty">
            <div className="clubs-empty-icon">🏟️</div>
            <p>No clubs found.</p>
          </div>
        ) : (
          <div className="clubs-grid">
            {clubs.map((club) => (
              <ClubCard
                key={club.id}
                club={club}
                userClub={userClub}
                isClubAdmin={isClubAdmin}
                loading={loading}
                onLeaveClub={handleLeaveClub}
                onJoinRequest={setJoinTarget}
              />
            ))}
          </div>
        )}
      </div>

      {showModal && (
        <ClubRequestModal
          form={form}
          setForm={setForm}
          attachedFiles={attachedFiles}
          onAddFiles={addFiles}
          onRemoveFile={removeFile}
          onClose={closeModal}
          onSubmit={handleRequestClub}
          loading={requestLoading}
          dragOver={dragOver}
          setDragOver={setDragOver}
        />
      )}

      {joinTarget && (
        <JoinClubModal
          club={joinTarget}
          motivation={joinMotivation}
          onMotivationChange={setJoinMotivation}
          onClose={() => {
            setJoinTarget(null);
            setJoinMotivation("");
          }}
          onSubmit={handleSubmitJoinRequest}
          loading={joinLoading}
        />
      )}
    </div>
  );
}
