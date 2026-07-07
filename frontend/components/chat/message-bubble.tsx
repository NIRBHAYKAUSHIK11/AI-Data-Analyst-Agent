"use client";

import * as React from "react";
import { motion, AnimatePresence } from "framer-motion";
import { Bookmark, Check, Copy, Loader2, Sparkles, User as UserIcon } from "lucide-react";
import ReactMarkdown from "react-markdown";
import remarkGfm from "remark-gfm";
import { toast } from "sonner";

import { AutoChart } from "@/components/charts/auto-chart";
import { api } from "@/lib/api";
import type { ChartSpec, Recommendation } from "@/lib/types";

export type ChatMessage = {
  id: string;
  role: "user" | "assistant" | "system";
  content: string;
  status?: string;
  payload?: {
    sql?: string;
    chart?: ChartSpec;
    columns?: string[];
    rows?: unknown[][];
    recommendations?: Recommendation;
  };
};

export function MessageBubble({
  message,
  datasetId = null,
  priorQuestion = "",
}: {
  message: ChatMessage;
  datasetId?: string | null;
  priorQuestion?: string;
}) {
  const isUser = message.role === "user";
  return (
    <motion.div
      initial={{ opacity: 0, y: 8 }}
      animate={{ opacity: 1, y: 0 }}
      transition={{ duration: 0.3 }}
      className={"flex gap-3 " + (isUser ? "justify-end" : "justify-start")}
    >
      {!isUser && (
        <div className="h-8 w-8 shrink-0 rounded-xl grid place-items-center bg-gradient-to-br from-accent-0 to-accent-2 text-white">
          <Sparkles className="h-4 w-4" />
        </div>
      )}
      <div
        className={
          "max-w-2xl rounded-2xl px-4 py-3 " +
          (isUser
            ? "bg-gradient-to-br from-accent-0 to-accent-1 text-white shadow-glow"
            : "bg-white/[0.04] border border-white/10 text-ink-0")
        }
      >
        {message.status && !message.content && (
          <div className="flex items-center gap-2 text-sm text-ink-2">
            <Loader2 className="h-3.5 w-3.5 animate-spin" />
            {message.status}
          </div>
        )}
        {message.content && (
          <div className="prose prose-invert prose-sm max-w-none prose-p:my-1 prose-pre:my-0">
            <ReactMarkdown remarkPlugins={[remarkGfm]}>{message.content}</ReactMarkdown>
          </div>
        )}
        {message.payload?.sql && (
          <SqlBlock
            sql={message.payload.sql}
            question={priorQuestion}
            datasetId={datasetId}
            visualization={message.payload.chart}
          />
        )}
        {message.payload?.chart && message.payload.columns && message.payload.rows && (
          <div className="mt-3 rounded-xl border border-white/10 bg-bg-0/50 p-3">
            <p className="text-xs text-ink-3 mb-2">{message.payload.chart.title}</p>
            <AutoChart
              spec={message.payload.chart}
              columns={message.payload.columns}
              rows={message.payload.rows}
              height={300}
            />
          </div>
        )}
        {message.payload?.recommendations && (
          <RecommendationsBlock data={message.payload.recommendations} />
        )}
      </div>
      {isUser && (
        <div className="h-8 w-8 shrink-0 rounded-xl grid place-items-center bg-white/10 text-ink-1">
          <UserIcon className="h-4 w-4" />
        </div>
      )}
    </motion.div>
  );
}

function SqlBlock({
  sql,
  question,
  datasetId,
  visualization,
}: {
  sql: string;
  question: string;
  datasetId: string | null;
  visualization?: unknown;
}) {
  const [copied, setCopied] = React.useState(false);
  const [saving, setSaving] = React.useState(false);
  const [open, setOpen] = React.useState(false);
  const [name, setName] = React.useState("");

  const onCopy = async () => {
    try {
      await navigator.clipboard.writeText(sql);
      setCopied(true);
      window.setTimeout(() => setCopied(false), 1500);
    } catch {
      toast.error("Could not copy to clipboard");
    }
  };

  const onSave = async () => {
    if (!name.trim()) {
      toast.error("Give the query a name first");
      return;
    }
    setSaving(true);
    try {
      await api.post("/api/v1/saved-queries", {
        name: name.trim(),
        question: question || "",
        sql,
        dataset_id: datasetId,
        visualization: visualization ?? null,
      });
      toast.success("Saved to library");
      setOpen(false);
      setName("");
    } catch (err: unknown) {
      const msg = err instanceof Error ? err.message : "Could not save query";
      toast.error(msg);
    } finally {
      setSaving(false);
    }
  };

  return (
    <details className="mt-3 group" onToggle={(e) => {
      // Auto-close the inline save form when collapsing
      if (!(e.currentTarget as HTMLDetailsElement).open) setOpen(false);
    }}>
      <summary className="cursor-pointer text-xs text-ink-2 select-none flex items-center gap-2">
        <span>Generated SQL</span>
        <button
          type="button"
          onClick={(e) => {
            e.preventDefault();
            onCopy();
          }}
          className="ml-2 inline-flex items-center gap-1 rounded-md border border-white/10 bg-white/5 px-1.5 py-0.5 text-[10px] uppercase tracking-wider text-ink-2 hover:bg-white/10"
          aria-label="Copy SQL"
        >
          {copied ? <Check className="h-3 w-3" /> : <Copy className="h-3 w-3" />}
          {copied ? "Copied" : "Copy"}
        </button>
        <button
          type="button"
          onClick={(e) => {
            e.preventDefault();
            setOpen((v) => !v);
          }}
          className="inline-flex items-center gap-1 rounded-md border border-white/10 bg-white/5 px-1.5 py-0.5 text-[10px] uppercase tracking-wider text-ink-2 hover:bg-white/10"
          aria-label="Save to library"
        >
          <Bookmark className="h-3 w-3" />
          Save
        </button>
      </summary>
      <pre className="mt-2 text-[12px] leading-relaxed bg-bg-0/60 border border-white/5 rounded-lg p-3 overflow-auto font-mono">
        {sql}
      </pre>
      {open && (
        <div className="mt-2 flex items-center gap-2">
          <input
            value={name}
            onChange={(e) => setName(e.target.value)}
            placeholder="Name this query (e.g. Top 10 customers)"
            className="flex-1 rounded-md border border-white/10 bg-white/5 px-2 py-1 text-xs text-ink-0 placeholder:text-ink-3 outline-none focus:border-accent-2"
            onKeyDown={(e) => {
              if (e.key === "Enter") onSave();
              if (e.key === "Escape") setOpen(false);
            }}
            autoFocus
          />
          <button
            type="button"
            onClick={onSave}
            disabled={saving}
            className="inline-flex items-center gap-1 rounded-md border border-accent-2/40 bg-accent-2/15 px-2 py-1 text-xs text-accent-1 hover:bg-accent-2/25 disabled:opacity-60"
          >
            {saving ? <Loader2 className="h-3 w-3 animate-spin" /> : <Bookmark className="h-3 w-3" />}
            Save
          </button>
        </div>
      )}
    </details>
  );
}

function RecommendationsBlock({ data }: { data: Recommendation }) {
  return (
    <div className="mt-3 grid gap-2">
      {data.summary && (
        <p className="text-sm text-ink-1 leading-relaxed">{data.summary}</p>
      )}
      {data.actions?.length ? (
        <div>
          <p className="text-[11px] uppercase tracking-wider text-ink-3 mb-1">Recommended actions</p>
          <ul className="space-y-1.5">
            {data.actions.map((a, i) => (
              <li key={i} className="flex items-start gap-2 text-sm">
                <span className="h-1.5 w-1.5 mt-2 rounded-full bg-accent-2" />
                <span>{a}</span>
              </li>
            ))}
          </ul>
        </div>
      ) : null}
      {data.opportunities?.length ? (
        <div>
          <p className="text-[11px] uppercase tracking-wider text-ink-3 mb-1">Opportunities</p>
          <ul className="space-y-1.5">
            {data.opportunities.map((o, i) => (
              <li key={i} className="flex items-start gap-2 text-sm text-emerald-300/90">
                <span className="h-1.5 w-1.5 mt-2 rounded-full bg-emerald-400" />
                <span>{o}</span>
              </li>
            ))}
          </ul>
        </div>
      ) : null}
      {data.risks?.length ? (
        <div>
          <p className="text-[11px] uppercase tracking-wider text-ink-3 mb-1">Risks</p>
          <ul className="space-y-1.5">
            {data.risks.map((r, i) => (
              <li key={i} className="flex items-start gap-2 text-sm text-rose-300/90">
                <span className="h-1.5 w-1.5 mt-2 rounded-full bg-rose-400" />
                <span>{r}</span>
              </li>
            ))}
          </ul>
        </div>
      ) : null}
    </div>
  );
}

export function ChatList({ children }: { children: React.ReactNode }) {
  return (
    <div className="space-y-6 pb-32">
      <AnimatePresence initial={false}>{children}</AnimatePresence>
    </div>
  );
}
