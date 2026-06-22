import { useState, useEffect } from "react";
import { useNavigate } from "react-router-dom";
import { useAuth } from "../context/AuthContext";
import { useMessage } from "../hooks/useMessage";
import MessageBanner from "../components/MessageBanner";
import "../styles/Admin.css";

import type {
  AdminUser,
  Club,
  LadderMembership,
} from "../components/admin/adminConstants";
import { authHeader } from "../components/admin/adminConstants";
import UserEditModal from "../components/admin/UserEditModal";
import ClubDeleteModal from "../components/admin/ClubDeleteModal";

/**
 * The Admin page component.
 * Provides a dashboard for global administrators to manage users, clubs, and club requests.
 * 
 * @returns {JSX.Element} The rendered Admin component.
 */
export default function Admin() {
  const navigate = useNavigate();
  const { isAdmin } = useAuth();
  const { message, clearMessage, showMessage } = useMessage();

  const [users, setUsers] = useState<AdminUser[]>([]);
  const [loading, setLoading] = useState(false);
  const [pendingCount, setPendingCount] = useState<number | null>(null);
  const [clubs, setClubs] = useState<Club[]>([]);

  const [editingUser, setEditingUser] = useState<AdminUser | null>(null);
  const [selectedClub, setSelectedClub] = useState<number | "">("");
  const [saving, setSaving] = useState(false);
  const [detailsLoading, setDetailsLoading] = useState(false);
  const [activeTab, setActiveTab] = useState<"club" | "team">("club");

  const [ladderMemberships, setLadderMemberships] = useState<LadderMembership[]>(
    [],
  );
  const [kickingTeamId, setKickingTeamId] = useState<number | null>(null);

  const [deletingClub, setDeletingClub] = useState<Club | null>(null);
  const [clubDeleteLoading, setClubDeleteLoading] = useState(false);

  useEffect(() => {
    if (!isAdmin) navigate("/");
  }, [isAdmin, navigate]);

  useEffect(() => {
    fetchUsers();
    fetchClubs();
    fetchPendingCount();
  }, []);

  /**
   * Fetches all users from the backend.
   */
  const fetchUsers = async () => {
    setLoading(true);
    try {
      const res = await fetch("/api/admin/users", { headers: authHeader() });
      const data = await res.json();
      if (res.ok) setUsers(data);
      else showMessage(data.error || "Could not load users", "error");
    } catch {
      showMessage("Could not connect", "error");
    } finally {
      setLoading(false);
    }
  };

  /**
   * Fetches the number of pending club requests.
   */
  const fetchPendingCount = async () => {
    try {
      const res = await fetch("/api/admin/club-requests", {
        headers: authHeader(),
      });
      const data = await res.json();
      if (data.success)
        setPendingCount(
          data.requests.filter((r: { status: string }) => r.status === "pending")
            .length,
        );
    } catch {
      /* silent */
    }
  };

  /**
   * Fetches all clubs from the backend.
   */
  const fetchClubs = async () => {
    const res = await fetch("/api/admin/clubs", { headers: authHeader() });
    if (res.ok) setClubs(await res.json());
  };

  /**
   * Deletes a user after confirmation.
   * 
   * @param {number} userId - The ID of the user to delete.
   */
  const handleDelete = async (userId: number) => {
    if (
      !window.confirm(
        "Are you sure you want to delete this user? This action cannot be undone.",
      )
    )
      return;
    try {
      const res = await fetch(`/api/admin/users/${userId}`, {
        method: "DELETE",
        headers: authHeader(),
      });
      if (res.ok) {
        setUsers(users.filter((u) => u.id !== userId));
        showMessage("User deleted successfully", "success");
      } else {
        const data = await res.json();
        showMessage(data.error || "Failed to delete user", "error");
      }
    } catch {
      showMessage("Network error occurred", "error");
    }
  };

  /**
   * Deletes a club.
   */
  const handleDeleteClub = async () => {
    if (!deletingClub) return;
    setClubDeleteLoading(true);
    try {
      const res = await fetch(`/api/admin/clubs/${deletingClub.id}`, {
        method: "DELETE",
        headers: authHeader(),
      });
      const data = await res.json();
      if (data.success) {
        setClubs(clubs.filter((c) => c.id !== deletingClub.id));
        showMessage(`Club "${deletingClub.name}" deleted`, "success");
      } else showMessage(data.error || "Deletion failed", "error");
    } catch {
      showMessage("Network error", "error");
    } finally {
      setClubDeleteLoading(false);
      setDeletingClub(null);
    }
  };

  /**
   * Opens the edit modal for a specific user and fetches their details.
   * 
   * @param {AdminUser} user - The user to edit.
   */
  const openEdit = async (user: AdminUser) => {
    setEditingUser(user);
    setActiveTab("club");
    setSelectedClub("");
    setLadderMemberships([]);
    setKickingTeamId(null);
    setDetailsLoading(true);
    try {
      const [detailsRes, membershipsRes] = await Promise.all([
        fetch(`/api/admin/users/${user.id}/details`, { headers: authHeader() }),
        fetch(`/api/admin/users/${user.id}/ladder-memberships`, {
          headers: authHeader(),
        }),
      ]);
      if (detailsRes.ok) {
        const d = await detailsRes.json();
        setSelectedClub(d.club_id ?? "");
      }
      if (membershipsRes.ok) {
        const m = await membershipsRes.json();
        if (m.success) setLadderMemberships(m.memberships);
      }
    } catch {
      /* silent */
    } finally {
      setDetailsLoading(false);
    }
  };

  /**
   * Closes the user edit modal.
   */
  const closeEdit = () => {
    setEditingUser(null);
    setKickingTeamId(null);
  };

  /**
   * Saves the updated club assignment for the user being edited.
   */
  const handleSaveClub = async () => {
    if (!editingUser) return;
    setSaving(true);
    try {
      const res = await fetch(`/api/admin/users/${editingUser.id}/club`, {
        method: "PUT",
        headers: { "Content-Type": "application/json", ...authHeader() },
        body: JSON.stringify({
          club_id: selectedClub === "" ? null : selectedClub,
        }),
      });
      const data = await res.json();
      if (res.ok) {
        showMessage("Club updated successfully", "success");
        closeEdit();
      } else showMessage(data.error || "Update failed", "error");
    } catch {
      showMessage("Could not connect", "error");
    } finally {
      setSaving(false);
    }
  };

  /**
   * Removes a user from a team/ladder.
   * 
   * @param {LadderMembership} membership - The membership to remove.
   */
  const handleKick = async (membership: LadderMembership) => {
    try {
      const res = await fetch(
        `/api/admin/users/${editingUser!.id}/teams/${membership.team_id}`,
        {
          method: "DELETE",
          headers: authHeader(),
        },
      );
      if (res.ok) {
        setLadderMemberships((prev) =>
          prev.filter((x) => x.team_id !== membership.team_id),
        );
        showMessage(`Kicked from ${membership.ladder_name}`, "success");
      } else {
        const d = await res.json();
        showMessage(d.error || "Failed", "error");
      }
    } catch {
      showMessage("Network error", "error");
    } finally {
      setKickingTeamId(null);
    }
  };

  return (
    <div className="admin-wrapper">
      <MessageBanner message={message} onClose={clearMessage} />

      <div className="admin-container">
        <div className="admin-header">
          <h1>Admin Dashboard</h1>
          <p>Manage users, clubs and requests.</p>
        </div>

        {/* Action cards */}
        <div
          style={{
            display: "grid",
            gridTemplateColumns: "repeat(auto-fit, minmax(280px, 1fr))",
            gap: "1.5rem",
            marginBottom: "2rem",
          }}
        >
          <div
            className="admin-card"
            style={{
              cursor: "pointer",
              transition: "transform 0.2s",
            }}
            onClick={() => navigate("/admin/club-requests")}
            onMouseEnter={(e) =>
              (e.currentTarget.style.transform = "translateY(-4px)")
            }
            onMouseLeave={(e) =>
              (e.currentTarget.style.transform = "translateY(0)")
            }
          >
            <div className="admin-card-header">
              <div
                style={{
                  display: "flex",
                  justifyContent: "space-between",
                  alignItems: "center",
                }}
              >
                <div>
                  <h2 style={{ fontSize: "1.2rem", margin: 0 }}>
                    Club Requests
                  </h2>
                  <p style={{ fontSize: "0.85rem", marginTop: "4px" }}>
                    Review new club requests
                  </p>
                </div>
                {pendingCount !== null && (
                  <span
                    style={{
                      background:
                        pendingCount > 0 ? "var(--clay)" : "var(--green-light)",
                      color: "white",
                      padding: "4px 10px",
                      borderRadius: "20px",
                      fontSize: "0.8rem",
                      fontWeight: 700,
                    }}
                  >
                    {pendingCount} pending
                  </span>
                )}
              </div>
            </div>
          </div>
        </div>

        {/* Users table */}
        <div className="admin-card">
          <div className="admin-card-header">
            <h2>Users</h2>
            <p>{users.length} registered accounts</p>
          </div>
          <div className="admin-table-wrapper">
            {loading ? (
              <p className="empty-cell">Loading…</p>
            ) : (
              <table className="admin-table">
                <thead>
                  <tr>
                    <th>First Name</th>
                    <th>Last Name</th>
                    <th>Email</th>
                    <th>Date of Birth</th>
                    <th>Registered</th>
                    <th>Actions</th>
                  </tr>
                </thead>
                <tbody>
                  {users.length > 0 ? (
                    users.map((user) => (
                      <tr key={user.id}>
                        <td style={{ fontWeight: 600 }}>{user.first_name}</td>
                        <td>{user.last_name}</td>
                        <td style={{ color: "var(--text-muted)" }}>
                          {user.email}
                        </td>
                        <td>{user.date_of_birth || "—"}</td>
                        <td>
                          {new Date(user.created_at).toLocaleDateString()}
                        </td>
                        <td>
                          <div style={{ display: "flex", gap: "8px" }}>
                            <button
                              className="edit-btn"
                              onClick={() => openEdit(user)}
                            >
                              Edit
                            </button>
                            <button
                              className="btn-danger"
                              onClick={() => handleDelete(user.id)}
                            >
                              Delete
                            </button>
                          </div>
                        </td>
                      </tr>
                    ))
                  ) : (
                    <tr>
                      <td colSpan={6} className="empty-cell">
                        No users found.
                      </td>
                    </tr>
                  )}
                </tbody>
              </table>
            )}
          </div>
        </div>

        {/* Clubs table */}
        <div className="admin-card" style={{ marginTop: "2rem" }}>
          <div className="admin-card-header">
            <h2>Clubs</h2>
            <p>
              {clubs.length} club{clubs.length !== 1 ? "s" : ""}
            </p>
          </div>
          <div className="admin-table-wrapper">
            <table className="admin-table">
              <thead>
                <tr>
                  <th>Name</th>
                  <th>City</th>
                  <th>Action</th>
                </tr>
              </thead>
              <tbody>
                {clubs.length > 0 ? (
                  clubs.map((club) => (
                    <tr key={club.id}>
                      <td>{club.name}</td>
                      <td>{club.city}</td>
                      <td>
                        <button
                          className="btn-danger"
                          style={{ padding: "5px 12px", borderRadius: "8px" }}
                          onClick={() => setDeletingClub(club)}
                        >
                          Delete
                        </button>
                      </td>
                    </tr>
                  ))
                ) : (
                  <tr>
                    <td colSpan={3} className="empty-cell">
                      No clubs found.
                    </td>
                  </tr>
                )}
              </tbody>
            </table>
          </div>
        </div>
      </div>

      {/* ── EDIT MODAL ── */}
      {editingUser && (
        <UserEditModal
          user={editingUser}
          clubs={clubs}
          activeTab={activeTab}
          setActiveTab={setActiveTab}
          selectedClub={selectedClub}
          setSelectedClub={setSelectedClub}
          ladderMemberships={ladderMemberships}
          detailsLoading={detailsLoading}
          saving={saving}
          onClose={closeEdit}
          onSaveClub={handleSaveClub}
          onKick={handleKick}
          kickingTeamId={kickingTeamId}
          setKickingTeamId={setKickingTeamId}
        />
      )}

      {/* ── CLUB DELETE CONFIRM ── */}
      {deletingClub && (
        <ClubDeleteModal
          club={deletingClub}
          loading={clubDeleteLoading}
          onClose={() => setDeletingClub(null)}
          onConfirm={handleDeleteClub}
        />
      )}
    </div>
  );
}
