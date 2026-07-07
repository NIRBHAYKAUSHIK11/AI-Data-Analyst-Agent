"use client";

import * as React from "react";
import { motion, AnimatePresence } from "framer-motion";
import { X, Keyboard } from "lucide-react";

interface Shortcut {
  keys: string[];
  description: string;
}

const SHORTCUTS: Shortcut[] = [
  { keys: ["⌘/Ctrl", "Enter"], description: "Send chat message" },
  { keys: ["Esc"], description: "Clear draft / close dialog" },
  { keys: ["?"], description: "Toggle this shortcuts dialog" },
  { keys: ["g", "d"], description: "Go to dashboard" },
  { keys: ["g", "c"], description: "Go to AI chat" },
  { keys: ["g", "s"], description: "Go to saved queries" },
  { keys: ["g", "r"], description: "Go to reports" },
  { keys: ["g", "q"], description: "Go to datasets" },
];

function isMac(): boolean {
  if (typeof navigator === "undefined") return false;
  return /Mac|iPhone|iPad/i.test(navigator.platform || navigator.userAgent);
}

export function KeyboardHelp() {
  const [open, setOpen] = React.useState(false);
  const [mac, setMac] = React.useState(false);

  React.useEffect(() => {
    setMac(isMac());
  }, []);

  React.useEffect(() => {
    const onKey = (e: KeyboardEvent) => {
      // Ignore key handling inside text inputs (except Esc).
      const target = e.target as HTMLElement | null;
      const inField =
        target &&
        (target.tagName === "INPUT" ||
          target.tagName === "TEXTAREA" ||
          target.isContentEditable);

      // Press "?" to open the help. Shift+/ is "?" on US keyboards.
      if (e.key === "?" && !inField) {
        e.preventDefault();
        setOpen((v) => !v);
        return;
      }
      if (e.key === "Escape" && open) {
        e.preventDefault();
        setOpen(false);
      }
    };
    window.addEventListener("keydown", onKey);
    return () => window.removeEventListener("keydown", onKey);
  }, [open]);

  const meta = mac ? "⌘" : "Ctrl";

  return (
    <>
      <button
        type="button"
        onClick={() => setOpen(true)}
        className="btn-ghost h-9 w-9 p-0"
        aria-label="Keyboard shortcuts"
        title="Press ? for shortcuts"
      >
        <Keyboard className="h-4 w-4" />
      </button>

      <AnimatePresence>
        {open && (
          <motion.div
            initial={{ opacity: 0 }}
            animate={{ opacity: 1 }}
            exit={{ opacity: 0 }}
            className="fixed inset-0 z-50 grid place-items-center bg-black/60 backdrop-blur-sm"
            onClick={() => setOpen(false)}
            role="dialog"
            aria-modal="true"
            aria-label="Keyboard shortcuts"
          >
            <motion.div
              initial={{ scale: 0.96, opacity: 0 }}
              animate={{ scale: 1, opacity: 1 }}
              exit={{ scale: 0.96, opacity: 0 }}
              transition={{ duration: 0.15 }}
              className="card p-6 w-full max-w-md mx-4"
              onClick={(e) => e.stopPropagation()}
            >
              <div className="flex items-start justify-between mb-4">
                <div>
                  <p className="text-xs uppercase tracking-wider text-ink-3">
                    Tips
                  </p>
                  <h2 className="text-lg font-semibold tracking-tight">
                    Keyboard shortcuts
                  </h2>
                </div>
                <button
                  type="button"
                  className="btn-ghost h-8 w-8 p-0"
                  onClick={() => setOpen(false)}
                  aria-label="Close"
                >
                  <X className="h-4 w-4" />
                </button>
              </div>

              <ul className="space-y-2.5">
                {SHORTCUTS.map((s) => (
                  <li
                    key={s.description}
                    className="flex items-center justify-between gap-3 rounded-lg border border-white/5 bg-white/[0.03] px-3 py-2"
                  >
                    <span className="text-sm text-ink-1">{s.description}</span>
                    <span className="flex items-center gap-1">
                      {s.keys.map((k, i) => (
                        <React.Fragment key={i}>
                          <kbd className="rounded-md border border-white/10 bg-white/[0.06] px-1.5 py-0.5 text-[11px] font-mono text-ink-1">
                            {k === "⌘/Ctrl" ? meta : k}
                          </kbd>
                          {i < s.keys.length - 1 && (
                            <span className="text-[10px] text-ink-3">+</span>
                          )}
                        </React.Fragment>
                      ))}
                    </span>
                  </li>
                ))}
              </ul>

              <p className="mt-4 text-[11px] text-ink-3">
                Press <kbd className="rounded border border-white/10 bg-white/5 px-1 py-0.5 text-[10px] font-mono">?</kbd>{" "}
                anytime to reopen this dialog.
              </p>
            </motion.div>
          </motion.div>
        )}
      </AnimatePresence>
    </>
  );
}