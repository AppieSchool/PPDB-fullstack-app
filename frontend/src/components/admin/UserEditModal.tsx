import type { AdminUser, Club, LadderMembership } from "./adminConstants";

interface UserEditModalProps {
  user: AdminUser;
  clubs: Club[];
  activeTab: "club" | "team";
  setActiveTab: (tab: "club" | "team") => void;
  selectedClub: number | "";
  setSelectedClub: (id: number | "") => void;
  ladderMemberships: LadderMembership[];
  detailsLoading: boolean;
  saving: boolean;
  onClose: () => void;
  onSaveClub: () => void;
  onKick: (membership: LadderMembership) => void;
  kickingTeamId: number | null;
  setKickingTeamId: (id: number | null) => void;
}

/**
 * Props for the UserEditModal component.
 * 
 * @typedef {Object} UserEditModalProps
 * @property {AdminUser} user - The user object being edited.
 * @property {Club[]} clubs - A list of all available clubs.
 * @property {"club" | "team"} activeTab - The currently active tab in the modal.
 * @property {(tab: "club" | "team") => void} setActiveTab - Callback to switch tabs.
 * @property {number | ""} selectedClub - The ID of the currently selected club for the user.
 * @property {(id: number | "") => void} setSelectedClub - Callback to update the selected club.
 * @property {LadderMembership[]} ladderMemberships - A list of ladders the user belongs to.
 * @property {boolean} detailsLoading - Whether user details are currently being fetched.
 * @property {boolean} saving - Whether a save operation is in progress.
 * @property {() => void} onClose - Callback to close the modal.
 * @property {() => void} onSaveClub - Callback to save the updated club assignment.
 * @property {(membership: LadderMembership) => void} onKick - Callback to remove the user from a ladder/team.
 * @property {number | null} kickingTeamId - The ID of the team from which the user is about to be kicked.
 * @property {(id: number | null) => void} setKickingTeamId - Callback to set the team ID for the kick confirmation.
 */

/**
 * A modal dialog for administrators to edit user details, including club assignment and ladder memberships.
 * 
 * @param {UserEditModalProps} props - The component props.
 * @returns {JSX.Element} The rendered UserEditModal component.
 */
export default function UserEditModal({
  user,
  clubs,
  activeTab,
  setActiveTab,
  selectedClub,
  setSelectedClub,
  ladderMemberships,
  detailsLoading,
  saving,
  onClose,
  onSaveClub,
  onKick,
  kickingTeamId,
  setKickingTeamId,
}: UserEditModalProps) {
  return (
    <div className="ad-overlay" onClick={onClose}>
      <div className="ad-modal" onClick={(e) => e.stopPropagation()}>
        <div className="ad-modal-header">
          <div>
            <p className="ad-modal-sub">Edit User</p>
            <h3 className="ad-modal-title">
              {user.first_name} {user.last_name}
            </h3>
          </div>
          <button className="ad-close-btn" onClick={onClose}>
            ✕
          </button>
        </div>

        <div className="ad-tabs">
          {(["club", "team"] as const).map((tab) => (
            <button
              key={tab}
              className={`ad-tab ${activeTab === tab ? "active" : ""}`}
              onClick={() => setActiveTab(tab)}
            >
              {tab === "club" ? "🏟️ Club" : "🎾 Ladders"}
            </button>
          ))}
        </div>

        <div className="ad-modal-body">
          {detailsLoading ? (
            <p className="ad-hint" style={{ textAlign: "center", padding: "1rem 0" }}>
              Loading…
            </p>
          ) : (
            <>
              {activeTab === "club" && (
                <>
                  <div className="ad-form-group">
                    <label className="ad-label">Club</label>
                    <select
                      className="ad-select"
                      value={selectedClub}
                      onChange={(e) =>
                        setSelectedClub(
                          e.target.value === "" ? "" : Number(e.target.value),
                        )
                      }
                    >
                      <option value="">— No club —</option>
                      {clubs.map((c) => (
                        <option key={c.id} value={c.id}>
                          {c.name} ({c.city})
                        </option>
                      ))}
                    </select>
                    <p className="ad-hint">
                      The club this user belongs to.
                    </p>
                  </div>

                  <div className="ad-modal-footer">
                    <button className="ad-cancel-btn" onClick={onClose}>
                      Cancel
                    </button>
                    <button
                      className="ad-save-btn"
                      onClick={onSaveClub}
                      disabled={saving}
                    >
                      {saving ? "Saving…" : "Save changes"}
                    </button>
                  </div>
                </>
              )}

              {activeTab === "team" && (
                <div className="ad-form-group">
                  <label className="ad-label">Ladder memberships</label>
                  {ladderMemberships.length === 0 ? (
                    <p className="ad-hint">This user is not in any ladder.</p>
                  ) : (
                    <div style={{ display: "flex", flexDirection: "column", gap: "8px" }}>
                      {ladderMemberships.map((m) => (
                        <div
                          key={m.team_id}
                          style={{
                            display: "flex",
                            justifyContent: "space-between",
                            alignItems: "center",
                            background: "rgba(255,255,255,0.03)",
                            padding: "8px 12px",
                            borderRadius: "8px",
                            border: "1px solid rgba(255,255,255,0.08)",
                          }}
                        >
                          <div style={{ flex: 1, minWidth: 0 }}>
                            <div style={{ fontSize: "0.85rem", fontWeight: 600, color: "#f4f9f5" }}>
                              {m.ladder_name}
                            </div>
                            <div style={{ fontSize: "0.75rem", color: "#8fb59a" }}>
                              Team: {m.team_name} ({m.member_count} pers)
                            </div>
                          </div>
                          {kickingTeamId === m.team_id ? (
                            <div style={{ display: "flex", gap: "4px" }}>
                              <button
                                style={{ background: "none", border: "none", color: "#f87171", fontSize: "0.75rem", fontWeight: 700, cursor: "pointer" }}
                                onClick={() => onKick(m)}
                              >
                                Yes
                              </button>
                              <button
                                style={{ background: "none", border: "none", color: "#8fb59a", fontSize: "0.75rem", fontWeight: 700, cursor: "pointer" }}
                                onClick={() => setKickingTeamId(null)}
                              >
                                No
                              </button>
                            </div>
                          ) : (
                            <button
                              className="btn-inline-danger"
                              style={{ fontSize: "0.7rem", padding: "4px 8px" }}
                              onClick={() => setKickingTeamId(m.team_id)}
                            >
                              Kick
                            </button>
                          )}
                        </div>
                      ))}
                    </div>
                  )}
                </div>
              )}
            </>
          )}
        </div>
      </div>
    </div>
  );
}
