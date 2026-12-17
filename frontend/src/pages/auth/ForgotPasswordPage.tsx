import React, { useState } from "react";
import { Link } from "react-router-dom";
import { Landmark, ArrowLeft } from "lucide-react";
import { api, extractErrorMessage } from "../../api/client";
import { useToast } from "../../contexts/ToastContext";

export const ForgotPasswordPage: React.FC = () => {
  const { showToast } = useToast();
  const [email, setEmail] = useState("");
  const [token, setToken] = useState("");
  const [newPassword, setNewPassword] = useState("");
  const [step, setStep] = useState<"request" | "reset">("request");
  const [loading, setLoading] = useState(false);

  const handleRequest = async (e: React.FormEvent) => {
    e.preventDefault();
    setLoading(true);
    try {
      const res = await api.post("/auth/forgot-password/", { email });
      if (res.data.reset_token) {
        setToken(res.data.reset_token);
      }
      showToast("Reset token generated. Complete your password reset below.", "info");
      setStep("reset");
    } catch (err) {
      showToast(extractErrorMessage(err), "error");
    } finally {
      setLoading(false);
    }
  };

  const handleReset = async (e: React.FormEvent) => {
    e.preventDefault();
    setLoading(true);
    try {
      await api.post("/auth/reset-password/", { token, new_password: newPassword });
      showToast("Password reset successfully! You can now sign in.", "success");
    } catch (err) {
      showToast(extractErrorMessage(err), "error");
    } finally {
      setLoading(false);
    }
  };

  return (
    <div className="min-h-screen flex items-center justify-center bg-surface p-4">
      <div className="w-full max-w-md fc-card p-8 bg-white">
        <div className="flex items-center gap-2 mb-6">
          <div className="w-8 h-8 rounded-md bg-forest-700 flex items-center justify-center">
            <Landmark className="w-4 h-4 text-white" />
          </div>
          <span className="text-lg font-bold text-ink-primary">FundCircle</span>
        </div>

        <h1 className="text-xl font-bold text-ink-primary">
          {step === "request" ? "Reset your password" : "Set a new password"}
        </h1>
        <p className="text-sm text-ink-secondary mt-1">
          {step === "request"
            ? "Enter your account email to generate a reset token."
            : "Confirm your reset token and choose a strong new password."}
        </p>

        {step === "request" ? (
          <form onSubmit={handleRequest} className="mt-5 space-y-4">
            <div>
              <label className="fc-label">Email Address</label>
              <input type="email" className="fc-input" required value={email} onChange={(e) => setEmail(e.target.value)} />
            </div>
            <button type="submit" disabled={loading} className="fc-btn-primary w-full">
              {loading ? "Sending..." : "Request Reset Token"}
            </button>
          </form>
        ) : (
          <form onSubmit={handleReset} className="mt-5 space-y-4">
            <div>
              <label className="fc-label">Reset Token</label>
              <input className="fc-input font-mono text-xs" required value={token} onChange={(e) => setToken(e.target.value)} />
            </div>
            <div>
              <label className="fc-label">New Password</label>
              <input type="password" className="fc-input" required minLength={8} value={newPassword} onChange={(e) => setNewPassword(e.target.value)} />
            </div>
            <button type="submit" disabled={loading} className="fc-btn-primary w-full">
              {loading ? "Resetting..." : "Update Password"}
            </button>
          </form>
        )}

        <Link to="/login" className="inline-flex items-center gap-1.5 text-sm text-forest-700 font-medium hover:underline mt-6">
          <ArrowLeft className="w-4 h-4" /> Back to Sign In
        </Link>
      </div>
    </div>
  );
};
