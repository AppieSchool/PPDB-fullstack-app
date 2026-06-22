import { useEffect, useState } from "react";
import { useNavigate } from "react-router-dom";
import { useAuth } from "../context/AuthContext";
import { useMessage } from "../hooks/useMessage";
import MessageBanner from "../components/MessageBanner";
import "../styles/MyClub.css";
import "../styles/Clubs.css";

import type {
  Member,
  JoinRequest,
  ClubLadder,
} from "../components/profile/myClubConstants";
import { authHeader, TODAY } from "../components/profile/myClubConstants";
import MemberTable from "../components/profile/MemberTable";
import JoinRequestTable from "../components/profile/JoinRequestTable";
import LadderTable from "../components/profile/LadderTable";
import CreateLadderModal from "../components/profile/CreateLadderModal";
import DeleteClubModal from "../components/profile/DeleteClubModal";
import LeaveClubModal from "../components/profile/LeaveClubModal";

const emptyForm = {
  name: "",
  team_size: "2",
  rules: "",
  start_date: TODAY,
  end_date: "",
  gender_restriction: "",
  min_age: "",
  max_age: "",
};

export default function MyClub() {
  const navigate = useNavigate();
  const { isClubAdmin, myClubName, myClubId, refreshClubStatus, isLoading, loggedInUser } = useAuth();
  const { message, clearMessage, showMessage } = useMessage();

  const [tab, setTab] = useState<"members" | "requests" | "ladders">("ladders");

  // Members
  const [members, setMembers] = useState<Member[]>([]);
  const [membersLoading, setMembersLoading] = useState(false);

  // Join requests
  const [joinRequests, setJoinRequests] = useState<JoinRequest[]>([]);
  const [requestsLoading, setRequestsLoading] = useState(false);
  const [actionLoading, setActionLoading] = useState<number | null>(null);
  const [requestFilter, setRequestFilter] = useState<"pending" | "all">(
    "pending",
  );

  // Ladders
  const [ladders, setLadders] = useState<ClubLadder[]>([]);
  const [laddersLoading, setLaddersLoading] = useState(false);
  const [showCreateForm, setShowCreateForm] = useState(false);
  const [form, setForm] = useState(emptyForm);
  const [creating, setCreating] = useState(false);

  // Delete club
  const [showDeleteConfirm, setShowDeleteConfirm] = useState(false);
  const [deleteLoading, setDeleteLoading] = useState(false);

  // Leave club
  const [showLeaveConfirm, setShowLeaveConfirm] = useState(false);
  const [leaveLoading, setLeaveLoading] = useState(false);

  useEffect(() => {
    if (!isClubAdmin && (tab === "members" || tab === "requests")) {
      setTab("ladders");
    }
  }, [isClubAdmin, tab]);

  useEffect(() => {
    if (!isLoading && loggedInUser && myClubId === null) navigate("/clubs");
  }, [isLoading, loggedInUser, myClubId, navigate]);

  // ── Members ──
  useEffect(() => {
    if (!myClubId || !isClubAdmin) return;
    setMembersLoading(true);
    fetch(`/api/clubs/${myClubId}/members`, { headers: authHeader() })
      .then((r) => r.json())
      .then((data) => {
        if (data.success) setMembers(data.members);
      })
      .catch(() => showMessage("Could not load members", "error"))
      .finally(() => setMembersLoading(false));
  }, [myClubId, isClubAdmin, showMessage]);

  // ── Join requests ──
  const fetchJoinRequests = () => {
    if (!myClubId || !isClubAdmin) return;
    setRequestsLoading(true);
    fetch(`/api/clubs/${myClubId}/join-requests`, { headers: authHeader() })
      .then((r) => r.json())
      .then((data) => {
        if (data.success) setJoinRequests(data.requests);
      })
      .catch(() => showMessage("Could not load requests", "error"))
      .finally(() => setRequestsLoading(false));
  };

  useEffect(() => {
    if (tab === "requests" && isClubAdmin) fetchJoinRequests();
  }, [tab, myClubId, isClubAdmin]);

  // ── Ladders ──
  const fetchLadders = () => {
    if (!myClubId) return;
    setLaddersLoading(true);
    fetch(`/api/clubs/${myClubId}/ladders`, { headers: authHeader() })
      .then((r) => r.json())
      .then((data) => {
        if (data.success) setLadders(data.ladders);
      })
      .catch(() => showMessage("Could not load ladders", "error"))
      .finally(() => setLaddersLoading(false));
  };

  useEffect(() => {
    if (tab === "ladders") fetchLadders();
  }, [tab, myClubId]);

  const handleCreateLadder = async () => {
    if (!form.name.trim()) {
      showMessage("Name is required", "error");
      return;
    }
    if (!form.end_date) {
      showMessage("End date is required", "error");
      return;
    }
    if (form.end_date < form.start_date) {
      showMessage("End date must be after start date", "error");
      return;
    }

    const parseOptAge = (raw: string): number | null | "invalid" => {
      if (raw.trim() === "") return null;
      const n = Number(raw);
      if (!Number.isInteger(n) || n < 0 || n > 120) return "invalid";
      return n;
    };
    const minAge = parseOptAge(form.min_age);
    const maxAge = parseOptAge(form.max_age);
    if (minAge === "invalid" || maxAge === "invalid") {
      showMessage("Invalid age entered", "error");
      return;
    }

    setCreating(true);
    try {
      const res = await fetch(`/api/clubs/${myClubId}/ladders`, {
        method: "POST",
        headers: { "Content-Type": "application/json", ...authHeader() },
        body: JSON.stringify({
          name: form.name.trim(),
          team_size: parseInt(form.team_size, 10),
          rules: form.rules.trim(),
          start_date: form.start_date,
          end_date: form.end_date,
          gender_restriction: form.gender_restriction || null,
          min_age: minAge,
          max_age: maxAge,
        }),
      });
      const data = await res.json();
      if (data.success) {
        showMessage("Ladder created successfully!", "success");
        setShowCreateForm(false);
        setForm(emptyForm);
        fetchLadders();
      } else {
        showMessage(data.error || "Creation failed", "error");
      }
    } catch {
      showMessage("Could not connect", "error");
    } finally {
      setCreating(false);
    }
  };

  const handleDeleteLadder = async (id: number) => {
    if (!window.confirm("Are you sure you want to delete this ladder?")) return;
    try {
      const res = await fetch(`/api/clubs/${myClubId}/ladders/${id}`, {
        method: "DELETE",
        headers: authHeader(),
      });
      const data = await res.json();
      if (data.success) {
        showMessage("Ladder deleted", "success");
        fetchLadders();
      } else {
        showMessage(data.error || "Deletion failed", "error");
      }
    } catch {
      showMessage("Network error", "error");
    }
  };

  const handleRequestAction = async (id: number, action: "approve" | "reject") => {
    setActionLoading(id);
    try {
      const res = await fetch(`/api/clubs/${myClubId}/join-requests/${id}/${action}`, {
        method: "POST",
        headers: authHeader(),
      });
      const data = await res.json();
      if (data.success) {
        showMessage(
          action === "approve" ? "Request approved" : "Request rejected",
          "success",
        );
        fetchJoinRequests();
      } else {
        showMessage(data.error || "Action failed", "error");
      }
    } catch {
      showMessage("Network error", "error");
    } finally {
      setActionLoading(null);
    }
  };

  const handleKickMember = async (id: number) => {
    if (!window.confirm("Remove member from club?")) return;
    try {
      const res = await fetch(`/api/clubs/${myClubId}/members/${id}`, {
        method: "DELETE",
        headers: authHeader(),
      });
      const data = await res.json();
      if (data.success) {
        showMessage("Member removed", "success");
        setMembers(members.filter((m) => m.id !== id));
      } else {
        showMessage(data.error || "Kick failed", "error");
      }
    } catch {
      showMessage("Network error", "error");
    }
  };

  const handlePromoteMember = async (id: number) => {
    if (!window.confirm("Make this member admin?")) return;
    try {
      const res = await fetch(`/api/clubs/${myClubId}/members/${id}/promote`, {
        method: "POST",
        headers: authHeader(),
      });
      const data = await res.json();
      if (data.success) {
        showMessage("Member is now an admin", "success");
        setMembers(
          members.map((m) => (m.id === id ? { ...m, is_admin: true } : m)),
        );
      } else {
        showMessage(data.error || "Promotion failed", "error");
      }
    } catch {
      showMessage("Network error", "error");
    }
  };

  const handleDeleteClub = async () => {
    setDeleteLoading(true);
    try {
      const res = await fetch(`/api/clubs/${myClubId}`, {
        method: "DELETE",
        headers: authHeader(),
      });
      const data = await res.json();
      if (data.success) {
        await refreshClubStatus();
        navigate("/clubs");
      } else {
        showMessage(data.error || "Deletion failed", "error");
      }
    } catch {
      showMessage("Network error", "error");
    } finally {
      setDeleteLoading(false);
    }
  };

  const handleLeaveClub = async () => {
    setLeaveLoading(true);
    try {
      const res = await fetch(`/api/clubs/${myClubId}/leave`, {
        method: "POST",
        headers: authHeader(),
      });
      const data = await res.json();
      if (data.success) {
        await refreshClubStatus();
        navigate("/clubs");
      } else {
        showMessage(data.error || "Leave failed", "error");
      }
    } catch {
      showMessage("Network error", "error");
    } finally {
      setLeaveLoading(false);
    }
  };

  return (
    <div className="my-club-container">
      <MessageBanner message={message} onClose={clearMessage} />

      <div className="my-club-header">
        <div className="club-title-block">
          <div className="club-icon-large">🏟️</div>
          <div>
            <h1 className="club-name-large">{myClubName}</h1>
            <p className="club-city-large">Manage your club and competitions.</p>
          </div>
        </div>

        <div className="view-tabs">
          <button
            className={`view-tab ${tab === "ladders" ? "active" : ""}`}
            onClick={() => setTab("ladders")}
          >
            Ladders
          </button>
          {isClubAdmin && (
            <>
              <button
                className={`view-tab ${tab === "members" ? "active" : ""}`}
                onClick={() => setTab("members")}
              >
                Members
              </button>
              <button
                className={`view-tab ${tab === "requests" ? "active" : ""}`}
                onClick={() => setTab("requests")}
              >
                Requests
              </button>
            </>
          )}
        </div>
      </div>

      <div className="my-club-content">
        {tab === "ladders" && (
          <LadderTable
            ladders={ladders}
            loading={laddersLoading}
            isClubAdmin={isClubAdmin}
            onDelete={handleDeleteLadder}
            onAdd={() => setShowCreateForm(true)}
          />
        )}

        {tab === "members" && isClubAdmin && (
          <MemberTable
            members={members}
            loading={membersLoading}
            onPromote={handlePromoteMember}
            onKick={handleKickMember}
          />
        )}

        {tab === "requests" && isClubAdmin && (
          <JoinRequestTable
            requests={joinRequests}
            loading={requestsLoading}
            filter={requestFilter}
            onFilterChange={setRequestFilter}
            onAction={handleRequestAction}
            actionLoading={actionLoading}
          />
        )}
      </div>

      <div className="danger-zone">
        {isClubAdmin ? (
          <div className="danger-card">
            <div>
              <p className="danger-title">Delete Club</p>
              <p className="danger-desc">
                Permanent action. All data will be deleted.
              </p>
            </div>
            <button
              className="btn-danger"
              style={{ width: "auto" }}
              onClick={() => setShowDeleteConfirm(true)}
            >
              Delete
            </button>
          </div>
        ) : (
          <div className="danger-card">
            <div>
              <p className="danger-title">Leave Club</p>
              <p className="danger-desc">
                You will immediately stop being a member of this club.
              </p>
            </div>
            <button
              className="btn-submit"
              style={{ backgroundColor: "#f59e0b", width: "auto" }}
              onClick={() => setShowLeaveConfirm(true)}
            >
              Leave
            </button>
          </div>
        )}
      </div>

      {showCreateForm && (
        <CreateLadderModal
          form={form}
          setForm={setForm}
          loading={creating}
          onClose={() => {
            setShowCreateForm(false);
            setForm(emptyForm);
          }}
          onSubmit={handleCreateLadder}
        />
      )}

      {showDeleteConfirm && (
        <DeleteClubModal
          clubName={myClubName || ""}
          loading={deleteLoading}
          onClose={() => setShowDeleteConfirm(false)}
          onConfirm={handleDeleteClub}
        />
      )}

      {showLeaveConfirm && (
        <LeaveClubModal
          clubName={myClubName || ""}
          loading={leaveLoading}
          onClose={() => setShowLeaveConfirm(false)}
          onConfirm={handleLeaveClub}
        />
      )}
    </div>
  );
}
