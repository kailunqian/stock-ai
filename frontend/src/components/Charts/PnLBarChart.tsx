import React from "react";
import {
  BarChart,
  Bar,
  XAxis,
  YAxis,
  CartesianGrid,
  Tooltip,
  Cell,
  ResponsiveContainer,
} from "recharts";
import { EquityPoint } from "../../types";
import { format, parseISO } from "date-fns";

interface Props {
  data: EquityPoint[];
}

export const PnLBarChart: React.FC<Props> = ({ data }) => {
  const formatted = data.map((d) => ({
    ...d,
    displayDate: d.date ? format(parseISO(d.date), "MM/dd") : "",
  }));

  return (
    <ResponsiveContainer width="100%" height={220}>
      <BarChart data={formatted} margin={{ top: 5, right: 5, bottom: 5, left: 5 }}>
        <CartesianGrid strokeDasharray="3 3" stroke="#1f2937" vertical={false} />
        <XAxis
          dataKey="displayDate"
          tick={{ fill: "#6b7280", fontSize: 10 }}
          tickLine={false}
          axisLine={false}
          interval={4}
        />
        <YAxis
          tick={{ fill: "#6b7280", fontSize: 10 }}
          tickLine={false}
          axisLine={false}
          tickFormatter={(v) => `$${v >= 0 ? "+" : ""}${(v / 1000).toFixed(1)}k`}
        />
        <Tooltip
          formatter={(val: number) => [
            `${val >= 0 ? "+" : ""}HK$${Math.abs(val).toLocaleString()}`,
            "P&L",
          ]}
          contentStyle={{
            backgroundColor: "#1f2937",
            border: "1px solid #374151",
            borderRadius: "8px",
            fontSize: "12px",
          }}
          labelStyle={{ color: "#9ca3af" }}
        />
        <Bar dataKey="daily_pnl" radius={[2, 2, 0, 0]}>
          {formatted.map((entry, index) => (
            <Cell
              key={index}
              fill={entry.daily_pnl >= 0 ? "#22c55e" : "#ef4444"}
              fillOpacity={0.8}
            />
          ))}
        </Bar>
      </BarChart>
    </ResponsiveContainer>
  );
};
