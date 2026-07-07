"use client";

import * as React from "react";
import { useRouter } from "next/navigation";

const NAV: { key: string; href: string }[] = [
  { key: "d", href: "/dashboard" },
  { key: "c", href: "/chat" },
  { key: "s", href: "/saved" },
  { key: "r", href: "/reports" },
  { key: "q", href: "/datasets" },
  { key: "a", href: "/admin" },
  { key: "x", href: "/settings" },
];

/**
 * Wires up "g + <key>" navigation shortcuts globally.
 * - Press `g`, then within 1.2s press a letter, to navigate.
 * - Ignored while the user is typing in form fields.
 */
export function useNavShortcuts() {
  const router = useRouter();

  React.useEffect(() => {
    let primedUntil = 0;
    const onKey = (e: KeyboardEvent) => {
      const target = e.target as HTMLElement | null;
      const inField =
        target &&
        (target.tagName === "INPUT" ||
          target.tagName === "TEXTAREA" ||
          target.isContentEditable);
      if (inField) return;

      // First stroke: "g" primes the navigator.
      if (e.key === "g" && !e.metaKey && !e.ctrlKey && !e.altKey) {
        primedUntil = Date.now() + 1200;
        return;
      }

      if (primedUntil > Date.now()) {
        const match = NAV.find((n) => n.key === e.key.toLowerCase());
        if (match) {
          e.preventDefault();
          router.push(match.href);
        }
        primedUntil = 0;
      }
    };
    window.addEventListener("keydown", onKey);
    return () => window.removeEventListener("keydown", onKey);
  }, [router]);
}