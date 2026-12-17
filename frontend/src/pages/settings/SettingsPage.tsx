import React, { useState } from "react";
import { Shield, KeyRound, User as UserIcon } from "lucide-react";
import { api, extractErrorMessage } from "../../api/client";
import { useAuth } from "../../contexts/AuthContext";
import { useToast } from "../../contexts/ToastContext";
import { ROLE_LABELS } from "../../utils/format";

export const SettingsPage: React.FC = () => {
  const { user, refreshUser } = useAuth();
  const { showToast } = useToast();
  const [profileForm, setProfileForm] = useState({
    first_name: user?.first_name || "",
    last_name: user?.last_name || "",
    phone: user?.phone || "",
  });
  const [pwdForm, setPwdForm] = useState({ old_password: "", new_password: "", confirm_password: "" });
  const [savingProfile, setSavingProfile] = useState(false);
  const [savingPwd, setSavingPwd] = useState(false);
  const [togglingMfa, setTogglingMfa] = useState(false);

  const handleProfileSave = async (e: React.FormEvent) => {
    e.preventDefault();
    setSavingProfile(true);
    try {
      await api.patch("/auth/me/", profileForm);
      await refreshUser();
      showToast("Profile updated successfully.", "success");
    } catch (err) {
      showToast(extractErrorMessage(err), "error");
    } finally {
      setSavingProfile(false);
    }
  };

  const handlePasswordChange = async (e: React.FormEvent) => {
    e.preventDefault();
    if (pwdForm.new_password !== pwdForm.confirm_password) {
      showToast("New passwords do not match.", "error");
      return;
    }
    setSavingPwd(true);
    try {
      await api.post("/auth/change-password/", pwdForm);
      setPwdForm({ old_password: "", new_password: "", confirm_password: "" });
      showToast("Password changed successfully.", "success");
    } catch (err) {
      showToast(extractErrorMessage(err), "error");
    } finally {
      setSavingPwd(false);
    }
  };

  const handleMfaToggle = async () => {
    setTogglingMfa(true);
    try {
      const res = await api.post("/auth/mfa/toggle/", { enable: !user?.mfa_enabled });
      await refreshUser();
      showToast(
        res.data.mfa_enabled ? "MFA enabled for your account." : "MFA disabled.",
        "success"
      );
    } catch (err) {
      showToast(extractErrorMessage(err), "error");
    } finally {
      setTogglingMfa(false);
    }
  };

  return (
    <div className="space-y-6 max-w-3xl">
      <div>
        <h2 className="text-xl font-bold text-ink-primary">Account Settings</h2>
        <p className="text-sm text-ink-secondary">Manage your profile information, password, and multi-factor security.</p>
      </div>

      <div className="fc-card p-6">
        <div className="flex items-center gap-2 mb-4">
          <UserIcon className="w-4 h-4 text-forest-700" />
          <h3 className="text-sm font-semibold text-ink-primary">Profile Details</h3>
        </div>
        <form onSubmit={handleProfileSave} className="space-y-4">
          <div className="grid grid-cols-1 sm:grid-cols-2 gap-4">
            <div>
              <label className="fc-label">First Name</label>
              <input className="fc-input" value={profileForm.first_name} onChange={(e) => setProfileForm({ ...profileForm, first_name: e.target.value })} />
            </div>
            <div>
              <label className="fc-label">Last Name</label>
              <input className="fc-input" value={profileForm.last_name} onChange={(e) => setProfileForm({ ...profileForm, last_name: e.target.value })} />
            </div>
          </div>
          <div className="grid grid-cols-1 sm:grid-cols-2 gap-4">
            <div>
              <label className="fc-label">Email</label>
              <input className="fc-input bg-forest-50" disabled value={user?.email || ""} />
            </div>
            <div>
              <label className="fc-label">Role</label>
              <input className="fc-input bg-forest-50" disabled value={user?.role ? ROLE_LABELS[user.role] : ""} />
            </div>
          </div>
          <div>
            <label className="fc-label">Phone Number</label>
            <input className="fc-input max-w-xs" value={profileForm.phone} onChange={(e) => setProfileForm({ ...profileForm, phone: e.target.value })} />
          </div>
          <button type="submit" className="fc-btn-primary" disabled={savingProfile}>
            {savingProfile ? "Saving..." : "Save Profile"}
          </button>
        </form>
      </div>

      <div className="fc-card p-6">
        <div className="flex items-center gap-2 mb-4">
          <KeyRound className="w-4 h-4 text-forest-700" />
          <h3 className="text-sm font-semibold text-ink-primary">Change Password</h3>
        </div>
        <form onSubmit={handlePasswordChange} className="space-y-4 max-w-md">
          <div>
            <label className="fc-label">Current Password</label>
            <input type="password" className="fc-input" required value={pwdForm.old_password} onChange={(e) => setPwdForm({ ...pwdForm, old_password: e.target.value })} />
          </div>
          <div>
            <label className="fc-label">New Password</label>
            <input type="password" className="fc-input" required minLength={8} value={pwdForm.new_password} onChange={(e) => setPwdForm({ ...pwdForm, new_password: e.target.value })} />
          </div>
          <div>
            <label className="fc-label">Confirm New Password</label>
            <input type="password" className="fc-input" required minLength={8} value={pwdForm.confirm_password} onChange={(e) => setPwdForm({ ...pwdForm, confirm_password: e.target.value })} />
          </div>
          <button type="submit" className="fc-btn-primary" disabled={savingPwd}>
            {savingPwd ? "Updating..." : "Update Password"}
          </button>
        </form>
      </div>

      <div className="fc-card p-6 flex items-center justify-between gap-4">
        <div className="flex items-start gap-3">
          <Shield className="w-5 h-5 text-forest-700 mt-0.5" />
          <div>
            <h3 className="text-sm font-semibold text-ink-primary">Multi-Factor Authentication (MFA)</h3>
            <p className="text-xs text-ink-secondary mt-0.5">
              Status: <strong className={user?.mfa_enabled ? "text-forest-700" : "text-amberfc-700"}>{user?.mfa_enabled ? "Enabled" : "Disabled"}</strong>
            </p>
          </div>
        </div>
        <button type="button" className={user?.mfa_enabled ? "fc-btn-secondary" : "fc-btn-primary"} onClick={handleMfaToggle} disabled={togglingMfa}>
          {user?.mfa_enabled ? "Disable MFA" : "Enable MFA"}
        </button>
      </div>
    </div>
  );
};
