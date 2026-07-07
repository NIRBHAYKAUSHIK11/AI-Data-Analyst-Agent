"use client";

import * as React from "react";
import Link from "next/link";
import { usePathname } from "next/navigation";
import { motion, AnimatePresence } from "framer-motion";
import {
  LayoutDashboard,
  MessageSquareText,
  Database,
  FileText,
  Sparkles,
  Settings2,
  ChevronsLeft,
  ChevronsRight,
  ShieldCheck,
  Bookmark,
} from "lucide-react";
import { cn } from "@/lib/utils";

const NAV = [
  { href: "/dashboard", label: "Dashboard", icon: LayoutDashboard },
  { href: "/chat", label: "AI Chat", icon: MessageSquareText },
  { href: "/datasets", label: "Datasets", icon: Database },
  { href: "/reports", label: "Reports", icon: FileText },
  { href: "/saved", label: "Saved queries", icon: Bookmark },
  { href: "/settings", label: "Settings", icon: Settings2 },
  { href: "/admin", label: "Admin", icon: ShieldCheck, role: "admin" as const },
];

export function Sidebar({ role }: { role?: string }) {
  const pathname = usePathname();
  // Persist the user's preference across reloads.
  const [collapsed, setCollapsed] = React.useState<boolean>(() => {
    if (typeof window === "undefined") return false;
    return window.localStorage.getItem("analyst.sidebar.collapsed") === "1";
  });

  React.useEffect(() => {
    if (typeof window !== "undefined") {
      window.localStorage.setItem(
        "analyst.sidebar.collapsed",
        collapsed ? "1" : "0",
      );
    }
  }, [collapsed]);

  const items = NAV.filter((n) => !n.role || n.role === role);

  return (
    <motion.aside
      animate={{ width: collapsed ? 72 : 240 }}
      transition={{ type: "spring", stiffness: 260, damping: 28 }}
      className="sticky top-0 z-30 hidden md:flex h-screen flex-col border-r border-line bg-bg-1/60 backdrop-blur-xl"
    >
      <div className="flex items-center gap-2 px-4 h-16 border-b border-line">
        <div className="h-8 w-8 grid place-items-center rounded-lg bg-gradient-to-br from-accent-0 to-accent-2 text-bg-0 shadow-glow">
          <Sparkles className="h-4 w-4" />
        </div>
        <AnimatePresence initial={false}>
          {!collapsed && (
            <motion.div
              initial={{ opacity: 0, x: -6 }}
              animate={{ opacity: 1, x: 0 }}
              exit={{ opacity: 0, x: -6 }}
              className="overflow-hidden whitespace-nowrap"
            >
              <p className="text-sm font-semibold tracking-tight">AI Data Analyst</p>
              <p className="text-[11px] text-ink-3">copilot · v1.1</p>
            </motion.div>
          )}
        </AnimatePresence>
      </div>

      <nav className="flex-1 p-3 space-y-1">
        {items.map((item) => {
          const active = pathname?.startsWith(item.href);
          const Icon = item.icon;
          return (
            <Link
              key={item.href}
              href={item.href}
              className={cn(
                "relative flex items-center gap-3 rounded-xl px-3 py-2 text-sm transition group",
                active
                  ? "text-white bg-white/10"
                  : "text-ink-1 hover:text-white hover:bg-white/5",
              )}
            >
              {active && (
                <motion.span
                  layoutId="active-pill"
                  className="absolute inset-0 rounded-xl bg-gradient-to-r from-accent-0/20 to-accent-2/10 border border-white/10"
                  transition={{ type: "spring", stiffness: 350, damping: 30 }}
                />
              )}
              <Icon className="h-4 w-4 shrink-0 relative z-10" />
              <AnimatePresence initial={false}>
                {!collapsed && (
                  <motion.span
                    initial={{ opacity: 0, x: -4 }}
                    animate={{ opacity: 1, x: 0 }}
                    exit={{ opacity: 0, x: -4 }}
                    className="relative z-10 whitespace-nowrap"
                  >
                    {item.label}
                  </motion.span>
                )}
              </AnimatePresence>
            </Link>
          );
        })}
      </nav>

      <div className="p-3 border-t border-line">
        <button
          onClick={() => setCollapsed((c) => !c)}
          className="w-full flex items-center justify-center gap-2 text-xs text-ink-2 hover:text-white py-2 rounded-lg hover:bg-white/5 transition"
        >
          {collapsed ? <ChevronsRight className="h-4 w-4" /> : <ChevronsLeft className="h-4 w-4" />}
          {!collapsed && <span>Collapse</span>}
        </button>
      </div>
    </motion.aside>
  );
}
