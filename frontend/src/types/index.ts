export interface Trade {
  id: number;
  symbol: string;
  direction: "LONG" | "SHORT";
  status: "PENDING" | "OPEN" | "CLOSED" | "CANCELLED";
  entry_price: number;
  exit_price?: number;
  quantity: number;
  realized_pnl?: number;
  return_pct?: number;
  strategy_name: string;
  trade_reason: string;
  expected_profit_hkd: number;
  entry_time?: string;
  exit_time?: string;
  reflection_notes?: string;
  was_successful?: boolean;
  mistake_category?: string;
  stop_loss_price?: number;
  take_profit_price?: number;
}

export interface Position {
  symbol: string;
  quantity: number;
  unrealized_pnl: number;
  market_value: number;
  avg_cost?: number;
}

export interface Portfolio {
  total_value_hkd: number;
  cash_hkd: number;
  positions_value_hkd: number;
  unrealized_pnl_hkd: number;
  realized_pnl_hkd: number;
  daily_pnl_hkd: number;
  positions: Position[];
}

export interface PortfolioMetrics {
  sharpe_ratio: number;
  sortino_ratio: number;
  max_drawdown_pct: number;
  win_rate: number;
  profit_factor: number;
  calmar_ratio: number;
}

export interface EquityPoint {
  date: string;
  value: number;
  daily_pnl: number;
}

export interface Signal {
  symbol: string;
  direction: "BUY" | "SELL" | "SHORT" | "COVER";
  entry_price: number;
  stop_loss: number;
  take_profit: number;
  expected_return_pct: number;
  expected_profit_hkd: number;
  confidence: number;
  strategy: string;
  reason: string;
  steps: string[];
}

export interface ReflectionSummary {
  total_reflections: number;
  win_rate: number;
  top_mistake_category: string;
  mistake_distribution: Record<string, number>;
  recent_lessons: string[];
}

export interface BacktestResult {
  symbol: string;
  period: string;
  initial_capital: number;
  final_capital: number;
  total_return_pct: number;
  annualized_return_pct: number;
  sharpe_ratio: number;
  max_drawdown_pct: number;
  win_rate: number;
  profit_factor: number;
  total_trades: number;
}
