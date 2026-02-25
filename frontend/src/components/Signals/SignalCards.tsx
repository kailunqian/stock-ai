import React, { useState } from "react";
import { useQuery } from "@tanstack/react-query";
import { ChevronDown, ChevronUp, TrendingUp, TrendingDown } from "lucide-react";
import { api } from "../../utils/api";
import { Signal } from "../../types";
import clsx from "clsx";

const SignalCard: React.FC<{ signal: Signal }> = ({ signal }) => {
  const [expanded, setExpanded] = useState(false);
  const isBuy = signal.direction === "BUY";

  return (
    <div className="border border-gray-700 rounded-lg mb-3 overflow-hidden">
      <div
        className="flex items-center justify-between p-3 cursor-pointer hover:bg-gray-800/50"
        onClick={() => setExpanded(!expanded)}
      >
        <div className="flex items-center gap-3">
          <div
            className={clsx(
              "flex items-center gap-1 text-xs font-bold px-2 py-1 rounded",
              isBuy ? "bg-green-900/50 text-green-400" : "bg-red-900/50 text-red-400"
            )}
          >
            {isBuy ? <TrendingUp size={12} /> : <TrendingDown size={12} />}
            {signal.direction}
          </div>
          <span className="text-white font-semibold text-sm">{signal.symbol}</span>
          <span className="text-gray-400 text-xs">{signal.strategy}</span>
        </div>
        <div className="flex items-center gap-3">
          <div className="text-right">
            <p className="text-green-400 font-semibold text-sm">
              +HK${signal.expected_profit_hkd.toFixed(0)}
            </p>
            <p className="text-gray-500 text-xs">{(signal.confidence * 100).toFixed(0)}% conf</p>
          </div>
          {expanded ? <ChevronUp size={14} className="text-gray-500" /> : <ChevronDown size={14} className="text-gray-500" />}
        </div>
      </div>

      {expanded && (
        <div className="px-3 pb-3 border-t border-gray-800 pt-3 space-y-3">
          {/* Price levels */}
          <div className="grid grid-cols-3 gap-2 text-xs">
            <div className="bg-gray-800 rounded p-2">
              <p className="text-gray-500">Entry</p>
              <p className="text-white font-medium">{signal.entry_price.toFixed(2)}</p>
            </div>
            <div className="bg-red-900/20 border border-red-900/40 rounded p-2">
              <p className="text-red-400">Stop Loss</p>
              <p className="text-red-300 font-medium">{signal.stop_loss.toFixed(2)}</p>
            </div>
            <div className="bg-green-900/20 border border-green-900/40 rounded p-2">
              <p className="text-green-400">Take Profit</p>
              <p className="text-green-300 font-medium">{signal.take_profit.toFixed(2)}</p>
            </div>
          </div>

          {/* Reason */}
          <div>
            <p className="text-gray-500 text-xs font-medium mb-1">Analysis</p>
            <p className="text-gray-300 text-xs leading-relaxed">{signal.reason}</p>
          </div>

          {/* Steps */}
          <div>
            <p className="text-gray-500 text-xs font-medium mb-1">Execution Steps</p>
            <ul className="space-y-0.5">
              {signal.steps.map((step, i) => (
                <li key={i} className="text-gray-400 text-xs">{step}</li>
              ))}
            </ul>
          </div>
        </div>
      )}
    </div>
  );
};

export const SignalCards: React.FC = () => {
  const { data: signals = [], isLoading } = useQuery<Signal[]>({
    queryKey: ["signals"],
    queryFn: () => api.get("/signals/scan?min_confidence=0.62"),
    refetchInterval: 60_000,
  });

  if (isLoading) {
    return <div className="text-gray-500 text-sm text-center py-4">Scanning market...</div>;
  }

  if (!signals.length) {
    return (
      <div className="text-gray-500 text-sm text-center py-4">
        No signals above confidence threshold
      </div>
    );
  }

  return (
    <div>
      {signals.slice(0, 5).map((s, i) => (
        <SignalCard key={i} signal={s} />
      ))}
    </div>
  );
};
