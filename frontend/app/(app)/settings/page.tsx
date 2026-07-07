"use client";

import * as React from "react";
import { motion } from "framer-motion";
import { Settings2, KeyRound, Plus, Trash2, Copy, Check } from "lucide-react";
import { api } from "@/lib/api";
import { toast } from "sonner";
import { useAuth } from "@/lib/store";

type ApiKey = {
  id: string;
  name: string;
  prefix: string;
  created_at: string;
  last_used_at?: string | null;
  revoked: boolean;
};

type Profile = {
  id: string;
  email: string;
  full_name?: string | null;
  role: string;
};

export default function SettingsPage() {
  const { user } = useAuth();
  const [profile, setProfile] = React.useState<Profile | null>(null);
  const [keys, setKeys] = React.useState<ApiKey[]>([]);
  const [name, setName] = React.useState("");
  const [creating, setCreating] = React.useState(false);
  const [revealed, setRevealed] = React.useState<{
    id: string;
    secret: string;
  } | null>(null);
  const [copied, setCopied] = React.useState(false);

  React.useEffect(() => {
    (async () => {
      try {
        const me = await api.get<Profile>("/api/v1/auth/me");
        setProfile(me);
      } catch {
        setProfile((user as Profile | null) ?? null);
      }
      try {
        const list = await api.get<ApiKey[]>("/api/v1/api-keys");
        setKeys(list);
      } catch {
        setKeys([]);
      }
    })();
  }, [user]);  const create = async (e: React.FormEvent) => {
    e.preventDefault();
    if (!name.trim()) return;
    setCreating(true);
    try {
      const out = await api.post<{
        id: string;
        name: string;
        prefix: string;
        secret: string;
      }>("/api/v1/api-keys", { name: name.trim() });
      setRevealed({ id: out.id, secret: out.secret });
      setName("");
      const list = await api.get<ApiKey[]>("/api/v1/api-keys");
      setKeys(list);
      toast.success(`Key "${out.name}" created`);
    } catch (err: any) {
      toast.error(err?.message || "Could not create API key");
    } finally {
      setCreating(false);
    }
  };

  const revoke = async (k: ApiKey) => {
    try {
      await api.del(`/api/v1/api-keys/${k.id}`);
      setKeys((prev) =>
        prev.map((x) => (x.id === k.id ? { ...x, revoked: true } : x)),
      );
      toast.success(`Revoked ${k.name}`);
    } catch (err: any) {
      toast.error(err?.message || "Could not revoke key");
    }
  };

  const copy = async (secret: string) => {
    try {
      await navigator.clipboard.writeText(secret);
      setCopied(true);
      setTimeout(() => setCopied(false), 1800);
    } catch {
      toast.error("Copy failed");
    }
  };

  return (
    <div className="space-y-6">
      <div>
        <p className="text-xs uppercase tracking-wider text-ink-3">Workspace</p>
        <h1 className="text-2xl font-semibold tracking-tight">Settings</h1>
      </div>

      <motion.section
        initial={{ opacity: 0, y: 6 }}
        animate={{ opacity: 1, y: 0 }}
        className="card p-5"
      >
        <div className="flex items-center gap-3 mb-4">
          <div className="h-9 w-9 grid place-items-center rounded-xl bg-gradient-to-br from-accent-0/20 to-accent-2/10 border border-white/10">
            <Settings2 className="h-4 w-4" />
          </div>
          <div>
            <h2 className="font-semibold">Profile</h2>
            <p className="text-xs text-ink-3">Your account details</p>
          </div>
        </div>
        {profile ? (
          <dl className="grid grid-cols-1 sm:grid-cols-2 gap-4 text-sm">
            <div>
              <dt className="text-xs text-ink-3">Name</dt>
              <dd>{profile.full_name || "—"}</dd>
            </div>
            <div>
              <dt className="text-xs text-ink-3">Email</dt>
              <dd>{profile.email}</dd>
            </div>
            <div>
              <dt className="text-xs text-ink-3">Role</dt>
              <dd className="capitalize">{profile.role}</dd>
            </div>
            <div>
              <dt className="text-xs text-ink-3">Workspace</dt>
              <dd>Default</dd>
            </div>
          </dl>
        ) : (
          <p className="text-ink-3 text-sm">Loading profile…</p>
        )}
      </motion.section>

      <motion.section
        initial={{ opacity: 0, y: 6 }}
        animate={{ opacity: 1, y: 0 }}
        className="card p-5"
      >
        <div className="flex items-center gap-3 mb-4">
          <div className="h-9 w-9 grid place-items-center rounded-xl bg-gradient-to-br from-accent-0/20 to-accent-2/10 border border-white/10">
            <KeyRound className="h-4 w-4" />
          </div>
          <div>
            <h2 className="font-semibold">API keys</h2>
            <p className="text-xs text-ink-3">
              Authenticate CLI, scripts, and integrations.
            </p>
          </div>
        </div>

        <form
          onSubmit={create}
          className="grid grid-cols-1 md:grid-cols-3 gap-3 mb-4"
        >
          <input
            value={name}
            onChange={(e) => setName(e.target.value)}
            placeholder="Key name (e.g. dbt nightly)"
            className="rounded-xl bg-white/5 border border-white/10 px-3 py-2 text-sm md:col-span-2"
          />
          <button className="btn-primary" disabled={creating}>
            <Plus className="h-4 w-4" />
            {creating ? "Creating…" : "Create key"}
          </button>
        </form>

        {revealed && (
          <div className="mb-4 rounded-xl border border-amber-300/30 bg-amber-300/[0.06] p-3">
            <p className="text-xs text-amber-200 mb-1">
              Save this secret now — you will not see it again.
            </p>
            <div className="flex items-center gap-2">
              <code className="flex-1 font-mono text-xs bg-black/30 rounded px-2 py-1 truncate">
                {revealed.secret}
              </code>
              <button
                className="btn-ghost h-8 px-2 text-xs"
                onClick={() => copy(revealed.secret)}
                aria-label="Copy secret"
              >
                {copied ? <Check className="h-3.5 w-3.5" /> : <Copy className="h-3.5 w-3.5" />}
              </button>
              <button
                className="btn-ghost h-8 px-2 text-xs"
                onClick={() => setRevealed(null)}
              >
                Dismiss
              </button>
            </div>
          </div>
        )}

        <ul className="space-y-2">
          {keys.length === 0 && (
            <li className="rounded-lg border border-dashed border-white/10 px-3 py-4 text-center">
              <p className="text-sm text-ink-2">No API keys yet.</p>
              <p className="text-[11px] text-ink-3 mt-1">
                Create one above to authenticate scripts and integrations.
              </p>
            </li>
          )}
          {keys.map((k) => (
            <li
              key={k.id}
              className="flex items-center gap-3 rounded-lg border border-white/5 bg-white/[0.03] px-3 py-2"
            >
              <div className="min-w-0 flex-1">
                <p className="text-sm font-medium truncate">{k.name}</p>
                <p className="text-[11px] text-ink-3 font-mono">
                  {k.prefix}… · created {new Date(k.created_at).toLocaleDateString()}
                  {k.last_used_at
                    ? ` · last used ${new Date(k.last_used_at).toLocaleDateString()}`
                    : " · never used"}
                </p>
              </div>
              <span
                className={
                  "chip " + (k.revoked ? "text-rose-300/90" : "text-emerald-300/90")
                }
              >
                {k.revoked ? "Revoked" : "Active"}
              </span>
              {!k.revoked && (
                <button
                  className="btn-ghost h-8 px-2 text-xs text-rose-300/90"
                  onClick={() => revoke(k)}
                  aria-label={`Revoke ${k.name}`}
                >
                  <Trash2 className="h-3.5 w-3.5" />
                </button>
              )}
            </li>
          ))}
        </ul>
      </motion.section>
    </div>
  );
}