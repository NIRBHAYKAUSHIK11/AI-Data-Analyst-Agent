"use client";

import { useState } from "react";
import Link from "next/link";
import { useRouter } from "next/navigation";
import { motion } from "framer-motion";
import { Sparkles, ArrowRight } from "lucide-react";
import { api } from "@/lib/api";
import { useAuth } from "@/lib/store";
import { toast } from "sonner";

export default function SignupPage() {
  const [email, setEmail] = useState("");
  const [password, setPassword] = useState("");
  const [name, setName] = useState("");
  const [loading, setLoading] = useState(false);
  const router = useRouter();
  const { setAuth } = useAuth();

  const submit = async (e: React.FormEvent) => {
    e.preventDefault();
    setLoading(true);
    try {
      await api.post("/api/v1/auth/register", { email, password, full_name: name, role: "analyst" });
      const data = await api.post<{ access_token: string }>("/api/v1/auth/login/json", { email, password });
      window.localStorage.setItem("access_token", data.access_token);
      const me = await api.get<{ id: string; email: string; role: string; full_name?: string }>("/api/v1/auth/me");
      setAuth(data.access_token, me);
      router.push("/dashboard");
    } catch (err: any) {
      toast.error(err?.message || "Could not create account");
    } finally {
      setLoading(false);
    }
  };

  return (
    <main className="min-h-screen grid place-items-center px-4">
      <motion.div initial={{ opacity: 0, y: 8 }} animate={{ opacity: 1, y: 0 }} className="card p-8 w-full max-w-md">
        <div className="flex items-center gap-2 mb-6">
          <div className="h-8 w-8 grid place-items-center rounded-lg bg-gradient-to-br from-accent-0 to-accent-2 shadow-glow">
            <Sparkles className="h-4 w-4 text-white" />
          </div>
          <p className="text-sm font-semibold">AI Data Analyst</p>
        </div>
        <h1 className="text-2xl font-semibold tracking-tight">Create your account</h1>
        <p className="text-sm text-ink-2 mt-1">Get instant access to the demo datasets.</p>

        <form onSubmit={submit} className="mt-6 space-y-3">
          <div>
            <label className="text-xs text-ink-2">Full name</label>
            <input
              value={name}
              onChange={(e) => setName(e.target.value)}
              className="mt-1 w-full rounded-xl bg-white/5 border border-white/10 px-3 py-2 text-sm"
            />
          </div>
          <div>
            <label className="text-xs text-ink-2">Email</label>
            <input
              type="email"
              value={email}
              onChange={(e) => setEmail(e.target.value)}
              required
              className="mt-1 w-full rounded-xl bg-white/5 border border-white/10 px-3 py-2 text-sm"
            />
          </div>
          <div>
            <label className="text-xs text-ink-2">Password</label>
            <input
              type="password"
              value={password}
              onChange={(e) => setPassword(e.target.value)}
              required
              minLength={6}
              className="mt-1 w-full rounded-xl bg-white/5 border border-white/10 px-3 py-2 text-sm"
            />
          </div>
          <button type="submit" className="btn-primary w-full justify-center" disabled={loading}>
            {loading ? "Creating…" : <>Create account <ArrowRight className="h-4 w-4" /></>}
          </button>
        </form>

        <p className="text-xs text-ink-3 mt-6">
          Already have an account?{" "}
          <Link href="/login" className="text-accent-2 hover:underline">Sign in</Link>
        </p>
      </motion.div>
    </main>
  );
}
