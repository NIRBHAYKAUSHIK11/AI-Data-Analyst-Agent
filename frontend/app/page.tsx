"use client";

import { useEffect, useState } from "react";
import { useRouter } from "next/navigation";
import Link from "next/link";
import { motion } from "framer-motion";
import { Sparkles, ArrowRight, BarChart3, Database, ShieldCheck } from "lucide-react";

export default function Home() {
  const router = useRouter();
  const [mounted, setMounted] = useState(false);
  useEffect(() => {
    setMounted(true);
    const t = setTimeout(() => {
      if (typeof window !== "undefined" && window.localStorage.getItem("access_token")) {
        router.replace("/dashboard");
      }
    }, 1200);
    return () => clearTimeout(t);
  }, [router]);

  return (
    <main className="min-h-screen">
      <header className="px-6 md:px-10 py-5 flex items-center justify-between">
        <Link href="/" className="flex items-center gap-2">
          <div className="h-8 w-8 grid place-items-center rounded-lg bg-gradient-to-br from-accent-0 to-accent-2 shadow-glow">
            <Sparkles className="h-4 w-4 text-white" />
          </div>
          <p className="text-sm font-semibold">AI Data Analyst Agent</p>
        </Link>
        <div className="flex items-center gap-2">
          <Link href="/login" className="btn-ghost">Sign in</Link>
          <Link href="/signup" className="btn-primary">Get started <ArrowRight className="h-4 w-4" /></Link>
        </div>
      </header>

      <section className="px-6 md:px-10 pt-12 md:pt-24 pb-24 max-w-6xl mx-auto">
        <motion.div
          initial={{ opacity: 0, y: 16 }}
          animate={{ opacity: 1, y: 0 }}
          transition={{ duration: 0.6 }}
          className="text-center"
        >
          <span className="chip">Multi-agent analytics copilot · v1.0</span>
          <h1 className="mt-5 text-4xl md:text-6xl font-semibold tracking-tight text-balance">
            Ask questions of your data.
            <br />
            <span className="bg-gradient-to-r from-accent-0 via-accent-1 to-accent-2 bg-clip-text text-transparent">
              Get SQL, charts, and business insights — instantly.
            </span>
          </h1>
          <p className="mt-5 text-base md:text-lg text-ink-2 max-w-2xl mx-auto">
            An AI Data Analyst that speaks English. Translates your questions into optimized SQL,
            runs them safely, and returns interactive visualizations, forecasts, and recommendations.
          </p>
          <div className="mt-8 flex items-center justify-center gap-3">
            <Link href="/signup" className="btn-primary px-5 py-3 text-base">
              Start analyzing <ArrowRight className="h-4 w-4" />
            </Link>
            <Link href="/login" className="btn-ghost px-5 py-3 text-base">Use demo account</Link>
          </div>
        </motion.div>

        <div className="mt-20 grid md:grid-cols-3 gap-4">
          {[
            { icon: BarChart3, title: "Auto-visualization", body: "Bar, line, pie, KPI, scatter — chosen automatically from your data shape." },
            { icon: Database, title: "Any SQL database", body: "PostgreSQL, MySQL, SQL Server, SQLite. Connect once, ask in English forever." },
            { icon: ShieldCheck, title: "Safe by design", body: "Read-only sandbox, identifier allow-list, row caps, statement timeouts, RBAC." },
          ].map((f, i) => {
            const Icon = f.icon;
            return (
              <motion.div
                key={i}
                initial={{ opacity: 0, y: 8 }}
                animate={{ opacity: 1, y: 0 }}
                transition={{ delay: 0.1 * i + 0.2 }}
                className="card p-6"
              >
                <div className="h-10 w-10 rounded-xl grid place-items-center bg-white/5 border border-white/10 text-accent-2">
                  <Icon className="h-4 w-4" />
                </div>
                <h3 className="mt-3 text-base font-semibold tracking-tight">{f.title}</h3>
                <p className="text-sm text-ink-2 mt-1">{f.body}</p>
              </motion.div>
            );
          })}
        </div>
      </section>

      <footer className="px-6 md:px-10 py-6 text-xs text-ink-3 text-center">
        © 2026 · Built with LangGraph · FastAPI · Next.js
      </footer>
    </main>
  );
}
