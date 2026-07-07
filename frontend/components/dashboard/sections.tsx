"use client";

import * as React from "react";
import { motion } from "framer-motion";
import { BarChart3, History, Lightbulb, Database } from "lucide-react";

export function SectionHeader({
  title,
  description,
  icon: Icon = BarChart3,
  action,
}: {
  title: string;
  description?: string;
  icon?: React.ComponentType<{ className?: string }>;
  action?: React.ReactNode;
}) {
  return (
    <div className="flex items-end justify-between gap-4 mb-4">
      <div className="flex items-center gap-3">
        <div className="h-9 w-9 grid place-items-center rounded-xl bg-gradient-to-br from-accent-0/20 to-accent-2/10 border border-white/10">
          <Icon className="h-4 w-4 text-ink-1" />
        </div>
        <div>
          <h2 className="text-lg font-semibold tracking-tight">{title}</h2>
          {description && <p className="text-sm text-ink-2">{description}</p>}
        </div>
      </div>
      {action}
    </div>
  );
}

export function Card({
  title,
  description,
  right,
  children,
}: {
  title?: string;
  description?: string;
  right?: React.ReactNode;
  children: React.ReactNode;
}) {
  return (
    <motion.section
      initial={{ opacity: 0, y: 6 }}
      animate={{ opacity: 1, y: 0 }}
      transition={{ duration: 0.4 }}
      className="card p-5"
    >
      {(title || right) && (
        <div className="flex items-center justify-between mb-3">
          <div>
            {title && <h3 className="text-sm font-semibold tracking-tight">{title}</h3>}
            {description && <p className="text-xs text-ink-3">{description}</p>}
          </div>
          {right}
        </div>
      )}
      {children}
    </motion.section>
  );
}

export function HistoryList({ items }: { items: { title: string; when: string }[] }) {
  return (
    <ul className="space-y-2">
      {items.map((it, i) => (
        <motion.li
          key={i}
          initial={{ opacity: 0, x: -4 }}
          animate={{ opacity: 1, x: 0 }}
          transition={{ delay: i * 0.04 }}
          className="flex items-center gap-3 rounded-lg border border-white/5 bg-white/[0.03] px-3 py-2 hover:bg-white/[0.06] transition"
        >
          <History className="h-4 w-4 text-ink-3" />
          <p className="text-sm flex-1 truncate">{it.title}</p>
          <p className="text-[11px] text-ink-3">{it.when}</p>
        </motion.li>
      ))}
    </ul>
  );
}

export function InsightsList({ items }: { items: string[] }) {
  return (
    <ul className="space-y-2">
      {items.map((it, i) => (
        <motion.li
          key={i}
          initial={{ opacity: 0, y: 4 }}
          animate={{ opacity: 1, y: 0 }}
          transition={{ delay: i * 0.05 }}
          className="flex items-start gap-3 rounded-lg border border-white/5 bg-white/[0.03] p-3"
        >
          <Lightbulb className="h-4 w-4 mt-0.5 text-amber-300" />
          <p className="text-sm text-ink-1">{it}</p>
        </motion.li>
      ))}
    </ul>
  );
}

export function DatasetPill({
  name,
  kind,
  onClick,
  active,
}: {
  name: string;
  kind: string;
  onClick?: () => void;
  active?: boolean;
}) {
  return (
    <button
      onClick={onClick}
      className={
        "card px-4 py-3 text-left w-full hover:bg-white/[0.07] transition " +
        (active ? "ring-1 ring-accent-0/50" : "")
      }
    >
      <div className="flex items-center justify-between">
        <p className="text-sm font-medium">{name}</p>
        <Database className="h-4 w-4 text-ink-3" />
      </div>
      <p className="text-[11px] text-ink-3 mt-1 capitalize">{kind}</p>
    </button>
  );
}
