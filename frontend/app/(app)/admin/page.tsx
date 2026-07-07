"use client";

import * as React from "react";
import Link from "next/link";
import { motion } from "framer-motion";
import { ShieldCheck, Users2, ScrollText, Database } from "lucide-react";
import { api } from "@/lib/api";
import { toast } from "sonner";
import { useAuth } from "@/lib/store";

type UserRow = {
  id: string;
  email: string;
  full_name?: string | null;
  role: string;
  is_active: boolean;
  created_at: string;
};

type AuditRow = {
  id: number;
  user_id: string | null;
  action: string;
  target: string | null;
  ip: string | null;
  created_at: string;
};

type DatasetRow = {
  id: string;
  name: string;
  kind: string;
  is_demo: boolean;
};

export default function AdminPage() {
  const { user } = useAuth();
  const [users, setUsers] = React.useState<UserRow[]>([]);
  const [audit, setAudit] = React.useState<AuditRow[]>([]);
  const [datasets, setDatasets] = React.useState<DatasetRow[]>([]);
  const [tab, setTab] = React.useState<"users" | "audit" | "datasets">("users");
  const [loading, setLoading] = React.useState(true);

  React.useEffect(() => {
    if (!user) return;
    if (user.role !== "admin") {
      toast.error("Admins only");
      return;
    }
    (async () => {
      setLoading(true);
      try {
        const [u, a, d] = await Promise.all([
          api.get<UserRow[]>("/api/v1/admin/users"),
          api.get<AuditRow[]>("/api/v1/admin/audit"),
          api.get<DatasetRow[]>("/api/v1/admin/datasets"),
        ]);
        setUsers(u);
        setAudit(a);
        setDatasets(d);
      } catch (err: any) {
        toast.error(err?.message || "Failed to load admin data");
      } finally {
        setLoading(false);
      }
    })();
  }, [user]);

  const updateUser = async (
    id: string,
    payload: { role?: string; is_active?: boolean; full_name?: string },
  ) => {
    try {
      const out = await api.patch<UserRow>(`/api/v1/admin/users/${id}`, payload);
      setUsers((prev) => prev.map((u) => (u.id === id ? out : u)));
      toast.success("User updated");
    } catch (err: any) {
      toast.error(err?.message || "Update failed");
    }
  };

  const deleteUser = async (u: UserRow) => {
    if (!confirm(`Delete ${u.email}?`)) return;
    try {
      await api.del(`/api/v1/admin/users/${u.id}`);
      setUsers((prev) => prev.filter((x) => x.id !== u.id));
      toast.success("User deleted");
    } catch (err: any) {
      toast.error(err?.message || "Delete failed");
    }
  };

  if (user && user.role !== "admin") {
    return (
      <div className="card p-8 text-center text-ink-3">
        <ShieldCheck className="h-6 w-6 mx-auto mb-2" />
        <p>You need admin privileges to view this page.</p>
        <Link href="/dashboard" className="btn-ghost mt-4 inline-block">
          Back to dashboard
        </Link>
      </div>
    );
  }

  return (
    <div className="space-y-6">
      <div className="flex items-end justify-between">
        <div>
          <p className="text-xs uppercase tracking-wider text-ink-3">Admin</p>
          <h1 className="text-2xl font-semibold tracking-tight">Workspace console</h1>
        </div>
        <Link href="/dashboard" className="btn-ghost">
          Back to dashboard
        </Link>
      </div>

      <div className="flex gap-2">
        <TabButton
          active={tab === "users"}
          onClick={() => setTab("users")}
          icon={Users2}
          label="Users"
          count={users.length}
        />
        <TabButton
          active={tab === "audit"}
          onClick={() => setTab("audit")}
          icon={ScrollText}
          label="Audit log"
          count={audit.length}
        />
        <TabButton
          active={tab === "datasets"}
          onClick={() => setTab("datasets")}
          icon={Database}
          label="Datasets"
          count={datasets.length}
        />
      </div>

      {loading && (
        <div className="card p-6 text-center text-ink-3 text-sm">
          Loading…
        </div>
      )}

      {!loading && tab === "users" && (
        <motion.section
          initial={{ opacity: 0, y: 6 }}
          animate={{ opacity: 1, y: 0 }}
          className="card p-0 overflow-hidden"
        >
          <table className="w-full text-sm">
            <thead className="bg-white/[0.03] text-left text-ink-3">
              <tr>
                <th className="px-4 py-2 font-normal">User</th>
                <th className="px-4 py-2 font-normal">Role</th>
                <th className="px-4 py-2 font-normal">Status</th>
                <th className="px-4 py-2 font-normal">Created</th>
                <th className="px-4 py-2"></th>
              </tr>
            </thead>
            <tbody>
              {users.map((u) => (
                <tr key={u.id} className="border-t border-white/5">
                  <td className="px-4 py-3">
                    <p className="font-medium">{u.email}</p>
                    <p className="text-[11px] text-ink-3">
                      {u.full_name || "—"}
                    </p>
                  </td>
                  <td className="px-4 py-3">
                    <select
                      value={u.role}
                      onChange={(e) =>
                        updateUser(u.id, { role: e.target.value })
                      }
                      className="bg-white/5 border border-white/10 rounded px-2 py-1 text-xs capitalize"
                    >
                      <option value="viewer">viewer</option>
                      <option value="analyst">analyst</option>
                      <option value="admin">admin</option>
                    </select>
                  </td>
                  <td className="px-4 py-3">
                    <button
                      onClick={() =>
                        updateUser(u.id, { is_active: !u.is_active })
                      }
                      className={
                        "chip " +
                        (u.is_active
                          ? "text-emerald-300/90"
                          : "text-rose-300/90")
                      }
                    >
                      {u.is_active ? "Active" : "Disabled"}
                    </button>
                  </td>
                  <td className="px-4 py-3 text-xs text-ink-3">
                    {new Date(u.created_at).toLocaleDateString()}
                  </td>
                  <td className="px-4 py-3 text-right">
                    <button
                      onClick={() => deleteUser(u)}
                      className="btn-ghost h-8 px-2 text-xs text-rose-300/90"
                      aria-label={`Delete ${u.email}`}
                    >
                      Delete
                    </button>
                  </td>
                </tr>
              ))}
              {!users.length && (
                <tr>
                  <td
                    colSpan={5}
                    className="px-4 py-8 text-center text-ink-3"
                  >
                    No users yet.
                  </td>
                </tr>
              )}
            </tbody>
          </table>
        </motion.section>
      )}

      {!loading && tab === "audit" && (
        <motion.section
          initial={{ opacity: 0, y: 6 }}
          animate={{ opacity: 1, y: 0 }}
          className="card p-0 overflow-hidden"
        >
          <table className="w-full text-sm">
            <thead className="bg-white/[0.03] text-left text-ink-3">
              <tr>
                <th className="px-4 py-2 font-normal">When</th>
                <th className="px-4 py-2 font-normal">Action</th>
                <th className="px-4 py-2 font-normal">Target</th>
                <th className="px-4 py-2 font-normal">IP</th>
                <th className="px-4 py-2 font-normal">User</th>
              </tr>
            </thead>
            <tbody>
              {audit.map((row) => (
                <tr key={row.id} className="border-t border-white/5">
                  <td className="px-4 py-2 text-xs text-ink-3">
                    {new Date(row.created_at).toLocaleString()}
                  </td>
                  <td className="px-4 py-2 font-mono text-xs">{row.action}</td>
                  <td className="px-4 py-2 text-xs">{row.target || "—"}</td>
                  <td className="px-4 py-2 text-xs text-ink-3">{row.ip || "—"}</td>
                  <td className="px-4 py-2 text-xs text-ink-3 truncate max-w-[180px]">
                    {row.user_id || "—"}
                  </td>
                </tr>
              ))}
              {!audit.length && (
                <tr>
                  <td
                    colSpan={5}
                    className="px-4 py-8 text-center text-ink-3"
                  >
                    No audit events yet.
                  </td>
                </tr>
              )}
            </tbody>
          </table>
        </motion.section>
      )}

      {!loading && tab === "datasets" && (
        <motion.section
          initial={{ opacity: 0, y: 6 }}
          animate={{ opacity: 1, y: 0 }}
          className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-3 gap-4"
        >
          {datasets.map((d) => (
            <div key={d.id} className="card p-4">
              <div className="flex items-center justify-between">
                <p className="font-medium">{d.name}</p>
                <span className="chip capitalize">{d.kind}</span>
              </div>
              <p className="text-xs text-ink-3 mt-1">
                {d.is_demo ? "Demo dataset" : "User dataset"}
              </p>
            </div>
          ))}
          {!datasets.length && (
            <div className="card p-6 text-center text-ink-3 text-sm md:col-span-3">
              No datasets connected.
            </div>
          )}
        </motion.section>
      )}
    </div>
  );
}

function TabButton({
  active,
  onClick,
  icon: Icon,
  label,
  count,
}: {
  active: boolean;
  onClick: () => void;
  icon: React.ComponentType<{ className?: string }>;
  label: string;
  count?: number;
}) {
  return (
    <button
      onClick={onClick}
      className={
        "flex items-center gap-2 px-3 py-2 rounded-xl text-sm border transition " +
        (active
          ? "bg-white/10 border-white/15 text-white"
          : "bg-white/[0.02] border-white/5 text-ink-2 hover:text-white hover:bg-white/5")
      }
    >
      <Icon className="h-4 w-4" />
      {label}
      {typeof count === "number" && (
        <span className="text-[11px] text-ink-3 ml-1">({count})</span>
      )}
    </button>
  );
}