import React, { useState } from "react";
import { Link, useNavigate } from "react-router-dom";
import { Landmark } from "lucide-react";
import { useAuth } from "../../contexts/AuthContext";
import { useToast } from "../../contexts/ToastContext";
import { extractErrorMessage } from "../../api/client";

export const RegisterPage: React.FC = () => {
  const { register } = useAuth();
  const { showToast } = useToast();
  const navigate = useNavigate();
  const [form, setForm] = useState({
    first_name: "",
    last_name: "",
    email: "",
    phone: "",
    password: "",
    password_confirm: "",
  });
  const [submitting, setSubmitting] = useState(false);
  const [error, setError] = useState("");

  const handleSubmit = async (e: React.FormEvent) => {
    e.preventDefault();
    setError("");
    if (form.password !== form.password_confirm) {
      setError("Passwords do not match.");
      return;
    }
    setSubmitting(true);
    try {
      await register(form);
      showToast("Account created successfully!", "success");
      navigate("/dashboard");
    } catch (err) {
      setError(extractErrorMessage(err));
    } finally {
      setSubmitting(false);
    }
  };

  return (
    <div className="min-h-screen flex items-center justify-center bg-surface p-4">
      <div className="w-full max-w-lg fc-card p-8 bg-white">
        <div className="flex items-center gap-2.5 mb-6">
          <div className="w-8 h-8 rounded-md bg-forest-700 flex items-center justify-center">
            <Landmark className="w-4 h-4 text-white" />
          </div>
          <span className="text-lg font-bold text-ink-primary">FundCircle</span>
        </div>

        <h1 className="text-2xl font-bold text-ink-primary">Create a member account</h1>
        <p className="text-sm text-ink-secondary mt-1">Register to join savings groups and track contributions.</p>

        {error && (
          <div className="mt-4 p-3 rounded-md bg-red-50 border border-red-200 text-sm text-red-800">{error}</div>
        )}

        <form onSubmit={handleSubmit} className="mt-5 space-y-4">
          <div className="grid grid-cols-1 sm:grid-cols-2 gap-4">
            <div>
              <label className="fc-label">First Name</label>
              <input className="fc-input" required value={form.first_name} onChange={(e) => setForm({ ...form, first_name: e.target.value })} />
            </div>
            <div>
              <label className="fc-label">Last Name</label>
              <input className="fc-input" required value={form.last_name} onChange={(e) => setForm({ ...form, last_name: e.target.value })} />
            </div>
          </div>
          <div>
            <label className="fc-label">Email Address</label>
            <input type="email" className="fc-input" required value={form.email} onChange={(e) => setForm({ ...form, email: e.target.value })} />
          </div>
          <div>
            <label className="fc-label">Phone Number</label>
            <input className="fc-input" placeholder="+1-555-0000" value={form.phone} onChange={(e) => setForm({ ...form, phone: e.target.value })} />
          </div>
          <div className="grid grid-cols-1 sm:grid-cols-2 gap-4">
            <div>
              <label className="fc-label">Password</label>
              <input type="password" className="fc-input" required minLength={8} value={form.password} onChange={(e) => setForm({ ...form, password: e.target.value })} />
            </div>
            <div>
              <label className="fc-label">Confirm Password</label>
              <input type="password" className="fc-input" required minLength={8} value={form.password_confirm} onChange={(e) => setForm({ ...form, password_confirm: e.target.value })} />
            </div>
          </div>
          <button type="submit" disabled={submitting} className="fc-btn-primary w-full py-2.5">
            {submitting ? "Creating account..." : "Create Account"}
          </button>
        </form>

        <p className="text-sm text-ink-secondary mt-5 text-center">
          Already have an account?{" "}
          <Link to="/login" className="font-semibold text-forest-700 hover:underline">Sign in</Link>
        </p>
      </div>
    </div>
  );
};
