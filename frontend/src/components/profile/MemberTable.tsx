import type { Member } from "./myClubConstants";

interface MemberTableProps {
  members: Member[];
  loading: boolean;
  onPromote: (id: number) => void;
  onKick: (id: number) => void;
}

/**
 * Props for the MemberTable component.
 * 
 * @typedef {Object} MemberTableProps
 * @property {Member[]} members - A list of club members.
 * @property {boolean} loading - Whether the member list is currently being loaded.
 * @property {(id: number) => void} onPromote - Callback to promote a member to club administrator.
 * @property {(id: number) => void} onKick - Callback to remove a member from the club.
 */

/**
 * A table component for club administrators to manage club members and roles.
 * 
 * @param {MemberTableProps} props - The component props.
 * @returns {JSX.Element} The rendered MemberTable component.
 */
export default function MemberTable({
  members,
  loading,
  onPromote,
  onKick,
}: MemberTableProps) {
  return (
    <div className="mc-table-card">
      <div className="mc-table-header">
        <h3 className="mc-table-title">Club Members</h3>
        <span className="admin-badge">{members.length} members</span>
      </div>

      <div className="mc-table-wrapper">
        {loading ? (
          <div className="mc-empty">Loading members…</div>
        ) : members.length === 0 ? (
          <div className="mc-empty">No members found.</div>
        ) : (
          <table className="mc-table">
            <thead>
              <tr>
                <th>Name</th>
                <th>Email</th>
                <th>ELO</th>
                <th>Role</th>
                <th>Actions</th>
              </tr>
            </thead>
            <tbody>
              {members.map((m) => (
                <tr key={m.id}>
                  <td style={{ fontWeight: 600 }}>
                    {m.first_name} {m.last_name}
                  </td>
                  <td style={{ color: "var(--text-muted)" }}>{m.email}</td>
                  <td style={{ color: "var(--green-light)", fontWeight: 700 }}>
                    {m.elo}
                  </td>
                  <td>
                    {m.is_admin ? (
                      <span className="admin-badge">Admin</span>
                    ) : (
                      <span style={{ fontSize: "0.85rem", opacity: 0.6 }}>
                        Member
                      </span>
                    )}
                  </td>
                  <td>
                    <div style={{ display: "flex", gap: "0.5rem" }}>
                      {!m.is_admin && (
                        <button
                          className="btn-inline"
                          onClick={() => onPromote(m.id)}
                        >
                          Make Admin
                        </button>
                      )}
                      <button
                        className="btn-inline-danger"
                        onClick={() => onKick(m.id)}
                      >
                        Kick
                      </button>
                    </div>
                  </td>
                </tr>
              ))}
            </tbody>
          </table>
        )}
      </div>
    </div>
  );
}
