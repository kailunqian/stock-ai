import React from "react";
import { useQuery } from "@tanstack/react-query";
import { TrendingUp, TrendingDown, DollarSign, Activity, AlertCircle } from "lucide-react";
import { api } from "../../utils/api";
import { EquityChart } from "../Charts/EquityChart";
import { PnLBarChart } from "../Charts/PnLBarChart";
import { PositionsTable } from "../Portfolio/PositionsTable";
import { RecentTrades } from "../TradeHistory/RecentTrades";
import { SignalCards } from "../Signals/SignalCards";
import clsx from "clsx";

const StatCard: React.FC<{
  title: string;
  value: string;
  sub?: string;
  positive?: boolean;
  icon: React.ReactNode;
}> = ({ title, value, sub, positive, icon }) => (
  <div className="bg-gray-900 border border-gray-700 rounded-xl p-5">
    <div className="flex items-center justify-between mb-3">
      <span className="text-gray-400 text-sm font-medium">{title}</span>
      <div className="text-gray-500">{icon}</div>
    </div>
    <div
      className={clsx(
        "text-2xl font-bold",
        positive === true && "text-green-400",
        positive === false && "text-red-400",
        positive === undefined && "text-white"
      )}
    >
      {value}
    </div>
    {sub && <div className="text-gray-500 text-xs mt-1">{sub}</div>}
  </div>
);

export const Dashboard: React.FC = () => {
  const { data: portfolio } = useQuery({
    queryKey: ["portfolio"],
    queryFn: () => api.get("/portfolio"),
    refetchInterval: 30_000,
  });

  const { data: metrics } = useQuery({
    queryKey: ["metrics"],
    queryFn: () => api.get("/portfolio/metrics"),
    refetchInterval: 60_000,
  });

  const { data: equity } = useQuery({
    queryKey: ["equity"],
    queryFn: () => api.get("/portfolio/equity-curve?days=90"),
    refetchInterval: 300_000,
  });

  const { data: status } = useQuery({
    queryKey: ["status"],
    queryFn: () => api.get("/status"),
    refetchInterval: 15_000,
  });

  const dailyPnl = portfolio?.daily_pnl_hkd ?? 0;
  const totalPnl = (portfolio?.realized_pnl_hkd ?? 0) + (portfolio?.unrealized_pnl_hkd ?? 0);

  return (
    <div className="min-h-screen bg-gray-950 text-white p-6">
      {/* Header */}
      <div className="flex items-center justify-between mb-8">
        <div>
          <h1 className="text-2xl font-bold text-white">HK Stock AI</h1>
          <p className="text-gray-400 text-sm">香港股票 AI 交易系统</p>
        </div>
        <div className="flex items-center gap-3">
          <div
            className={clsx(
              "flex items-center gap-2 px-3 py-1.5 rounded-full text-sm font-medium",
              status?.market_open
                ? "bg-green-900/50 text-green-400 border border-green-700"
                : "bg-gray-800 text-gray-400 border border-gray-700"
            )}
          >
            <span
              className={clsx(
                "w-2 h-2 rounded-full",
                status?.market_open ? "bg-green-400 animate-pulse" : "bg-gray-500"
              )}
            />
            {status?.market_open ? "Market Open" : "Market Closed"}
          </div>
        </div>
      </div>

      {/* Stats row */}
      <div className="grid grid-cols-2 lg:grid-cols-4 gap-4 mb-6">
        <StatCard
          title="Total Portfolio"
          value={`HK$${(portfolio?.total_value_hkd ?? 0).toLocaleString("en-HK", { maximumFractionDigits: 0 })}`}
          sub={`Cash: HK$${(portfolio?.cash_hkd ?? 0).toLocaleString()}`}
          icon={<DollarSign size={18} />}
        />
        <StatCard
          title="Total P&L"
          value={`${totalPnl >= 0 ? "+" : ""}HK$${Math.abs(totalPnl).toLocaleString("en-HK", { maximumFractionDigits: 0 })}`}
          positive={totalPnl >= 0}
          icon={totalPnl >= 0 ? <TrendingUp size={18} /> : <TrendingDown size={18} />}
        />
        <StatCard
          title="Today's P&L"
          value={`${dailyPnl >= 0 ? "+" : ""}HK$${Math.abs(dailyPnl).toLocaleString("en-HK", { maximumFractionDigits: 0 })}`}
          positive={dailyPnl >= 0}
          icon={<Activity size={18} />}
        />
        <StatCard
          title="Win Rate"
          value={`${((metrics?.win_rate ?? 0) * 100).toFixed(1)}%`}
          sub={`Sharpe: ${(metrics?.sharpe_ratio ?? 0).toFixed(2)}`}
          positive={(metrics?.win_rate ?? 0) > 0.5}
          icon={<AlertCircle size={18} />}
        />
      </div>

      {/* Charts row */}
      <div className="grid grid-cols-1 lg:grid-cols-3 gap-4 mb-6">
        <div className="lg:col-span-2 bg-gray-900 border border-gray-700 rounded-xl p-5">
          <h2 className="text-sm font-semibold text-gray-300 mb-4">Portfolio Equity Curve</h2>
          <EquityChart data={equity?.data ?? []} />
        </div>
        <div className="bg-gray-900 border border-gray-700 rounded-xl p-5">
          <h2 className="text-sm font-semibold text-gray-300 mb-4">Daily P&L (Last 30d)</h2>
          <PnLBarChart data={equity?.data?.slice(-30) ?? []} />
        </div>
      </div>

      {/* Signals + Positions row */}
      <div className="grid grid-cols-1 lg:grid-cols-2 gap-4 mb-6">
        <div className="bg-gray-900 border border-gray-700 rounded-xl p-5">
          <h2 className="text-sm font-semibold text-gray-300 mb-4">Live Signals</h2>
          <SignalCards />
        </div>
        <div className="bg-gray-900 border border-gray-700 rounded-xl p-5">
          <h2 className="text-sm font-semibold text-gray-300 mb-4">Open Positions</h2>
          <PositionsTable positions={portfolio?.positions ?? []} />
        </div>
      </div>

      {/* Recent trades */}
      <div className="bg-gray-900 border border-gray-700 rounded-xl p-5">
        <h2 className="text-sm font-semibold text-gray-300 mb-4">Recent Trades</h2>
        <RecentTrades />
      </div>
    </div>
  );
};
