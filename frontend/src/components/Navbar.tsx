import { useNavigate, useLocation } from "react-router-dom";
import { useAuth } from "../context/AuthContext";
import { useState, useEffect, useRef } from "react";
import "../styles/Navbar.css";
import { useNotifications } from "../hooks/useNotification";
import { useMessage } from "../hooks/useMessage";

/**
 * Navbar component that provides navigation, notifications, and user profile access.
 * 
 * @returns {JSX.Element} The rendered Navbar component.
 */
export default function Navbar() {
  const navigate = useNavigate();
  const location = useLocation();
  const { loggedInUser, isAdmin, myClubName, myClubId, logout } = useAuth();
  const { notifications, dismissNotification, refresh } = useNotifications();
  const { showMessage } = useMessage();

  const [dropdownOpen, setDropdownOpen] = useState(false);
  const [menuDropdownOpen, setMenuDropdownOpen] = useState(false);

  const dropdownRef = useRef<HTMLDivElement>(null);
  const menuDropdownRef = useRef<HTMLDivElement>(null);

  /**
   * Determines if a given path is currently active.
   * 
   * @param {string} path - The path to check.
   * @returns {string} "active" if the path is active, otherwise an empty string.
   */
  const active = (path: string) => (location.pathname === path ? "active" : "");

  /**
   * Handles user logout by calling the logout function and navigating to the home page.
   */
  const handleLogout = () => {
    logout();
    navigate("/", {
      state: { message: "You have been logged out.", type: "success" },
    });
  };

  /**
   * Toggles the notification dropdown and refreshes notifications when opened.
   */
  const handleBellClick = () => {
    const nextOpen = !dropdownOpen;
    setDropdownOpen(nextOpen);
    if (nextOpen) refresh();
  };

  const respondToInvite = async (eventId: number, action: "accept" | "reject") => {
    const token = localStorage.getItem("token");
    try {
      const res = await fetch(`/api/teams/invites/${eventId}/respond`, {
        method: "POST",
        headers: {
          "Content-Type": "application/json",
          Authorization: `Bearer ${token}`,
        },
        body: JSON.stringify({ action }),
      });
      const data = await res.json();
      if (res.ok) {
        showMessage(action === "accept" ? "Invite accepted!" : "Invite rejected", "success");
        refresh();
      } else {
        showMessage(data.error || "Action failed", "error");
      }
    } catch {
      showMessage("Connection error", "error");
    }
  };

  useEffect(() => {
    /**
     * Closes the notification dropdown when clicking outside of it.
     */
    const handleClickOutside = (e: MouseEvent) => {
      if (
        dropdownRef.current &&
        !dropdownRef.current.contains(e.target as Node)
      ) {
        setDropdownOpen(false);
      }
    };
    document.addEventListener("mousedown", handleClickOutside);
    return () => document.removeEventListener("mousedown", handleClickOutside);
  }, []);

  useEffect(() => {
    /**
     * Closes the menu dropdown when clicking outside of it.
     */
    const handleMenuClickOutside = (e: MouseEvent) => {
      if (
        menuDropdownRef.current &&
        !menuDropdownRef.current.contains(e.target as Node)
      ) {
        setMenuDropdownOpen(false);
      }
    };
    document.addEventListener("mousedown", handleMenuClickOutside);
    return () =>
      document.removeEventListener("mousedown", handleMenuClickOutside);
  }, []);

  /**
   * Navigates to a path and closes the menu dropdown.
   * 
   * @param {string} path - The path to navigate to.
   */
  const navAndCloseMenu = (path: string) => {
    navigate(path);
    setMenuDropdownOpen(false);
  };

  return (
    <nav className="navbar">
      <div className="nav-left">
        {loggedInUser && (
          <div ref={menuDropdownRef} className="nav-dropdown-wrapper">
            <button
              onClick={() => setMenuDropdownOpen(!menuDropdownOpen)}
              className="nav-menu-btn"
            >
              ☰
            </button>

            {menuDropdownOpen && (
              <div className="nav-dropdown nav-dropdown-left">
                {loggedInUser && (
                  <>
                    {isAdmin && (
                      <NavLinkItem
                        path="/admin"
                        label="Admin"
                        active={active("/admin")}
                        onClick={navAndCloseMenu}
                      />
                    )}
                    <NavLinkItem
                      path="/teams"
                      label="My Teams"
                      active={active("/teams")}
                      onClick={navAndCloseMenu}
                    />

                    <NavLinkItem
                      path="/availability"
                      label="Availability"
                      active={active("/availability")}
                      onClick={navAndCloseMenu}
                    />

                    <NavLinkItem
                      path="/matches"
                      label="Matches"
                      active={active("/matches")}
                      onClick={navAndCloseMenu}
                    />

                    <NavLinkItem
                      path="/ladders"
                      label="Ladders"
                      active={active("/ladders")}
                      onClick={navAndCloseMenu}
                    />

                    <NavLinkItem
                      path="/friendly-matches"
                      label="Friendly"
                      active={active("/friendly-matches")}
                      onClick={navAndCloseMenu}
                    />

                    {myClubId ? (
                      <NavLinkItem
                        path="/my-club"
                        label="My Club"
                        active={active("/my-club")}
                        onClick={navAndCloseMenu}
                        title={myClubName ?? "My Club"}
                      />
                    ) : (
                      <NavLinkItem
                        path="/clubs"
                        label="Clubs"
                        active={active("/clubs")}
                        onClick={navAndCloseMenu}
                      />
                    )}
                  </>
                )}
              </div>
            )}
          </div>
        )}

        <div className="nav-brand clickable" onClick={() => navigate("/")}>
          <span className="nav-logo">🎾</span>
          <span className="nav-title">MatchUp</span>
        </div>
      </div>
      <div className="nav-links">
        {!loggedInUser ? (
          <>
            <button
              className={`nav-btn ${active("/login")}`}
              onClick={() => navigate("/login")}
            >
              Login
            </button>
            <button
              className="nav-btn nav-cta"
              onClick={() => navigate("/register")}
            >
              Join Now
            </button>
          </>
        ) : (
          <>
            <div ref={dropdownRef} className="nav-dropdown-wrapper">
              <button
                onClick={() => handleBellClick()}
                className="nav-bell-btn"
              >
                🔔
                {notifications.length > 0 && (
                  <span className="nav-badge">{notifications.length}</span>
                )}
              </button>
              {dropdownOpen && (
                <div className="nav-dropdown nav-dropdown-right">
                  <div className="nav-dropdown-header">notifications</div>

                  {notifications.length === 0 ? (
                    <div className="nav-dropdown-empty">
                      No pending notifications
                    </div>
                  ) : (
                    notifications.map((n) => {
                      const deleteButton = (
                        <button
                          type="button"
                          className="nav-notification-delete"
                          aria-label={`Delete notification: ${n.message}`}
                          title="Delete notification"
                          onClick={(e) => {
                            e.stopPropagation();
                            dismissNotification(n);
                          }}
                        >
                          🗑️
                        </button>
                      );

                      if (n.type === "team_invite") {
                        return (
                          <div
                            key={`${n.type}-${n.id}`}
                            className="nav-dropdown-text nav-notification-item"
                          >
                            <div className="nav-notification-row">
                              <span className="nav-notification-icon">👥</span>
                              <span className="nav-notification-message">
                                {n.message}
                              </span>
                              {deleteButton}
                            </div>
                            <div className="nav-invite-actions">
                              <button
                                onClick={(e) => {
                                  e.stopPropagation();
                                  respondToInvite(n.id, "accept");
                                }}
                                className="nav-invite-accept"
                              >
                                Accept
                              </button>
                              <button
                                onClick={(e) => {
                                  e.stopPropagation();
                                  respondToInvite(n.id, "reject");
                                }}
                                className="nav-invite-reject"
                              >
                                Reject
                              </button>
                            </div>
                          </div>
                        );
                      }
                      const icon =
                        n.type === "join_request" || n.type === "club_request"
                          ? "👤"
                          : n.type === "friendly_match_invite" ||
                              n.type === "match_confirmed"
                            ? "🎾"
                            : "👥";
                      return (
                        <div
                          key={`${n.type}-${n.id}`}
                          className="nav-dropdown-text nav-notification-item"
                        >
                          <div className="nav-notification-row">
                            <span className="nav-notification-icon">
                              {icon}
                            </span>
                            <span className="nav-notification-message">
                              {n.message}
                            </span>
                            {deleteButton}
                          </div>
                        </div>
                      );
                    })
                  )}
                </div>
              )}
            </div>

            <button
              className={`nav-btn nav-user-btn ${active("/profile")}`}
              onClick={() => navigate("/profile")}
            >
              👋 {loggedInUser}
            </button>
            <button className="nav-btn" onClick={handleLogout}>
              Logout
            </button>
          </>
        )}
      </div>
    </nav>
  );
}

/**
 * Props for the NavLinkItem component.
 * 
 * @typedef {Object} NavLinkItemProps
 * @property {string} path - The navigation path.
 * @property {string} label - The display label for the link.
 * @property {string} active - CSS class for active state.
 * @property {(p: string) => void} onClick - Callback when the link is clicked.
 * @property {string} [title] - Optional title attribute for the button.
 */

/**
 * A sub-component for individual navigation links in the dropdown.
 * 
 * @param {NavLinkItemProps} props - The component props.
 * @returns {JSX.Element} The rendered NavLinkItem component.
 */
function NavLinkItem({
  path,
  label,
  active,
  onClick,
  title,
}: {
  path: string;
  label: string;
  active: string;
  onClick: (p: string) => void;
  title?: string;
}) {
  return (
    <button
      className={`nav-btn nav-dropdown-item ${active}`}
      onClick={() => onClick(path)}
      title={title}
    >
      {label}
    </button>
  );
}
