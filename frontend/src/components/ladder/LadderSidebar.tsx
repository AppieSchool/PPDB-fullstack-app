import type { LadderData } from "./ladderConstants";

interface LadderSidebarProps {
  search: string;
  onSearchChange: (value: string) => void;
  ladders: LadderData[];
  loading: boolean;
  selectedId: number | undefined;
  onSelect: (ladder: LadderData) => void;
  isInLadder: (ladder: LadderData) => boolean;
}

/**
 * Props for the LadderSidebar component.
 * 
 * @typedef {Object} LadderSidebarProps
 * @property {string} search - The current search query.
 * @property {(value: string) => void} onSearchChange - Callback to update the search query.
 * @property {LadderData[]} ladders - The list of all ladders.
 * @property {boolean} loading - Whether the ladders are currently being loaded.
 * @property {number | undefined} selectedId - The ID of the currently selected ladder.
 * @property {(ladder: LadderData) => void} onSelect - Callback to select a ladder.
 * @property {(ladder: LadderData) => boolean} isInLadder - Function to check if the user is enrolled in a ladder.
 */

/**
 * A sidebar component for searching and selecting ladders from a list.
 * 
 * @param {LadderSidebarProps} props - The component props.
 * @returns {JSX.Element} The rendered LadderSidebar component.
 */
export default function LadderSidebar({
  search,
  onSearchChange,
  ladders,
  loading,
  selectedId,
  onSelect,
  isInLadder,
}: LadderSidebarProps) {
  const filtered = ladders.filter((l) =>
    l.name.toLowerCase().includes(search.toLowerCase()),
  );

  return (
    <div className="ladders-sidebar">
      <div className="ladders-search-wrap">
        <input
          className="ladders-search"
          type="text"
          placeholder="Search ladders…"
          value={search}
          onChange={(e) => onSearchChange(e.target.value)}
        />
      </div>

      <div className="ladders-list">
        {loading ? (
          <p className="sidebar-msg">Loading…</p>
        ) : filtered.length === 0 ? (
          <p className="sidebar-msg">No ladders found.</p>
        ) : (
          filtered.map((ladder) => {
            const enrolled = isInLadder(ladder);
            return (
              <button
                key={ladder.id}
                className={`ladder-list-btn${selectedId === ladder.id ? " active" : ""}`}
                onClick={() => onSelect(ladder)}
              >
                <div
                  className={`ladder-list-dot${enrolled ? "" : " inactive"}`}
                />
                <div className="ladder-list-info">
                  <div className="ladder-list-name">{ladder.name}</div>
                  <div className="ladder-list-meta">
                    {ladder.teams.length} team
                    {ladder.teams.length !== 1 ? "s" : ""} ·{" "}
                    {ladder.team_size === 1
                      ? "Solo"
                      : `${ladder.team_size}v${ladder.team_size}`}
                    {enrolled && (
                      <span className="enrolled-label">· enrolled</span>
                    )}
                  </div>
                </div>
              </button>
            );
          })
        )}
      </div>
    </div>
  );
}
