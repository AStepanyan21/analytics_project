import {
  Bar,
  BarChart,
  CartesianGrid,
  ResponsiveContainer,
  Tooltip,
  XAxis,
  YAxis,
} from "recharts";

import { formatNumber } from "../format";

export function toHistogramData(bins) {
  return bins.map((bin) => ({
    name: `${formatNumber(Math.round(bin.range_start))}–${formatNumber(
      Math.round(bin.range_end),
    )}`,
    count: bin.count,
  }));
}

export function PriceHistogram({ bins }) {
  const data = toHistogramData(bins);

  return (
    <div className="card h-100">
      <div className="card-body">
        <h2 className="h5">Распределение цен</h2>
        {data.length === 0 ? (
          <p className="text-muted">Нет данных</p>
        ) : (
          <ResponsiveContainer width="100%" height={300}>
            <BarChart data={data}>
              <CartesianGrid strokeDasharray="3 3" vertical={false} />
              <XAxis dataKey="name" tick={{ fontSize: 11 }} />
              <YAxis allowDecimals={false} />
              <Tooltip formatter={(value) => [value, "Товаров"]} />
              <Bar dataKey="count" fill="#6f42c1" isAnimationActive={false} />
            </BarChart>
          </ResponsiveContainer>
        )}
      </div>
    </div>
  );
}
