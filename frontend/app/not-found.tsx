"use client";

import Link from "next/link";
import { motion } from "framer-motion";
import { Compass, ArrowLeft, Search } from "lucide-react";

export default function NotFound() {
  return (
    <main className="min-h-screen grid place-items-center px-6">
      <motion.div
        initial={{ opacity: 0, y: 12 }}
        animate={{ opacity: 1, y: 0 }}
        transition={{ duration: 0.4 }}
        className="card p-10 text-center max-w-md w-full"
      >
        <motion.div
          initial={{ scale: 0.95, opacity: 0 }}
          animate={{ scale: 1, opacity: 1 }}
          transition={{ delay: 0.1 }}
          className="h-12 w-12 rounded-2xl bg-gradient-to-br from-accent-0/30 to-accent-2/20 grid place-items-center mx-auto"
        >
          <Compass className="h-5 w-5 text-accent-2" />
        </motion.div>
        <p className="mt-5 text-xs uppercase tracking-wider text-ink-3">404</p>
        <h1 className="mt-1 text-2xl font-semibold tracking-tight">
          Off the map
        </h1>
        <p className="mt-2 text-sm text-ink-2">
          The page you're looking for doesn't exist, or was moved. Try one of
          the common destinations below.
        </p>
        <div className="mt-6 grid grid-cols-2 gap-2">
          <Link href="/dashboard" className="btn-ghost h-9">
            <ArrowLeft className="h-4 w-4" /> Dashboard
          </Link>
          <Link href="/chat" className="btn-primary h-9">
            <Search className="h-4 w-4" /> Ask the data
          </Link>
        </div>
      </motion.div>
    </main>
  );
}