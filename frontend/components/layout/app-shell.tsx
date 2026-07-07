"use client";

import * as React from "react";
import { motion } from "framer-motion";
import { Sidebar } from "./sidebar";
import { Topbar } from "./topbar";
import { useAuth } from "@/lib/store";
import { useRouter, usePathname } from "next/navigation";

export function AppShell({ children }: { children: React.ReactNode }) {
  const { token, user } = useAuth();
  const router = useRouter();
  const pathname = usePathname();

  React.useEffect(() => {
    if (!token && !pathname?.startsWith("/login") && !pathname?.startsWith("/signup")) {
      router.push("/login");
    }
  }, [token, router, pathname]);

  if (pathname?.startsWith("/login") || pathname?.startsWith("/signup")) {
    return <main className="min-h-screen">{children}</main>;
  }

  return (
    <div className="flex min-h-screen">
      <Sidebar role={user?.role} />
      <div className="flex-1 min-w-0 flex flex-col">
        <Topbar />
        <motion.main
          initial={{ opacity: 0, y: 4 }}
          animate={{ opacity: 1, y: 0 }}
          transition={{ duration: 0.35, ease: "easeOut" }}
          className="flex-1 px-4 md:px-8 py-6"
        >
          {children}
        </motion.main>
      </div>
    </div>
  );
}
