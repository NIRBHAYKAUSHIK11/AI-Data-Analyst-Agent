"use client";

import * as React from "react";
import { motion } from "framer-motion";
import { Send, Sparkles, Wand2, Lightbulb, TrendingUp, Users2, Square, RefreshCcw } from "lucide-react";
import { toast } from "sonner";
import { api } from "@/lib/api";
import { useAuth, useChat } from "@/lib/store";
import { MessageBubble, ChatList, type ChatMessage } from "./message-bubble";
import type { ChartSpec, Recommendation } from "@/lib/types";

interface Dataset {
  id: string;
  name: string;
  description?: string;
  kind: string;
  is_demo: boolean;
}

const SUGGESTIONS = [
  { icon: TrendingUp, text: "Show me top 10 products by revenue this year." },
  { icon: Users2, text: "Identify customers likely to churn in the next 30 days." },
  { icon: Wand2, text: "Why did sales drop in March?" },
  { icon: Lightbulb, text: "Compare revenue across regions for the last 12 months." },
];

const STORAGE_KEY = "analyst.chat.activeDatasetId";

export function ChatInterface({ initialDataset }: { initialDataset?: Dataset }) {
  const { token } = useAuth();
  const { currentConversationId, setConversationId } = useChat();
  const [messages, setMessages] = React.useState<ChatMessage[]>([]);
  const [input, setInput] = React.useState("");
  const [streaming, setStreaming] = React.useState(false);
  const [datasets, setDatasets] = React.useState<Dataset[]>([]);
  const [activeDataset, setActiveDataset] = React.useState<Dataset | null>(initialDataset ?? null);
  const abortRef = React.useRef<AbortController | null>(null);
  const scrollerRef = React.useRef<HTMLDivElement | null>(null);

  // Load datasets and rehydrate the previously selected one if it still exists.
  React.useEffect(() => {
    let mounted = true;
    api
      .get<Dataset[]>("/api/v1/datasets")
      .then((rows) => {
        if (!mounted) return;
        setDatasets(rows);
        if (!activeDataset) {
          // Prefer the last-used dataset the user picked in this browser.
          const savedId =
            typeof window !== "undefined"
              ? window.localStorage.getItem(STORAGE_KEY)
              : null;
          const remembered = savedId ? rows.find((r) => r.id === savedId) : null;
          setActiveDataset(remembered || rows[0] || null);
        }
      })
      .catch(() => {
        if (!mounted) return;
        setDatasets([]);
        toast.error("Couldn't load datasets — check your connection and retry.");
      });
    return () => {
      mounted = false;
    };
    // We only want this to run once on mount; `activeDataset` guards above.
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, []);

  // Persist dataset selection so navigating away and back keeps the choice.
  React.useEffect(() => {
    if (activeDataset && typeof window !== "undefined") {
      window.localStorage.setItem(STORAGE_KEY, activeDataset.id);
    }
  }, [activeDataset]);

  React.useEffect(() => {
    scrollerRef.current?.scrollTo({ top: scrollerRef.current.scrollHeight, behavior: "smooth" });
  }, [messages]);

  if (!token) {
    return (
      <div className="card p-8 text-center">
        <p className="text-ink-1">Sign in to start asking questions of your data.</p>
      </div>
    );
  }

  const send = async (text: string) => {
    if (!text.trim() || !activeDataset || streaming) return;
    setInput("");

    const userMsg: ChatMessage = {
      id: crypto.randomUUID(),
      role: "user",
      content: text,
    };
    const assistantId = crypto.randomUUID();
    const assistantMsg: ChatMessage = {
      id: assistantId,
      role: "assistant",
      content: "",
      status: "Thinking…",
    };
    setMessages((m) => [...m, userMsg, assistantMsg]);
    setStreaming(true);

    const controller = new AbortController();
    abortRef.current = controller;

    try {
      await api.stream(
        "/api/v1/query",
        { question: text, dataset_id: activeDataset.id, conversation_id: currentConversationId },
        (event, data) => {
          setMessages((m) => {
            const next = [...m];
            const idx = next.findIndex((x) => x.id === assistantId);
            if (idx < 0) return m;
            const cur = { ...next[idx] };
            switch (event) {
              case "status":
                cur.status = String(data);
                break;
              case "sql":
                cur.payload = { ...(cur.payload || {}), sql: (data as any).sql };
                break;
              case "rows":
                cur.payload = {
                  ...(cur.payload || {}),
                  columns: (data as any).columns,
                  rows: (data as any).rows,
                };
                cur.status = undefined;
                break;
              case "chart":
                cur.payload = { ...(cur.payload || {}), chart: data as ChartSpec };
                break;
              case "insight":
                cur.content = String(data);
                break;
              case "recommendation":
                cur.payload = { ...(cur.payload || {}), recommendations: data as Recommendation };
                break;
              case "error":
                cur.content = String(data);
                cur.status = undefined;
                break;
              case "done":
                if ((data as any)?.conversation_id) {
                  setConversationId((data as any).conversation_id);
                }
                cur.status = undefined;
                break;
            }
            next[idx] = cur;
            return next;
          });
        },
        controller.signal,
      );
    } catch (err: any) {
      // Toast so the user actually sees the failure (inline content can scroll out).
      const msg = err?.message || "Something went wrong";
      toast.error(msg);
      setMessages((m) =>
        m.map((x) =>
          x.id === assistantId
            ? { ...x, content: `⚠️ ${msg}`, status: undefined }
            : x,
        ),
      );
    } finally {
      setStreaming(false);
      abortRef.current = null;
    }
  };

  return (
    <div className="grid grid-cols-1 lg:grid-cols-[260px_1fr] gap-6">
      <aside className="space-y-3">
        <p className="text-xs uppercase tracking-wider text-ink-3 px-1">Datasets</p>
        {datasets.length === 0 && (
          <div className="card p-3 text-xs text-ink-2">
            <p className="font-medium text-ink-1">No datasets available</p>
            <p className="mt-1 text-ink-3">
              Ask an admin to connect a database, or check the
              <span className="px-1 font-mono">/datasets</span> page.
            </p>
          </div>
        )}
        {datasets.map((d) => (
          <button
            key={d.id}
            onClick={() => setActiveDataset(d)}
            className={
              "card w-full text-left p-3 transition " +
              (activeDataset?.id === d.id ? "ring-1 ring-accent-0/50 bg-white/[0.07]" : "hover:bg-white/[0.06]")
            }
          >
            <p className="text-sm font-medium">{d.name}</p>
            <p className="text-[11px] text-ink-3 line-clamp-2">{d.description || d.kind}</p>
          </button>
        ))}
      </aside>

      <section className="card p-0 flex flex-col h-[80vh]">
        <div ref={scrollerRef} className="flex-1 overflow-y-auto p-6">
          {messages.length === 0 ? (
            <EmptyState onPick={send} />
          ) : (
            <ChatList>
              {messages.map((m, i) => {
                // Find the most recent user message preceding this assistant message
                // so the SQL block can save the question text alongside the query.
                const prior = m.role === "assistant"
                  ? [...messages.slice(0, i)].reverse().find((x) => x.role === "user")?.content ?? ""
                  : "";
                return (
                  <MessageBubble
                    key={m.id}
                    message={m}
                    datasetId={activeDataset?.id ?? null}
                    priorQuestion={prior}
                  />
                );
              })}
            </ChatList>
          )}
        </div>

        {(() => {
          // Surface a regenerate affordance when the last assistant message
          // has a question behind it — clicking re-runs that question.
          const lastAssistantIdx = (() => {
            for (let i = messages.length - 1; i >= 0; i--) {
              if (messages[i].role === "assistant") return i;
            }
            return -1;
          })();
          const priorQuestionForLast =
            lastAssistantIdx > 0
              ? [...messages.slice(0, lastAssistantIdx)]
                  .reverse()
                  .find((x) => x.role === "user")?.content
              : undefined;
          return priorQuestionForLast ? (
            <div className="border-t border-white/5 px-4 py-2 flex items-center gap-2 text-xs text-ink-2">
              <button
                type="button"
                disabled={streaming}
                onClick={() => send(priorQuestionForLast)}
                className="inline-flex items-center gap-1.5 rounded-md border border-white/10 bg-white/5 px-2 py-1 text-ink-1 hover:bg-white/10 disabled:opacity-50"
              >
                <RefreshCcw className="h-3 w-3" />
                Regenerate last answer
              </button>
              <span className="truncate text-ink-3">↻ "{priorQuestionForLast}"</span>
            </div>
          ) : null;
        })()}

        <form
          onSubmit={(e) => {
            e.preventDefault();
            send(input);
          }}
          className="border-t border-white/5 p-3 flex items-center gap-2"
        >
          <div className="flex-1 relative">
            <Sparkles className="absolute left-3 top-1/2 -translate-y-1/2 h-4 w-4 text-ink-3" />
            <input
              value={input}
              onChange={(e) => setInput(e.target.value)}
              onKeyDown={(e) => {
                // Cmd/Ctrl + Enter to send without losing focus on multiline prompts
                if (e.key === "Enter" && (e.metaKey || e.ctrlKey)) {
                  e.preventDefault();
                  send(input);
                }
                // Esc clears the draft
                if (e.key === "Escape") {
                  setInput("");
                }
              }}
              placeholder={
                activeDataset
                  ? `Ask ${activeDataset.name} anything…`
                  : "Pick a dataset to start…"
              }
              disabled={!activeDataset}
              className="w-full rounded-xl bg-white/5 border border-white/10 pl-9 pr-3 py-2.5 text-sm placeholder:text-ink-3 focus:outline-none focus:ring-2 focus:ring-accent-0/40"
            />
          </div>
          <button type="submit" className="btn-primary" disabled={!input.trim() || streaming}>
            <Send className="h-4 w-4" />
            <span className="hidden sm:inline">Ask</span>
          </button>
          {streaming && (
            <button
              type="button"
              onClick={() => abortRef.current?.abort()}
              className="inline-flex items-center gap-1 rounded-xl border border-white/10 bg-white/5 px-3 py-2 text-sm text-ink-1 hover:bg-white/10"
              aria-label="Stop"
            >
              <Square className="h-3.5 w-3.5" />
              <span className="hidden sm:inline">Stop</span>
            </button>
          )}
        </form>
      </section>
    </div>
  );
}

function EmptyState({ onPick }: { onPick: (q: string) => void }) {
  return (
    <div className="h-full grid place-items-center">
      <div className="text-center max-w-xl">
        <motion.div
          initial={{ scale: 0.95, opacity: 0 }}
          animate={{ scale: 1, opacity: 1 }}
          className="h-12 w-12 rounded-2xl bg-gradient-to-br from-accent-0 to-accent-2 grid place-items-center mx-auto shadow-glow"
        >
          <Sparkles className="h-5 w-5 text-white" />
        </motion.div>
        <h2 className="mt-4 text-xl font-semibold tracking-tight">Ask your data anything</h2>
        <p className="text-sm text-ink-2 mt-1">
          Type a question in plain English. I'll generate SQL, run it, and show you a chart plus insights.
        </p>
        <div className="mt-6 grid sm:grid-cols-2 gap-2">
          {SUGGESTIONS.map((s, i) => {
            const Icon = s.icon;
            return (
              <button
                key={i}
                onClick={() => onPick(s.text)}
                className="card p-3 text-left hover:bg-white/[0.07] transition flex items-center gap-3"
              >
                <Icon className="h-4 w-4 text-accent-2" />
                <p className="text-sm">{s.text}</p>
              </button>
            );
          })}
        </div>
      </div>
    </div>
  );
}
