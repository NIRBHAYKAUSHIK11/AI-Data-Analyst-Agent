"use client";

import * as React from "react";
import { motion } from "framer-motion";
import { Database, Plus, Trash2 } from "lucide-react";
import { api } from "@/lib/api";
import { toast } from "sonner";

type Dataset = {
  id: string;
  name: string;
  description?: string;
  kind: string;
  is_demo: boolean;
};

export default function DatasetsPage() {
  const [datasets, setDatasets] = React.useState<Dataset[]>([]);
  const [name, setName] = React.useState("");
  const [url, setUrl] = React.useState("");
  const [kind, setKind] = React.useState("postgres");
  const [loading, setLoading] = React.useState(false);

  React.useEffect(() => {
    api.get<Dataset[]>("/api/v1/datasets").then(setDatasets).catch(() => setDatasets([]));
  }, []);

  const connect = async (e: React.FormEvent) => {
    e.preventDefault();
    setLoading(true);
    try {
      await api.post("/api/v1/datasets/connect", { name, kind, connection_url: url });
      toast.success("Dataset connected");
      setName(""); setUrl("");
      const rows = await api.get<Dataset[]>("/api/v1/datasets");
      setDatasets(rows);
    } catch (err: any) {
      toast.error(err?.message || "Could not connect");
    } finally {
      setLoading(false);
    }
  };

  return (
    <div className="space-y-6">
      <div>
        <p className="text-xs uppercase tracking-wider text-ink-3">Data sources</p>
        <h1 className="text-2xl font-semibold tracking-tight">Datasets</h1>
      </div>

      <div className="grid grid-cols-1 md:grid-cols-3 gap-4">
        {datasets.map((d) => (
          <motion.div
            key={d.id}
            initial={{ opacity: 0, y: 6 }}
            animate={{ opacity: 1, y: 0 }}
            className="card p-5"
          >
            <div className="flex items-start justify-between">
              <div className="flex items-center gap-3">
                <div className="h-9 w-9 grid place-items-center rounded-xl bg-white/5 border border-white/10">
                  <Database className="h-4 w-4 text-accent-2" />
                </div>
                <div>
                  <p className="font-medium">{d.name}</p>
                  <p className="text-xs text-ink-3 capitalize">{d.kind}{d.is_demo ? " · demo" : ""}</p>
                </div>
              </div>
              {d.is_demo ? <span className="chip">Built-in</span> : (
                <button
                  className="btn-ghost h-8 px-2 text-xs text-rose-300/90"
                  onClick={async () => {
                    try {
                      await api.del(`/api/v1/datasets/${d.id}`);
                      toast.success("Dataset removed");
                      setDatasets((prev) => prev.filter((x) => x.id !== d.id));
                    } catch (err: any) {
                      toast.error(err?.message || "Could not remove dataset");
                    }
                  }}
                  aria-label={`Delete ${d.name}`}
                >
                  <Trash2 className="h-3.5 w-3.5" />
                </button>
              )}
            </div>
            {d.description && <p className="text-sm text-ink-2 mt-3">{d.description}</p>}
          </motion.div>
        ))}
        {!datasets.length && (
          <div className="card p-8 md:col-span-3 text-center">
            <div className="h-10 w-10 rounded-xl bg-white/5 border border-white/10 grid place-items-center mx-auto">
              <Database className="h-4 w-4 text-ink-3" />
            </div>
            <h3 className="mt-3 text-sm font-semibold">No datasets yet</h3>
            <p className="mt-1 text-xs text-ink-2 max-w-md mx-auto">
              Connect your first database below, or open the AI chat to
              explore the built-in demo dataset.
            </p>
          </div>
        )}
      </div>

      <div className="card p-5">
        <div className="flex items-center gap-3 mb-4">
          <Plus className="h-4 w-4 text-accent-2" />
          <h3 className="text-sm font-semibold">Connect a new dataset</h3>
        </div>
        <form onSubmit={connect} className="grid grid-cols-1 md:grid-cols-4 gap-3">
          <input
            placeholder="Name (e.g. warehouse_prod)"
            value={name}
            onChange={(e) => setName(e.target.value)}
            className="rounded-xl bg-white/5 border border-white/10 px-3 py-2 text-sm"
            required
          />
          <select
            value={kind}
            onChange={(e) => setKind(e.target.value)}
            className="rounded-xl bg-white/5 border border-white/10 px-3 py-2 text-sm"
          >
            <option value="postgres">PostgreSQL</option>
            <option value="mysql">MySQL</option>
            <option value="sqlite">SQLite</option>
            <option value="sqlserver">SQL Server</option>
          </select>
          <input
            placeholder="postgresql+asyncpg://user:pass@host:5432/db"
            value={url}
            onChange={(e) => setUrl(e.target.value)}
            className="rounded-xl bg-white/5 border border-white/10 px-3 py-2 text-sm md:col-span-2"
            required
          />
          <button className="btn-primary md:col-span-4" disabled={loading}>
            {loading ? "Connecting…" : "Connect"}
          </button>
        </form>
      </div>
    </div>
  );
}
