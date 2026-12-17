import React, { useState } from "react";
import { Link, useNavigate } from "react-router-dom";
import { Landmark, ArrowRight } from "lucide-react";
import { useAuth } from "../../contexts/AuthContext";
import { useToast } from "../../contexts/ToastContext";
import { extractErrorMessage } from "../../api/client";

const DEMO_ACCOUNTS = [
  { label: "Super Admin", email: "admin@fundcircle.io", pwd: "AdminPass@123" },
  { label: "Org Admin", email: "orgadmin@fundcircle.io", pwd: "AdminPass@123" },
  { label: "Group Manager", email: "manager@fundcircle.io", pwd: "AdminPass@123" },
  { label: "Treasurer", email: "treasurer@fundcircle.io", pwd: "AdminPass@123" },
  { label: "Auction Mgr", email: "auction@fundcircle.io", pwd: "AdminPass@123" },
  { label: "Member", email: "member1@fundcircle.io", pwd: "MemberPass@123" },
  { label: "Auditor", email: "auditor@fundcircle.io", pwd: "AdminPass@123" },
];

export const LoginPage: React.FC = () => {
  const { login } = useAuth();
  const { showToast } = useToast();
  const navigate = useNavigate();
  const [email, setEmail] = useState("");
  const [password, setPassword] = useState("");
  const [submitting, setSubmitting] = useState(false);
  const [error, setError] = useState("");

  const handleSubmit = async (e: React.FormEvent) => {
    e.preventDefault();
    setError("");
    if (!email || !password) {
      setError("Please enter both email and password.");
      return;
    }
    setSubmitting(true);
    try {
      const user = await login(email, password);
      showToast(`Welcome back, ${user.full_name}`, "success");
      navigate("/dashboard");
    } catch (err) {
      setError(extractErrorMessage(err));
    } finally {
      setSubmitting(false);
    }
  };

  return (
    <div className="min-h-screen flex items-center justify-center bg-surface p-4">
      <div className="w-full max-w-4xl grid md:grid-cols-5 fc-card overflow-hidden">
        <div className="md:col-span-2 bg-forest-900 text-white p-8 flex flex-col justify-between">
          <div>
            <div className="flex items-center gap-2.5 mb-8">
              <div className="w-9 h-9 rounded-md bg-forest-600 flex items-center justify-center border border-forest-500">
                <Landmark className="w-5 h-5 text-white" />
              </div>
              <div>
                <p className="text-lg font-bold tracking-tight leading-none">FundCircle</p>
                <p className="text-[11px] uppercase tracking-wider text-forest-200/80 mt-0.5">Group Savings Platform</p>
              </div>
            </div>
            <h2 className="text-xl font-semibold leading-snug">Transparent collective savings management.</h2>
            <p className="text-sm text-forest-100/80 mt-3 leading-relaxed">
              Manage organizations, recurring contribution schedules, immutable financial ledgers, reverse auctions, and maker-checker payouts.
            </p>
          </div>
          <div className="mt-8 pt-6 border-t border-white/10">
            <p className="text-[11px] uppercase tracking-wider text-forest-200/70 mb-2.5">Quick Fill Demo Account</p>
            <div className="flex flex-wrap gap-1.5">
              {DEMO_ACCOUNTS.map((acc) => (
                <button
                  key={acc.email}
                  type="button"
                  onClick={() => {
                    setEmail(acc.email);
                    setPassword(acc.pwd);
                  }}
                  className="px-2 py-1 text-[11px] rounded bg-white/10 hover:bg-forest-700 text-forest-50 transition-colors border border-white/10"
                >
                  {acc.label}
                </button>
              ))}
            </div>
          </div>
        </div>

        <div className="md:col-span-3 p-8 bg-white">
          <h1 className="text-2xl font-bold text-ink-primary">Sign in to your account</h1>
          <p className="text-sm text-ink-secondary mt-1">Enter your registered email and password to continue.</p>

          {error && (
            <div className="mt-4 p-3 rounded-md bg-red-50 border border-red-200 text-sm text-red-800">{error}</div>
          )}

          <form onSubmit={handleSubmit} className="mt-6 space-y-4">
            <div>
              <label className="fc-label" htmlFor="login-email">Email Address</label>
              <input
                id="login-email"
                type="email"
                className="fc-input"
                placeholder="name@organization.org"
                value={email}
                onChange={(e) => setEmail(e.target.value)}
                required
              />
            </div>

            <div>
              <div className="flex items-center justify-between mb-1">
                <label className="fc-label mb-0" htmlFor="login-password">Password</label>
                <Link to="/forgot-password" className="text-xs font-medium text-forest-700 hover:underline">
                  Forgot password?
                </Link>
              </div>
              <input
                id="login-password"
                type="password"
                className="fc-input"
                placeholder="Enter your password"
                value={password}
                onChange={(e) => setPassword(e.target.value)}
                required
              />
            </div>

            <button type="submit" disabled={submitting} className="fc-btn-primary w-full py-2.5">
              {submitting ? "Signing in..." : "Sign In"}
              <ArrowRight className="w-4 h-4" />
            </button>
          </form>

          <p className="text-sm text-ink-secondary mt-6 text-center">
            New to FundCircle?{" "}
            <Link to="/register" className="font-semibold text-forest-700 hover:underline">
              Create member account
            </Link>
          </p>
        </div>
      </div>
    </div>
  );
};
