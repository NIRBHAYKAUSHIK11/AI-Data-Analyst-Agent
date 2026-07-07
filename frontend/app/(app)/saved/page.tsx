"use client";

import * as React from "react";
import { motion } from "framer-motion";
import Link from "next/link";
import { Bookmark, Play, Trash2, Search, Sparkles } from "lucide-react";
import { api } from "@/lib/api";
import { toast } from "sonner";
import { AutoChart } from "@/components/charts/auto-chart";
import type { ChartSpec } from "@/lib/types";

type SavedQuery = {
  id: string;
  name: string;
  question: string;
  sql: string;
  dataset_id?: string | null;
  tags: string[];
  visualization?: ChartSpec | null;
  rows?: unknown[][];
  columns?: string[];
  created_at: string;
};

export default function SavedQueriesPage() {
  const [items, setItems] = React.useState<SavedQuery[]>([]);
  const [loading, setLoading] = React.useState(true);
  const [query, setQuery] = React.useState("");

  const load = React.useCallback(async () => {
    setLoading(true);
    try {
      const rows = await api.get<SavedQuery[]>("/api/v1/saved-queries");
      setItems(rows);
    } catch {
      setItems([]);
    } finally {
      setLoading(false);
    }
  }, []);

  React.useEffect(() => {
    load();
  }, [load]);

  const run = async (q: SavedQuery) => {
    try {
      const datasetId = q.dataset_id || (await defaultDatasetId());
      const res = await api.post<{
        chart: ChartSpec | null;
        columns: string[];
        rows: unknown[][];
      }>("/api/v1/query", {
        question: q.question,
        dataset_id: datasetId,
        stream: false,
      });
      setItems((prev) =>
        prev.map((it) =>
          it.id === q.id
            ? { ...it, visualization: res.chart, columns: res.columns, rows: res.rows }
            : it,
        ),
      );
      toast.success(`Re-ran "${q.name}"`);
    } catch (err: any) {
      toast.error(err?.message || "Could not re-run query");
    }
  };

  const remove = async (q: SavedQuery) => {
    try {
      await api.del(`/api/v1/saved-queries/${q.id}`);
      setItems((prev) => prev.filter((x) => x.id !== q.id));
      toast.success("Saved query removed");
    } catch (err: any) {
      toast.error(err?.message || "Could not delete");
    }
  };

  const filtered = React.useMemo(() => {
    const q = query.trim().toLowerCase();
    if (!q) return items;
    return items.filter(
      (it) =>
        it.name.toLowerCase().includes(q) ||
        it.question.toLowerCase().includes(q) ||
        it.tags.some((t) => t.toLowerCase().includes(q)),
    );
  }, [items, query]);

  return (
    <div className="space-y-6">
      <div className="flex items-end justify-between">
        <div>
          <p className="text-xs uppercase tracking-wider text-ink-3">Library</p>
          <h1 className="text-2xl font-semibold tracking-tight">Saved queries</h1>
        </div>
        <Link href="/chat" className="btn-primary">
          <Bookmark className="h-4 w-4" /> New in chat
        </Link>
      </div>

      <div className="card p-3 flex items-center gap-2">
        <Search className="h-4 w-4 text-ink-3 ml-1" />
        <input
          value={query}
          onChange={(e) => setQuery(e.target.value)}
          placeholder="Search by name, question, or tag…"
          className="flex-1 bg-transparent text-sm focus:outline-none placeholder:text-ink-3"
        />
        <span className="text-[11px] text-ink-3 pr-2">
          {filtered.length} of {items.length}
        </span>
      </div>

      {loading && (
        <div className="card p-6 text-center text-ink-3 text-sm">
          Loading saved queries…
        </div>
      )}

      {!loading && !filtered.length && (
        <div className="card p-10 text-center">
          <motion.div
            initial={{ scale: 0.96, opacity: 0 }}
            animate={{ scale: 1, opacity: 1 }}
            className="h-12 w-12 rounded-2xl bg-gradient-to-br from-accent-0/30 to-accent-2/20 grid place-items-center mx-auto"
          >
            <Bookmark className="h-5 w-5 text-accent-2" />
          </motion.div>
          <h3 className="mt-4 text-lg font-semibold tracking-tight">
            Your library is empty
          </h3>
          <p className="mt-1 text-sm text-ink-2 max-w-md mx-auto">
            Pin useful answers from the AI chat and they'll show up here, ready
            to re-run with one click.
          </p>
          <Link href="/chat" className="btn-primary mt-5 inline-flex">
            <Sparkles className="h-4 w-4" /> Open AI Chat
          </Link>
        </div>
      )}

      <div className="grid grid-cols-1 lg:grid-cols-2 gap-4">
        {filtered.map((q) => (
          <motion.div
            key={q.id}
            initial={{ opacity: 0, y: 6 }}
            animate={{ opacity: 1, y: 0 }}
            className="card p-5 space-y-3"
          >
            <div className="flex items-start justify-between gap-3">
              <div className="min-w-0">
                <p className="font-semibold truncate">{q.name}</p>
                <p className="text-xs text-ink-3 truncate">{q.question}</p>
              </div>
              <div className="flex gap-1 shrink-0">
                <button
                  className="btn-ghost h-8 px-2 text-xs"
                  onClick={() => run(q)}
                  title="Re-run"
                  aria-label={`Re-run ${q.name}`}
                >
                  <Play className="h-3.5 w-3.5" />
                </button>
                <button
                  className="btn-ghost h-8 px-2 text-xs text-rose-300/90"
                  onClick={() => remove(q)}
                  title="Delete"
                  aria-label={`Delete ${q.name}`}
                >
                  <Trash2 className="h-3.5 w-3.5" />
                </button>
              </div>
            </div>

            {q.tags.length > 0 && (
              <div className="flex flex-wrap gap-1.5">
                {q.tags.map((t) => (
                  <span key={t} className="chip">
                    {t}
                  </span>
                ))}
              </div>
            )}

            {q.visualization && q.rows && q.columns ? (
              <AutoChart
                spec={q.visualization}
                columns={q.columns}
                rows={q.rows}
                height={200}
              />
            ) : (
              <pre className="text-[11px] text-ink-2 bg-white/[0.03] border border-white/5 rounded-lg p-2 overflow-x-auto">
                {q.sql}
              </pre>
            )}
          </motion.div>
        ))}
      </div>
    </div>
  );
}

async function defaultDatasetId(): Promise<string> {
  try {
    const rows = await api.get<{ id: string; is_demo: boolean }[]>(
      "/api/v1/datasets",
    );
    const demo = rows.find((d) => d.is_demo);
    return (demo || rows[0])?.id || "";
  } catch {
    return "";
  }
}