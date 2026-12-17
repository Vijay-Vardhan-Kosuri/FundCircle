import React, { createContext, useContext, useState, useEffect, useCallback } from "react";
import { api } from "../api/client";
import type { User } from "../types";

interface AuthContextValue {
  user: User | null;
  token: string | null;
  loading: boolean;
  login: (email: string, password: string) => Promise<User>;
  register: (payload: {
    email: string;
    first_name: string;
    last_name: string;
    phone?: string;
    password: string;
    password_confirm: string;
  }) => Promise<User>;
  logout: () => Promise<void>;
  refreshUser: () => Promise<void>;
}

const AuthContext = createContext<AuthContextValue | null>(null);

export const AuthProvider: React.FC<{ children: React.ReactNode }> = ({ children }) => {
  const [user, setUser] = useState<User | null>(() => {
    const raw = localStorage.getItem("fc_user");
    return raw ? (JSON.parse(raw) as User) : null;
  });
  const [token, setToken] = useState<string | null>(() => localStorage.getItem("fc_access_token"));
  const [loading, setLoading] = useState<boolean>(Boolean(localStorage.getItem("fc_access_token")));

  const refreshUser = useCallback(async () => {
    const t = localStorage.getItem("fc_access_token");
    if (!t) {
      setUser(null);
      setLoading(false);
      return;
    }
    try {
      const res = await api.get<User>("/auth/me/");
      setUser(res.data);
      localStorage.setItem("fc_user", JSON.stringify(res.data));
    } catch {
      localStorage.removeItem("fc_access_token");
      localStorage.removeItem("fc_refresh_token");
      localStorage.removeItem("fc_user");
      setUser(null);
      setToken(null);
    } finally {
      setLoading(false);
    }
  }, []);

  useEffect(() => {
    refreshUser();
  }, [refreshUser]);

  const login = async (email: string, password: string): Promise<User> => {
    const res = await api.post<{ user: User; tokens: { access: string; refresh: string } }>("/auth/login/", {
      email,
      password,
    });
    localStorage.setItem("fc_access_token", res.data.tokens.access);
    localStorage.setItem("fc_refresh_token", res.data.tokens.refresh);
    localStorage.setItem("fc_user", JSON.stringify(res.data.user));
    setToken(res.data.tokens.access);
    setUser(res.data.user);
    return res.data.user;
  };

  const register = async (payload: {
    email: string;
    first_name: string;
    last_name: string;
    phone?: string;
    password: string;
    password_confirm: string;
  }): Promise<User> => {
    const res = await api.post<{ user: User; tokens: { access: string; refresh: string } }>("/auth/register/", payload);
    localStorage.setItem("fc_access_token", res.data.tokens.access);
    localStorage.setItem("fc_refresh_token", res.data.tokens.refresh);
    localStorage.setItem("fc_user", JSON.stringify(res.data.user));
    setToken(res.data.tokens.access);
    setUser(res.data.user);
    return res.data.user;
  };

  const logout = async () => {
    try {
      const refresh = localStorage.getItem("fc_refresh_token");
      await api.post("/auth/logout/", { refresh });
    } catch {
      // Ignore logout network errors
    } finally {
      localStorage.removeItem("fc_access_token");
      localStorage.removeItem("fc_refresh_token");
      localStorage.removeItem("fc_user");
      setUser(null);
      setToken(null);
    }
  };

  return (
    <AuthContext.Provider value={{ user, token, loading, login, register, logout, refreshUser }}>
      {children}
    </AuthContext.Provider>
  );
};

export function useAuth() {
  const ctx = useContext(AuthContext);
  if (!ctx) throw new Error("useAuth must be used inside AuthProvider");
  return ctx;
}
