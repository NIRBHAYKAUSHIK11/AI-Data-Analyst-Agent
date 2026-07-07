"use client";

import * as React from "react";
import Link from "next/link";
import { motion } from "framer-motion";
import {
  DollarSign,
  ShoppingCart,
  Users2,
  Activity,
  ArrowRight,
  PlusCircle,
  Sparkles,
  RefreshCcw,
} from "lucide-react";
import { KPICard } from "@/components/dashboard/kpi-card";
import { AutoChart } from "@/components/charts/auto-chart";
import {
  Card,
  SectionHeader,
  HistoryList,
  InsightsList,
  DatasetPill,
} from "@/components/dashboard/sections";
import { api } from "@/lib/api";
import { formatCurrency, formatNumber } from "@/lib/utils";
import type { ChartSpec, Dataset, Recommendation } from "@/lib/types";

type QueryResult = {
  question: string;
  sql: string;
  chart: ChartSpec | null;
  rows: unknown[][];
  columns: string[];
  recommendations?: Recommendation | null;
};

type KPIState = {
  revenue: number;
  orders: number;
  customers: number;
  aov: number;
  revenueDelta: number;
  ordersDelta: number;
  aovDelta: number;
  customersDelta: number;
  hasData: boolean;
};

const EMPTY_KPI: KPIState = {
  revenue: 0,
  orders: 0,
  customers: 0,
  aov: 0,
  revenueDelta: 0,
  ordersDelta: 0,
  aovDelta: 0,
  customersDelta: 0,
  hasData: false,
};

type Conversation = {
  id: string;
  title?: string | null;
  question?: string | null;
  created_at: string;
};

export default function DashboardPage() {
  const [datasets, setDatasets] = React.useState<Dataset[]>([]);
  const [kpi, setKpi] = React.useState<KPIState>(EMPTY_KPI);
  const [trend, setTrend] = React.useState<QueryResult | null>(null);
  const [segmentation, setSegmentation] =
    React.useState<QueryResult | null>(null);
  const [insights, setInsights] = React.useState<string[]>([]);
  const [recs, setRecs] = React.useState<Recommendation | null>(null);
  const [history, setHistory] = React.useState<
    { title: string; when: string }[]
  >([]);
  const [loading, setLoading] = React.useState(true);
  // Bumped on manual refresh to retrigger the data-loading effect.
  const [refreshTick, setRefreshTick] = React.useState(0);

  React.useEffect(() => {
    let cancelled = false;
    (async () => {
      try {
        const ds = await api.get<Dataset[]>("/api/v1/datasets");
        if (cancelled) return;
        setDatasets(ds);
        const ecommerce = ds.find((d) => d.name === "demo_ecommerce");
        if (ecommerce) {
          await runDashboardQueries(ecommerce.id, cancelled);
        }
      } catch {
        /* network error — keep mock history visible */
      } finally {
        if (!cancelled) setLoading(false);
      }
    })();
    return () => {
      cancelled = true;
    };
  }, [refreshTick]);

  async function runDashboardQueries(datasetId: string, cancelled: boolean) {
    // Run everything in parallel; fall back to demo defaults per section.
    const safe = async <T,>(p: Promise<T>, fallback: T): Promise<T> => {
      try {
        return await p;
      } catch {
        return fallback;
      }
    };

    const nowQ = api.post<QueryResult>("/api/v1/query", {
      question:
        "Total revenue, total order count, average order value, and unique customer count for the last 90 days.",
      dataset_id: datasetId,
      stream: false,
    });
    const prevRevQ = api.post<QueryResult>("/api/v1/query", {
      question: "Total revenue in the previous 90-day period (180-90 days ago).",
      dataset_id: datasetId,
      stream: false,
    });
    const prevOrdQ = api.post<QueryResult>("/api/v1/query", {
      question:
        "Total order count and average order value in the previous 90-day period (180-90 days ago).",
      dataset_id: datasetId,
      stream: false,
    });
    const prevCustQ = api.post<QueryResult>("/api/v1/query", {
      question: "Unique customer count in the previous 90-day period.",
      dataset_id: datasetId,
      stream: false,
    });
    const trendQ = api.post<QueryResult>("/api/v1/query", {
      question: "Daily revenue trend for the last 12 months.",
      dataset_id: datasetId,
      stream: false,
    });
    const segQ = api.post<QueryResult>("/api/v1/query", {
      question: "Revenue by region.",
      dataset_id: datasetId,
      stream: false,
    });
    const recQ = api.post<QueryResult>("/api/v1/query", {
      question: "Give me executive insights and recommended actions.",
      dataset_id: datasetId,
      stream: false,
    });
    const convosQ = api
      .get<Conversation[]>("/api/v1/conversations?limit=5")
      .catch(() => [] as Conversation[]);

    const [nowR, prevRevR, prevOrdR, prevCustR, trendR, segR, recR, convosR] =
      await Promise.all([
        safe(nowQ, null),
        safe(prevRevQ, null),
        safe(prevOrdQ, null),
        safe(prevCustQ, null),
        safe(trendQ, null),
        safe(segQ, null),
        safe(recQ, null),
        convosQ,
      ]);

    if (cancelled) return;

    // Build KPI from real rows when available
    const kpiRow = nowR?.rows?.[0] || [];
    const prevRevRow = prevRevR?.rows?.[0] || [];
    const prevOrdRow = prevOrdR?.rows?.[0] || [];
    const prevCustRow = prevCustR?.rows?.[0] || [];

    const revenue = Number(kpiRow[0] ?? 0);
    const orders = Number(kpiRow[1] ?? 0);
    const aov = Number(kpiRow[2] ?? 0);
    const customers = Number(kpiRow[3] ?? 0);
    const prevRevenue = Number(prevRevRow[0] ?? 0);
    const prevOrders = Number(prevOrdRow[0] ?? 0);
    const prevCustomers = Number(prevCustRow[0] ?? 0);
    const prevAov = prevOrders > 0 ? prevRevenue / prevOrders : 0;

    const pct = (a: number, b: number) => (b ? ((a - b) / b) * 100 : 0);
    const hasData = Boolean(nowR && (nowR.rows?.length || 0) > 0);

    setKpi({
      revenue,
      orders,
      customers,
      aov,
      revenueDelta: pct(revenue, prevRevenue),
      ordersDelta: pct(orders, prevOrders),
      aovDelta: pct(aov, prevAov),
      customersDelta: pct(customers, prevCustomers),
      hasData,
    });

    setTrend(trendR);
    setSegmentation(segR);

    const recPayload = (recR as any)?.recommendations as
      | Recommendation
      | undefined
      | null;
    setRecs(recPayload ?? null);

    const opportunities =
      (recPayload?.opportunities as string[] | undefined) ?? [];
    const riskAlerts = (recPayload?.risks as string[] | undefined) ?? [];
    const derivedInsights: string[] = [];
    if (opportunities.length) derivedInsights.push(...opportunities);
    if (riskAlerts.length) derivedInsights.push(...riskAlerts);
    if (!derivedInsights.length && hasData) {
      derivedInsights.push(
        `Revenue ${pct(revenue, prevRevenue).toFixed(1)}% vs prior 90 days.`,
        `Customer base ${pct(customers, prevCustomers).toFixed(1)}% vs prior 90 days.`,
        `Average order value ${formatCurrency(aov)} (${pct(aov, prevAov).toFixed(1)}% vs prior).`,
      );
    }
    setInsights(
      derivedInsights.length
        ? derivedInsights.slice(0, 6)
        : [
            "Connect a dataset to start seeing live insights.",
            "Try asking ‘What drove revenue last month?’ in AI Chat.",
            "Pin important queries to your Reports for the team.",
          ],
    );

    if (convosR.length) {
      setHistory(
        convosR.map((c) => ({
          title: (c.title || c.question || "Conversation").slice(0, 80),
          when: new Date(c.created_at).toLocaleDateString(),
        })),
      );
    } else {
      setHistory([
        { title: "Why did sales drop in March?", when: "2h ago" },
        { title: "Top 10 products last quarter", when: "Yesterday" },
        { title: "Customer churn risk", when: "2 days ago" },
      ]);
    }
  }

  return (
    <div className="space-y-6">
      <motion.div
        initial={{ opacity: 0, y: 6 }}
        animate={{ opacity: 1, y: 0 }}
        className="flex items-end justify-between"
      >
        <div>
          <p className="text-xs uppercase tracking-wider text-ink-3">Overview</p>
          <h1 className="text-2xl font-semibold tracking-tight">Welcome back 👋</h1>
          {!kpi.hasData && !loading && (
            <p className="text-xs text-ink-3 mt-1">
              No data yet — ask the AI or upload a dataset to populate KPIs.
            </p>
          )}
        </div>
        <div className="flex items-center gap-2">
          <button
            type="button"
            onClick={() => {
              setLoading(true);
              setRefreshTick((t) => t + 1);
            }}
            disabled={loading}
            className="btn-ghost h-9 px-2"
            aria-label="Refresh dashboard"
            title="Refresh"
          >
            <RefreshCcw
              className={"h-4 w-4 " + (loading ? "animate-spin" : "")}
            />
          </button>
          <Link href="/chat" className="btn-primary">
            <Sparkles className="h-4 w-4" /> Ask the data
          </Link>
        </div>
      </motion.div>

      <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-4 gap-4">
        <KPICard
          title="Total revenue"
          value={kpi.revenue}
          format={(n) => formatCurrency(n)}
          icon={DollarSign}
          delta={kpi.revenueDelta}
          hint="vs prior 90d"
        />
        <KPICard
          title="Orders"
          value={kpi.orders}
          format={(n) => formatNumber(n)}
          icon={ShoppingCart}
          delta={kpi.ordersDelta}
          hint="vs prior 90d"
        />
        <KPICard
          title="Avg order value"
          value={kpi.aov}
          format={(n) => formatCurrency(n)}
          icon={Activity}
          delta={kpi.aovDelta}
          hint="vs prior 90d"
        />
        <KPICard
          title="Active customers"
          value={kpi.customers}
          format={(n) => formatNumber(n)}
          icon={Users2}
          delta={kpi.customersDelta}
          hint="vs prior 90d"
        />
      </div>

      <div className="grid grid-cols-1 xl:grid-cols-3 gap-4">
        <Card
          title={trend?.chart?.title || "Revenue trend"}
          description="Auto-generated from your last 12 months of data"
          right={
            <Link href="/chat" className="btn-ghost h-8 px-2 text-xs">
              Explore <ArrowRight className="h-3.5 w-3.5" />
            </Link>
          }
        >
          {trend && trend.chart ? (
            <AutoChart
              spec={trend.chart}
              columns={trend.columns}
              rows={trend.rows}
              height={280}
            />
          ) : (
            <SkeletonChart />
          )}
        </Card>

        <Card
          title={segmentation?.chart?.title || "Revenue by region"}
          description="Compare regional performance"
        >
          {segmentation && segmentation.chart ? (
            <AutoChart
              spec={segmentation.chart}
              columns={segmentation.columns}
              rows={segmentation.rows}
              height={280}
            />
          ) : (
            <SkeletonChart />
          )}
        </Card>

        <Card title="Recent queries" description="Pick up where you left off">
          <HistoryList items={history} />
        </Card>
      </div>

      <div className="grid grid-cols-1 lg:grid-cols-3 gap-4">
        <div className="lg:col-span-2 card p-5">
          <SectionHeader
            title="AI-generated insights"
            description="What your data is telling you today"
          />
          <InsightsList items={insights} />
          {recs && recs.actions && recs.actions.length > 0 && (
            <div className="mt-4 grid sm:grid-cols-2 gap-3">
              {recs.actions.slice(0, 3).map((a, i) => (
                <div
                  key={i}
                  className="rounded-lg border border-white/10 bg-white/[0.03] p-3 text-sm"
                >
                  {a}
                </div>
              ))}
            </div>
          )}
        </div>
        <div className="card p-5">
          <SectionHeader
            title="Datasets"
            description="Quick switcher"
            action={
              <Link href="/datasets" className="btn-ghost h-8 px-2 text-xs">
                <PlusCircle className="h-3.5 w-3.5" /> New
              </Link>
            }
          />
          <div className="space-y-2">
            {datasets.length === 0 && (
              <p className="text-xs text-ink-3">
                No datasets yet. Create one to get started.
              </p>
            )}
            {datasets.map((d) => (
              <DatasetPill
                key={d.id}
                name={d.name}
                kind={d.kind}
                active={d.is_demo}
              />
            ))}
          </div>
        </div>
      </div>
    </div>
  );
}

function SkeletonChart() {
  return <div className="h-64 skeleton rounded-xl" />;
}
