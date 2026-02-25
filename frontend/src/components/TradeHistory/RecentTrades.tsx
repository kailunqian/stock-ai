import React, { useState } from "react";
import { useQuery } from "@tanstack/react-query";
import { ChevronDown, ChevronUp } from "lucide-react";
import { api } from "../../utils/api";
import { Trade } from "../../types";
import clsx from "clsx";

const TradeRow: React.FC<{ trade: Trade }> = ({ trade }) => {
  const [expanded, setExpanded] = useState(false);
  const pnl = trade.realized_pnl ?? 0;
  const isWin = pnl > 0;

  return (
    <>
      <tr
        className="border-b border-gray-800 hover:bg-gray-800/50 cursor-pointer transition-colors"
        onClick={() => setExpanded(!expanded)}
      >
        <td className="py-3 px-4">
          <div className="flex items-center gap-2">
            <span
              className={clsx(
                "text-xs font-bold px-2 py-0.5 rounded",
                trade.direction === "LONG"
                  ? "bg-blue-900/50 text-blue-400"
                  : "bg-orange-900/50 text-orange-400"
              )}
            >
              {trade.direction}
            </span>
            <span className="text-white font-medium text-sm">{trade.symbol}</span>
          </div>
        </td>
        <td className="py-3 px-4 text-gray-300 text-sm">{trade.strategy_name}</td>
        <td className="py-3 px-4 text-gray-300 text-sm">
          {trade.entry_price?.toFixed(2)} → {trade.exit_price?.toFixed(2) ?? "—"}
        </td>
        <td className="py-3 px-4">
          <span
            className={clsx(
              "font-semibold text-sm",
              isWin ? "text-green-400" : pnl < 0 ? "text-red-400" : "text-gray-400"
            )}
          >
            {pnl !== 0 ? `${pnl >= 0 ? "+" : ""}HK$${Math.abs(pnl).toLocaleString("en-HK", { maximumFractionDigits: 0 })}` : "—"}
          </span>
        </td>
        <td className="py-3 px-4">
          <span
            className={clsx(
              "text-xs px-2 py-1 rounded-full font-medium",
              trade.status === "CLOSED" && isWin && "bg-green-900/50 text-green-400",
              trade.status === "CLOSED" && !isWin && "bg-red-900/50 text-red-400",
              trade.status === "OPEN" && "bg-blue-900/50 text-blue-400",
              trade.status === "PENDING" && "bg-yellow-900/50 text-yellow-400"
            )}
          >
            {trade.status}
          </span>
        </td>
        <td className="py-3 px-4 text-gray-500 text-xs">
          {expanded ? <ChevronUp size={14} /> : <ChevronDown size={14} />}
        </td>
      </tr>
      {expanded && (
        <tr className="bg-gray-900/50">
          <td colSpan={6} className="px-4 py-4">
            <div className="grid grid-cols-1 md:grid-cols-2 gap-4 text-xs">
              <div>
                <p className="text-gray-400 font-medium mb-1">Trade Reason</p>
                <p className="text-gray-300 leading-relaxed">{trade.trade_reason}</p>
              </div>
              {trade.reflection_notes && (
                <div>
                  <p className="text-gray-400 font-medium mb-1">AI Reflection</p>
                  <p className="text-gray-300 leading-relaxed">{trade.reflection_notes}</p>
                  {trade.mistake_category && trade.mistake_category !== "NONE" && (
                    <span className="mt-1 inline-block bg-yellow-900/30 text-yellow-400 text-xs px-2 py-0.5 rounded">
                      {trade.mistake_category.replace(/_/g, " ")}
                    </span>
                  )}
                </div>
              )}
            </div>
          </td>
        </tr>
      )}
    </>
  );
};

export const RecentTrades: React.FC = () => {
  const { data: trades = [], isLoading } = useQuery<Trade[]>({
    queryKey: ["trades"],
    queryFn: () => api.get("/trades?limit=20"),
    refetchInterval: 30_000,
  });

  if (isLoading) {
    return <div className="text-gray-500 text-sm text-center py-8">Loading trades...</div>;
  }

  if (!trades.length) {
    return <div className="text-gray-500 text-sm text-center py-8">No trades yet. Run a backtest or start trading.</div>;
  }

  return (
    <div className="overflow-x-auto">
      <table className="w-full text-sm">
        <thead>
          <tr className="text-gray-500 text-xs uppercase border-b border-gray-800">
            <th className="pb-2 px-4 text-left">Symbol</th>
            <th className="pb-2 px-4 text-left">Strategy</th>
            <th className="pb-2 px-4 text-left">Entry → Exit</th>
            <th className="pb-2 px-4 text-left">P&L</th>
            <th className="pb-2 px-4 text-left">Status</th>
            <th className="pb-2 px-4" />
          </tr>
        </thead>
        <tbody>
          {trades.map((t) => (
            <TradeRow key={t.id} trade={t} />
          ))}
        </tbody>
      </table>
    </div>
  );
};
