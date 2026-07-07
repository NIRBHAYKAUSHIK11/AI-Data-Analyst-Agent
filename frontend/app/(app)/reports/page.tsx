"use client";

import * as React from "react";
import { motion } from "framer-motion";
import { Bookmark, Trash2, Sparkles } from "lucide-react";
import { api } from "@/lib/api";
import { toast } from "sonner";
import Link from "next/link";

type Report = { id: string; title: string; summary?: string; content: any; is_public: boolean };

export default function ReportsPage() {
  const [reports, setReports] = React.useState<Report[]>([]);
  const [title, setTitle] = React.useState("");
  const [summary, setSummary] = React.useState("");

  React.useEffect(() => {
    api.get<Report[]>("/api/v1/reports").then(setReports).catch(() => setReports([]));
  }, []);

  const save = async (e: React.FormEvent) => {
    e.preventDefault();
    try {
      await api.post("/api/v1/reports", {
        title,
        summary,
        content: { kpis: [], notes: summary, charts: [] },
        is_public: false,
      });
      toast.success("Report saved");
      setTitle(""); setSummary("");
      const rows = await api.get<Report[]>("/api/v1/reports");
      setReports(rows);
    } catch (err: any) {
      toast.error(err?.message || "Could not save report");
    }
  };

  return (
    <div className="space-y-6">
      <div>
        <p className="text-xs uppercase tracking-wider text-ink-3">Library</p>
        <h1 className="text-2xl font-semibold tracking-tight">Saved reports</h1>
      </div>

      <div className="card p-5">
        <form onSubmit={save} className="grid grid-cols-1 md:grid-cols-3 gap-3">
          <input
            value={title}
            onChange={(e) => setTitle(e.target.value)}
            placeholder="Report title"
            className="rounded-xl bg-white/5 border border-white/10 px-3 py-2 text-sm"
            required
          />
          <input
            value={summary}
            onChange={(e) => setSummary(e.target.value)}
            placeholder="Short summary"
            className="rounded-xl bg-white/5 border border-white/10 px-3 py-2 text-sm md:col-span-2"
          />
          <button className="btn-primary md:col-span-3">Save report</button>
        </form>
      </div>

      <div className="grid grid-cols-1 md:grid-cols-3 gap-4">
        {reports.map((r) => (
          <motion.div
            key={r.id}
            initial={{ opacity: 0, y: 6 }}
            animate={{ opacity: 1, y: 0 }}
            className="card p-5"
          >
            <div className="flex items-start justify-between">
              <div className="flex items-center gap-3">
                <div className="h-9 w-9 grid place-items-center rounded-xl bg-white/5 border border-white/10">
                  <Bookmark className="h-4 w-4 text-accent-2" />
                </div>
                <div>
                  <p className="font-medium">{r.title}</p>
                  <p className="text-xs text-ink-3">{r.is_public ? "Public" : "Private"}</p>
                </div>
              </div>
              <button
                className="btn-ghost h-8 px-2 text-xs text-rose-300/90"
                onClick={async () => {
                  try {
                    await api.del(`/api/v1/reports/${r.id}`);
                    toast.success("Report removed");
                    setReports((prev) => prev.filter((x) => x.id !== r.id));
                  } catch (err: any) {
                    toast.error(err?.message || "Could not remove report");
                  }
                }}
                aria-label={`Delete ${r.title}`}
              >
                <Trash2 className="h-3.5 w-3.5" />
              </button>
            </div>
            {r.summary && <p className="text-sm text-ink-2 mt-3">{r.summary}</p>}
          </motion.div>
        ))}
        {!reports.length && (
          <div className="card p-8 md:col-span-3 text-center">
            <div className="h-10 w-10 rounded-xl bg-white/5 border border-white/10 grid place-items-center mx-auto">
              <Bookmark className="h-4 w-4 text-ink-3" />
            </div>
            <h3 className="mt-3 text-sm font-semibold">No reports yet</h3>
            <p className="mt-1 text-xs text-ink-2 max-w-md mx-auto">
              Save an analysis from the AI chat to share with your team.
            </p>
            <Link href="/chat" className="btn-ghost h-9 mt-4 inline-flex">
              <Sparkles className="h-4 w-4" /> Open AI chat
            </Link>
          </div>
        )}
      </div>
    </div>
  );
}
