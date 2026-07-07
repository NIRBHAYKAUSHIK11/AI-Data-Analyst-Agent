export type Dataset = {
  id: string;
  name: string;
  description?: string;
  kind: "postgres" | "mysql" | "sqlite" | "sqlserver" | "demo";
  is_demo: boolean;
};

export type ChartSpec = {
  type:
    | "bar"
    | "line"
    | "pie"
    | "scatter"
    | "kpi"
    | "area"
    | "funnel"
    | "treemap"
    | "radar"
    | "radialBar"
    | "waterfall"
    | "heatmap"
    | "gauge"
    | "table";
  title: string;
  x?: string;
  y?: string[];
  config?: Record<string, unknown>;
};

export type Recommendation = {
  summary: string;
  actions: string[];
  risks: string[];
  opportunities: string[];
};

export type Message = {
  id: string;
  role: "user" | "assistant" | "system";
  content: string;
  payload?: {
    sql?: string;
    chart?: ChartSpec;
    columns?: string[];
    rows?: unknown[][];
    recommendations?: Recommendation;
  };
  createdAt?: string;
};

export type Conversation = {
  id: string;
  title: string;
  createdAt: string;
  messages: Message[];
};

export type KPIData = {
  revenue: number;
  orders: number;
  customers: number;
  aov: number;
};
