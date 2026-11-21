export type StockSearchResult = {
  name: string;
  code: string;
  market: string;
  category: string;
  score: number;
  match_type: string;
};

export type StockAnalysisResponse = {
  stock_name: string;
  stock_code: string;
  market: string;
  quote: {
    stock_name: string;
    stock_code: string;
    current_price: number;
    change: number;
    change_pct: number;
    open_price: number;
    high_price: number;
    low_price: number;
    volume: number;
    amplitude_pct: number;
    timestamp: string;
  };
  technical_indicators: Record<string, number | null>;
  signal_summary: {
    overall_score: number;
    overall_signal: string;
    categories: Record<string, unknown>;
  };
  technical_commentary: string[];
  ai_insight: {
    enabled: boolean;
    content?: string | null;
    provider?: string | null;
    model?: string | null;
    error?: string | null;
  };
  chart_series: Array<{
    date: string;
    open: number | null;
    high: number | null;
    low: number | null;
    close: number | null;
    volume: number | null;
  }>;
  metadata: Record<string, unknown>;
};

export type AnalysisProgressResponse = {
  request_id: string;
  status: "pending" | "completed" | "error" | "unknown";
  stage: string;
  progress_pct: number;
  message: string;
  stock_code?: string | null;
  include_ai: boolean;
  updated_at?: string | null;
};

export type NewsItem = {
  id: string;
  stock_code: string;
  stock_name: string;
  source: string;
  published_at: string;
  title: string;
  summary: string;
  relation_type: string;
  sentiment: "bullish" | "bearish" | "neutral";
  impact_level: number;
  ai_takeaway?: string | null;
  url?: string | null;
};

export type GlobalNewsItem = {
  id: string;
  title: string;
  summary: string;
  source: string;
  published_at: string;
  category: string;
  topic: string;
  region: string;
  sentiment: "bullish" | "bearish" | "neutral";
  impact_level: number;
  url?: string | null;
  related_symbols: string[];
  raw_payload?: Record<string, unknown>;
};

export type WebSearchResult = {
  id: string;
  title: string;
  snippet: string;
  url: string;
  source: string;
  published_at?: string | null;
  provider: string;
  query: string;
};

export type HotspotItem = {
  topic_name: string;
  heat_score: number;
  reason: string;
  trend_direction: "up" | "down" | "flat";
  ai_summary?: string | null;
  source: string;
  heat_breakdown: {
    trading_activity: number;
    discussion_heat: number;
    news_heat: number;
    alert_count: number;
    rank_hits: number;
    attention_level: "focus" | "caution" | "watch";
    basis: string[];
  };
  related_stocks: Array<{
    stock_name: string;
    stock_code: string;
    reason: string;
  }>;
};

export type HotspotDetailResponse = {
  topic: HotspotItem;
  related_news: NewsItem[];
  history: Array<{
    date: string;
    score: number;
    count: number;
  }>;
};

export type MarketIndexSnapshot = {
  stock_code: string;
  stock_name: string;
  current_price: number;
  change_pct: number;
  above_ma20: boolean;
  above_ma60: boolean;
  trend_score: number;
  currency?: string;
  data_as_of?: string | null;
  provider?: string | null;
  is_proxy?: boolean;
};

export type MarketRegimeResponse = {
  regime: "risk_on" | "neutral" | "risk_off";
  is_loading: boolean;
  score: number;
  action_bias: string;
  position_guidance: string;
  summary: string;
  notes: string[];
  indices: MarketIndexSnapshot[];
  updated_at?: string | null;
  market?: "a_share" | "us" | "hk";
  status?: "ready" | "partial" | "loading" | "unavailable";
  data_gaps?: string[];
};

export type PortfolioPosition = {
  id?: number | string;
  stock_code: string;
  stock_name: string;
  cost_price: number;
  quantity: number;
  weight_pct?: number | null;
  created_at?: string | null;
  updated_at?: string | null;
};

export type PortfolioAnalysisResponse = {
  total_cost: number;
  total_market_value: number;
  total_pnl: number;
  total_pnl_pct: number;
  concentration_risk: string;
  technical_risk: string;
  rebalance_suggestions: string[];
  currency?: string | null;
  aggregation_available?: boolean;
  data_gaps?: string[];
  positions: Array<{
    position: PortfolioPosition;
    current_price: number;
    market_value: number;
    pnl: number;
    pnl_pct: number;
    risk_level: string;
    signal_summary: {
      overall_score: number;
      overall_signal: string;
    };
    suggestion: string;
    currency?: string;
    data_as_of?: string | null;
  }>;
};

export type StrategyScoreBreakdown = {
  c: number;
  a: number;
  n: number;
  s: number;
  l: number;
  i: number;
  m: number;
  total: number;
};

export type StrategyCandidate = {
  strategy_key: string;
  stock_code: string;
  stock_name: string;
  market: string;
  score: StrategyScoreBreakdown;
  factor_notes: Record<string, string>;
  reasons: string[];
  risks: string[];
  source_scope: "hotspot" | "market";
  source_topic?: string | null;
  metadata: Record<string, unknown>;
};

export type StrategyScreenResponse = {
  strategy_key: string;
  scope: "hotspot" | "market";
  topic?: string | null;
  generated_at: string;
  candidates: StrategyCandidate[];
};

export type StrategyHolding = {
  id?: number;
  strategy_key: string;
  stock_code: string;
  stock_name: string;
  entry_price: number;
  quantity: number;
  entry_date?: string | null;
  exit_price?: number | null;
  exit_date?: string | null;
  source_topic?: string | null;
  plan_reason?: string | null;
  plan_entry_trigger?: string | null;
  plan_entry_zone?: string | null;
  plan_stop_loss?: number | null;
  plan_take_profit?: number | null;
  plan_max_position_pct?: number | null;
  notes?: string | null;
  status: "watching" | "planned" | "holding" | "weakening" | "exited" | "invalidated";
  created_at?: string | null;
  updated_at?: string | null;
};

export type StrategyHoldingAnalysis = {
  holding: StrategyHolding;
  current_price: number;
  market_value: number;
  pnl: number;
  pnl_pct: number;
  realized_pnl: number;
  realized_pnl_pct: number;
  strategy_score: StrategyScoreBreakdown;
  thesis_status: "active" | "weakening" | "broken";
  factor_notes: Record<string, string>;
  invalidation_reason?: string | null;
  action_label: string;
  action_reason: string;
  trigger_hits: string[];
  alerts: string[];
  analysis_status: "live" | "cached" | "degraded" | "local";
};

export type StrategyTodoItem = {
  holding_id?: number | null;
  stock_code: string;
  stock_name: string;
  status: string;
  action_label: string;
  action_reason: string;
  priority: number;
};

export type StrategyReviewItem = {
  holding_id?: number | null;
  stock_code: string;
  stock_name: string;
  status: string;
  summary: string;
  outcome_label: string;
};

export type StrategyHoldingAnalysisResponse = {
  total_cost: number;
  total_market_value: number;
  total_pnl: number;
  total_pnl_pct: number;
  total_realized_pnl: number;
  holding_count: number;
  active_count: number;
  watching_count: number;
  planned_count: number;
  weakening_count: number;
  exited_count: number;
  invalidated_count: number;
  win_rate_pct: number;
  average_score: number;
  todo_items: StrategyTodoItem[];
  review_items: StrategyReviewItem[];
  holdings: StrategyHoldingAnalysis[];
};

export type SecFinancialFact = {
  taxonomy: string; concept: string; unit: string; val: number;
  start?: string | null; end: string; filed: string; form: string; accession: string;
  url: string; freshness?: string;
};

export type SecCompanyData = {
  company: { code: string; name: string; cik: string };
  retrieved_at: string;
  financials: SecFinancialFact[];
  filings: Array<{ form: string; filed: string; report_date?: string; accession: string; url: string }>;
  data_gaps: string[];
};

export type WatchlistItem = { code: string; name: string };
export type WatchlistSnapshot = { initialized: boolean; items: WatchlistItem[] };
export type WatchlistResult = WatchlistSnapshot & {
  action: "add" | "remove" | "list";
  stock_code?: string;
  stock_name?: string;
  changed?: boolean;
};

export type AgentResponse = {
  intent: string;
  summary: string;
  actions: string[];
  ui_components?: Array<"chart" | "table" | "comparison" | "actions">;
  clarification?: AgentClarification | null;
  citations: string[];
  research_steps?: Array<{ tool: string; status: "completed" | "unavailable"; retrieved_at: string; evidence_count: number; reason_code?: string | null }>;
  evidence?: Array<{ id: string; source: string; url?: string | null; retrieved_at: string; data_as_of?: string | null; freshness: string; title?: string | null; excerpts?: Array<{ location: string; text: string }> }>;
  data_gaps?: string[];
  payload: {
    watchlist?: WatchlistResult;
    sec_company?: SecCompanyData;
    sec_companies?: SecCompanyData[];
    financial_comparison?: {
      companies: SecCompanyData["company"][];
      metrics: Array<{ metric: string; values: Array<{ code: string; fact: SecFinancialFact | null }>; comparable: boolean; comparison_note: string }>;
      data_gaps: string[];
    };
    _meta?: {
      tools_used: string[];
      cache_hits: string[];
      usage?: { requests: number; input_tokens: number; output_tokens: number };
      framework?: string;
      estimated_cost_usd?: number | null;
      latency_seconds?: number;
      limit_reached?: boolean;
      usage_unresolved?: boolean;
      retrieval_calls?: number;
      synthesis_incomplete?: boolean;
      failure_type?: string;
      run_id?: string;
      finish_reason?: string;
      limit_reason?: string;
      diagnostics_saved?: boolean;
      cost_basis?: string;
      rewritten_query?: string;
      slots?: {
        current_stock?: {
          name: string;
          code: string;
        } | null;
        current_topic?: string | null;
        current_market_scope?: string;
        requested_action?: string;
        comparison_mode?: string | null;
        time_horizon?: string;
        follow_up?: boolean;
      };
      memory_profile?: {
        preferred_market?: string | null;
        last_stock_code?: string | null;
        last_stock_name?: string | null;
        active_goal?: string | null;
        pinned_memory?: string[];
        watchlist?: Array<{
          code: string;
          name?: string | null;
        }>;
      };
      heartbeat?: {
        ran?: boolean;
        summary_text?: string | null;
        memory_markdown_path?: string | null;
        heartbeat_count?: number;
        last_heartbeat_at?: string | null;
      };
    };
    _credits?: {
      charged: number;
      reserved: number;
      released: number;
      remaining?: number | null;
      unlimited?: boolean;
    };
    stock?: {
      name: string;
      code: string;
    };
    news?: NewsItem[];
    hotspots?: HotspotItem[];
    global_news?: GlobalNewsItem[];
    web_results?: WebSearchResult[];
  } & Partial<StockAnalysisResponse> &
    Partial<PortfolioAnalysisResponse> &
    Record<string, unknown>;
};

export type AgentClarification = {
  question: string;
  options: string[];
  allow_free_text: boolean;
};

export type CreditBalanceResponse = {
  balance: number | null;
  lifetime_granted: number;
  lifetime_purchased: number;
  lifetime_used: number;
  unlimited: boolean;
};

export type AgentHistoryTurn = {
  role: "user" | "agent";
  content: string;
  intent?: string | null;
  stock_code?: string | null;
  stock_name?: string | null;
};

export type AgentResearchCapabilities = {
  quick_available: boolean;
  deep_available: boolean;
  deep_unavailable_reason: string | null;
  deep_unavailable_message: string | null;
};

export type UserSettingsResponse = {
  llm_model: string;
  llm_model_source: "env";
  llm_base_url?: string | null;
  llm_configured: boolean;
  updated_at?: string | null;
};

export type InvestmentExperience = "beginner" | "one_to_three_years" | "three_to_five_years" | "five_plus_years";

export type WaitlistApplicationStatus = "submitted" | "reviewing" | "invited" | "declined";

export type WaitlistApplication = {
  id: string;
  user_id: string;
  email: string;
  investment_experience: InvestmentExperience;
  focus_markets: string[];
  research_goals: string[];
  note: string;
  status: WaitlistApplicationStatus;
  invitation_sent_at: string | null;
  invitation_email_id: string | null;
  created_at: string;
  updated_at: string;
};
