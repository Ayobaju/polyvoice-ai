"use client";

import { createContext, useContext, useEffect, useState } from "react";

interface AuthContextValue {
  token: string | null;
  setToken: (t: string | null) => void;
  isReady: boolean;
}

const AuthContext = createContext<AuthContextValue>({
  token: null,
  setToken: () => {},
  isReady: false,
});

const STORAGE_KEY = "polyvoice_token";

export function AuthProvider({ children }: { children: React.ReactNode }) {
  const [token, setTokenState] = useState<string | null>(null);
  const [isReady, setIsReady] = useState(false);

  useEffect(() => {
    // Read once on mount — never touches localStorage during SSR.
    const stored = window.localStorage.getItem(STORAGE_KEY);
    setTokenState(stored);
    setIsReady(true);
  }, []);

  const setToken = (t: string | null) => {
    setTokenState(t);
    if (t) window.localStorage.setItem(STORAGE_KEY, t);
    else window.localStorage.removeItem(STORAGE_KEY);
  };

  return (
    <AuthContext.Provider value={{ token, setToken, isReady }}>{children}</AuthContext.Provider>
  );
}

export function useAuth() {
  return useContext(AuthContext);
}
