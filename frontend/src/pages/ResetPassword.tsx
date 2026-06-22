import { useState, useEffect } from "react";
import { useNavigate, useSearchParams } from "react-router-dom";
import { useMessage } from "../hooks/useMessage";
import MessageBanner from "../components/MessageBanner";
import "../styles/Auth.css";

/**
 * The ResetPassword page component.
 * Allows users to set a new password using a token received via email.
 * 
 * @returns {JSX.Element} The rendered ResetPassword component.
 */
export default function ResetPassword() {
  const navigate = useNavigate();
  const [searchParams] = useSearchParams();
  const { message, clearMessage, showMessage } = useMessage();
  const [resetToken, setResetToken] = useState("");
  const [resetPassword, setResetPassword] = useState("");
  const [resetConfirm, setResetConfirm] = useState("");
  const [loading, setLoading] = useState(false);

  useEffect(() => {
    const token = searchParams.get("token");
    if (token) setResetToken(token);
  }, [searchParams]);

  const handleSubmit = async (e: React.FormEvent) => {
    e.preventDefault();
    clearMessage();
    if (resetPassword !== resetConfirm) {
      showMessage("Passwords do not match", "error");
      return;
    }
    if (resetPassword.length < 8) {
      showMessage("Password must be at least 8 characters long", "error");
      return;
    }
    setLoading(true);
    try {
      const res = await fetch("/api/auth/reset-password", {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ token: resetToken, new_password: resetPassword }),
      });
      const data = await res.json();
      if (res.ok) {
        navigate("/login", { state: { message: data.message, type: "success" } });
      } else {
        showMessage(data.error, "error");
      }
    } catch {
      showMessage("Could not connect to the server", "error");
    } finally {
      setLoading(false);
    }
  };

  return (
    <div className="auth-wrapper">
      <MessageBanner message={message} onClose={clearMessage} />
      <div className="auth-card">
        <div className="auth-header">
          <span className="auth-icon">🔒</span>
          <h2>Set new password</h2>
          <p>Choose a strong password of at least 8 characters.</p>
        </div>
        {resetToken ? (
          <form onSubmit={handleSubmit} className="auth-form">
            <div className="form-group">
              <label htmlFor="reset-password">New password</label>
              <input id="reset-password" type="password" placeholder="Min. 8 characters" required value={resetPassword} onChange={(e) => setResetPassword(e.target.value)} />
            </div>
            <div className="form-group">
              <label htmlFor="reset-password-confirm">Confirm password</label>
              <input id="reset-password-confirm" type="password" placeholder="Repeat password" required value={resetConfirm} onChange={(e) => setResetConfirm(e.target.value)} />
            </div>
            <button type="submit" className="btn-submit" disabled={loading}>
              {loading ? "Saving…" : "Set Password"}
            </button>
          </form>
        ) : (
          <p style={{ textAlign: "center", color: "var(--text-muted)", marginTop: "1rem" }}>
            No valid reset link found. Request a new one via "Forgot password".
          </p>
        )}
        <p className="auth-switch">
          <button onClick={() => navigate("/login")}>← Back to login</button>
        </p>
      </div>
    </div>
  );
}