"use client";

import * as React from "react";
import { motion } from "framer-motion";
import { ArrowDownRight, ArrowUpRight, type LucideIcon } from "lucide-react";
import { Counter } from "./counter";
import { cn } from "@/lib/utils";

interface Props {
  title: string;
  value: number;
  format?: (n: number) => string;
  delta?: number;
  icon?: LucideIcon;
  hint?: string;
}

export function KPICard({ title, value, format, delta, icon: Icon, hint }: Props) {
  const positive = (delta ?? 0) >= 0;
  return (
    <motion.div
      initial={{ opacity: 0, y: 8 }}
      animate={{ opacity: 1, y: 0 }}
      transition={{ duration: 0.4, ease: "easeOut" }}
      whileHover={{ y: -2 }}
      className="card p-5 relative overflow-hidden"
    >
      <div className="absolute -top-16 -right-16 h-40 w-40 rounded-full bg-accent-0/10 blur-2xl pointer-events-none" />
      <div className="flex items-center justify-between">
        <p className="text-xs uppercase tracking-wider text-ink-3">{title}</p>
        {Icon && (
          <div className="h-8 w-8 grid place-items-center rounded-lg bg-white/5 border border-white/10 text-ink-1">
            <Icon className="h-4 w-4" />
          </div>
        )}
      </div>
      <div className="mt-3 text-2xl md:text-3xl font-semibold tracking-tight">
        <Counter value={value} format={format} />
      </div>
      <div className="mt-2 flex items-center gap-2 text-xs">
        {typeof delta === "number" && (
          <span
            className={cn(
              "inline-flex items-center gap-1 px-1.5 py-0.5 rounded-md",
              positive ? "bg-emerald-400/10 text-emerald-300" : "bg-rose-400/10 text-rose-300",
            )}
          >
            {positive ? <ArrowUpRight className="h-3 w-3" /> : <ArrowDownRight className="h-3 w-3" />}
            {Math.abs(delta).toFixed(1)}%
          </span>
        )}
        {hint && <span className="text-ink-3">{hint}</span>}
      </div>
    </motion.div>
  );
}
