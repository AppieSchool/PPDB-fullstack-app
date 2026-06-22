import { useEffect, useState } from "react";
import { useSearchParams, useNavigate } from "react-router-dom";
import { useMessage } from "../hooks/useMessage";
import MessageBanner from "../components/MessageBanner";

/**
 * The VerifyEmail page component.
 * Handles the email verification process using a token from the URL.
 * 
 * @returns {JSX.Element} The rendered VerifyEmail component.
 */
export default function VerifyEmail() {
  const [searchParams] = useSearchParams();
  const [loading, setLoading] = useState(true);
  const { message, clearMessage, showMessage } = useMessage();
  const navigate = useNavigate();
  const token = searchParams.get("token");

  useEffect(() => {
    if (!token) {
      setLoading(false);
      showMessage("No token found in the URL.", "error");
      return;
    }

    const verify = async () => {
      try {
        const res = await fetch("/api/auth/verify-email", {
          method: "POST",
          headers: { "Content-Type": "application/json" },
          body: JSON.stringify({ token }),
        });
        const data = await res.json();
        if (res.ok) {
          showMessage(data.message || "Email verified successfully!", "success");
          setTimeout(() => navigate("/login"), 3000);
        } else {
          showMessage(data.error || "Verification failed.", "error");
        }
      } catch {
        showMessage("An error occurred during verification.", "error");
      } finally {
        setLoading(false);
      }
    };

    verify();
  }, [token, navigate, showMessage]);

  return (
    <div className="auth-wrapper">
      <MessageBanner message={message} onClose={clearMessage} />
      <div className="auth-card">
        <div className="auth-header">
          <span className="auth-icon">📧</span>
          <h2>Email Verification</h2>
          {loading ? (
            <p>Verifying your email, please wait...</p>
          ) : (
            <p>You will be redirected to the login page shortly after success.</p>
          )}
        </div>
        {!loading && !message && (
            <button className="btn-submit" onClick={() => navigate("/login")}>
                Go to Login
            </button>
        )}
      </div>
    </div>
  );
}
