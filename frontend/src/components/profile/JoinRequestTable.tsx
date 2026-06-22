import type { JoinRequest } from "./myClubConstants";
import { STATUS_LABEL } from "./myClubConstants";

interface JoinRequestTableProps {
  requests: JoinRequest[];
  loading: boolean;
  filter: "pending" | "all";
  onFilterChange: (filter: "pending" | "all") => void;
  onAction: (requestId: number, action: "approve" | "reject") => void;
  actionLoading: number | null;
}

/**
 * Props for the JoinRequestTable component.
 * 
 * @typedef {Object} JoinRequestTableProps
 * @property {JoinRequest[]} requests - A list of club join requests.
 * @property {boolean} loading - Whether the requests are currently being loaded.
 * @property {"pending" | "all"} filter - The current filter applied to the list.
 * @property {(filter: "pending" | "all") => void} onFilterChange - Callback to update the filter.
 * @property {(requestId: number, action: "approve" | "reject") => void} onAction - Callback to approve or reject a request.
 * @property {number | null} actionLoading - The ID of the request currently being processed.
 */

/**
 * A table component for club administrators to manage membership join requests.
 * 
 * @param {JoinRequestTableProps} props - The component props.
 * @returns {JSX.Element} The rendered JoinRequestTable component.
 */
export default function JoinRequestTable({
  requests,
  loading,
  filter,
  onFilterChange,
  onAction,
  actionLoading,
}: JoinRequestTableProps) {
  const filtered =
    filter === "pending" ? requests.filter((r) => r.status === "pending") : requests;

  return (
    <div className="mc-table-card">
      <div className="mc-table-header">
        <h3 className="mc-table-title">Join Requests</h3>
        <div className="view-tabs" style={{ marginBottom: 0, padding: "0.3rem" }}>
          {(["pending", "all"] as const).map((f) => (
            <button
              key={f}
              className={`view-tab ${filter === f ? "active" : ""}`}
              style={{ padding: "0.4rem 0.8rem", fontSize: "0.8rem" }}
              onClick={() => onFilterChange(f)}
            >
              {f === "pending" ? "Pending" : "All"}
            </button>
          ))}
        </div>
      </div>

      <div className="mc-table-wrapper">
        {loading ? (
          <div className="mc-empty">Loading requests…</div>
        ) : filtered.length === 0 ? (
          <div className="mc-empty">No requests found.</div>
        ) : (
          <table className="mc-table">
            <thead>
              <tr>
                <th>Requester</th>
                <th>Motivation</th>
                <th>Date</th>
                <th>Status</th>
                <th>Actions</th>
              </tr>
            </thead>
            <tbody>
              {filtered.map((r) => {
                const s = STATUS_LABEL[r.status];
                return (
                  <tr key={r.id}>
                    <td>
                      <div style={{ fontWeight: 600 }}>{r.requester_name}</div>
                      <div style={{ fontSize: "0.75rem", color: "var(--text-muted)" }}>
                        {r.requester_email}
                      </div>
                    </td>
                    <td style={{ maxWidth: "250px" }}>
                      <p style={{ fontSize: "0.85rem", fontStyle: r.motivation ? "normal" : "italic" }}>
                        {r.motivation || "No motivation provided"}
                      </p>
                    </td>
                    <td style={{ fontSize: "0.85rem" }}>
                      {new Date(r.created_at).toLocaleDateString()}
                    </td>
                    <td>
                      <span className="status-pill" style={{ backgroundColor: `${s.color}22`, color: s.color, border: `1px solid ${s.color}44` }}>
                        {s.label}
                      </span>
                    </td>
                    <td>
                      {r.status === "pending" && (
                        <div style={{ display: "flex", gap: "0.5rem" }}>
                          <button
                            className="btn-inline"
                            disabled={actionLoading !== null}
                            onClick={() => onAction(r.id, "approve")}
                          >
                            {actionLoading === r.id ? "…" : "✓"}
                          </button>
                          <button
                            className="btn-inline"
                            style={{ borderColor: "#ef4444", color: "#f87171" }}
                            disabled={actionLoading !== null}
                            onClick={() => onAction(r.id, "reject")}
                          >
                            {actionLoading === r.id ? "…" : "✕"}
                          </button>
                        </div>
                      )}
                    </td>
                  </tr>
                );
              })}
            </tbody>
          </table>
        )}
      </div>
    </div>
  );
}
