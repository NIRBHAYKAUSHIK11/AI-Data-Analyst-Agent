"use client";

import * as React from "react";
import { useAuth } from "@/lib/store";
import { api } from "@/lib/api";
import { Bell, LogOut, Search } from "lucide-react";
import { useRouter } from "next/navigation";
import { KeyboardHelp } from "./keyboard-help";
import { useNavShortcuts } from "./nav-shortcuts";

export function Topbar() {
  const { user, logout } = useAuth();
  const router = useRouter();
  const [query, setQuery] = React.useState("");

  // Wire up g+d / g+c / g+s style navigation shortcuts globally.
  useNavShortcuts();

  const onLogout = React.useCallback(async () => {
    try {
      await api.post("/api/v1/auth/logout", {});
    } catch {
      /* no-op */
    }
    if (typeof window !== "undefined") {
      window.localStorage.removeItem("access_token");
      window.localStorage.removeItem("analyst-auth");
    }
    logout();
    router.push("/login");
  }, [logout, router]);

  return (
    <header className="sticky top-0 z-20 h-16 border-b border-line bg-bg-1/60 backdrop-blur-xl">
      <div className="h-full px-4 flex items-center gap-3">
        <div className="relative flex-1 max-w-md">
          <Search className="absolute left-3 top-1/2 -translate-y-1/2 h-4 w-4 text-ink-3" />
          <input
            value={query}
            onChange={(e) => setQuery(e.target.value)}
            placeholder="Search datasets, queries, reports…"
            className="w-full rounded-xl bg-white/5 border border-white/10 pl-9 pr-3 py-2 text-sm placeholder:text-ink-3 focus:outline-none focus:ring-2 focus:ring-accent-0/40"
          />
        </div>
        <div className="ml-auto flex items-center gap-2">
          <KeyboardHelp />
          <button className="btn-ghost h-9 w-9 p-0" aria-label="Notifications">
            <Bell className="h-4 w-4" />
          </button>
          {user && (
            <div className="flex items-center gap-2 pl-2 pr-1 py-1 rounded-xl border border-white/10 bg-white/5">
              <div className="h-7 w-7 rounded-lg bg-gradient-to-br from-accent-0 to-accent-1 grid place-items-center text-[11px] font-semibold text-white">
                {user.email?.[0]?.toUpperCase() || "U"}
              </div>
              <div className="text-xs leading-tight pr-1">
                <p className="font-medium">{user.full_name || user.email}</p>
                <p className="text-ink-3 capitalize">{user.role}</p>
              </div>
              <button onClick={onLogout} className="btn-ghost h-8 w-8 p-0" title="Sign out">
                <LogOut className="h-4 w-4" />
              </button>
            </div>
          )}
        </div>
      </div>
    </header>
  );
}
