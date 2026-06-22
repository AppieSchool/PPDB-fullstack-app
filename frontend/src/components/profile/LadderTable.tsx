import type { ClubLadder } from "./myClubConstants";
import { GENDER_LABEL } from "./myClubConstants";

interface LadderTableProps {
  ladders: ClubLadder[];
  loading: boolean;
  isClubAdmin: boolean;
  onDelete: (id: number) => void;
  onAdd: () => void;
}

/**
 * Props for the LadderTable component.
 * 
 * @typedef {Object} LadderTableProps
 * @property {ClubLadder[]} ladders - A list of ladders belonging to the club.
 * @property {boolean} loading - Whether the ladders are currently being loaded.
 * @property {boolean} isClubAdmin - Whether the current user is a club administrator.
 * @property {(id: number) => void} onDelete - Callback to delete a ladder.
 * @property {() => void} onAdd - Callback to open the ladder creation modal.
 */

/**
 * A table component showing all active ladders for a club, with management options for administrators.
 * 
 * @param {LadderTableProps} props - The component props.
 * @returns {JSX.Element} The rendered LadderTable component.
 */
export default function LadderTable({
  ladders,
  loading,
  isClubAdmin,
  onDelete,
  onAdd,
}: LadderTableProps) {
  return (
    <div className="mc-table-card">
      <div className="mc-table-header">
        <h3 className="mc-table-title">Active Ladders</h3>
        {isClubAdmin && (
          <button className="btn-primary" onClick={onAdd} style={{ padding: "8px 16px", fontSize: "0.85rem" }}>
            + New Ladder
          </button>
        )}
      </div>

      <div className="mc-table-wrapper">
        {loading ? (
          <div className="mc-empty">Loading ladders…</div>
        ) : ladders.length === 0 ? (
          <div className="mc-empty">No active ladders found.</div>
        ) : (
          <table className="mc-table">
            <thead>
              <tr>
                <th>Name</th>
                <th>Period</th>
                <th>Type</th>
                <th>Restrictions</th>
                <th>Teams</th>
                {isClubAdmin && <th>Actions</th>}
              </tr>
            </thead>
            <tbody>
              {ladders.map((l) => (
                <tr key={l.id}>
                  <td>
                    <strong style={{ color: "var(--white)" }}>{l.name}</strong>
                  </td>
                  <td style={{ fontSize: "0.85rem" }}>
                    {new Date(l.start_date).toLocaleDateString()} -{" "}
                    {new Date(l.end_date).toLocaleDateString()}
                  </td>
                  <td>
                    <span className={`detail-chip ${l.team_size === 1 ? "solo" : "team"}`} style={{ fontSize: "0.7rem", padding: "2px 8px" }}>
                      {l.team_size === 1 ? "Solo" : `Duo (${l.team_size})`}
                    </span>
                  </td>
                  <td>
                    <div style={{ display: "flex", flexWrap: "wrap", gap: "4px" }}>
                      {l.gender_restriction && (
                        <span className="admin-badge" style={{ fontSize: "0.65rem" }}>
                          {GENDER_LABEL[l.gender_restriction] || l.gender_restriction}
                        </span>
                      )}
                      {(l.min_age || l.max_age) && (
                        <span className="admin-badge" style={{ fontSize: "0.65rem", backgroundColor: "rgba(201,119,59,0.15)", color: "var(--clay-light)" }}>
                          {l.min_age ? `Min ${l.min_age}` : ""}
                          {l.min_age && l.max_age ? " - " : ""}
                          {l.max_age ? `Max ${l.max_age}` : ""}
                        </span>
                      )}
                      {!l.gender_restriction && !l.min_age && !l.max_age && (
                        <span style={{ fontSize: "0.75rem", opacity: 0.5 }}>None</span>
                      )}
                    </div>
                  </td>
                  <td style={{ textAlign: "center", fontWeight: 600 }}>
                    {l.team_count}
                  </td>
                  {isClubAdmin && (
                    <td>
                      <button
                        className="btn-inline-danger"
                        onClick={() => onDelete(l.id)}
                      >
                        Delete
                      </button>
                    </td>
                  )}
                </tr>
              ))}
            </tbody>
          </table>
        )}
      </div>
    </div>
  );
}
