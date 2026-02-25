import React from "react";
import { Position } from "../../types";
import clsx from "clsx";

interface Props {
  positions: Position[];
}

export const PositionsTable: React.FC<Props> = ({ positions }) => {
  if (!positions.length) {
    return (
      <div className="text-gray-500 text-sm text-center py-8">
        No open positions
      </div>
    );
  }

  return (
    <div className="overflow-x-auto">
      <table className="w-full text-sm">
        <thead>
          <tr className="text-gray-500 text-xs uppercase border-b border-gray-800">
            <th className="pb-2 text-left">Symbol</th>
            <th className="pb-2 text-right">Qty</th>
            <th className="pb-2 text-right">Market Value</th>
            <th className="pb-2 text-right">Unrealized P&L</th>
          </tr>
        </thead>
        <tbody>
          {positions.map((p) => (
            <tr key={p.symbol} className="border-b border-gray-800/50 hover:bg-gray-800/30">
              <td className="py-2.5 text-white font-medium">{p.symbol}</td>
              <td className="py-2.5 text-right text-gray-300">{p.quantity.toLocaleString()}</td>
              <td className="py-2.5 text-right text-gray-300">
                HK${p.market_value.toLocaleString("en-HK", { maximumFractionDigits: 0 })}
              </td>
              <td className="py-2.5 text-right">
                <span
                  className={clsx(
                    "font-semibold",
                    p.unrealized_pnl >= 0 ? "text-green-400" : "text-red-400"
                  )}
                >
                  {p.unrealized_pnl >= 0 ? "+" : ""}
                  HK${Math.abs(p.unrealized_pnl).toLocaleString("en-HK", { maximumFractionDigits: 0 })}
                </span>
              </td>
            </tr>
          ))}
        </tbody>
      </table>
    </div>
  );
};
