"use client";

import * as React from "react";
import {
  Bar,
  BarChart,
  CartesianGrid,
  Cell,
  Legend,
  Line,
  LineChart,
  Pie,
  PieChart,
  ResponsiveContainer,
  Scatter,
  ScatterChart,
  Tooltip,
  XAxis,
  YAxis,
  ZAxis,
  Area,
  AreaChart,
  Funnel,
  FunnelChart,
  LabelList,
  Radar,
  RadarChart,
  PolarGrid,
  PolarAngleAxis,
  PolarRadiusAxis,
  RadialBar,
  RadialBarChart,
  Treemap,
} from "recharts";
import { motion } from "framer-motion";

import type { ChartSpec } from "@/lib/types";

const COLORS = [
  "#7c5cff",
  "#22d3ee",
  "#34d399",
  "#fbbf24",
  "#f472b6",
  "#60a5fa",
  "#a78bfa",
];

interface Props {
  spec: ChartSpec;
  columns: string[];
  rows: unknown[][];
  height?: number;
}

export function AutoChart({ spec, columns, rows, height = 320 }: Props) {
  const data = React.useMemo(() => buildSeries(columns, rows, spec), [columns, rows, spec]);
  if (!data.length) {
    return <EmptyChart />;
  }
  return (
    <motion.div
      initial={{ opacity: 0, scale: 0.98 }}
      animate={{ opacity: 1, scale: 1 }}
      transition={{ duration: 0.5, ease: "easeOut" }}
      style={{ height }}
    >
      <ResponsiveContainer width="100%" height="100%">
        {(() => {
          switch (spec.type) {
            case "line":
              return (
                <LineChart data={data} margin={{ top: 8, right: 16, left: 8, bottom: 8 }}>
                  <CartesianGrid stroke="rgba(255,255,255,0.05)" />
                  <XAxis dataKey={spec.x} stroke="#8a8f9b" tick={{ fontSize: 11 }} />
                  <YAxis stroke="#8a8f9b" tick={{ fontSize: 11 }} />
                  <Tooltip
                    contentStyle={tooltipStyle}
                    labelStyle={{ color: "#cbd0d8" }}
                    cursor={{ stroke: "rgba(255,255,255,0.1)" }}
                  />
                  <Legend wrapperStyle={{ color: "#cbd0d8" }} />
                  {(spec.y || []).map((y, i) => (
                    <Line
                      key={y}
                      type="monotone"
                      dataKey={y}
                      stroke={COLORS[i % COLORS.length]}
                      strokeWidth={2}
                      dot={false}
                      activeDot={{ r: 4 }}
                      isAnimationActive
                      animationDuration={900}
                    />
                  ))}
                </LineChart>
              );
            case "area":
              return (
                <AreaChart data={data} margin={{ top: 8, right: 16, left: 8, bottom: 8 }}>
                  <defs>
                    {(spec.y || []).map((y, i) => (
                      <linearGradient key={y} id={`g-${y}`} x1="0" y1="0" x2="0" y2="1">
                        <stop offset="0%" stopColor={COLORS[i % COLORS.length]} stopOpacity={0.6} />
                        <stop offset="100%" stopColor={COLORS[i % COLORS.length]} stopOpacity={0.05} />
                      </linearGradient>
                    ))}
                  </defs>
                  <CartesianGrid stroke="rgba(255,255,255,0.05)" />
                  <XAxis dataKey={spec.x} stroke="#8a8f9b" tick={{ fontSize: 11 }} />
                  <YAxis stroke="#8a8f9b" tick={{ fontSize: 11 }} />
                  <Tooltip contentStyle={tooltipStyle} />
                  <Legend wrapperStyle={{ color: "#cbd0d8" }} />
                  {(spec.y || []).map((y, i) => (
                    <Area
                      key={y}
                      type="monotone"
                      dataKey={y}
                      stroke={COLORS[i % COLORS.length]}
                      fill={`url(#g-${y})`}
                      isAnimationActive
                      animationDuration={1000}
                    />
                  ))}
                </AreaChart>
              );
            case "pie":
              return (
                <PieChart>
                  <Tooltip contentStyle={tooltipStyle} />
                  <Legend wrapperStyle={{ color: "#cbd0d8" }} />
                  <Pie
                    data={data}
                    dataKey={(spec.y || [])[0] || "value"}
                    nameKey={spec.x || "label"}
                    outerRadius={Math.min(height, 280) / 2 - 16}
                    innerRadius={Math.min(height, 280) / 3}
                    paddingAngle={2}
                    isAnimationActive
                    animationDuration={900}
                  >
                    {data.map((_, i) => (
                      <Cell key={i} fill={COLORS[i % COLORS.length]} stroke="#0a0a0f" />
                    ))}
                  </Pie>
                </PieChart>
              );
            case "scatter":
              return (
                <ScatterChart margin={{ top: 8, right: 16, left: 8, bottom: 8 }}>
                  <CartesianGrid stroke="rgba(255,255,255,0.05)" />
                  <XAxis dataKey={spec.x} stroke="#8a8f9b" tick={{ fontSize: 11 }} />
                  <YAxis dataKey={(spec.y || [])[0]} stroke="#8a8f9b" tick={{ fontSize: 11 }} />
                  <ZAxis range={[40, 80]} />
                  <Tooltip cursor={{ strokeDasharray: "3 3" }} contentStyle={tooltipStyle} />
                  <Scatter
                    data={data}
                    fill={COLORS[0]}
                    isAnimationActive
                    animationDuration={900}
                  />
                </ScatterChart>
              );
            case "funnel":
              return (
                <FunnelChart>
                  <Tooltip contentStyle={tooltipStyle} />
                  <Funnel
                    dataKey={(spec.y || [])[0] || "value"}
                    data={data}
                    isAnimationActive
                  >
                    {data.map((_, i) => (
                      <Cell key={i} fill={COLORS[i % COLORS.length]} />
                    ))}
                    <LabelList
                      position="right"
                      fill="#cbd0d8"
                      stroke="none"
                      dataKey={spec.x || "label"}
                    />
                  </Funnel>
                </FunnelChart>
              );
            case "treemap":
              return (
                <Treemap
                  data={data}
                  dataKey={(spec.y || [])[0] || "value"}
                  stroke="rgba(0,0,0,0.4)"
                  fill={COLORS[0]}
                  content={<TreemapCell colors={COLORS} />}
                  isAnimationActive
                />
              );
            case "radar":
              return (
                <RadarChart data={data}>
                  <PolarGrid stroke="rgba(255,255,255,0.1)" />
                  <PolarAngleAxis
                    dataKey={spec.x}
                    stroke="#8a8f9b"
                    tick={{ fontSize: 11 }}
                  />
                  <PolarRadiusAxis stroke="#8a8f9b" tick={{ fontSize: 10 }} />
                  {(spec.y || []).map((y, i) => (
                    <Radar
                      key={y}
                      name={y}
                      dataKey={y}
                      stroke={COLORS[i % COLORS.length]}
                      fill={COLORS[i % COLORS.length]}
                      fillOpacity={0.35}
                    />
                  ))}
                  <Legend wrapperStyle={{ color: "#cbd0d8" }} />
                  <Tooltip contentStyle={tooltipStyle} />
                </RadarChart>
              );
            case "radialBar":
              return (
                <RadialBarChart
                  innerRadius="20%"
                  outerRadius="90%"
                  data={data}
                  startAngle={90}
                  endAngle={-270}
                >
                  <Tooltip contentStyle={tooltipStyle} />
                  <Legend
                    iconSize={10}
                    layout="vertical"
                    verticalAlign="middle"
                    align="right"
                    wrapperStyle={{ color: "#cbd0d8" }}
                  />
                  <RadialBar
                    dataKey={(spec.y || [])[0] || "value"}
                    background
                  >
                    {data.map((_, i) => (
                      <Cell key={i} fill={COLORS[i % COLORS.length]} />
                    ))}
                  </RadialBar>
                </RadialBarChart>
              );
            case "waterfall":
              return <Waterfall data={data} spec={spec} />;
            case "heatmap":
              return <Heatmap data={data} spec={spec} />;
            case "gauge":
              return <Gauge data={data} spec={spec} />;
            case "table":
              return <TableView columns={columns} rows={rows} />;
            case "kpi":
              return <KPIBlock data={data} column={(spec.y || [])[0] || "value"} />;
            case "bar":
            default:
              return (
                <BarChart data={data} margin={{ top: 8, right: 16, left: 8, bottom: 8 }}>
                  <CartesianGrid stroke="rgba(255,255,255,0.05)" />
                  <XAxis dataKey={spec.x} stroke="#8a8f9b" tick={{ fontSize: 11 }} />
                  <YAxis stroke="#8a8f9b" tick={{ fontSize: 11 }} />
                  <Tooltip cursor={{ fill: "rgba(255,255,255,0.04)" }} contentStyle={tooltipStyle} />
                  <Legend wrapperStyle={{ color: "#cbd0d8" }} />
                  {(spec.y || []).map((y, i) => (
                    <Bar
                      key={y}
                      dataKey={y}
                      fill={COLORS[i % COLORS.length]}
                      radius={[6, 6, 0, 0]}
                      isAnimationActive
                      animationDuration={900}
                    />
                  ))}
                </BarChart>
              );
          }
        })()}
      </ResponsiveContainer>
    </motion.div>
  );
}

const tooltipStyle: React.CSSProperties = {
  background: "rgba(20,20,28,0.95)",
  border: "1px solid rgba(255,255,255,0.1)",
  borderRadius: 12,
  color: "#f5f5fa",
  fontSize: 12,
};

function EmptyChart() {
  return (
    <div className="h-40 grid place-items-center text-ink-3 text-sm">No data to visualize.</div>
  );
}

function KPIBlock({ data, column }: { data: any[]; column: string }) {
  const v = data[0]?.[column];
  return (
    <div className="h-full grid place-items-center">
      <div className="text-center">
        <p className="text-xs uppercase tracking-wide text-ink-3">Result</p>
        <p className="text-4xl md:text-5xl font-semibold mt-1">
          {typeof v === "number" ? new Intl.NumberFormat("en-US").format(v) : String(v ?? "—")}
        </p>
      </div>
    </div>
  );
}

/**
 * Lightweight waterfall renderer using stacked positive/negative bars.
 * Each row's "value" is split into an "up" (positive) and a "down" (negative)
 * component so the bars appear to flow from one total to the next.
 */
function Waterfall({ data, spec }: { data: any[]; spec: ChartSpec }) {
  const valueKey = (spec.y || [])[0] || "value";
  const xKey = spec.x || columnsKey(data);
  let running = 0;
  const series = data.map((row) => {
    const raw = Number(row[valueKey] ?? 0);
    const isTotal = Boolean(row.__is_total) || row[valueKey + "_type"] === "total";
    if (isTotal) {
      const up = raw >= 0 ? raw : 0;
      const down = raw < 0 ? raw : 0;
      running = raw;
      return { ...row, __base: down, up, down };
    }
    const base = raw >= 0 ? running : running + raw;
    const up = raw >= 0 ? raw : 0;
    const down = raw < 0 ? raw : 0;
    running += raw;
    return { ...row, __base: base, up, down };
  });

  return (
    <BarChart data={series} margin={{ top: 8, right: 16, left: 8, bottom: 8 }}>
      <CartesianGrid stroke="rgba(255,255,255,0.05)" />
      <XAxis dataKey={xKey} stroke="#8a8f9b" tick={{ fontSize: 11 }} />
      <YAxis stroke="#8a8f9b" tick={{ fontSize: 11 }} />
      <Tooltip contentStyle={tooltipStyle} cursor={{ fill: "rgba(255,255,255,0.04)" }} />
      <Legend wrapperStyle={{ color: "#cbd0d8" }} />
      <Bar dataKey="__base" stackId="wf" fill="transparent" />
      <Bar dataKey="up" stackId="wf" fill={COLORS[0]} radius={[4, 4, 0, 0]} />
      <Bar dataKey="down" stackId="wf" fill={COLORS[3]} radius={[0, 0, 4, 4]} />
    </BarChart>
  );
}

/**
 * Heatmap renderer — renders a colored grid of cells when rows are
 * shaped like { x, y, value } triples. Falls back to a scatter plot when
 * the data is not in a recognizable shape.
 */
function Heatmap({ data, spec }: { data: any[]; spec: ChartSpec }) {
  const valueKey = (spec.y || [])[0] || "value";
  const xKey = spec.x || "x";
  if (!data.length || typeof data[0][xKey] === "undefined") {
    return <EmptyChart />;
  }
  const xs = Array.from(new Set(data.map((d) => String(d[xKey]))));
  const ysSet = new Set<string>();
  data.forEach((d) => Object.keys(d).forEach((k) => { if (k !== xKey && k !== valueKey) ysSet.add(k); }));
  let ys = Array.from(ysSet);
  if (!ys.length) ys = Array.from(new Set(data.map((d) => String(d.y ?? ""))));
  const values = data.map((d) => Number(d[valueKey] ?? 0));
  const min = Math.min(...values);
  const max = Math.max(...values);
  const norm = (v: number) => (max === min ? 0.5 : (v - min) / (max - min));

  return (
    <div className="h-full w-full overflow-auto">
      <table className="text-[10px] text-ink-1 border-separate border-spacing-1">
        <thead>
          <tr>
            <th></th>
            {xs.map((x) => (
              <th key={x} className="px-1 text-ink-3 font-normal">{x}</th>
            ))}
          </tr>
        </thead>
        <tbody>
          {ys.map((y) => (
            <tr key={y}>
              <td className="pr-2 text-ink-3 whitespace-nowrap">{y}</td>
              {xs.map((x) => {
                const cell = data.find((d) => String(d[xKey]) === x && String(d.y ?? "") === y);
                const v = cell ? Number(cell[valueKey] ?? 0) : null;
                if (v === null) return <td key={x} className="w-6 h-6"></td>;
                const t = norm(v);
                return (
                  <td
                    key={x}
                    className="w-6 h-6 rounded"
                    title={`${y} · ${x} · ${v}`}
                    style={{ background: `rgba(124,92,255,${0.15 + 0.75 * t})` }}
                  />
                );
              })}
            </tr>
          ))}
        </tbody>
      </table>
    </div>
  );
}

/**
 * Gauge renderer — uses a RadialBarChart with a single arc.
 * Reads either a "value" (current) and "max" (target), or falls back
 * to the first row's first numeric column.
 */
function Gauge({ data, spec }: { data: any[]; spec: ChartSpec }) {
  const valueKey = (spec.y || [])[0] || "value";
  const v = Number(data[0]?.[valueKey] ?? 0);
  const max = Number((spec.config?.max as number) ?? 100);
  const pct = max > 0 ? Math.min(100, (v / max) * 100) : 0;
  return (
    <div className="h-full grid place-items-center">
      <div className="relative w-44 h-44">
        <ResponsiveContainer width="100%" height="100%">
          <RadialBarChart
            innerRadius="75%"
            outerRadius="100%"
            data={[{ name: "v", value: pct, fill: COLORS[0] }]}
            startAngle={210}
            endAngle={-30}
          >
            <RadialBar dataKey="value" cornerRadius={6} background={{ fill: "rgba(255,255,255,0.06)" }} />
          </RadialBarChart>
        </ResponsiveContainer>
        <div className="absolute inset-0 grid place-items-center">
          <div className="text-center">
            <p className="text-3xl font-semibold">{pct.toFixed(0)}%</p>
            <p className="text-[10px] uppercase text-ink-3 tracking-wider">
              {v.toLocaleString()} / {max.toLocaleString()}
            </p>
          </div>
        </div>
      </div>
    </div>
  );
}

function TableView({ columns, rows }: { columns: string[]; rows: unknown[][] }) {
  return (
    <div className="h-full overflow-auto">
      <table className="w-full text-xs">
        <thead>
          <tr className="text-left text-ink-3">
            {columns.map((c) => (
              <th key={c} className="py-1.5 px-2 font-normal border-b border-white/5">
                {c}
              </th>
            ))}
          </tr>
        </thead>
        <tbody>
          {rows.slice(0, 200).map((r, i) => (
            <tr key={i} className="border-b border-white/[0.03]">
              {r.map((v, j) => (
                <td key={j} className="py-1 px-2 whitespace-nowrap">
                  {typeof v === "number" ? v.toLocaleString() : String(v ?? "")}
                </td>
              ))}
            </tr>
          ))}
        </tbody>
      </table>
    </div>
  );
}

function TreemapCell({ x, y, width, height, index, colors }: any) {
  if (width <= 0 || height <= 0) return null;
  return (
    <g>
      <rect
        x={x}
        y={y}
        width={width}
        height={height}
        fill={colors[index % colors.length]}
        stroke="rgba(0,0,0,0.4)"
      />
      {width > 60 && height > 28 && (
        <text
          x={x + 6}
          y={y + 18}
          fill="#fff"
          fontSize={11}
          fillOpacity={0.95}
        >
          {index}
        </text>
      )}
    </g>
  );
}

function columnsKey(data: any[]): string {
  return data.length ? Object.keys(data[0])[0] : "label";
}

function buildSeries(columns: string[], rows: unknown[][], spec: ChartSpec) {
  if (!rows.length) return [];
  const xKey = spec.x && columns.includes(spec.x) ? spec.x : columns[0];
  return rows.map((r) => {
    const obj: Record<string, unknown> = {};
    columns.forEach((c, i) => {
      obj[c] = r[i];
    });
    obj.__x = obj[xKey];
    return obj;
  });
}
